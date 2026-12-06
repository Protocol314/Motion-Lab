"""Stage public static assets and a lossless, new-database D1 SQL export.

This command does not rebuild the catalog, contact Cloudflare, or alter the
source SQLite database. Bulk files are streamed from fixed, hashed raw parts.
"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.analysis_schema import ANALYSIS_FILTERS  # noqa: E402
from motionlab.payload_codec import decode_payload  # noqa: E402
from motionlab.validation import CATEGORIES, KINDS  # noqa: E402
from scripts.site_files import REQUIRED_FILES, REDIRECT_HTML, REDIRECT_JS, collect_dist_files  # noqa: E402
from scripts.package import checked_path  # noqa: E402

MAX_ASSET_BYTES = 25 * 1024 * 1024
PART_BYTES = 8 * 1024 * 1024
MAX_ASSET_FILES = 20_000
MAX_STATEMENT_BYTES = 100_000
PAYLOAD_CHUNK_BYTES = 30_000
OWNER = "motion-lab-cloudflare-v1"

SCHEMA = (
    "CREATE TABLE items (id TEXT NOT NULL UNIQUE,title TEXT NOT NULL,"
    "category TEXT NOT NULL,license TEXT NOT NULL,kind TEXT NOT NULL,"
    "access TEXT NOT NULL,payload BLOB NOT NULL,facets TEXT NOT NULL,discovery TEXT NOT NULL)",
    "CREATE INDEX items_filter ON items(category,kind,license)",
    "CREATE VIRTUAL TABLE item_search USING fts5(title,description,category,tags,sourceName,analysis,"
    "content='',tokenize='unicode61 remove_diacritics 2')",
    "CREATE TABLE metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL)",
    "CREATE TABLE aliases (alias TEXT PRIMARY KEY,item_id TEXT NOT NULL,variant_id TEXT NOT NULL)",
)


def _regular(path, root):
    info = checked_path(path, root)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Cloudflare input must be an ordinary file without links")
    return info


def _digest(path, root):
    _regular(path, root)
    digest, size = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while body := stream.read(1024 * 1024):
            digest.update(body)
            size += len(body)
    return {"bytes": size, "sha256": digest.hexdigest()}


def _descriptor(path, stage, root):
    return {"path": path.relative_to(stage).as_posix(), **_digest(path, root)}


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def _output_file(path, root):
    info = checked_path(path, root, missing=True)
    if info is not None:
        _regular(path, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    checked_path(path.parent, root)


def _write_generated(path, value, root):
    _output_file(path, root)
    handle, temporary = tempfile.mkstemp(prefix=".motionlab-generated-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(_json_bytes(value))
        _output_file(path, root)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


SQL_RENDER = {
    "item": ("SELECT printf(?,?,?,?,?,?,?,?,?,?,?)",
             "INSERT INTO items(rowid,id,title,category,license,kind,access,payload,facets,discovery) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"),
    "payload": ("SELECT printf(?,?,?)", "UPDATE items SET payload=CAST(payload||%s AS BLOB) WHERE rowid=%s"),
    "search": ("SELECT printf(?,?,?,?,?,?,?,?)",
               "INSERT INTO item_search(rowid,title,description,category,tags,sourceName,analysis) VALUES (%s,%s,%s,%s,%s,%s,%s)"),
    "metadata": ("SELECT printf(?,?,?)", "INSERT INTO metadata(key,value) VALUES (%s,%s)"),
    "alias": ("SELECT printf(?,?,?,?)", "INSERT INTO aliases(alias,item_id,variant_id) VALUES (%s,%s,%s)"),
}


def _render(connection, operation, values):
    """SQLite itself quotes bound values and renders a fixed dump statement."""
    quoted = []
    for value in values:
        if value is not None and type(value) not in (str, bytes, int):
            raise ValueError("Unsupported SQL export value")
        # SQLite quote(TEXT) truncates embedded NUL; its BLOB representation
        # preserves all bytes, with a fixed CAST restoring the original type.
        if isinstance(value, str) and "\x00" in value:
            quoted.append(connection.execute("SELECT printf('CAST(%s AS TEXT)',quote(?))",
                                              (value.encode("utf-8"),)).fetchone()[0])
        else:
            quoted.append(connection.execute("SELECT quote(?)", (value,)).fetchone()[0])
    query, template = SQL_RENDER[operation]
    return connection.execute(query, (template, *quoted)).fetchone()[0]


def discovery_entry(original):
    """Match Catalog.search_index without code, bodies or full rights notices."""
    entry = {key: original[key] for key in
             ("id", "title", "sourceName", "sourceUrl", "license", "licenseUrl", "category", "kind", "language")
             if key in original}
    analysis = original.get("analysis", {})
    entry["analysis"] = {key: analysis[key] for key in
                         ("domain", "assetType", "effects", "components", "useCases") if key in analysis}
    evidence = analysis.get("evidence", {})
    entry["analysis"]["evidence"] = {key: evidence[key] for key in ("basis", "confidence") if key in evidence}
    if original.get("aliases"):
        entry["aliases"] = original["aliases"]
    if original.get("variants"):
        entry["variantCount"] = original.get("consolidation", {}).get("variantCount", len(original["variants"]))
        entry["variantTitles"] = [variant["title"] for variant in original["variants"]]
        entry["variantSourceNames"] = list(dict.fromkeys(variant["sourceName"] for variant in original["variants"]))
    review = original.get("referenceReview")
    if isinstance(review, dict):
        entry["referenceReview"] = {key: review[key] for key in
            ("targetDomain", "resourceType", "assetType", "effects", "components", "useCases") if key in review}
        entry["referenceReview"]["evidence"] = {key: review.get("evidence", {})[key]
            for key in ("basis", "confidence") if key in review.get("evidence", {})}
        entry["referenceReview"]["preview"] = {key: review.get("preview", {})[key]
            for key in ("mode", "assetId") if key in review.get("preview", {})}
    return entry


class _Statements:
    def __init__(self, stream):
        self.stream = stream
        self.count = 0
        self.largest = 0

    def write(self, statement):
        body = (statement + ";\n").encode("utf-8")
        if len(body) >= MAX_STATEMENT_BYTES:
            raise ValueError("D1 export statement reaches the 100000-byte limit")
        self.stream.write(body)
        self.count += 1
        self.largest = max(self.largest, len(body))


def export_d1(root, destination):
    """Copy original row IDs, BLOB bytes, aliases and FTS terms into new tables."""
    root, destination = Path(root).absolute(), Path(destination).absolute()
    source = root / "data/motionlab.sqlite"
    _regular(source, root)
    _output_file(destination, root)
    connection = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
    connection.execute("PRAGMA query_only=ON")
    formatter = sqlite3.connect(":memory:")
    counts = Counter()
    try:
        with destination.open("xb") as output:
            writer = _Statements(output)
            for statement in SCHEMA:
                writer.write(statement)
            for row in connection.execute("SELECT rowid,id,title,category,license,kind,access,payload FROM items ORDER BY rowid"):
                rowid, identifier, title, category, license_name, kind, access, payload = row
                if type(rowid) is not int or not isinstance(payload, bytes):
                    raise ValueError("D1 export needs original integer row IDs and BLOB payloads")
                item = decode_payload(payload)
                if item.get("id") != identifier:
                    raise ValueError("SQLite identity does not match its original payload")
                facets = {field: [] for field in ANALYSIS_FILTERS}
                for field, value in connection.execute(
                        "SELECT field,value FROM facets WHERE item_id=? ORDER BY field,value", (identifier,)):
                    if field not in ANALYSIS_FILTERS or value not in ANALYSIS_FILTERS[field]:
                        raise ValueError("SQLite facet is outside the public vocabulary")
                    facets[field].append(value)
                discovery = discovery_entry(item)
                before = (rowid, identifier, title, category, license_name, kind, access)
                after = (json.dumps(facets, ensure_ascii=False, separators=(",", ":")),
                         json.dumps(discovery, ensure_ascii=False, separators=(",", ":")))
                def insert(body):
                    return _render(formatter, "item", (*before, body, *after))
                full_statement = insert(payload)
                if len((full_statement + ";\n").encode("utf-8")) < MAX_STATEMENT_BYTES:
                    writer.write(full_statement)
                else:
                    writer.write(insert(payload[:PAYLOAD_CHUNK_BYTES]))
                    for offset in range(PAYLOAD_CHUNK_BYTES, len(payload), PAYLOAD_CHUNK_BYTES):
                        writer.write(_render(formatter, "payload", (payload[offset:offset + PAYLOAD_CHUNK_BYTES], rowid)))
                    counts["chunkedPayloads"] += 1
                counts["items"] += 1
            for row in connection.execute("SELECT rowid,title,description,category,tags,sourceName,analysis FROM item_search ORDER BY rowid"):
                writer.write(_render(formatter, "search", row))
                counts["searchRows"] += 1
            if counts["searchRows"] != counts["items"]:
                raise ValueError("FTS and stored item counts do not agree")
            for row in connection.execute("SELECT key,value FROM metadata ORDER BY key"):
                writer.write(_render(formatter, "metadata", row))
                counts["metadata"] += 1
            for row in connection.execute("SELECT alias,item_id,variant_id FROM aliases ORDER BY alias"):
                writer.write(_render(formatter, "alias", row))
                counts["aliases"] += 1
            counts["statements"] = writer.count
            counts["largestStatementBytes"] = writer.largest
    finally:
        connection.close()
        formatter.close()
    return dict(counts)


def _skill_archive(stage, root):
    """Publish exactly the lightweight skill and repository license, byte intact."""
    source_files = ((root / "skills/motion-lab/SKILL.md", "motion-lab/SKILL.md", 128 * 1024),
                    (root / "skills/motion-lab/scripts/retrieve.py", "motion-lab/scripts/retrieve.py", 128 * 1024),
                    (root / "LICENSE", "motion-lab/LICENSE", 128 * 1024))
    bodies = []
    for source, name, maximum in source_files:
        if not 1 <= _regular(source, root).st_size <= maximum:
            raise ValueError("Skill archive source is empty or exceeds its bound")
        with source.open("rb") as stream:
            body = stream.read(maximum + 1)
        if len(body) > maximum:
            raise ValueError("Skill archive source changed beyond its size bound")
        bodies.append((name, body))
    target = stage / "assets/dist/motion-lab-skill.zip"
    _output_file(target, root)
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, body in bodies:
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, body)
    return _descriptor(target, stage, root)


def _owned_stage(stage, root):
    """Verify complete ownership before replacing any generated directory."""
    if stage.absolute() != root / "_cloudflare":
        raise ValueError("Cloudflare staging path escaped its fixed directory")
    checked_path(stage, root)
    manifest_path = stage / "manifest.json"
    if _regular(manifest_path, root).st_size > 8 * 1024 * 1024:
        raise ValueError("Cloudflare ownership manifest is oversized")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (not isinstance(manifest, dict) or manifest.get("version") != 1 or manifest.get("owner") != OWNER
            or not isinstance(manifest.get("files"), list)):
        raise ValueError("Existing staging has no valid Cloudflare ownership manifest")
    expected = {"manifest.json"}
    for descriptor in manifest["files"]:
        if not isinstance(descriptor, dict) or set(descriptor) != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid staging ownership entry")
        name = descriptor["path"]
        if (not isinstance(name, str) or "\\" in name or ":" in name
                or any(part in ("", ".", "..") or part.startswith(".") for part in name.split("/"))
                or not (name.startswith("assets/") or name == "catalog.sql") or name in expected):
            raise ValueError("Staging ownership path escaped its generated files")
        expected.add(name)
        if _digest(stage / name, root) != {key: descriptor[key] for key in ("bytes", "sha256")}:
            raise ValueError("Owned staging file changed; replacement refused")
    seen = set()
    pending = [stage]
    while pending:
        current = pending.pop()
        info = checked_path(current, root)
        if stat.S_ISDIR(info.st_mode):
            relative = current.relative_to(stage).as_posix()
            if current != stage and not any(name.startswith(relative + "/") for name in expected):
                raise ValueError("Unowned staging directory prevents replacement")
            pending.extend(current.iterdir())
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            seen.add(current.relative_to(stage).as_posix())
        else:
            raise ValueError("Linked or special staging file prevents replacement")
    if seen != expected:
        raise ValueError("Unowned or missing staging file prevents replacement")
    return manifest


def _remove_stage(stage, root, *, temporary=False):
    # Native, one-runtime deletion: final absolute target and every path are
    # checked before any unlink. Existing stages additionally need ownership.
    if temporary:
        if stage.parent != root or not stage.name.startswith(".motionlab-cloudflare-"):
            raise ValueError("Unexpected temporary Cloudflare staging path")
    else:
        _owned_stage(stage, root)
    paths = list(stage.rglob("*"))
    for path in [stage, *paths]:
        info = checked_path(path, root)
        if not stat.S_ISDIR(info.st_mode) and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError("Staging cleanup encountered a linked or special file")
    for path in sorted(paths, key=lambda entry: len(entry.parts), reverse=True):
        if path.is_dir():
            path.rmdir()
        else:
            path.unlink()
    stage.rmdir()


def build_cloudflare(root=ROOT, *, replace=False, site_only=False):
    root = Path(root).absolute()
    checked_path(root, root)
    output = root / "_cloudflare"
    exists = checked_path(output, root, missing=True) is not None
    if exists and not replace:
        raise ValueError("The _cloudflare directory already exists; use --replace for verified owned staging")
    previous = _owned_stage(output, root) if exists else None
    if site_only and (not replace or previous is None or "sql" not in previous):
        raise ValueError("--site-only requires --replace and an existing verified SQL export")
    files = collect_dist_files(root)
    names = {path.relative_to(root / "dist").as_posix() for path in files}
    if set(REQUIRED_FILES) - names:
        raise ValueError("Rebuild the complete catalog before Cloudflare staging")
    if "motion-lab-skill.zip" in names:
        raise ValueError("The lightweight skill archive is generated only in Cloudflare staging")
    for name in ("bulk.json", "vocabulary.json"):
        _output_file(root / "cloudflare/generated" / name, root)
    temporary = Path(tempfile.mkdtemp(prefix=".motionlab-cloudflare-", dir=root))
    descriptors, routes, part_cache = [], {}, {}
    catalog_hash = None
    try:
        for source in files:
            relative = source.relative_to(root / "dist")
            receipt = _digest(source, root)
            if relative.as_posix() == "catalog.json":
                catalog_hash = receipt["sha256"]
            if receipt["bytes"] <= MAX_ASSET_BYTES:
                # Cloudflare parses _headers only at the asset-directory root.
                target = (temporary / "assets/_headers" if relative.as_posix() == "_headers"
                          else temporary / "assets/dist" / relative)
                _output_file(target, root)
                shutil.copyfile(source, target)
                descriptor = _descriptor(target, temporary, root)
                if {key: descriptor[key] for key in ("bytes", "sha256")} != receipt:
                    raise ValueError("Public source changed while staging")
                descriptors.append(descriptor)
            else:
                if receipt["sha256"] in part_cache:
                    routes["/dist/" + relative.as_posix()] = {**receipt, "parts": part_cache[receipt["sha256"]]}
                    continue
                parts, combined = [], hashlib.sha256()
                with source.open("rb") as stream:
                    index = 0
                    while body := stream.read(PART_BYTES):
                        target = temporary / "assets/__bulk" / receipt["sha256"] / (str(index) + ".bin")
                        _output_file(target, root)
                        target.write_bytes(body)
                        descriptor = _descriptor(target, temporary, root)
                        if descriptor["bytes"] > MAX_ASSET_BYTES:
                            raise ValueError("A raw bulk part exceeds Cloudflare's asset limit")
                        descriptors.append(descriptor)
                        parts.append({"path": "/" + target.relative_to(temporary / "assets").as_posix(),
                                      "bytes": descriptor["bytes"], "sha256": descriptor["sha256"]})
                        # Re-read the emitted raw parts, not an in-memory proxy.
                        with target.open("rb") as staged:
                            while block := staged.read(1024 * 1024):
                                combined.update(block)
                        index += 1
                if combined.hexdigest() != receipt["sha256"] or sum(part["bytes"] for part in parts) != receipt["bytes"]:
                    raise ValueError("Raw bulk parts do not reconstruct the original bytes")
                routes["/dist/" + relative.as_posix()] = {**receipt, "parts": parts}
                part_cache[receipt["sha256"]] = parts
        # Browser discovery uses the origin root even when the pages live in /dist/.
        root_icon = temporary / "assets/favicon.ico"
        _output_file(root_icon, root)
        shutil.copyfile(temporary / "assets/dist/favicon.ico", root_icon)
        descriptors.append(_descriptor(root_icon, temporary, root))
        for name, body in (("index.html", REDIRECT_HTML), ("redirect.js", REDIRECT_JS)):
            target = temporary / "assets" / name
            _output_file(target, root)
            target.write_text(body, encoding="utf-8", newline="\n")
            descriptors.append(_descriptor(target, temporary, root))
        descriptors.append(_skill_archive(temporary, root))
        if len(descriptors) > MAX_ASSET_FILES:
            raise ValueError("Cloudflare staging exceeds the 20000-asset Free-plan limit")
        if any(descriptor["bytes"] > MAX_ASSET_BYTES for descriptor in descriptors):
            raise ValueError("A generated asset exceeds Cloudflare's individual file limit")
        sql_path = temporary / "catalog.sql"
        if site_only:
            if previous.get("catalogSha256") != catalog_hash:
                raise ValueError("Catalog changed; regenerate the SQL export without --site-only")
            shutil.copyfile(output / "catalog.sql", sql_path)
            sql = previous["sql"]
            if _digest(sql_path, root) != {key: sql[key] for key in ("bytes", "sha256")}:
                raise ValueError("Preserved SQL export differs from its ownership manifest")
        else:
            counts = export_d1(root, sql_path)
            sql = {"path": "catalog.sql", **_digest(sql_path, root), **counts}
        descriptors.append(_descriptor(sql_path, temporary, root))
        manifest = {"version": 1, "owner": OWNER, "entry": "/dist/index.html", "catalogSha256": catalog_hash,
                    "counts": {"sourceFiles": len(files), "assetFiles": len(descriptors) - 1,
                               "items": sql["items"], "aliases": sql.get("aliases", 0), "bulkRoutes": len(routes),
                               "bulkParts": sum(len(route["parts"]) for route in routes.values())},
                    "sql": sql, "routes": routes, "files": descriptors}
        (temporary / "manifest.json").write_bytes(_json_bytes(manifest))
        if exists:
            _remove_stage(output, root)
        os.replace(temporary, output)
        _write_generated(root / "cloudflare/generated/bulk.json", {"version": 1, "routes": routes}, root)
        _write_generated(root / "cloudflare/generated/vocabulary.json",
                         {"categories": CATEGORIES, "kinds": KINDS, "filters": ANALYSIS_FILTERS}, root)
        return manifest
    finally:
        if temporary.exists():
            _remove_stage(temporary, root, temporary=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--replace", action="store_true", help="Replace only manifest-verified generated staging")
    parser.add_argument("--site-only", action="store_true", help="Preserve verified SQL when only public site files changed")
    options = parser.parse_args()
    try:
        result = build_cloudflare(options.root, replace=options.replace, site_only=options.site_only)
        print(json.dumps({"counts": result["counts"], "sql": result["sql"], "entry": result["entry"]}))
    except (OSError, ValueError, sqlite3.Error) as error:
        print("Cloudflare staging failed: " + str(error), file=sys.stderr)
        sys.exit(1)
