"""Lossless Cloudflare staging and bounded D1 import from isolated fixtures."""

from copy import deepcopy
from contextlib import closing
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from motionlab.catalog import Catalog
from motionlab.payload_codec import encode_payload
from scripts.build import build_database
from scripts.build_cloudflare import (MAX_ASSET_BYTES, MAX_STATEMENT_BYTES, PART_BYTES,
                                     build_cloudflare, discovery_entry, export_d1)
from scripts.site_files import REQUIRED_FILES


def fixture_item(identifier="fixture", *, code=".sample{opacity:1}"):
    return {"id": identifier, "title": "A'); DROP TABLE items; -- 한글", "description": "apostrophe's pulse;\nsecond line",
            "category": "animation", "license": "MIT", "licenseUrl": "https://example.org/license",
            "licenseText": "Original rights and full notice", "kind": "code", "language": "css", "access": "public",
            "sourceName": "Author's source", "sourceUrl": "https://example.org/fixture", "tags": ["pulse"],
            "code": code, "analysis": {"domain": "motion", "assetType": "animation", "effects": ["fade"],
                "components": ["shape"], "useCases": ["intro"], "properties": [], "techniques": ["keyframes"],
                "evidence": {"basis": "code", "confidence": "high", "summaryKO": "검증 문구", "summaryEN": "pulse source",
                             "signals": ["fixture"]}}}


