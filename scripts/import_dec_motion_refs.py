"""Regenerate December's public example links from a reviewed, offline manifest."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from scripts.build import canonical_url, validate_item  # noqa: E402
from scripts.import_getdesign import SLUG, json_text, read_regular  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

MANIFEST = Path("data/upstream/refresh-20261207/motion-links.json")
REVIEW_DATE = "2026-12-07"
LIMIT = 4 * 1024 * 1024
NOTICE = "Public reference link. The publisher's terms apply to the original work."
LIMITATION = "See the publisher's page for the demonstration. Source access may require a separate license."


def import_references(root=ROOT, *, check=False):
    body = read_regular(root / MANIFEST, root, limit=LIMIT)
    digest = sha256(body).hexdigest()
    manifest = json.loads(body)
    if manifest["version"] != 1 or manifest["reviewedAt"] != REVIEW_DATE:
        raise ValueError("Unexpected example review snapshot")
    items, reviews, ids, urls, counts, cache = [], [], set(), set(), {}, {}
    for source in manifest["sources"]:
        provider, name, index = source["id"], source["name"], source["index"]
        if (not SLUG.fullmatch(provider) or provider in counts
                or not canonical_url(index).startswith("https://")
                or not 1 <= len(source["entries"]) <= 500):
            raise ValueError(f"Invalid or duplicate example index: {provider}")
        artifact = {"path": MANIFEST.as_posix(), "sha256": digest, "sourceUrl": index}
        counts[provider] = len(source["entries"])
        for entry in source["entries"]:
            slug, url = entry["slug"], entry["url"]
            identifier = f"ref-dec-{provider}-{slug}"
            key = canonical_url(url)
            if (identifier in ids or key in urls or not SLUG.fullmatch(slug)
                    or not key.startswith("https://") or urlsplit(key).netloc != urlsplit(index).netloc
                    or not urlsplit(key).path.endswith("/" + slug) or entry["httpStatus"] != 200):
                raise ValueError(f"Invalid or duplicate public example: {identifier}")
            ids.add(identifier)
            urls.add(key)
            signals = [f"official-index:{index}", f"official-example:{url}"]
            if "publishedAt" in entry:
                published = date.fromisoformat(entry["publishedAt"]).isoformat()
                if published > REVIEW_DATE:
                    raise ValueError(f"Publication after review date: {identifier}")
                signals.append(f"published:{published}")
            item = {
                "id": identifier, "title": f"{name} · {entry['title']}",
                "description": f"{entry['ko']}\n\n{entry['en']}", "category": "reference",
                "tags": list(dict.fromkeys([provider, *entry["tags"]])),
                "sourceUrl": url, "sourceName": name, "license": "reference-only",
                "licenseText": NOTICE, "verifiedAt": REVIEW_DATE, "kind": "reference",
                "verification": "official-source-refresh-reviewed", "access": "public",
                "preview": {"type": "reference", "variant": "link-only"},
                "code": None, "colors": [], "language": "link",
            }
            review = {
                "id": identifier, "sourceSha256": source_sha256(item),
                "targetDomain": entry["domain"], "resourceType": entry.get("resourceType", "example"),
                "assetType": entry["assetType"], "effects": entry["effects"],
                "components": entry["components"], "useCases": entry["useCases"],
                "evidence": {
                    "basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
                    "summaryKO": entry["ko"], "summaryEN": entry["en"],
                    "signals": signals, "artifacts": [artifact],
                },
                "preview": {"mode": "link-only", "limitations": [LIMITATION]},
            }
            validate_item(item)
            validate_review(review, item=item, root=root, artifact_cache=cache)
            items.append(item)
            reviews.append(review)
    # The catalog validates at most 500 reviews per document.
    if not 500 < len(reviews) <= 1000:
        raise ValueError("December motion snapshot needs two bounded review documents")
    for filename, payload in (("dec-motion-reference-items.json", items),
                              ("reference-review-dec-motion.json", {"version": 1, "reviews": reviews[:500]}),
                              ("reference-review-dec-motion-002.json", {"version": 1, "reviews": reviews[500:]})):
        path = root / "data" / filename
        text = json_text(payload)
        if check:
            if read_regular(path, root, limit=LIMIT) != text.encode("utf-8"):
                raise ValueError(f"Stale reference input: {filename}")
        else:
            write_text(path, root, text)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check generated inputs without rewriting them")
    print(json.dumps(import_references(check=parser.parse_args().check)))
