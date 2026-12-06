"""Standalone, read-only retrieval from Motion Lab's public catalog."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE_URL = "https://motion-lab.jtech-co.workers.dev/dist/"
API_URL = "https://motion-lab.jtech-co.workers.dev/api/"
MAX_BROWSE_BYTES = 32 * 1024 * 1024
MAX_DETAIL_BYTES = 512 * 1024
MAX_API_INDEX_BYTES = 2 * 1024 * 1024
MAX_API_ITEM_BYTES = 8 * 1024 * 1024
DETAIL_PATH = re.compile(r"catalog-details/([a-f0-9]{64})\.json\Z")
ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,159}\Z")
FACETS = {
    "asset_type": ("animation", "transition", "typography", "interaction", "background", "loader",
                   "palette", "gradient", "shader", "reference", "pattern", "shape", "material", "design-system"),
    "effect": ("fade", "slide", "scale", "rotate", "flip", "spring", "shake", "pulse", "mask",
               "glitch", "pixel", "wave", "text", "stagger", "blur", "other"),
    "component": ("text", "shape", "image", "particles", "grid", "stroke", "mask", "layer", "color"),
    "use_case": ("intro", "outro", "scene-change", "status", "attention", "feedback", "ambient",
                 "color-system", "reference", "design-kit"),
    "basis": ("code", "color-values", "reviewed-source", "metadata", "image"),
}
ANALYSIS_FIELDS = {"asset_type": "assetType", "effect": "effects", "component": "components",
                   "use_case": "useCases", "basis": "basis"}


class RetrievalError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RetrievalError("Catalog redirects are not followed")


def unique_keys(pairs):
    value = {}
    for key, entry in pairs:
        if key in value:
            raise RetrievalError("Duplicate catalog JSON keys")
        value[key] = entry
    return value


def reject_constant(_value):
    raise RetrievalError("Non-finite catalog JSON number")


def read_resource(name, maximum, dist=None):
    if name not in ("catalog-browse.json", "catalog-stats.json") and not DETAIL_PATH.fullmatch(name):
        raise RetrievalError("Unsupported catalog resource")
    if dist is not None:
        root = Path(dist).resolve(strict=True)
        target = (root / name).resolve(strict=True)
        if (not target.is_relative_to(root) or not target.is_file() or (root / name).is_symlink()
                or target.stat().st_nlink != 1 or not stat.S_ISREG(target.stat().st_mode)):
            raise RetrievalError("Catalog resource must be an ordinary file inside dist")
        with target.open("rb") as stream:
            body = stream.read(maximum + 1)
    else:
        request = Request(BASE_URL + name, headers={"Accept": "application/json",
                                                  "User-Agent": "Motion-Lab-Skill/1"})
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            body = response.read(maximum + 1)
    if len(body) > maximum:
        raise RetrievalError("Catalog resource exceeds its size limit")
    return body


def parse_json(body):
    result = json.loads(body.decode("utf-8"), object_pairs_hook=unique_keys,
                        parse_constant=reject_constant)
    if not isinstance(result, dict):
        raise RetrievalError("Catalog resource must be a JSON object")
    return result


def read_api(route, maximum, parameters=None):
    # The caller cannot supply a host, arbitrary path or redirect target.
    if route != "search-index" and not (route.startswith("items/") and ITEM_ID.fullmatch(route[6:])):
        raise RetrievalError("Unsupported API resource")
    if parameters and route != "search-index":
        raise RetrievalError("Unexpected item query")
    query = "?" + urlencode(parameters) if parameters else ""
    request = Request(API_URL + route + query, headers={"Accept": "application/json",
                                                       "User-Agent": "Motion-Lab-Skill/1"})
    with build_opener(NoRedirect()).open(request, timeout=30) as response:
        body = response.read(maximum + 1)
    if len(body) > maximum:
        raise RetrievalError("API response exceeds its size limit")
    return parse_json(body)


def browse(dist=None):
    value = parse_json(read_resource("catalog-browse.json", MAX_BROWSE_BYTES, dist))
    if value.get("browseVersion") != 1 or not isinstance(value.get("items"), list):
        raise RetrievalError("Unsupported discovery catalog")
    if not isinstance(value.get("detailShards"), list) or not isinstance(value.get("aliases", {}), dict):
        raise RetrievalError("Invalid discovery catalog routing")
    return value


def search_options(options):
    query = unicodedata.normalize("NFC", options.query).strip()
    if len(query) > 240 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in query):
        raise RetrievalError("Query must be at most 240 characters without controls")
    if not 1 <= options.limit <= 20 or not 0 <= options.offset <= 100000:
        raise RetrievalError("Limit must be 1-20 and offset 0-100000")
    if len(options.license) > 120 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in options.license):
        raise RetrievalError("License label exceeds its limit or contains controls")
    return query


def search_remote(options):
    query = search_options(options)
    fields = ("domain", "category", "kind", "license", "asset_type", "effect", "component", "use_case", "basis")
    parameters = {"limit": options.limit, "offset": options.offset}
    if query:
        parameters["q"] = query
    parameters.update({field: getattr(options, field) for field in fields if getattr(options, field)})
    result = read_api("search-index", MAX_API_INDEX_BYTES, parameters)
    items = result.get("items")
    if (not isinstance(items, list) or len(items) > options.limit
            or type(result.get("total")) is not int or result["total"] < 0
            or type(result.get("limit")) is not int or result["limit"] != options.limit
            or type(result.get("offset")) is not int or result["offset"] != options.offset):
        raise RetrievalError("Invalid API search result")
    for item in items:
        if (not isinstance(item, dict) or not isinstance(item.get("id"), str)
                or not ITEM_ID.fullmatch(item["id"]) or any(key in item for key in ("code", "licenseText", "variants"))):
            raise RetrievalError("Invalid API search entry")
    return result


def get_remote(identifier):
    if not ITEM_ID.fullmatch(identifier):
        raise RetrievalError("Invalid item ID")
    item = read_api("items/" + identifier, MAX_API_ITEM_BYTES)
    if item.get("id") != identifier or item.get("access") != "public":
        raise RetrievalError("Selected public API item is missing")
    return item


def search(catalog, options):
    query = search_options(options)
    terms = query.casefold().split()
    matches = []
    for item in catalog["items"]:
        if not isinstance(item, dict) or not ITEM_ID.fullmatch(item.get("id", "")):
            raise RetrievalError("Invalid discovery entry")
        if any(getattr(options, field) and item.get(field) != getattr(options, field)
               for field in ("domain", "category", "kind", "license")):
            continue
        analysis = item.get("referenceReview") or item.get("analysis") or {}
        evidence = analysis.get("evidence") or {}
        rejected = False
        for facet, field in ANALYSIS_FIELDS.items():
            wanted = getattr(options, facet)
            current = evidence.get("basis") if facet == "basis" else analysis.get(field)
            values = current if isinstance(current, list) else [current]
            if wanted and wanted not in values:
                rejected = True
                break
        if rejected:
            continue
        haystack = str(item.get("searchText", "")).casefold()
        if not all(term in haystack for term in terms):
            continue
        matches.append(item)
    matches.sort(key=lambda item: (str(item.get("title", "")).casefold(), item["id"]))
    fields = ("id", "title", "domain", "category", "kind", "language", "license", "sourceName",
              "sourceUrl", "analysis", "referenceReview", "variantCount", "detailShard")
    return {"items": [{key: item[key] for key in fields if key in item}
                      for item in matches[options.offset:options.offset + options.limit]],
            "total": len(matches), "limit": options.limit, "offset": options.offset,
            "updatedAt": catalog.get("updatedAt")}


def get(catalog, identifier, dist=None):
    if not ITEM_ID.fullmatch(identifier):
        raise RetrievalError("Invalid item ID")
    canonical = catalog.get("aliases", {}).get(identifier, identifier)
    entries = [item for item in catalog["items"] if item.get("id") == canonical]
    if len(entries) != 1:
        raise RetrievalError("Item not found")
    name = entries[0].get("detailShard", "")
    match = DETAIL_PATH.fullmatch(name)
    manifests = [entry for entry in catalog["detailShards"] if entry.get("path") == name]
    if not match or len(manifests) != 1:
        raise RetrievalError("Invalid detail shard routing")
    manifest = manifests[0]
    if (manifest.get("sha256") != match[1] or type(manifest.get("bytes")) is not int
            or not 0 < manifest["bytes"] <= MAX_DETAIL_BYTES
            or type(manifest.get("count")) is not int or not 1 <= manifest["count"] <= 64):
        raise RetrievalError("Invalid detail shard manifest")
    body = read_resource(name, MAX_DETAIL_BYTES, dist)
    if len(body) != manifest["bytes"] or hashlib.sha256(body).hexdigest() != manifest["sha256"]:
        raise RetrievalError("Detail shard digest mismatch; retry against a consistent deployment")
    detail = parse_json(body)
    items = detail.get("items")
    if (detail.get("version") != 1 or not isinstance(items, list)
            or len(items) != manifest["count"]):
        raise RetrievalError("Invalid detail shard")
    records = [item for item in items if item.get("id") == canonical]
    if len(records) != 1 or records[0].get("access") != "public":
        raise RetrievalError("Selected public item is missing")
    parent = records[0]
    if identifier == canonical:
        return parent
    variants = [item for item in parent.get("variants", []) if item.get("id") == identifier]
    if len(variants) != 1 or variants[0].get("access") != "public":
        raise RetrievalError("Original alias variant is missing")
    result = {**variants[0], "canonicalId": canonical}
    role = parent.get("consolidation", {}).get("variantRoles", {}).get(identifier)
    if role in ("component-part", "exact-source", "motion-variant", "palette-variant", "design-variant"):
        result["variantRole"] = role
    return result


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--dist", type=Path, help="Read an existing local dist directory instead of HTTPS")
    commands = result.add_subparsers(dest="command", required=True)
    find = commands.add_parser("search", help="Return at most 20 metadata candidates, without original code")
    find.add_argument("query", nargs="?", default="")
    find.add_argument("--domain", choices=("motion", "design"), default="")
    find.add_argument("--kind", choices=("code", "palette", "image", "reference"), default="")
    find.add_argument("--category", choices=FACETS["asset_type"], default="")
    find.add_argument("--license", default="")
    for field, choices in FACETS.items():
        find.add_argument("--" + field.replace("_", "-"), choices=choices, default="")
    find.add_argument("--limit", type=int, default=12)
    find.add_argument("--offset", type=int, default=0)
    commands.add_parser("get", help="Return one complete record with code, notices and evidence").add_argument("id")
    commands.add_parser("stats", help="Return compact catalog counts")
    return result


def main(argv=None):
    options = parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if options.command == "stats":
            value = parse_json(read_resource("catalog-stats.json", 64 * 1024, options.dist))
        elif options.dist is None:
            value = search_remote(options) if options.command == "search" else get_remote(options.id)
        else:
            if options.command == "search":
                search_options(options)
            elif not ITEM_ID.fullmatch(options.id):
                raise RetrievalError("Invalid item ID")
            catalog = browse(options.dist)
            value = search(catalog, options) if options.command == "search" else get(catalog, options.id, options.dist)
        # Escapes protect terminals while JSON decoding retains original source text.
        rendered = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        print(rendered.translate({code: f"\\u{code:04x}" for code in range(127, 160)}))
        return 0
    except RetrievalError as error:
        print("Motion Lab: " + str(error), file=sys.stderr)
    except HTTPError as error:
        print(f"Motion Lab: published catalog HTTP lookup failed (status {error.code})", file=sys.stderr)
        error.close()
    except URLError:
        print("Motion Lab: cannot reach the published HTTPS catalog; check network permission/connectivity or use --dist",
              file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        print("Motion Lab: catalog data is unavailable or invalid", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