class CloudflareFixture(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        for name in REQUIRED_FILES:
            (self.dist / name).write_bytes(b"public\n")
        skill = self.root / "skills/motion-lab"
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_bytes(b"---\nname: motion-lab\n---\nRetrieve only selected records.\n")
        (skill / "scripts/retrieve.py").write_bytes(b"# UTF-8 helper fixture\r\nprint('retrieval')\r\n")
        (self.root / "LICENSE").write_bytes(b"Fixture code license\n")
        self.item = fixture_item()
        self.write_database([self.item])

    def write_database(self, items, aliases=None):
        build_database(self.root / "data/motionlab.sqlite",
                       {"items": items, "aliases": aliases or {}, "stats": {"total": len(items)},
                        "version": 1, "updatedAt": "2026-10-19"})

    def restored(self, path):
        sql = path.read_text(encoding="utf-8")
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        connection.executescript(sql)
        return connection

    def test_only_public_dist_and_exact_three_file_skill_archive_are_published(self):
        for name in ("data/private.json", ".vsf/private.md", "skills/motion-lab/.env",
                     "skills/motion-lab/scripts/__pycache__/cached.pyc"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture-private")
        result = build_cloudflare(self.root)
        stage = self.root / "_cloudflare"
        self.assertEqual(result["entry"], "/dist/index.html")
        self.assertEqual((stage / "assets/dist/app.js").read_bytes(), b"public\n")
        self.assertEqual((stage / "assets/dist/repository-highlight.js").read_bytes(), b"public\n")
        icon = (self.dist / "favicon.ico").read_bytes()
        self.assertEqual((stage / "assets/favicon.ico").read_bytes(), icon)
        self.assertEqual((stage / "assets/dist/favicon.ico").read_bytes(), icon)
        self.assertEqual({p.name for p in stage.iterdir()}, {"assets", "catalog.sql", "manifest.json"})
        self.assertFalse((stage / "assets/data").exists())
        self.assertFalse((self.dist / "motion-lab-skill.zip").exists())
        redirect = (stage / "assets/redirect.js").read_text(encoding="utf-8")
        self.assertIn("destination.hash = location.hash", redirect)
        self.assertIn("destination.search = location.search", redirect)
        self.assertIn('./dist/index.html', (stage / "assets/index.html").read_text(encoding="utf-8"))
        with zipfile.ZipFile(stage / "assets/dist/motion-lab-skill.zip") as archive:
            self.assertEqual(set(archive.namelist()), {"motion-lab/SKILL.md", "motion-lab/scripts/retrieve.py", "motion-lab/LICENSE"})
            for source, name in (("skills/motion-lab/SKILL.md", "motion-lab/SKILL.md"),
                                 ("skills/motion-lab/scripts/retrieve.py", "motion-lab/scripts/retrieve.py"),
                                 ("LICENSE", "motion-lab/LICENSE")):
                self.assertEqual(archive.read(name), (self.root / source).read_bytes())
        vocabulary = json.loads((self.root / "cloudflare/generated/vocabulary.json").read_text())
        self.assertIn("domain", vocabulary["filters"])
        self.assertEqual(json.loads((self.root / "cloudflare/generated/bulk.json").read_text()), {"version": 1, "routes": {}})

    def test_actual_25_mib_boundary_splits_into_raw_8_mib_parts_without_loss(self):
        large = self.dist / "large-export.bin"
        with large.open("wb") as stream:
            stream.write(b"\x00\xff'\n")
            stream.truncate(MAX_ASSET_BYTES + 1)
        expected = hashlib.sha256(large.read_bytes()).hexdigest()
        result = build_cloudflare(self.root)
        route = result["routes"]["/dist/large-export.bin"]
        self.assertFalse((self.root / "_cloudflare/assets/dist/large-export.bin").exists())
        self.assertEqual(route["sha256"], expected)
        self.assertEqual(route["bytes"], MAX_ASSET_BYTES + 1)
        self.assertEqual(len(route["parts"]), 4)
        digest, size = hashlib.sha256(), 0
        for index, part in enumerate(route["parts"]):
            self.assertEqual(part["path"], f"/__bulk/{expected}/{index}.bin")
            content = (self.root / "_cloudflare/assets" / part["path"].lstrip("/")).read_bytes()
            self.assertLessEqual(len(content), PART_BYTES)
            self.assertEqual(hashlib.sha256(content).hexdigest(), part["sha256"])
            digest.update(content)
            size += len(content)
        self.assertEqual((digest.hexdigest(), size), (expected, MAX_ASSET_BYTES + 1))

    def test_root_headers_are_mapped_to_asset_root_with_original_bytes(self):
        headers = b"/dist/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
        (self.dist / "_headers").write_bytes(headers)
        result = build_cloudflare(self.root)
        stage = self.root / "_cloudflare"
        self.assertEqual((stage / "assets/_headers").read_bytes(), headers)
        self.assertFalse((stage / "assets/dist/_headers").exists())
        names = {entry["path"] for entry in result["files"]}
        self.assertIn("assets/_headers", names)
        self.assertNotIn("assets/dist/_headers", names)

    def test_equal_large_exports_share_owned_parts_and_remain_replaceable(self):
        (self.dist / "one.bin").write_bytes(b"same raw body" * 100)
        (self.dist / "two.bin").write_bytes(b"same raw body" * 100)
        with patch("scripts.build_cloudflare.MAX_ASSET_BYTES", 1024), patch("scripts.build_cloudflare.PART_BYTES", 512):
            result = build_cloudflare(self.root)
            self.assertEqual(result["routes"]["/dist/one.bin"]["parts"], result["routes"]["/dist/two.bin"]["parts"])
            self.assertEqual(len({entry["path"] for entry in result["files"]}), len(result["files"]))
            build_cloudflare(self.root, replace=True, site_only=True)

    def test_hidden_and_missing_public_inputs_are_rejected(self):
        hidden = self.dist / ".env"
        hidden.write_bytes(b"fixture-private")
        with self.assertRaisesRegex(ValueError, "Hidden"):
            build_cloudflare(self.root)
        hidden.unlink()
        (self.dist / "catalog-browse.json").unlink()
        with self.assertRaisesRegex(ValueError, "Rebuild"):
            build_cloudflare(self.root)
        self.assertFalse((self.root / "_cloudflare").exists())

    def test_hardlinked_public_file_is_rejected(self):
        linked = self.dist / "linked.txt"
        try:
            linked.hardlink_to(self.root / "LICENSE")
        except OSError as error:
            self.skipTest(f"Hard links unavailable: {error}")
        with self.assertRaisesRegex(ValueError, "without links"):
            build_cloudflare(self.root)
        self.assertFalse((self.root / "_cloudflare").exists())

    def test_symlinked_public_directory_cannot_escape(self):
        outside = self.root / "not-public"
        outside.mkdir()
        (outside / "secret.txt").write_bytes(b"fixture-private")
        try:
            (self.dist / "escape").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Directory symlinks unavailable: {error}")
        with self.assertRaisesRegex(ValueError, "Linked"):
            build_cloudflare(self.root)

    def test_replace_never_deletes_an_unowned_file_or_path_escape(self):
        build_cloudflare(self.root)
        stage = self.root / "_cloudflare"
        sentinel = stage / "keep.txt"
        sentinel.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_cloudflare(self.root)
        with self.assertRaisesRegex(ValueError, "Unowned"):
            build_cloudflare(self.root, replace=True)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        sentinel.unlink()
        manifest_path = stage / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["files"][0]["path"] = "assets/../../LICENSE"
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "escaped"):
            build_cloudflare(self.root, replace=True)
        self.assertEqual((self.root / "LICENSE").read_bytes(), b"Fixture code license\n")

    def test_site_only_preserves_sql_and_refuses_changed_catalog(self):
        first = build_cloudflare(self.root)
        before = (self.root / "_cloudflare/catalog.sql").read_bytes()
        (self.dist / "app.js").write_bytes(b"changed public UI")
        with patch("scripts.build_cloudflare.export_d1", side_effect=AssertionError("SQL must not regenerate")):
            second = build_cloudflare(self.root, replace=True, site_only=True)
        self.assertEqual((self.root / "_cloudflare/catalog.sql").read_bytes(), before)
        self.assertEqual(second["sql"], first["sql"])
        (self.dist / "catalog.json").write_bytes(b"a changed catalog")
        with self.assertRaisesRegex(ValueError, "Catalog changed"):
            build_cloudflare(self.root, replace=True, site_only=True)
        self.assertEqual((self.root / "_cloudflare/catalog.sql").read_bytes(), before)

    def test_d1_import_roundtrip_quotes_blob_chunks_sparse_rowids_and_contentless_fts(self):
        large = fixture_item("large", code=random.Random(7).randbytes(160_000).hex())
        self.write_database([self.item, large])
        database = self.root / "data/motionlab.sqlite"
        with closing(sqlite3.connect(database)) as source:
            source.execute("UPDATE items SET rowid=? WHERE id=?", (17, "large"))
            source.execute("UPDATE item_search SET rowid=? WHERE rowid=?", (17, 2))
            source.execute("INSERT INTO metadata(key,value) VALUES (?,?)", ("nul-fixture", "value\x00tail'\n"))
            original = source.execute("SELECT rowid,id,title,category,license,kind,access,payload FROM items ORDER BY rowid").fetchall()
            meta = source.execute("SELECT * FROM metadata ORDER BY key").fetchall()
            match = source.execute("SELECT rowid,bm25(item_search) FROM item_search WHERE item_search MATCH ? ORDER BY rowid", ('"pulse"*',)).fetchall()
            source.commit()
        source_hash = hashlib.sha256(database.read_bytes()).hexdigest()
        output = self.root / "catalog.sql"
        result = export_d1(self.root, output)
        self.assertEqual(hashlib.sha256(database.read_bytes()).hexdigest(), source_hash)
        self.assertEqual(result["chunkedPayloads"], 1)
        self.assertLess(result["largestStatementBytes"], MAX_STATEMENT_BYTES)
        restored = self.restored(output)
        self.assertEqual(restored.execute("SELECT rowid,id,title,category,license,kind,access,payload FROM items ORDER BY rowid").fetchall(), original)
        self.assertEqual(restored.execute("SELECT * FROM metadata ORDER BY key").fetchall(), meta)
        self.assertEqual(restored.execute("SELECT rowid,bm25(item_search) FROM item_search WHERE item_search MATCH ? ORDER BY rowid", ('"pulse"*',)).fetchall(), match)
        self.assertIsNone(restored.execute("SELECT name FROM sqlite_master WHERE name=?", ("item_search_content",)).fetchone())
        self.assertIsNone(restored.execute("SELECT name FROM sqlite_master WHERE name=?", ("facets",)).fetchone())
        self.assertTrue(all(row[0] == "blob" for row in restored.execute("SELECT typeof(payload) FROM items")))
        with self.assertRaises(sqlite3.OperationalError):
            restored.executescript(output.read_text(encoding="utf-8"))

    def test_discovery_exactly_matches_local_search_index_including_reference_and_variants(self):
        parent = fixture_item("parent")
        variant = fixture_item("old-id")
        variant["title"] = "Another source title"
        variant["sourceName"] = "Second provider"
        parent.update(aliases=["old-id"], variants=[deepcopy(parent), variant], consolidation={"variantCount": 1})
        reference = fixture_item("reference")
        reference.update(kind="reference", language="link", code=None)
        reference["analysis"]["domain"] = None
        reference["analysis"]["evidence"]["basis"] = "metadata"
        reference["referenceReview"] = {"targetDomain": "mixed", "resourceType": "example", "assetType": "interaction",
            "effects": ["scale"], "components": ["shape"], "useCases": ["feedback"],
            "evidence": {"basis": "metadata", "confidence": "low", "summaryKO": "Not in metadata response"},
            "preview": {"mode": "related-asset", "assetId": "parent", "limitations": ["Not source execution"]}}
        self.write_database([parent, reference], {"old-id": "parent"})
        expected = Catalog(self.root).search_index(limit=100)["items"]
        self.assertEqual({entry["id"]: entry for entry in expected}, {item["id"]: discovery_entry(item) for item in (parent, reference)})
        output = self.root / "catalog.sql"
        export_d1(self.root, output)
        restored = self.restored(output)
        actual = {key: json.loads(value) for key, value in restored.execute("SELECT id,discovery FROM items")}
        self.assertEqual(actual, {entry["id"]: entry for entry in expected})
        self.assertEqual(restored.execute("SELECT * FROM aliases").fetchall(), [("old-id", "parent", "old-id")])
        facets = json.loads(restored.execute("SELECT facets FROM items WHERE id=?", ("parent",)).fetchone()[0])
        self.assertEqual(facets["effect"], ["fade"])
        self.assertEqual(facets["domain"], ["motion"])
        self.assertNotIn("code", actual["parent"])
        self.assertNotIn("licenseText", actual["parent"])


if __name__ == "__main__":
    unittest.main()
