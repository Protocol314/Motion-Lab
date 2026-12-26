"""Offline consistency checks for the 2026-12-07 inventory and its additions."""
from hashlib import sha256
import json
from pathlib import Path
import unittest


DATA = Path(__file__).resolve().parents[1] / "data"
REVIEW = DATA / "upstream/refresh-20261207"


def load(path):
    return json.loads(path.read_bytes())


class DecemberRefreshTest(unittest.TestCase):
    def test_review_is_bound_to_the_complete_previous_catalog(self):
        report = load(DATA / "source-refresh-report-20261207.json")
        for evidence in report["evidence"]:
            path = DATA.parent / evidence["path"]
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), evidence["sha256"], path.name)
        coverage = load(REVIEW / "coverage.json")
        self.assertEqual(coverage["baselineCatalogSha256"], report["baselineCatalogSha256"])
        audited = []
        for name in ("github.json", "web.json"):
            review = load(REVIEW / name)
            self.assertEqual(coverage["baselineCatalogSha256"], review["baselineCatalogSha256"])
            audited.extend(review["sources"])
        keys = lambda rows: [(r["index"], r["sourceId"]) for r in rows]
        self.assertCountEqual(keys(audited), keys(coverage["sources"]))
        self.assertEqual(len(set(keys(audited))), report["scope"]["registeredSources"])
        original_ids = [i for row in coverage["sources"] for i in row["recordIds"]]
        self.assertEqual(len(original_ids), len(set(original_ids)))
        self.assertEqual(len(original_ids), report["scope"]["originalIdentities"])
        self.assertTrue(set(original_ids).isdisjoint(report["verification"]["addedIds"]))

    def test_every_new_id_has_one_input_and_every_reference_has_one_review(self):
        report = load(DATA / "source-refresh-report-20261207.json")
        items = [row for name in report["added"]["inputs"] for row in load(DATA / (name + ".json"))]
        ids = [row["id"] for row in items]
        self.assertEqual(len(set(ids)), len(items))
        self.assertCountEqual(ids, report["verification"]["addedIds"])
        reviews = []
        for name in ("dec-motion", "dec-motion-002", "dec-web", "refresh-20261207"):
            batch = load(DATA / ("reference-review-" + name + ".json"))["reviews"]
            self.assertLessEqual(len(batch), 500)
            reviews.extend(batch)
        references = [row for row in items if row["kind"] == "reference"]
        self.assertCountEqual([r["id"] for r in reviews], [r["id"] for r in references])
        self.assertEqual(len({r["sourceUrl"].rstrip("/") for r in references}), len(references))
        self.assertTrue(all(r["code"] is None for r in references))
        self.assertEqual(report["before"]["total"] + len(items), report["after"]["total"])


if __name__ == "__main__":
    unittest.main()
