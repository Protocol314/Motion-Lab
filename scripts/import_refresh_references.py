"""Regenerate public link references from dated source reviews."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from motionlab.validation import text_value  # noqa: E402
from scripts.build import canonical_url, validate_item  # noqa: E402
from scripts.import_getdesign import json_text, read_regular  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

DEFAULT_COLLECTION = "refresh-20261130"
COLLECTIONS = {
    DEFAULT_COLLECTION: ("source-refresh-20261130", "2026-11-03", "2026-11-30"),
    "3dtextures-followup-20261130": ("3dtextures-followup-20261130", "2026-10-21", "2026-11-30"),
    "refresh-20261207": ("refresh-20261207", "2026-11-30", "2026-12-07"),
}
MAX_BYTES = 2 * 1024 * 1024
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
REQUIRED = {"id", "title", "sourceName", "sourceUrl", "evidenceUrls", "summaryKO", "summaryEN", "tags",
            "targetDomain", "assetType", "effects", "components"}
NOTICE = "Public design reference. Original content and any applicable usage terms remain with the linked publisher."
LIMITATION = "Open the publisher's link for the original design reference."


def public_https(value):
    value = text_value(value, "reference URL", 1000, allow_empty=False)
    if not canonical_url(value).startswith("https://"):
        raise ValueError("Source review URLs must use HTTPS")
    return value


def make_record(row, digest, collection=DEFAULT_COLLECTION):
    upstream, publication_floor, reviewed_at = COLLECTIONS[collection]
    if not isinstance(row, dict) or not REQUIRED <= set(row) <= REQUIRED | {"publishedAt", "licenseUrl"}:
        raise ValueError("Invalid source review entry fields")
    slug = text_value(row["id"], "reference slug", 120, allow_empty=False)
    if not SLUG.fullmatch(slug):
        raise ValueError(f"Invalid refresh reference slug: {slug}")
    published = row.get("publishedAt")
    if published is not None and (date.fromisoformat(published).isoformat() != published
                                  or not publication_floor < published <= reviewed_at):
        raise ValueError(f"Reference date falls outside the review window: {slug}")
    links = row["evidenceUrls"]
    if not isinstance(links, list) or not 1 <= len(links) <= 4:
        raise ValueError(f"Expected bounded public evidence URLs: {slug}")
    links = list(dict.fromkeys(public_https(link) for link in links))
    ko = text_value(row["summaryKO"], "Korean reference summary", 900, allow_empty=False)
    en = text_value(row["summaryEN"], "English reference summary", 900, allow_empty=False)
    tags = row["tags"]
    if not isinstance(tags, list) or not 1 <= len(tags) <= 16:
        raise ValueError(f"Expected bounded reference tags: {slug}")
    tags = [text_value(tag, "reference tag", 100, allow_empty=False) for tag in tags]
    item = {
        "id": f"ref-{collection}-{slug}",
        "title": text_value(row["title"], "reference title", 200, allow_empty=False),
        "description": f"{ko}\n\n{en}", "category": "reference",
        "tags": list(dict.fromkeys([upstream, *tags])),
        "sourceUrl": public_https(row["sourceUrl"]),
        "sourceName": text_value(row["sourceName"], "publisher name", 150, allow_empty=False),
        "license": "reference-only", "licenseText": NOTICE,
        "verifiedAt": reviewed_at, "verification": "official-source-refresh-reviewed",
        "kind": "reference", "preview": {"type": "reference", "variant": "link-only"},
        "code": None, "colors": [], "language": "link", "access": "public",
    }
    if "licenseUrl" in row:
        item["licenseUrl"] = public_https(row["licenseUrl"])
    signals = [f"official-source:{link}" for link in links]
    if published:
        signals.append(f"published:{published}")
    review = {
        "id": item["id"], "sourceSha256": source_sha256(item),
        "targetDomain": row["targetDomain"], "resourceType": "example", "assetType": row["assetType"],
        "effects": row["effects"], "components": row["components"], "useCases": ["reference"],
        "evidence": {"basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
                     "summaryKO": ko, "summaryEN": en, "signals": signals,
                     "artifacts": [{"path": f"data/upstream/{upstream}/reference-manifest.json",
                                    "sha256": digest, "sourceUrl": item["sourceUrl"]}]},
        "preview": {"mode": "link-only", "limitations": [LIMITATION]},
    }
    validate_item(item)
    return item, review


def build_references(root, *, check=False, collection=DEFAULT_COLLECTION):
    upstream, publication_floor, reviewed_at = COLLECTIONS[collection]
    manifest_path = root / "data/upstream" / upstream / "reference-manifest.json"
    body = read_regular(manifest_path, root, limit=MAX_BYTES)
    digest = sha256(body).hexdigest()
    manifest = json.loads(body)
    entries = manifest["entries"]
    if (manifest["version"] != 1 or manifest["reviewedAt"] != reviewed_at
            or manifest.get("publicationAfter", manifest.get("previousCompleteReview")) != publication_floor
            or not isinstance(entries, list) or not 1 <= len(entries) <= 500):
        raise ValueError("Unexpected source review manifest")
    items, reviews, ids, urls, artifact_cache = [], [], set(), set(), {}
    for row in sorted(entries, key=lambda entry: entry["id"]):
        item, review = make_record(row, digest, collection)
        if item["id"] in ids or item["sourceUrl"] in urls:
            raise ValueError(f"Duplicate refresh reference: {item['id']}")
        ids.add(item["id"])
        urls.add(item["sourceUrl"])
        validate_review(review, item=item, root=root, artifact_cache=artifact_cache)
        items.append(item)
        reviews.append(review)
    for name, payload in ((f"{collection}-reference-items.json", items),
                          (f"reference-review-{collection}.json", {"version": 1, "reviews": reviews})):
        output = root / "data" / name
        text = json_text(payload)
        if check:
            if read_regular(output, root, limit=MAX_BYTES) != text.encode("utf-8"):
                raise ValueError(f"Outdated source review input: {name}")
        else:
            write_text(output, root, text)
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", choices=COLLECTIONS, default=DEFAULT_COLLECTION)
    parser.add_argument("--check", action="store_true", help="Verify existing inputs without rewriting them")
    options = parser.parse_args()
    count = build_references(ROOT, check=options.check, collection=options.collection)
    print(f"Verified public design references: {count}")
