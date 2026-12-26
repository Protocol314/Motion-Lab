"""Rebuild the December web refresh from the reviewed, public link manifest."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from scripts.build import validate_item  # noqa: E402
from scripts.import_getdesign import SLUG, json_text, read_regular  # noqa: E402
from scripts.import_refresh_references import LIMITATION, NOTICE, public_https  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

MANIFEST = Path("data/upstream/refresh-20261207/web-links.json")
REVIEWED = "2026-12-07"
LIMIT = 2 * 1024 * 1024


def import_references(root=ROOT, *, check=False):
    body = read_regular(root / MANIFEST, root, limit=LIMIT)
    manifest = json.loads(body)
    digest = sha256(body).hexdigest()
    if (manifest["version"] != 1 or manifest["reviewedAt"] != REVIEWED
            or not 1 <= len(manifest["entries"]) <= 500):
        raise ValueError("Unexpected web reference manifest")
    urls, ids, cache = set(), set(), {}
    items, reviews = [], []
    for row in manifest["entries"]:
        slug = row["slug"]
        observed = row["date"]
        if (not SLUG.fullmatch(slug) or slug in ids or date.fromisoformat(observed).isoformat() != observed
                or not "2026-11-30" < observed <= REVIEWED
                or row["dateType"] not in ("released", "modified", "added")):
            raise ValueError(f"Invalid or duplicate web reference: {slug}")
        ids.add(slug)
        pages = row["pages"]
        if not 1 <= len(pages) <= 3:
            raise ValueError(f"Expected a reviewed page and up to two variants: {slug}")
        url = public_https(pages[0]["url"])
        signals = [f"{row['dateType']}:{observed}", f"index:{public_https(row['indexUrl'])}"]
        for page in pages:
            page_url = public_https(page["url"])
            if (page_url in urls or urlsplit(page_url).netloc != urlsplit(url).netloc
                    or page["status"] != 200 or not re.fullmatch(r"[a-f0-9]{64}", page["sha256"])):
                raise ValueError(f"Invalid or duplicate source receipt: {page_url}")
            urls.add(page_url)
            signals.append(f"official-source:{page_url}")
        item = {
            "id": f"ref-dec-web-{slug}", "title": row["title"],
            "description": f"{row['ko']}\n\n{row['en']}", "category": "reference",
            "tags": row["tags"], "sourceUrl": url, "sourceName": row["name"],
            "license": "reference-only", "licenseText": NOTICE,
            "verifiedAt": REVIEWED, "verification": "official-source-refresh-reviewed",
            "kind": "reference", "preview": {"type": "reference", "variant": "link-only"},
            "code": None, "colors": [], "language": "link", "access": "public",
        }
        if row.get("licenseUrl"):
            item["licenseUrl"] = public_https(row["licenseUrl"])
        review = {
            "id": item["id"], "sourceSha256": source_sha256(item),
            "targetDomain": row["domain"], "resourceType": row["resourceType"],
            "assetType": row["assetType"], "effects": row["effects"],
            "components": row["components"], "useCases": ["reference"],
            "evidence": {
                "basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
                "summaryKO": row["ko"], "summaryEN": row["en"], "signals": signals,
                "artifacts": [{"path": MANIFEST.as_posix(), "sha256": digest, "sourceUrl": url}],
            },
            "preview": {"mode": "link-only", "limitations": [LIMITATION]},
        }
        validate_item(item)
        validate_review(review, item=item, root=root, artifact_cache=cache)
        items.append(item)
        reviews.append(review)
    for name, payload in (("dec-web-reference-items.json", items),
                          ("reference-review-dec-web.json", {"version": 1, "reviews": reviews})):
        text = json_text(payload)
        output = root / "data" / name
        if check:
            if read_regular(output, root, limit=LIMIT) != text.encode("utf-8"):
                raise ValueError(f"Outdated references: {name}")
        else:
            write_text(output, root, text)
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the generated files without writing")
    print(f"Verified web references: {import_references(check=parser.parse_args().check)}")
