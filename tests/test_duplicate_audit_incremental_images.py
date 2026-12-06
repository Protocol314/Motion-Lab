"""Small, offline regressions for incremental image comparison and file bounds."""

import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from scripts import duplicate_audit_incremental_images as incremental


PROJECT = Path(__file__).resolve().parents[1]


def texture_bytes(seed=0):
    """48px asymmetric texture: enough structure to confirm an exact clone."""
    pixels = bytearray()
    for y in range(48):
        for x in range(48):
            value = 40 + ((x // (6 + seed) + 2 * (y // 8)) % 3) * 55
            if (x - 14) ** 2 + (y - 31) ** 2 < 67:
                value += 30
            pixels.extend((value, value // 2 + 30, 220 - value // 2))
    output = io.BytesIO()
    Image.frombytes("RGB", (48, 48), bytes(pixels)).save(output, "JPEG", quality=95)
    return output.getvalue()


def image_record(identifier, body):
    digest = hashlib.sha256(body).hexdigest()
    return {
        "id": identifier, "title": identifier, "description": "Generated static test texture.",
        "category": "material", "domain": "design", "tags": [], "colors": [],
        "sourceUrl": "https://example.org/" + identifier, "sourceName": "Test fixture",
        "license": "CC0-1.0", "licenseText": "Generated test fixture.",
        "verifiedAt": "2026-10-26", "verification": "fixture", "access": "public",
        "kind": "image", "language": "image", "code": None,
        "preview": {"type": "image", "variant": "material"},
        "image": {"path": "assets/materials/" + identifier + ".jpg", "mime": "image/jpeg",
                  "width": 48, "height": 48, "sha256": digest, "sourceSha256": digest},
    }


class IncrementalImageAuditTest(unittest.TestCase):
    def setUp(self):
        # All temporary roots, including the outside-path fixture, stay in the workspace.
        self.temporary = tempfile.TemporaryDirectory(dir=PROJECT / "tests")
        self.addCleanup(self.temporary.cleanup)
        self.parent = Path(self.temporary.name).resolve()
        self.root = self.parent / "project"
        (self.root / "data").mkdir(parents=True)
        self.baseline = []

    def add_baseline(self, identifier, body):
        item = image_record(identifier, body)
        target = self.root / "dist" / item["image"]["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        self.baseline.append(item)
        (self.root / "data/catalog.json").write_text(
            json.dumps({"items": self.baseline, "aliases": {}}), encoding="utf-8")
        return item, target

    def candidate(self, identifier, body):
        target = self.root / "work" / (identifier + ".jpg")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        return {"record": image_record(identifier, body),
                "workImagePath": target.relative_to(self.root).as_posix()}

    def test_exact_new_clone_is_recognized_against_valid_baseline_records(self):
        body = texture_bytes()
        self.add_baseline("old-a", body)
        self.add_baseline("old-b", texture_bytes(1))
        result = incremental.audit(self.root, [self.candidate("new-clone", body)])

        self.assertEqual(result["items"][0]["exactStoredMatches"], ["old-a"])
        confirmed = next(pair for pair in result["confirmedPairs"]
                         if pair["ids"] == ["new-clone", "old-a"])
        self.assertEqual(confirmed["scope"], "new-to-existing")
        self.assertGreater(confirmed["normalizedCorrelation"], 0.999)
        self.assertEqual(result["coverage"]["baselineFileHashesVerified"], 2)
        self.assertFalse(result["sourceExecution"])
        self.assertFalse(result["browserRendering"])

    def test_no_old_pairs_are_compared_even_when_every_texture_matches(self):
        body = texture_bytes()
        for name in ("old-a", "old-b", "old-c"):
            self.add_baseline(name, body)
        candidates = [self.candidate("new-a", body), self.candidate("new-b", body)]
        # Exercise the real structural matcher; its call count catches hidden old-pair work.
        with patch.object(incremental, "compare_image_structure",
                          wraps=incremental.compare_image_structure) as compare:
            result = incremental.audit(self.root, candidates)

        self.assertEqual(result["coverage"]["oldToOldComparisons"], 0)
        self.assertEqual(result["coverage"]["newToExistingPairs"], 6)
        self.assertEqual(result["coverage"]["newToNewPairs"], 1)
        self.assertEqual(compare.call_count, 7)
        self.assertEqual(len(result["pairs"]), 7)
        for pair in result["pairs"]:
            self.assertTrue(pair["ids"][0].startswith("new-"))
            self.assertIn(pair["scope"], ("new-to-existing", "new-to-new"))

    def test_changed_baseline_bytes_are_rejected_even_with_matching_cached_features(self):
        body = texture_bytes()
        item, path = self.add_baseline("old-a", body)
        cached = [{"id": item["id"], "canonicalSha256": item["image"]["sha256"],
                   "features": incremental.image_features(incremental.decode_image(body))}]
        path.write_bytes(texture_bytes(1))

        with self.assertRaisesRegex(ValueError, "Baseline image digest changed"):
            incremental.audit(self.root, [self.candidate("new-a", body)], cached)

    def test_relative_and_absolute_work_image_paths_outside_root_are_rejected(self):
        body = texture_bytes()
        self.add_baseline("old-a", body)
        outside = self.parent / "outside.jpg"
        outside.write_bytes(body)
        for value in ("../outside.jpg", str(outside)):
            with self.subTest(workImagePath=value):
                candidate = {"record": image_record("new-outside", body), "workImagePath": value}
                with self.assertRaisesRegex(ValueError, "escaped the project"):
                    incremental.audit(self.root, [candidate])

    def test_feature_cache_arrays_and_nonfinite_values_are_bounded(self):
        body = texture_bytes()
        item, _ = self.add_baseline('old-a', body)
        feature = incremental.image_features(incremental.decode_image(body))
        cached = {'id': item['id'], 'canonicalSha256': item['image']['sha256'], 'features': feature}
        self.assertEqual(set(incremental.cached_features([cached])), {'old-a'})
        for name, value in (('hashes', [0] * 9), ('quantiles', [0] * 16),
                            ('spectrum', [float('nan')] * 7), ('edge', float('inf'))):
            with self.subTest(field=name):
                invalid = {**cached, 'features': {**feature, name: value}}
                with self.assertRaisesRegex(ValueError, 'feature cache'):
                    incremental.cached_features([invalid])
        with self.assertRaisesRegex(ValueError, 'entry limit'):
            incremental.cached_features([cached] * 3001)
        with self.assertRaisesRegex(ValueError, 'identity'):
            incremental.cached_features([cached, cached])


if __name__ == "__main__":
    unittest.main()
