"""New source reviews cannot approve changed code, DOM context, or input files."""

import hashlib
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.build import build, project_url
from scripts.recheck_consolidation import (audit_javascript, audit_source_reviews, candidate_review,
                                         domain_for, history, recheck)
from scripts.verify_catalog import verify


def digest(value):
    return hashlib.sha256(value).hexdigest()


def javascript_asset(root, index):
    upstream = root / "data/upstream/expansion12-fixture"
    upstream.mkdir(parents=True, exist_ok=True)
    code = f"function component_{index}(mesh, time) {{\n  mesh.position.x = time * {index + 1};\n}}\n"
    source = upstream / f"component-{index}.js"
    source.write_bytes(code.encode("utf-8"))
    notice = upstream / "LICENSE"
    notice.write_bytes(b"Complete MIT fixture notice")
    code_digest = digest(code.encode("utf-8"))
    return {"id": f"javascript-{index}", "kind": "code", "language": "javascript", "domain": "motion",
            "code": code, "license": "MIT", "licenseText": notice.read_text(),
            "sourceName": "Fixture", "sourceUrl": f"https://example.org/component-{index}.js",
            "preview": {"type": "reference", "variant": "stored-javascript"},
            "collectionEvidence": {"version": 1, "storedSha256": code_digest,
                "original": {"path": source.relative_to(root).as_posix(), "sha256": digest(source.read_bytes())},
                "notice": {"path": notice.relative_to(root).as_posix(), "sha256": digest(notice.read_bytes())}},
            "sourceReview": {"version": 1, "sourceSha256": code_digest, "revision": "1" * 40,
                "sourceRange": {"startLine": 1, "endLine": 3},
                "classification": {"domain": "motion", "assetType": "animation", "effects": ["slide"],
                    "components": ["shape"], "useCases": ["intro"], "techniques": ["transform"]},
                "evidence": {"basis": "reviewed-source", "confidence": "high", "summaryKO": "검토된 위치 이동",
                    "summaryEN": "Reviewed time-driven position assignment", "signals": ["mesh.position.x uses time"]},
                "dependencies": ["caller supplied mesh and time"], "limitations": ["Caller provides the update loop."],
                "preview": {"mode": "illustration", "language": "svg", "code": '<svg viewBox="0 0 80 60"><circle cx="10" cy="30" r="5"/></svg>',
                    "license": "CC0-1.0", "notice": "Independent CC0 fixture illustration", "attribution": "Motion Lab",
                    "limitations": ["Independent diagram; original JavaScript is not executed."]}}}


def reviewed_source_asset(root, language, index=0):
    """Real-language fixture bodies stay text, even when they would raise/run."""
    bodies = {
        "typescript": "export const amount: number = 2;\nexport const move = (time: number) => time * amount;\n",
        "processing": "void draw() {\n  ellipse(frameCount, 30, 10, 10);\n}\n",
        "kotlin": "fun amount(time: Float): Float {\n  return time * 2\n}\n",
        "python": "raise RuntimeError('reviewed source must never execute')\n",
        "rust": "pub fn amount(time: f32) -> f32 {\n  time * 2.0\n}\n",
        "cpp": "float amount(float time) {\n  return time * 2.0f;\n}\n",
        "ruby": "def amount(time)\n  time * 2\nend\n",
        "metal": "fragment float4 shade() {\n  return float4(1.0);\n}\n",
        "wgsl": "@compute @workgroup_size(1)\nfn main() {}\n",
        "godot-shader": "shader_type canvas_item;\nvoid fragment() { COLOR = vec4(1.0); }\n",
        "html": "<script>throw new Error('reviewed source must never execute')</script>\n",
        "json": '{\n  "phase": [0, 1]\n}\n',
        "glsl": "uniform sampler2D previousFrame;\nvec4 host_only(vec2 uv) { return texture2D(previousFrame, uv); }\n",
    }
    item = javascript_asset(root, index)
    code = bodies[language]
    source = root / f"data/upstream/expansion12-fixture/{language}-{index}.txt"
    source.write_bytes(code.encode("utf-8"))
    fingerprint = digest(code.encode("utf-8"))
    item.update(id=f"source-{language}-{index}", language=language, code=code,
                sourceUrl=f"https://example.org/{language}-{index}.txt")
    item["collectionEvidence"].update(storedSha256=fingerprint,
        original={"path": source.relative_to(root).as_posix(), "sha256": fingerprint})
    item["sourceReview"].update(sourceSha256=fingerprint,
        sourceRange={"startLine": 1, "endLine": len(code.splitlines())})
    item["sourceReview"]["preview"]["limitations"] = ["Independent diagram; original source is not executed."]
    return item


