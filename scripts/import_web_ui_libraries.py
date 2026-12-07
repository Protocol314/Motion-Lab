"""Generate link-only reference entries from reviewed web UI indexes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from scripts.build import validate_item, write_json  # noqa: E402
from scripts.import_getdesign import SLUG, read_regular  # noqa: E402

SOURCES = ("beautiful-ui", "origin-kit", "coss-ui", "componentry")
UPSTREAM = Path("data/upstream/web-ui-libraries")
VERIFIED_AT = "2026-12-07"
NOTICE = "Public design reference. Usage of the original material is governed by its publisher."
LIMITATION = "Open the publisher's page to view the original design or demonstration."


def import_references(root=ROOT, *, check=False):
    items, reviews, counts = [], [], {}
    artifact_cache = {}
    for source in SOURCES:
        path = UPSTREAM / f"{source}.json"
        raw = read_regular(root / path, root, limit=256 * 1024)
        catalog = json.loads(raw)
        rows = catalog["entries"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
            raise ValueError(f"Invalid reference count in {path}")
        counts[catalog["name"]] = len(rows)
        index_url = catalog["catalogUrl"]
        provider = urlsplit(index_url)
        if provider.scheme != "https" or not provider.hostname or provider.username or provider.password:
            raise ValueError(f"Invalid source index in {path}")
        artifact = {"path": path.as_posix(), "sha256": sha256(raw).hexdigest(), "sourceUrl": index_url}
        seen_slugs, seen_urls = set(), set()
        for row in rows:
            slug, url = row["slug"], row["url"]
            parts = urlsplit(url)
            if (not SLUG.fullmatch(slug) or slug in seen_slugs or url in seen_urls
                    or parts.scheme != "https" or parts.netloc != provider.netloc):
                raise ValueError(f"Invalid or duplicate reference URL or identifier in {path}: {slug}")
            seen_slugs.add(slug)
            seen_urls.add(url)
            item = {
                "id": f"ref-{source}-{slug}", "title": row["title"],
                "description": f"{row['ko']}\n\n{row['en']}", "category": "reference",
                "tags": list(dict.fromkeys([source, "web-ui", *row["tags"]])),
                "sourceUrl": url, "sourceName": catalog["name"], "license": "reference-only",
                "licenseText": NOTICE, "verifiedAt": VERIFIED_AT,
                "verification": "official-ui-reference-reviewed", "kind": "reference",
                "preview": {"type": "reference", "variant": "link-only"},
                "code": None, "colors": [], "language": "link", "access": "public",
            }
            if catalog.get("licenseUrl"):
                item["licenseUrl"] = catalog["licenseUrl"]
            review = {
                "id": item["id"], "sourceSha256": source_sha256(item),
                "targetDomain": row["domain"], "resourceType": row.get("resourceType", "example"),
                "assetType": row["assetType"], "effects": row["effects"], "components": row["components"],
                "useCases": row.get("useCases", ["reference"]),
                "evidence": {
                    "basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
                    "summaryKO": row["ko"], "summaryEN": row["en"],
                    "signals": [f"official-reference:{url}"], "artifacts": [artifact],
                },
                "preview": {"mode": "link-only", "limitations": [LIMITATION]},
            }
            validate_item(item)
            validate_review(review, item=item, root=root, artifact_cache=artifact_cache)
            items.append(item)
            reviews.append(review)

    for name, payload in (("web-ui-reference-items.json", items),
                          ("reference-review-web-ui.json", {"version": 1, "reviews": reviews})):
        path = root / "data" / name
        if check:
            if json.loads(read_regular(path, root, limit=1024 * 1024)) != payload:
                raise ValueError(f"Generated reference input differs: {name}")
        else:
            write_json(path, payload)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the generated inputs without rewriting them")
    print(json.dumps(import_references(check=parser.parse_args().check), ensure_ascii=False))
