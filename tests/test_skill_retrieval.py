"""Retrieval-first skill: bounded metadata, exact selected sources and safe routing."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request


HELPER = Path(__file__).resolve().parents[1] / "skills/motion-lab/scripts/retrieve.py"
SPEC = importlib.util.spec_from_file_location("motion_lab_skill_retrieve", HELPER)
retrieve = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(retrieve)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def record(identifier):
    return {"id": identifier, "title": "Mask " + identifier, "category": "transition", "kind": "code",
            "language": "javascript", "sourceUrl": "https://source.invalid/never-fetch",
            "sourceName": "Fixture", "access": "public", "license": "MIT",
            "licenseText": "Original full notice \u00a9 fixture; keep this variant's rights",
            "code": '\ufeffthrow new Error("Never execute source");\r\n// 정확한 원문\r\n',
            "analysis": {"domain": "motion", "assetType": "transition", "effects": ["mask"],
                         "components": ["image"], "useCases": ["scene-change"],
                         "evidence": {"basis": "reviewed-source", "confidence": "high"}}}


class SkillRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.dist = Path(self.temporary.name) / "dist"
        (self.dist / "catalog-details").mkdir(parents=True)
        self.asset = record("canonical")
        self.original = record("legacy")
        self.original.update(license="BSD-3-Clause", licenseText="Distinct original BSD notice",
                             code="// Original legacy code\r\n")
        self.asset.update(variants=[deepcopy(self.asset), self.original],
                          consolidation={"variantRoles": {"legacy": "component-part"}})
        self.body = json_bytes({"version": 1, "items": [self.asset, record("second")]})
        digest = hashlib.sha256(self.body).hexdigest()
        self.name = "catalog-details/" + digest + ".json"
        (self.dist / self.name).write_bytes(self.body)
        self.catalog = {"browseVersion": 1, "updatedAt": "2026-10-13", "aliases": {"legacy": "canonical"},
                        "items": [{key: self.asset[key] for key in ("id", "title", "category", "kind",
                                  "language", "license", "sourceName", "sourceUrl", "analysis")}],
                        "detailShards": [{"path": self.name, "sha256": digest,
                                          "bytes": len(self.body), "count": 2}]}
        self.catalog["items"][0].update(domain="motion", searchText="Mask source 설명 image", detailShard=self.name)
        (self.dist / "catalog-browse.json").write_bytes(json_bytes(self.catalog))
        (self.dist / "catalog-stats.json").write_bytes(json_bytes({"version": 1, "stats": {"total": 1}}))

    def options(self, *arguments):
        return retrieve.parser().parse_args(["search", *arguments])

    def test_search_returns_bounded_metadata_and_preserves_filter_semantics(self):
        result = retrieve.search(self.catalog, self.options("source 설명", "--effect", "mask", "--component", "image"))
        self.assertEqual((result["total"], result["limit"], len(result["items"])), (1, 12, 1))
        self.assertEqual(result["items"][0]["id"], "canonical")
        for key in ("code", "licenseText", "variants", "searchText"):
            self.assertNotIn(key, result["items"][0])
        for arguments in (("--domain", "design"), ("--effect", "glitch"), ("--component", "shape"),
                          ("--kind", "reference"), ("source absent",), ("--basis", "code")):
            self.assertEqual(retrieve.search(self.catalog, self.options(*arguments))["total"], 0)
        large = deepcopy(self.catalog)
        large["items"] = [{**large["items"][0], "id": "item-" + str(number)} for number in range(35)]
        page = retrieve.search(large, self.options("--limit", "20", "--offset", "20"))
        self.assertEqual((page["total"], len(page["items"])), (35, 15))

    def test_reference_filters_use_review_topic_without_motion_domain(self):
        reference = deepcopy(self.catalog)
        item = reference["items"][0]
        item.update(kind="reference", domain=None)
        item["analysis"]["domain"] = None
        item["referenceReview"] = {"assetType": "loader", "effects": ["pulse"], "components": ["shape"],
                                   "useCases": ["status"], "evidence": {"basis": "reviewed-source"}}
        result = retrieve.search(reference, self.options("--kind", "reference", "--asset-type", "loader",
                                                        "--effect", "pulse", "--basis", "reviewed-source"))
        self.assertEqual(result["total"], 1)
        self.assertEqual(retrieve.search(reference, self.options("--domain", "motion"))["total"], 0)

    def test_get_preserves_source_bytes_notices_and_original_alias_rights(self):
        restored = retrieve.get(retrieve.browse(self.dist), "canonical", self.dist)
        self.assertEqual(restored, self.asset)
        self.assertEqual(restored["code"].encode("utf-8"), self.asset["code"].encode("utf-8"))
        alias = retrieve.get(self.catalog, "legacy", self.dist)
        self.assertEqual(alias, {**self.original, "canonicalId": "canonical", "variantRole": "component-part"})
        self.assertNotEqual(alias["licenseText"], restored["licenseText"])

    def test_alias_role_parity_preserves_original_record_for_every_known_role(self):
        for role in ("component-part", "exact-source", "motion-variant", "palette-variant", "design-variant"):
            with self.subTest(role=role):
                parent = deepcopy(self.asset)
                parent["consolidation"]["variantRoles"]["legacy"] = role
                body = json_bytes({"version": 1, "items": [parent]})
                digest = hashlib.sha256(body).hexdigest()
                name = "catalog-details/" + digest + ".json"
                (self.dist / name).write_bytes(body)
                catalog = deepcopy(self.catalog)
                catalog["items"][0]["detailShard"] = name
                catalog["detailShards"] = [{"path": name, "sha256": digest, "bytes": len(body), "count": 1}]
                alias = retrieve.get(catalog, "legacy", self.dist)
                self.assertEqual(alias, {**self.original, "canonicalId": "canonical", "variantRole": role})

    def test_only_selected_bounded_shard_is_fetched_and_record_urls_are_ignored(self):
        resources = {"catalog-browse.json": json_bytes(self.catalog), self.name: self.body}
        requests = []

        class Opener:
            def open(self, request, timeout):
                self_url = request.full_url
                self_name = self_url.removeprefix(retrieve.BASE_URL)
                requests.append((self_url, timeout))
                return io.BytesIO(resources[self_name])

        with patch.object(retrieve, "build_opener", return_value=Opener()):
            full = retrieve.get(retrieve.browse(), "canonical")
        self.assertEqual(full, self.asset)
        self.assertEqual(requests, [(retrieve.BASE_URL + "catalog-browse.json", 30),
                                    (retrieve.BASE_URL + self.name, 30)])

    def test_size_limits_digest_and_record_count_fail_closed(self):
        with self.assertRaisesRegex(retrieve.RetrievalError, "size limit"):
            retrieve.read_resource("catalog-stats.json", 2, self.dist)
        (self.dist / self.name).write_bytes(self.body.replace(b"Original full notice", b"Changed full notice"))
        with self.assertRaisesRegex(retrieve.RetrievalError, "digest mismatch"):
            retrieve.get(self.catalog, "canonical", self.dist)
        (self.dist / self.name).write_bytes(self.body)
        altered = deepcopy(self.catalog)
        altered["detailShards"][0]["count"] = 1
        with self.assertRaisesRegex(retrieve.RetrievalError, "Invalid detail shard"):
            retrieve.get(altered, "canonical", self.dist)
        altered["detailShards"][0]["bytes"] = retrieve.MAX_DETAIL_BYTES + 1
        with self.assertRaisesRegex(retrieve.RetrievalError, "Invalid detail shard manifest"):
            retrieve.get(altered, "canonical", self.dist)

    def test_invalid_ids_routes_redirects_and_json_are_rejected(self):
        for name in ("../private.json", "catalog.json", "https://source.invalid/asset", "catalog-details/../x.json"):
            with self.subTest(name=name), patch.object(retrieve, "build_opener") as network:
                with self.assertRaises(retrieve.RetrievalError):
                    retrieve.read_resource(name, 100)
                network.assert_not_called()
        for identifier in ("../canonical", "", "x" * 161):
            with self.assertRaises(retrieve.RetrievalError):
                retrieve.get(self.catalog, identifier, self.dist)
        with self.assertRaisesRegex(retrieve.RetrievalError, "redirect"):
            retrieve.NoRedirect().redirect_request(Request(retrieve.BASE_URL), None, 302, "Found", {},
                                                   "https://source.invalid/other")
        for body in (b'{"items":[],"items":[]}', b'{"number":NaN}', b'{"number":Infinity}'):
            with self.assertRaises(retrieve.RetrievalError):
                retrieve.parse_json(body)

    def test_invalid_search_and_id_reject_before_network(self):
        for args in (("search", "--limit", "21"), ("search", "--offset", "-1"),
                     ("search", "x" * 241), ("search", "bad\x1bquery"), ("search", "bad\x7fquery"),
                     ("search", "--license", "x" * 121), ("get", "../private")):
            with self.subTest(args=args), patch.object(retrieve, "read_resource") as read, patch.object(retrieve, "build_opener") as opener:
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(retrieve.main(list(args)), 2)
                read.assert_not_called()
                opener.assert_not_called()

    def test_remote_search_and_get_use_fixed_api_without_bulk_index(self):
        requests = []
        indexed = {key: self.asset[key] for key in ("id", "title", "kind", "category", "analysis")}
        replies = {"/api/search-index": {"items": [indexed], "total": 1, "limit": 8, "offset": 0},
                   "/api/items/canonical": self.asset}

        class Opener:
            def open(self, request, timeout):
                requests.append((request, timeout))
                return io.BytesIO(json_bytes(replies[urlsplit(request.full_url).path]))

        outputs = []
        with patch.object(retrieve, "build_opener", return_value=Opener()) as opener, \
             patch.object(retrieve, "browse", side_effect=AssertionError("bulk browse must not be fetched")):
            for arguments in (["search", "ztd 차트", "--effect", "mask", "--limit", "8"],
                              ["get", "canonical"]):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(retrieve.main(arguments), 0)
                outputs.append(json.loads(out.getvalue()))
            self.assertTrue(all(isinstance(call.args[0], retrieve.NoRedirect) for call in opener.call_args_list))
        self.assertEqual(outputs[0]["items"], [indexed])
        self.assertEqual(outputs[1], self.asset)
        first, second = (entry[0] for entry in requests)
        self.assertEqual(urlsplit(first.full_url).scheme, "https")
        self.assertEqual(urlsplit(first.full_url).netloc, "motion-lab.jtech-co.workers.dev")
        self.assertEqual(urlsplit(first.full_url).path, "/api/search-index")
        self.assertEqual(parse_qs(urlsplit(first.full_url).query),
                         {"q": ["ztd 차트"], "effect": ["mask"], "limit": ["8"], "offset": ["0"]})
        self.assertEqual(second.full_url, retrieve.API_URL + "items/canonical")
        self.assertEqual(first.get_header("User-agent"), "Motion-Lab-Skill/1")
        self.assertEqual([entry[1] for entry in requests], [30, 30])

    def test_remote_api_validation_rejects_bad_responses_and_arbitrary_paths(self):
        options = self.options("mask", "--limit", "8")
        cases = ({"items": [{"id": "../x"}], "total": 1, "limit": 8, "offset": 0},
                 {"items": [{"id": "valid", "code": "unsafe bulk"}], "total": 1, "limit": 8, "offset": 0},
                 {"items": [], "total": 0, "limit": 9, "offset": 0},
                 {"items": [], "total": True, "limit": 8, "offset": 0})
        for body in cases:
            with self.subTest(body=body), patch.object(retrieve, "read_api", return_value=body):
                with self.assertRaises(retrieve.RetrievalError):
                    retrieve.search_remote(options)
        for body in ({**self.asset, "id": "other"}, {**self.asset, "access": "private"}):
            with self.subTest(body=body["id"]), patch.object(retrieve, "read_api", return_value=body):
                with self.assertRaises(retrieve.RetrievalError):
                    retrieve.get_remote("canonical")
        for route in ("https://source.invalid/x", "items/../private", "search-index/../items/x"):
            with self.subTest(route=route), patch.object(retrieve, "build_opener") as opener:
                with self.assertRaises(retrieve.RetrievalError):
                    retrieve.read_api(route, 100)
                opener.assert_not_called()

        class Oversized:
            def open(self, request, timeout):
                return io.BytesIO(b"x" * 11)
        with patch.object(retrieve, "build_opener", return_value=Oversized()):
            with self.assertRaisesRegex(retrieve.RetrievalError, "size limit"):
                retrieve.read_api("search-index", 10)

    def test_remote_http_errors_remain_errors_without_leaking_details(self):
        for status in (403, 429):
            error = HTTPError(retrieve.API_URL, status, "private provider message", {}, None)
            output = io.StringIO()
            with self.subTest(status=status), patch.object(retrieve, "read_api", side_effect=error):
                with redirect_stderr(output):
                    self.assertEqual(retrieve.main(["search", "mask"]), 2)
            self.assertIn("status " + str(status), output.getvalue())
            self.assertNotIn("private", output.getvalue())

    def test_network_failures_are_actionable_without_exposing_private_error_details(self):
        cases = ((URLError("private proxy credential"), "network permission/connectivity"),
                 (HTTPError(retrieve.BASE_URL, 503, "private provider message", {}, None), "status 503"))
        for error, expected in cases:
            output = io.StringIO()
            with self.subTest(expected=expected), patch.object(retrieve, "read_resource", side_effect=error):
                with redirect_stderr(output):
                    self.assertEqual(retrieve.main(["stats"]), 2)
            self.assertIn(expected, output.getvalue())
            self.assertNotIn("private", output.getvalue())

    def test_linked_local_sources_cannot_expose_outside_files(self):
        original = self.dist / "catalog-stats.json"
        outside = self.dist.parent / "outside.json"
        original.rename(outside)
        try:
            original.hardlink_to(outside)
        except OSError as error:
            self.skipTest(f"Hard links unavailable: {error}")
        with self.assertRaisesRegex(retrieve.RetrievalError, "ordinary file"):
            retrieve.read_resource("catalog-stats.json", 100, self.dist)
        self.assertEqual(outside.read_bytes(), json_bytes({"version": 1, "stats": {"total": 1}}))

    def test_stdout_escapes_terminal_controls_without_changing_decoded_original(self):
        value = {**self.asset, "code": "\x1b[2J\x9b31m\r\n원문"}
        output = io.StringIO()
        with patch.object(retrieve, "browse", return_value=self.catalog), patch.object(retrieve, "get", return_value=value):
            with redirect_stdout(output):
                self.assertEqual(retrieve.main(["--dist", str(self.dist), "get", "canonical"]), 0)
        rendered = output.getvalue()
        self.assertNotIn("\x1b", rendered)
        self.assertNotIn("\x9b", rendered)
        self.assertEqual(json.loads(rendered), value)


if __name__ == "__main__":
    unittest.main()
