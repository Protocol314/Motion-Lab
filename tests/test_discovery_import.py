"""Offline discovery reconstruction must fail before publishing invalid evidence."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.analyze import analyze_item
from scripts.build import build, validate_item
from scripts.import_discovery import make_source_item, rebuild
from scripts.verify_catalog import verify
from tests.test_motionlab import item as catalog_item
from tests.test_source_review import fixture


def source_spec(item):
    review = item["sourceReview"]
    return {
        **{key: item[key] for key in
           ("id", "title", "sourceName", "sourceUrl", "license", "language")},
        "licenseUrl": item["sourceUrl"],
        "originalPath": item["collectionEvidence"]["original"]["path"],
        "noticePath": item["collectionEvidence"]["notice"]["path"],
        "revision": review["revision"], "classification": review["classification"],
        **review["sourceRange"],
        "summaryKO": review["evidence"]["summaryKO"],
        "summaryEN": review["evidence"]["summaryEN"],
        "previewCode": review["preview"]["code"],
        "dependencies": review["dependencies"], "limitations": review["limitations"],
    }


class DiscoveryImportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.manifest = self.root / "data/upstream/expansion12-discovery/accepted-manifest.json"
        self.manifest.parent.mkdir(parents=True)
        self.output = self.root / "data/expansion12-discovery-items.json"

    def write_manifest(self, entries):
        self.manifest.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")

    def test_reviewed_records_rebuild_losslessly_and_repeatably(self):
        records = [fixture(self.root, "typescript"), fixture(self.root, "wgsl")]
        self.write_manifest([{"record": item} for item in records])
        self.assertEqual(rebuild(self.root), records)
        first_output = self.output.read_bytes()
        self.assertEqual(json.loads(first_output), records)
        self.assertEqual(rebuild(self.root), records)
        self.assertEqual(self.output.read_bytes(), first_output)
        for item in records:
            self.assertIn("\r\n", item["code"])
            self.assertEqual(analyze_item(item)["preview"]["renderer"], "none")

    def test_source_adaptation_import_preserves_explicit_mit_preview_rights(self):
        item = fixture(self.root)
        spec = source_spec(item)
        spec.update(previewMode="source-adaptation", previewLanguage="svg", previewLicense="MIT",
                    previewAttribution=item["sourceName"], previewNotice=item["licenseText"].strip())
        rebuilt = make_source_item(spec, root=self.root)
        self.assertEqual(rebuilt["code"], item["code"])
        self.assertEqual(rebuilt["sourceReview"]["preview"]["mode"], "source-adaptation")
        self.assertEqual(rebuilt["sourceReview"]["preview"]["license"], "MIT")
        self.assertEqual(rebuilt["sourceReview"]["preview"]["notice"], item["licenseText"].strip())

    def test_november_wave_rejects_unreviewed_glsl_before_publishing(self):
        item = fixture(self.root, "glsl")
        item.pop("sourceReview")
        # This legacy receipt prefix permits native GLSL elsewhere. The new
        # intake must still require a reviewed, inert source record.
        path = self.root / "data/refresh-november-items.json"
        path.write_text(json.dumps([item]), encoding="utf-8")
        with self.assertRaises(ValueError):
            build(self.root)
        self.assertFalse((self.root / "dist/catalog.json").exists())

    def test_record_range_mismatch_preserves_existing_output(self):
        item = fixture(self.root, "wgsl")
        item["sourceReview"]["sourceRange"]["startLine"] = 1
        self.write_manifest([{"record": item}])
        previous = b"previous output must remain unchanged\n"
        self.output.write_bytes(previous)
        with self.assertRaisesRegex(ValueError, "range does not exactly reproduce"):
            rebuild(self.root)
        self.assertEqual(self.output.read_bytes(), previous)

    def test_ambiguous_or_missing_entry_and_duplicate_id_never_publish(self):
        item = fixture(self.root, "typescript")
        cases = (
            ([{"record": item, "sourceSpec": source_spec(item)}], "one sourceSpec or record"),
            ([{}], "one sourceSpec or record"),
            ([{"record": item}, {"record": deepcopy(item)}], "Duplicate discovery record identity"),
        )
        for entries, message in cases:
            with self.subTest(message=message):
                self.write_manifest(entries)
                with self.assertRaisesRegex(ValueError, message):
                    rebuild(self.root)
                self.assertFalse(self.output.exists())

    def test_original_execution_sentinel_stays_inert_in_both_import_branches(self):
        marker = self.root / "original-must-never-execute.txt"
        body = ("from pathlib import Path\r\n"
                + "Path(" + repr(str(marker)) + ").write_text('executed')\r\n"
                + "raise RuntimeError('original source was executed')\r\n")
        item = fixture(self.root, "python", body)
        for entry in ({"record": item}, {"sourceSpec": source_spec(item)}):
            with self.subTest(branch=next(iter(entry))):
                self.write_manifest([entry])
                rebuilt = rebuild(self.root)[0]
                self.assertFalse(marker.exists())
                self.assertEqual(rebuilt["code"], body)
                self.assertEqual(rebuilt["collectionEvidence"], item["collectionEvidence"])
                self.assertEqual(rebuilt["sourceReview"]["sourceRange"], {"startLine": 2, "endLine": 4})
                self.assertEqual(analyze_item(rebuilt)["preview"]["renderer"], "none")

    def test_missing_glsl_or_json_review_cannot_publish_even_with_legacy_receipt_path(self):
        samples = {
            "glsl": "vec4 transition(vec2 uv) {\r\n  return vec4(uv, 0.0, 1.0);\r\n}\r\n",
            "json": '{\r\n  "sourceOnly": "keep as data"\r\n}\r\n',
        }
        for language, body in samples.items():
            for prefix in ("expansion12-discovery-test", "expansion12-promptfilm"):
                with self.subTest(language=language, receipt_prefix=prefix):
                    item = fixture(self.root, language, body)
                    item.pop("sourceReview")
                    for role in ("original", "notice"):
                        descriptor = item["collectionEvidence"][role]
                        old_path = self.root / descriptor["path"]
                        path = self.root / "data/upstream" / prefix / old_path.name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(old_path.read_bytes())
                        descriptor["path"] = path.relative_to(self.root).as_posix()
                    if language == "glsl" and prefix.startswith("expansion12-discovery"):
                        with self.assertRaises(ValueError):
                            validate_item(item)
                    self.write_manifest([{"record": item}])
                    with self.assertRaises(ValueError):
                        rebuild(self.root)
                    self.assertFalse(self.output.exists())
                    # A hand-written wave must not bypass the importer guard.
                    self.output.write_text(json.dumps([item]), encoding="utf-8")
                    before = self.output.read_bytes()
                    with self.assertRaises(ValueError):
                        build(self.root)
                    self.assertEqual(self.output.read_bytes(), before)
                    self.assertFalse((self.root / "data/catalog.json").exists())
                    self.assertFalse((self.root / "data/motionlab.sqlite").exists())
                    self.output.unlink()

    def test_legacy_native_glsl_stays_supported_outside_discovery(self):
        body = "vec4 transition(vec2 uv) {\r\n  return vec4(uv, 0.0, 1.0);\r\n}\r\n"
        item = fixture(self.root, "glsl", body)
        item.pop("sourceReview")
        validate_item(item)
        (self.root / "data/imported-items.json").write_text(json.dumps([item]), encoding="utf-8")
        stats = build(self.root)
        published = json.loads((self.root / "data/catalog.json").read_text(encoding="utf-8"))["items"]
        self.assertEqual(stats["total"], 1)
        self.assertEqual(published[0]["code"], body)
        self.assertNotIn("sourceReview", published[0])
        self.assertEqual(published[0]["analysis"]["preview"]["renderer"], "glsl")

    def test_lucian_collection_preserves_html_and_does_not_overwrite_discovery(self):
        item = fixture(self.root, "html")
        manifest = self.root / "data/upstream/expansion12-lucian-uxui/accepted-manifest.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps([{"sourceSpec": source_spec(item)}]), encoding="utf-8")
        self.output.write_bytes(b"existing discovery output\n")
        records = rebuild(self.root, collection="lucian")
        self.assertEqual(records[0]["code"], item["code"])
        self.assertEqual(analyze_item(records[0])["preview"]["renderer"], "none")
        self.assertEqual(self.output.read_bytes(), b"existing discovery output\n")
        output = self.root / "data/expansion12-lucian-items.json"
        before = output.read_bytes()
        self.assertEqual(rebuild(self.root, collection="lucian"), records)
        self.assertEqual(output.read_bytes(), before)

    def test_collection_selector_cannot_be_an_arbitrary_path(self):
        for value in ("../outside", "expansion12-discovery", "", None, []):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Unknown reviewed source collection"):
                rebuild(self.root, collection=value)
        self.assertFalse(self.output.exists())

    def test_lucian_record_limit_preserves_previous_output(self):
        manifest = self.root / "data/upstream/expansion12-lucian-uxui/accepted-manifest.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps([{}] * 201), encoding="utf-8")
        output = self.root / "data/expansion12-lucian-items.json"
        output.write_bytes(b"previous Lucian output\n")
        with self.assertRaisesRegex(ValueError, "bounded discovery manifest"):
            rebuild(self.root, collection="lucian")
        self.assertEqual(output.read_bytes(), b"previous Lucian output\n")

    def test_lucian_wave_cannot_bypass_source_review_and_builds_verified_html(self):
        original = fixture(self.root, "html")
        wave = self.root / "data/expansion12-lucian-items.json"
        wave.write_text(json.dumps([original]), encoding="utf-8")
        stats = build(self.root)
        result = verify(self.root, minimum=1, minimum_stored=1)
        self.assertEqual(stats["total"], 1)
        self.assertEqual(result["codeLanguages"], {"html": 1})
        bad = fixture(self.root, "glsl")
        bad.pop("sourceReview")
        wave.write_text(json.dumps([bad]), encoding="utf-8")
        before = (self.root / "data/catalog.json").read_bytes()
        with self.assertRaises(ValueError):
            build(self.root)
        self.assertEqual((self.root / "data/catalog.json").read_bytes(), before)

    def test_mixed_baseline_and_discovery_references_build_and_verify_in_same_order(self):
        existing = catalog_item("existing-reference", "Existing reference", "reference", "reference")
        discovered = catalog_item("discovered-reference", "New discovery reference", "reference", "reference")
        original = fixture(self.root, "typescript")
        for filename, records in (
            ("research-sources.json", [existing]),
            ("discovery-reference-items.json", [discovered]),
            ("manual-items.json", [original]),
        ):
            (self.root / "data" / filename).write_text(json.dumps(records), encoding="utf-8")
        (self.root / "data/consolidation-policy.json").write_text(
            json.dumps({"version": 1, "groups": []}), encoding="utf-8")
        stats = build(self.root)
        published = json.loads((self.root / "data/catalog.json").read_text(encoding="utf-8"))["items"]
        self.assertEqual([entry["id"] for entry in published],
                         [existing["id"], discovered["id"], original["id"]])
        self.assertEqual(published[-1]["code"], original["code"])
        self.assertEqual(published[-1]["sourceReview"], original["sourceReview"])
        self.assertEqual(stats["total"], 3)
        result = verify(self.root, minimum=3, minimum_stored=1)
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["originalIdentities"], 3)
        self.assertEqual(result["mergedGroups"], 0)
        self.assertEqual(result["aliases"], 0)
        self.assertEqual(result["codeLanguages"], {"typescript": 1})


if __name__ == "__main__":
    unittest.main()