class ConsolidationReviewTests(unittest.TestCase):
    def test_generic_sources_recheck_all_languages_without_execution_or_near_matching(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            languages = ["typescript", "processing", "kotlin", "python", "rust", "cpp", "ruby",
                         "metal", "wgsl", "godot-shader", "html", "json", "glsl"]
            items = [reviewed_source_asset(root, language, index) for index, language in enumerate(languages)]
            self.assertTrue(all(domain_for(item) == "source-review" for item in items))
            (root / "data/catalog.json").write_text(json.dumps({"items": items}), encoding="utf-8")
            result = recheck(root, progress=lambda _message: None)
            sources = result["domains"]["source-review"]
            self.assertEqual(sources["coverage"]["sourceEvidenceVerifiedItems"], len(languages))
            self.assertEqual(sources["sourceLanguageCounts"], dict.fromkeys(languages, 1))
            self.assertEqual({entry["language"] for entry in sources["inspectionManifest"]}, set(languages))
            self.assertEqual(sources["nearGroups"], [])
            self.assertEqual(sources["methodology"]["near"], "unassessed")
            self.assertEqual(sources["coverage"]["visualComparedPairs"], 0)
            self.assertEqual(sources["errors"], [])
            self.assertFalse(sources["sourceExecution"])
            self.assertTrue(result["passed"])

    def test_stored_glsl_never_enters_native_glsl_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = reviewed_source_asset(root, "glsl")
            native = {"id": "native-glsl", "kind": "code", "language": "glsl",
                      "code": "void main() { gl_FragColor = vec4(1.0); }"}
            self.assertEqual(domain_for(native), "glsl")
            self.assertEqual(domain_for(source), "source-review")
            (root / "data/catalog.json").write_text(json.dumps({"items": [native, source]}), encoding="utf-8")
            result = recheck(root, progress=lambda _message: None)
            self.assertEqual(result["domains"]["glsl"]["coverage"]["itemCount"], 1)
            self.assertEqual(result["domains"]["source-review"]["coverage"]["itemCount"], 1)
            self.assertEqual(result["domains"]["source-review"]["inspectionManifest"][0]["language"], "glsl")
            self.assertTrue(result["passed"])

    def test_generic_source_rejects_changed_receipts_rights_and_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = reviewed_source_asset(root, "metal")
            for change in (lambda entry: entry["collectionEvidence"]["notice"].update(sha256="0" * 64),
                           lambda entry: entry["sourceReview"]["sourceRange"].update(endLine=2),
                           lambda entry: entry["sourceReview"]["preview"].update(license="MIT")):
                mutated = deepcopy(original)
                change(mutated)
                report = audit_source_reviews([mutated], root)
                self.assertEqual(report["items"], [])
                self.assertEqual(report["errors"][0]["language"], "metal")
            source = root / original["collectionEvidence"]["original"]["path"]
            source.write_bytes(source.read_bytes() + b"// altered upstream evidence\n")
            report = audit_source_reviews([original], root)
            self.assertEqual(report["coverage"]["sourceEvidenceVerifiedItems"], 0)
            self.assertEqual(len(report["errors"]), 1)

    def test_generic_exact_bodies_preserve_each_language_and_rights_context(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = reviewed_source_asset(root, "typescript")
            second = deepcopy(first)
            second["id"] = "same-typescript-separate-context"
            second["licenseText"] += "\nSeparate source attribution"
            second["sourceReview"]["preview"]["notice"] += " Additional illustration attribution."
            report = audit_source_reviews([first, second], root)
            self.assertEqual(len(report["exactGroups"]), 1)
            records = report["items"]
            self.assertNotEqual(records[0]["originalRightsSha256"], records[1]["originalRightsSha256"])
            self.assertNotEqual(records[0]["previewRightsSha256"], records[1]["previewRightsSha256"])
            self.assertEqual(set(report["exactGroups"][0]["evidence"]["language"].values()), {"typescript"})
            self.assertFalse(report["sourceExecution"])
            self.assertEqual(report["nearGroups"], [])
            with self.assertRaisesRegex(ValueError, "Unsupported canonical"):
                domain_for({"id": "unreviewed-typescript", "kind": "code", "language": "typescript"})

    def test_javascript_recheck_includes_all_40_sources_without_claiming_near_similarity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            items = [javascript_asset(root, index) for index in range(40)]
            self.assertTrue(all(domain_for(item) == "javascript" for item in items))
            (root / "data/catalog.json").write_text(json.dumps({"items": items, "updatedAt": "2026-10-11"}), encoding="utf-8")
            result = recheck(root, progress=lambda _message: None)
            javascript = result["domains"]["javascript"]
            self.assertEqual(javascript["coverage"]["itemCount"], 40)
            self.assertEqual(javascript["coverage"]["sourceEvidenceVerifiedItems"], 40)
            self.assertEqual(javascript["coverage"]["identityComparedPairs"], 780)
            self.assertEqual(javascript["coverage"]["visualComparedPairs"], 0)
            self.assertEqual(javascript["coverage"]["behavioralComparedPairs"], 0)
            self.assertEqual(javascript["methodology"]["near"], "unassessed")
            self.assertEqual(javascript["exactGroups"], [])
            self.assertEqual(javascript["errors"], [])
            self.assertFalse(result["sourceExecution"])
            self.assertTrue(result["passed"])

    def test_exact_javascript_bodies_keep_source_and_independent_preview_rights_context(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = javascript_asset(root, 0)
            variant = deepcopy(original)
            variant["id"] = "same-body-other-preview"
            variant["sourceReview"]["preview"]["code"] = '<svg viewBox="0 0 80 60"><rect width="30" height="20"/></svg>'
            variant["sourceReview"]["preview"]["notice"] += " with a separate illustration notice"
            variant["licenseText"] += "\nAdditional source attribution context"
            report = audit_javascript([original, variant], root)
            self.assertEqual(len(report["exactGroups"]), 1)
            first, second = report["items"]
            self.assertEqual(first["codeSha256"], second["codeSha256"])
            for field in ("sourceContextSha256", "canonicalSha256", "previewCodeSha256", "originalRightsSha256", "previewRightsSha256"):
                self.assertNotEqual(first[field], second[field])
            self.assertEqual(report["exactGroups"][0]["evidence"]["sourceContextSha256"][first["id"]], first["sourceContextSha256"])
            self.assertFalse(report["sourceExecution"])

    def test_javascript_inspection_rejects_stale_source_ranges_and_unlicensed_previews(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = javascript_asset(root, 0)
            for change in (lambda entry: entry["sourceReview"]["sourceRange"].update(endLine=2),
                           lambda entry: entry["sourceReview"]["preview"].update(license="MIT"),
                           lambda entry: entry["sourceReview"].update(sourceSha256="0" * 64)):
                mutated = deepcopy(item)
                change(mutated)
                report = audit_javascript([mutated], root)
                self.assertEqual(report["coverage"]["itemCount"], 1)
                self.assertEqual(report["coverage"]["sourceEvidenceVerifiedItems"], 0)
                self.assertEqual(report["errors"][0]["id"], item["id"])
                self.assertEqual(report["items"], [])

    def test_review_requires_unchanged_code_and_preview_context(self):
        ids = ["phase2-motion-a", "phase2-motion-b"]
        entries = {identifier: {"code": identifier} for identifier in ids}
        contexts = {identifier: {"canonicalSha256": digest((identifier + "dom").encode())}
                    for identifier in ids}
        decision = {"ids": ids, "domain": "css", "classification": "distinct-composition",
                    "basis": "manual-code-and-DOM-review", "reviewScope": "phase2",
                    "reviewFile": "upstream/phase2-motion/css-review-decisions.json",
                    "codeSha256": {identifier: digest(identifier.encode()) for identifier in ids}}
        decisions = {("css", tuple(sorted(ids))): decision}
        signatures = {("css", identifier): contexts[identifier]["canonicalSha256"] for identifier in ids}
        result = candidate_review("css", {"ids": ids}, contexts, entries, decisions, signatures)
        self.assertEqual(result["status"], "current-code-and-context-review-valid")
        entries[ids[0]]["code"] += " changed"
        self.assertEqual(candidate_review("css", {"ids": ids}, contexts, entries, decisions, signatures)
                         ["status"], "requires-current-source-review")
        entries[ids[0]]["code"] = ids[0]
        contexts[ids[0]]["canonicalSha256"] = digest(b"different DOM")
        self.assertEqual(candidate_review("css", {"ids": ids}, contexts, entries, decisions, signatures)
                         ["status"], "requires-current-source-review")

    def test_phase2_review_rejects_changed_authoritative_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            upstream = root / "data/upstream/phase2-motion"
            upstream.mkdir(parents=True)
            (root / "data/phase2-motion-items.json").write_bytes(b"[]\n")
            (upstream / "css-review-decisions.json").write_text(json.dumps({
                "phase2MotionInputSha256": digest(b"different input"), "decisions": []}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "input changed"):
                history(root)

    def test_material_assets_count_as_two_projects(self):
        self.assertEqual(project_url("https://ambientcg.com/view?id=Bricks001"), "https://ambientcg.com")
        self.assertEqual(project_url("https://polyhaven.com/a/wood_floor"), "https://polyhaven.com")
        self.assertNotEqual(project_url("https://example.org/a"), project_url("https://example.org/b"))

    def test_hosted_originals_share_a_source_without_merging_other_urls(self):
        base = "https://motion-lab.jtech-co.workers.dev"
        self.assertEqual(project_url(base + "/api/items/ml-original-wipe-reveal"), base + "/")
        self.assertEqual(project_url(base + "/api/items/ml-original-iris-reveal"), base + "/")
        self.assertNotEqual(project_url(base + "/api/items/other"), base + "/")
        self.assertNotEqual(project_url("https://motion-lab.jtech-co.workers.dev.example.org/api/items/ml-original-wipe-reveal"), base + "/")
        self.assertNotEqual(project_url(base + "/api/items/ml-original-wipe-reveal?version=2"), base + "/")

    def test_missing_empty_domain_export_cannot_pass_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            item = {"id": "fixture", "title": "Fixture", "description": "Stored source",
                    "category": "animation", "kind": "code", "language": "css", "access": "public",
                    "tags": [], "colors": [], "sourceName": "Fixture", "sourceUrl": "https://example.org/fixture",
                    "license": "MIT", "licenseText": "Complete fixture notice", "verifiedAt": "2026-10-09",
                    "verification": "fixture", "code": ".motion-sample{animation:wave 1s infinite}@keyframes wave{to{opacity:0}}",
                    "preview": {"type": "css", "variant": "source"}}
            (root / "data/imported-items.json").write_text(json.dumps([item]), encoding="utf-8")
            build(root)
            self.assertEqual(verify(root, minimum=1, minimum_stored=1)["storedAssets"], 1)
            (root / "dist/collections/domain-design.json").unlink()
            with self.assertRaisesRegex(ValueError, "required domain collection is missing"):
                verify(root, minimum=1, minimum_stored=1)


if __name__ == "__main__":
    unittest.main()
