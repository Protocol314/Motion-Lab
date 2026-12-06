"""Stored source provenance, reviewed classification and non-executable previews."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from motionlab.catalog import Catalog
from motionlab.source_review import (DOCUMENT_LIMITATION, ILLUSTRATION_LIMITATION, UNEXECUTED_LIMITATION,
                                    validate_source_review)
from scripts.analyze import analyze_item
from scripts.browse_exports import browse_documents
from scripts.build import build, validate_item
from scripts.verify_catalog import verify


SOURCE_SAMPLES = {
    "typescript": ("ts", "export function move(t: number): number {\r\n  return t;\r\n}\r\n"),
    "wgsl": ("wgsl", "fn move(t: f32) -> f32 {\r\n  return t;\r\n}\r\n"),
    "processing": ("pde", "void draw() {\r\n  ellipse(frameCount % 80, 30, 10, 10);\r\n}\r\n"),
    "html": ("html", '<script>\r\n  throw new Error("original HTML must remain inert");\r\n</script>\r\n'),
    "glsl": ("frag", "vec2 move(float t) {\r\n  return vec2(t, 0.0);\r\n}\r\n"),
    "json": ("json", '{\r\n  "sourceOnly": "never-executed"\r\n}\r\n'),
}


def fixture(root, language="javascript", body=None):
    extension, default_body = SOURCE_SAMPLES.get(language, ("js", "function move(mesh, t) {\r\n  mesh.position.x = t;\r\n}\r\n"))
    if language == "python":
        extension = "py"
    original = root / ("data/upstream/expansion12-promptfilm/engine." + extension)
    original.parent.mkdir(parents=True, exist_ok=True)
    source = "// header\r\n" + (body if body is not None else default_body) + "// end\r\n"
    original.write_bytes(source.encode("utf-8"))
    code = "".join(source.splitlines(keepends=True)[1:4])
    notice = original.with_name("LICENSE")
    notice.write_bytes(b"Complete MIT fixture notice\nCopyright source author")
    digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
    item = {"id": "promptfilm-move" if language == "javascript" else "source-text-" + language + "-move",
            "title": "Position interpolation" if language == "javascript" else language + " source text",
            "description": "A reviewed motion function; THREE object input is required.",
            "sourceName": "Promptfilm", "sourceUrl": "https://github.com/Seokwoooo/promptfilm/blob/" + "1" * 40 + "/" + original.name,
            "license": "MIT", "licenseText": notice.read_text(),
            "verifiedAt": "2026-10-11", "verification": "source-and-license-reviewed",
            "access": "public", "domain": "motion", "category": "animation", "kind": "code",
            "language": language, "code": code, "tags": ["threejs"], "colors": [],
            "preview": {"type": "reference", "variant": "stored-" + language},
            "collectionEvidence": {"version": 1,
                "original": {"path": original.relative_to(root).as_posix(), "sha256": hashlib.sha256(original.read_bytes()).hexdigest()},
                "notice": {"path": notice.relative_to(root).as_posix(), "sha256": hashlib.sha256(notice.read_bytes()).hexdigest()},
                "storedSha256": digest},
            "sourceReview": {"version": 1, "sourceSha256": digest, "revision": "1" * 40,
                "sourceRange": {"startLine": 2, "endLine": 4},
                "classification": {"domain": "motion", "assetType": "animation", "effects": ["slide"],
                    "components": ["shape"], "useCases": ["intro"], "techniques": ["transform"]},
                "evidence": {"basis": "reviewed-source", "confidence": "high",
                    "summaryKO": "원문에서 위치 보간을 확인했습니다.", "summaryEN": "Reviewed positional interpolation in source.",
                    "signals": ["mesh.position.x assignment uses the time input"]},
                "dependencies": ["THREE.Object3D", "caller-supplied time"],
                "limitations": ["Caller supplies the scene and update loop."],
                "preview": {"mode": "illustration", "language": "svg",
                    "code": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 60"><circle cx="10" cy="30" r="5"><animate attributeName="cx" values="10;70;10" dur="3s" repeatCount="indefinite"/></circle></svg>',
                    "license": "CC0-1.0", "notice": "Independent Motion Lab illustration dedicated under CC0 1.0.",
                    "attribution": "Motion Lab", "limitations": ["Independent 2D illustration; no imported script execution."]}}}
    return item


class SourceReviewTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.item = fixture(self.root)

    def test_exact_crlf_source_and_separate_rights_survive_review(self):
        before = deepcopy(self.item)
        self.assertIs(validate_source_review(self.item, root=self.root), self.item["sourceReview"])
        self.assertIs(validate_item(self.item), self.item)
        result = analyze_item(self.item)
        self.assertEqual(self.item, before)
        self.assertEqual(result["domain"], "motion")
        self.assertEqual(result["effects"], ["slide"])
        self.assertEqual(result["evidence"]["basis"], "reviewed-source")
        self.assertEqual(result["preview"]["renderer"], "none")
        self.assertIn(UNEXECUTED_LIMITATION, result["preview"]["limitations"])
        self.assertIn(ILLUSTRATION_LIMITATION, result["preview"]["limitations"])
        self.assertEqual(self.item["license"], "MIT")
        self.assertEqual(self.item["sourceReview"]["preview"]["license"], "CC0-1.0")

    def test_new_source_languages_keep_exact_receipts_and_non_executable_classification(self):
        for language in ("typescript", "wgsl", "processing", "html"):
            with self.subTest(language=language):
                item = fixture(self.root, language)
                before = deepcopy(item)
                self.assertIs(validate_source_review(item, root=self.root), item["sourceReview"])
                validate_item(item)
                result = analyze_item(item)
                self.assertEqual(item, before)
                self.assertIn("\r\n", item["code"])
                self.assertEqual(result["preview"]["renderer"], "none")
                self.assertEqual(result["evidence"]["basis"], "reviewed-source")
                self.assertIn("original-source-language:" + language, result["evidence"]["signals"])
                self.assertIn("original-source-execution:disabled", result["evidence"]["signals"])
                changed = deepcopy(item)
                changed["sourceReview"]["sourceRange"]["startLine"] = 1
                with self.assertRaisesRegex(ValueError, "range does not exactly"):
                    validate_source_review(changed, root=self.root)
                changed = deepcopy(item)
                changed["collectionEvidence"]["storedSha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "matching collection receipt"):
                    validate_source_review(changed, root=self.root)
                changed = deepcopy(item)
                changed.pop("sourceReview")
                with self.assertRaises(ValueError):
                    validate_item(changed)

    def test_reviewed_glsl_and_json_do_not_fall_back_to_original_renderers(self):
        for language in ("glsl", "json"):
            with self.subTest(language=language):
                item = fixture(self.root, language)
                validate_source_review(item, root=self.root)
                validate_item(item)
                with patch("scripts.analyze._glsl_analysis", side_effect=AssertionError("original shader parser called")):
                    result = analyze_item(item)
                self.assertEqual(result["preview"]["renderer"], "none")
                self.assertEqual(result["evidence"]["basis"], "reviewed-source")
                self.assertEqual(result["domain"], "motion")

    def test_new_languages_cannot_promote_original_text_to_illustration_code(self):
        for language in ("typescript", "wgsl", "processing", "html"):
            item = fixture(self.root, language)
            changes = (
                {"language": language, "code": item["code"]},
                {"mode": "source"},
                {"code": '<svg><script>alert("imported source")</script></svg>'},
                {"language": "css", "code": '.source{background:url(https://example.org/source.png)}'},
                {"license": "MIT"},
            )
            for preview in changes:
                changed = deepcopy(item)
                changed["sourceReview"]["preview"].update(preview)
                with self.subTest(language=language, preview=preview), self.assertRaises(ValueError):
                    validate_source_review(changed)

    def test_mit_source_adaptation_retains_notice_and_inert_original(self):
        item = deepcopy(self.item)
        item["sourceReview"]["preview"].update(
            mode="source-adaptation", license="MIT", attribution=item["sourceName"],
            notice=item["licenseText"].strip())
        original_code = item["code"]
        validate_source_review(item, root=self.root)
        analysis = analyze_item(item)
        self.assertEqual(analysis["preview"]["renderer"], "none")
        self.assertEqual(analysis["preview"]["sourceMode"], "source-adaptation")
        self.assertEqual(item["code"], original_code)
        full = {**item, "analysis": analysis}
        browse, shards, _ = browse_documents({"version": 1, "updatedAt": "2026-10-21",
            "stats": {"total": 1}, "sources": [], "aliases": {}, "items": [full]})
        projected = json.loads(browse)["items"][0]
        self.assertEqual(projected["sourceReview"]["preview"]["mode"], "source-adaptation")
        self.assertNotIn(original_code, browse.decode())
        restored = json.loads(shards[projected["detailShard"]])["items"][0]
        self.assertEqual(restored["code"], original_code)
        self.assertEqual(restored["sourceReview"]["preview"]["notice"], item["licenseText"].strip())

    def test_source_adaptation_cannot_relabel_rights_or_run_active_content(self):
        item = deepcopy(self.item)
        item["sourceReview"]["preview"].update(
            mode="source-adaptation", license="MIT", attribution=item["sourceName"],
            notice=item["licenseText"].strip())
        for change in ({"license": "CC0-1.0"}, {"attribution": "Motion Lab"},
                       {"notice": "MIT without the original copyright"}, {"language": "html"},
                       {"code": '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'},
                       {"code": '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.org/asset"/></svg>'}):
            changed = deepcopy(item)
            changed["sourceReview"]["preview"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_source_review(changed)
        item["license"] = "reference-only"
        with self.assertRaises(ValueError):
            validate_source_review(item)

    def test_stored_python_is_data_and_cannot_create_an_execution_marker(self):
        marker = self.root / "must-not-exist.txt"
        body = ("from pathlib import Path\r\n"
                + "Path(" + repr(str(marker)) + ").write_text('executed')\r\n"
                + "raise RuntimeError('imported source was executed')\r\n")
        item = fixture(self.root, "python", body)
        validate_source_review(item, root=self.root)
        full = {**item, "analysis": analyze_item(item)}
        browse, shards, _ = browse_documents({"version": 1, "updatedAt": "2026-10-11", "stats": {"total": 1},
                                              "sources": [], "aliases": {}, "items": [full]})
        projected = json.loads(browse)["items"][0]
        self.assertFalse(marker.exists())
        self.assertNotIn(item["code"], browse.decode())
        self.assertEqual(json.loads(shards[projected["detailShard"]])["items"][0]["code"], body)
        self.assertEqual(full["analysis"]["preview"]["renderer"], "none")

    def test_markdown_is_bound_to_the_complete_inert_design_system_document(self):
        item = deepcopy(self.item)
        code = "# Fixture design\r\n\r\n<script>fetch('https://example.invalid/never')</script>\r\n"
        base = self.root / "data/upstream/expansion12-getdesign"
        original = base / "design-md/fixture/DESIGN.md"
        original.parent.mkdir(parents=True)
        original.write_bytes(code.encode("utf-8"))
        notice = base / "LICENSE"
        notice.write_bytes(item["licenseText"].encode("utf-8"))
        source_url = "https://github.com/VoltAgent/awesome-design-md/blob/" + "1" * 40 + "/"
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        item.update(id="getdesign-fixture", category="design-system", domain="design", language="markdown",
                    code=code, sourceName="Getdesign.md", sourceUrl=source_url + "design-md/fixture/DESIGN.md",
                    licenseUrl=source_url + "LICENSE", preview={"type": "reference", "variant": "document"})
        item["collectionEvidence"].update(
            original={"path": original.relative_to(self.root).as_posix(), "sha256": digest},
            notice={"path": notice.relative_to(self.root).as_posix(),
                    "sha256": hashlib.sha256(notice.read_bytes()).hexdigest()},
            storedSha256=digest)
        review = item["sourceReview"]
        review.update(sourceSha256=digest, sourceRange={"startLine": 1, "endLine": 3}, dependencies=[],
                      preview={"mode": "document", "limitations": ["Plain text only."]})
        review["classification"].update(domain="design", assetType="design-system", effects=[],
                                        components=["text", "color"], useCases=["design-kit"],
                                        techniques=["static-design"])
        validate_item(item)
        validate_source_review(item, root=self.root)
        result = analyze_item(item)
        self.assertEqual(result["domain"], "design")
        self.assertEqual(result["preview"]["sourceMode"], "document")
        self.assertEqual(result["preview"]["renderer"], "none")
        self.assertIn(DOCUMENT_LIMITATION, result["preview"]["limitations"])
        full = {**item, "analysis": result}
        browse, shards, _ = browse_documents({"version": 1, "updatedAt": "2026-11-21", "stats": {"total": 1},
                                              "sources": [], "aliases": {}, "items": [full]})
        projected = json.loads(browse)["items"][0]
        self.assertEqual(projected["sourceReview"], {"preview": {"mode": "document", "domain": "design"}})
        self.assertNotIn(b"<script>", browse)
        self.assertEqual(json.loads(shards[projected["detailShard"]])["items"][0]["code"], code)
        for mutate in (
            lambda entry: entry.update(language="html"),
            lambda entry: entry.update(license="CC0-1.0"),
            lambda entry: entry.update(sourceUrl=source_url.replace("1" * 40, "2" * 40) + "design-md/fixture/DESIGN.md"),
            lambda entry: entry["sourceReview"]["preview"].update(code="<script></script>"),
            lambda entry: entry["sourceReview"]["preview"].update(mode="illustration"),
            lambda entry: entry["sourceReview"]["classification"].update(effects=["fade"]),
            lambda entry: entry["collectionEvidence"]["original"].update(sha256="0" * 64),
        ):
            modified = deepcopy(item)
            mutate(modified)
            with self.assertRaises(ValueError):
                validate_source_review(modified)

    def test_original_hash_line_range_and_exact_newlines_are_bound(self):
        for changed in (
            lambda item: item["sourceReview"]["sourceRange"].update(startLine=1),
            lambda item: item["sourceReview"]["sourceRange"].update(endLine=3),
            lambda item: item["sourceReview"].update(sourceSha256="0" * 64),
        ):
            item = deepcopy(self.item)
            changed(item)
            with self.subTest(item=item["sourceReview"]), self.assertRaises(ValueError):
                validate_source_review(item, root=self.root)
        item = deepcopy(self.item)
        item["code"] = item["code"].replace("\r\n", "\n")
        digest = hashlib.sha256(item["code"].encode()).hexdigest()
        item["sourceReview"]["sourceSha256"] = digest
        item["collectionEvidence"]["storedSha256"] = digest
        with self.assertRaisesRegex(ValueError, "range does not exactly"):
            validate_source_review(item, root=self.root)
        original = self.root / item["collectionEvidence"]["original"]["path"]
        original.write_bytes(original.read_bytes().replace(b"mesh.position.x", b"mesh.position.y"))
        with self.assertRaisesRegex(ValueError, "file digest"):
            validate_source_review(self.item, root=self.root)

    def test_source_shape_limits_vocabularies_and_safe_receipt_paths(self):
        mutations = [
            lambda item: item.pop("sourceReview"),
            lambda item: item.update(language="css"),
            lambda item: item.update(kind="reference"),
            lambda item: item["preview"].update(type="css"),
            lambda item: item["sourceReview"].update(version=True),
            lambda item: item["sourceReview"].update(revision="main"),
            lambda item: item["sourceReview"].update(unexpected=True),
            lambda item: item["sourceReview"]["sourceRange"].update(startLine=True),
            lambda item: item["sourceReview"]["sourceRange"].update(endLine=100001),
            lambda item: item["sourceReview"]["classification"].update(domain="tooling"),
            lambda item: item["sourceReview"]["classification"].update(effects=["arbitrary-js"]),
            lambda item: item["sourceReview"]["classification"].update(techniques=["eval"]),
            lambda item: item["sourceReview"]["evidence"].update(basis="code"),
            lambda item: item["sourceReview"]["evidence"].update(confidence="low"),
            lambda item: item["sourceReview"].update(dependencies=[str(i) for i in range(33)]),
            lambda item: item["sourceReview"].update(limitations=[]),
            lambda item: item["sourceReview"]["preview"].update(limitations=[]),
            lambda item: item["collectionEvidence"]["original"].update(path="data/upstream/expansion12-promptfilm/../../outside.js"),
            lambda item: item["collectionEvidence"]["original"].update(path="C:/outside.js"),
            lambda item: item["collectionEvidence"]["original"].update(path="data\\upstream\\engine.js"),
            lambda item: item["collectionEvidence"]["original"].update(sha256="x" * 64),
        ]
        for index, mutate in enumerate(mutations):
            item = deepcopy(self.item)
            mutate(item)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                validate_source_review(item)
        missing = deepcopy(self.item)
        missing.pop("sourceReview")
        with self.assertRaises(ValueError):
            validate_item(missing)

    def test_shared_illustration_validator_rejects_active_content_and_wrong_rights(self):
        previews = [
            {"language": "javascript"}, {"mode": "source"}, {"license": "MIT"},
            {"attribution": "Promptfilm"}, {"notice": ""}, {"code": "x" * 100001},
            {"code": '<svg><script>alert(1)</script></svg>'},
            {"code": '<svg><image href="https://example.org/image.png"/></svg>'},
            {"code": '<svg><rect onclick="alert(1)"/></svg>'},
            {"language": "css", "code": '.x{background:url(https://example.org/image.png)}'},
            {"language": "css", "code": '@import "https://example.org/style.css";'},
            {"language": "css", "code": '.x{opacity:1}', "dom": {"tag": "script"}},
        ]
        for index, changes in enumerate(previews):
            item = deepcopy(self.item)
            item["sourceReview"]["preview"].update(changes)
            with self.subTest(preview=index), self.assertRaises(ValueError):
                validate_source_review(item)

    def test_originals_and_notices_fit_lossless_browser_utf16_limits(self):
        for field, value in (("code", "a" * 300001), ("code", "\U0001f600" * 150001),
                             ("licenseText", "n" * 120001),
                             ("licenseText", "\U0001f600" * 60001), ("code", "\ud800")):
            item = deepcopy(self.item)
            item[field] = value
            with self.subTest(field=field, size=len(value)), self.assertRaises(ValueError):
                validate_source_review(item)

    def test_notice_file_change_and_missing_license_fail_closed(self):
        item = deepcopy(self.item)
        item["licenseText"] = "Different license"
        with self.assertRaisesRegex(ValueError, "license notice"):
            validate_source_review(item, root=self.root)
        item["licenseText"] = ""
        with self.assertRaises(ValueError):
            validate_source_review(item)
        notice = self.root / self.item["collectionEvidence"]["notice"]["path"]
        notice.write_bytes(b"A changed notice")
        with self.assertRaisesRegex(ValueError, "file digest"):
            validate_source_review(self.item, root=self.root)

    def test_browser_projection_keeps_discovery_and_lossless_source_separate(self):
        full = {**self.item, "analysis": analyze_item(self.item)}
        browse, shards, _ = browse_documents({"version": 1, "updatedAt": "2026-10-11", "stats": {"total": 1},
                                              "sources": [], "aliases": {}, "items": [full]})
        projected = json.loads(browse)["items"][0]
        self.assertEqual(projected["analysis"]["domain"], full["analysis"]["domain"])
        self.assertEqual(projected["analysis"]["effects"], full["analysis"]["effects"])
        self.assertEqual(projected["sourceReview"], {"preview": {"mode": "illustration", "domain": "motion"}})
        for term in ("THREE.Object3D", "caller-supplied time", "Caller supplies the scene", "위치 보간", "positional interpolation"):
            self.assertIn(term, projected["searchText"])
        self.assertNotIn("code", projected)
        self.assertNotIn("licenseText", projected)
        self.assertNotIn(self.item["sourceReview"]["preview"]["code"], browse.decode())
        self.assertEqual(json.loads(shards[projected["detailShard"]])["items"], [full])

    def test_build_sqlite_and_full_verifier_keep_original_notices_and_reviewed_facets(self):
        (self.root / "data/expansion12-promptfilm-items.json").write_text(json.dumps([self.item]), encoding="utf-8")
        self.assertEqual(build(self.root)["total"], 1)
        catalog = Catalog(self.root)
        saved = catalog.get(self.item["id"])
        self.assertEqual(saved["code"], self.item["code"])
        self.assertEqual(saved["sourceReview"], self.item["sourceReview"])
        self.assertEqual(saved["licenseText"], self.item["licenseText"])
        self.assertEqual(catalog.search(effect="slide", component="shape", basis="reviewed-source")["total"], 1)
        self.assertEqual(catalog.search(query="caller-supplied time")["total"], 1)
        self.assertEqual(verify(self.root, minimum=1)["codeLanguages"], {"javascript": 1})
        original = self.root / self.item["collectionEvidence"]["original"]["path"]
        original.write_bytes(original.read_bytes().replace(b"mesh.position.x", b"mesh.position.y"))
        with self.assertRaises(ValueError):
            build(self.root)

    def test_multi_language_build_search_and_lazy_details_preserve_originals_without_browse_code(self):
        languages = ("typescript", "wgsl", "processing", "html", "glsl", "json")
        originals = [fixture(self.root, language) for language in languages]
        (self.root / "data/expansion12-promptfilm-items.json").write_text(json.dumps(originals), encoding="utf-8")
        self.assertEqual(build(self.root)["total"], len(originals))
        catalog = Catalog(self.root)
        self.assertEqual(verify(self.root, minimum=len(originals))["codeLanguages"], dict.fromkeys(languages, 1))
        saved = [catalog.get(item["id"]) for item in originals]
        browse, shards, _ = browse_documents({"version": 1, "updatedAt": "2026-10-11", "stats": {"total": len(saved)},
                                              "sources": [], "aliases": {}, "items": saved})
        projected = {item["id"]: item for item in json.loads(browse)["items"]}
        for item in originals:
            with self.subTest(language=item["language"]):
                full = catalog.get(item["id"])
                self.assertEqual(full["language"], item["language"])
                self.assertEqual(full["code"], item["code"])
                self.assertEqual(full["licenseText"], item["licenseText"])
                self.assertEqual(full["sourceReview"], item["sourceReview"])
                self.assertEqual(full["analysis"]["preview"]["renderer"], "none")
                summary = projected[item["id"]]
                self.assertNotIn("code", summary)
                self.assertNotIn("licenseText", summary)
                self.assertEqual(summary["sourceReview"], {"preview": {"mode": "illustration", "domain": "motion"}})
                self.assertNotIn(item["code"], browse.decode())
                shard = json.loads(shards[summary["detailShard"]])["items"]
                self.assertEqual(next(x for x in shard if x["id"] == item["id"]), full)
                self.assertEqual(catalog.search(query=item["language"] + " source text")["total"], 1)


if __name__ == "__main__":
    unittest.main()
