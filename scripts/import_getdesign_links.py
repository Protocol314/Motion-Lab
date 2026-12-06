"""Regenerate the approved getdesign.md link records without network access."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from scripts.import_getdesign import SLUG, UPSTREAM, json_text, read_regular, strict_bounded_text  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

REVIEW = UPSTREAM / "public-links-review.json"
FOLLOWUP = Path("data/upstream/source-refresh-20261130/getdesign-link-followup.json")
CATALOG = "https://getdesign.md/design-md"
TERMS = "https://getdesign.md/terms"
NOTICE = "Public links and classification only. All content at the linked site remains subject to its own terms."
LIMIT = "This entry links to a public website design reference and has no local preview."


def build_links(root, *, check=False):
    body = read_regular(root / REVIEW, root)
    audit = json.loads(body)
    if audit["version"] != 1 or audit["catalogUrl"] != CATALOG or audit["termsUrl"] != TERMS:
        raise ValueError("Unexpected public getdesign.md link review")
    date = audit["reviewedAt"]
    reviewed_sha = sha256(body).hexdigest()
    document_index = json.loads(read_regular(root / UPSTREAM / "snapshot.json", root))
    excluded = {row["slug"] for row in audit["excluded"]} | {row["slug"] for row in document_index["documents"]}
    followup_body = read_regular(root / FOLLOWUP, root) if (root / FOLLOWUP).is_file() else None
    followup = json.loads(followup_body) if followup_body else None
    if followup and (followup["version"] != 1 or followup["previousReviewSha256"] != reviewed_sha):
        raise ValueError("Existing public reference review differs from the link follow-up")
    items, reviews, source_hosts = [], [], set()
    for row in sorted(audit["entries"], key=lambda entry: entry["slug"]):
        slug, title = row["slug"], row["title"]
        en, ko = row["subjectEN"], row["subjectKO"]
        url = row["catalogUrl"]
        original = urlsplit(row["originalUrl"])
        host = (original.hostname or "").removeprefix("www.")
        if (not SLUG.fullmatch(slug) or slug in excluded or host in source_hosts
                or url not in (f"{CATALOG}/{slug}", f"https://getdesign.md/{slug}/design-md")
                or original.scheme != "https" or not host or original.username or original.password
                or not all(map(strict_bounded_text, (title, en, ko)))):
            raise ValueError(f"Unapproved, duplicate or invalid public reference: {slug}")
        excluded.add(slug)
        source_hosts.add(host)
        summary_en = f"Public website design example for {en.lower()}."
        summary_ko = f"{ko} 웹사이트의 공개 디자인 사례입니다."
        item = {
            "id": f"ref-getdesign-{slug}", "title": f"{title} - Website design",
            "description": f"{summary_ko}\n\n{summary_en}", "category": "reference",
            "tags": ["getdesign.md", "website-design", "link-only", en, ko],
            "sourceUrl": url, "sourceName": "getdesign.md / Public website catalog",
            "license": "reference-only", "licenseUrl": TERMS, "licenseText": NOTICE,
            "verifiedAt": date, "verification": "public-catalog-page-reviewed",
            "kind": "reference", "preview": {"type": "reference", "variant": "link-only"},
            "code": None, "colors": [], "language": "link", "access": "public",
        }
        review = {
            "id": item["id"], "sourceSha256": source_sha256(item),
            "targetDomain": "design", "resourceType": "case-study", "assetType": "design-system",
            "effects": [], "components": [], "useCases": ["reference"],
            "evidence": {
                "basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
                "summaryKO": summary_ko, "summaryEN": summary_en,
                "signals": ["public-catalog-overview-reviewed", "official-website-identified", "link-only"],
                "artifacts": [{"path": REVIEW.as_posix(), "sha256": reviewed_sha, "sourceUrl": url}],
            },
            "preview": {"mode": "link-only", "limitations": [LIMIT]},
        }
        if followup and followup["id"] == item["id"]:
            terms = urlsplit(followup["licenseUrl"])
            if (followup["previousUrl"] != url or followup["sourceUrl"] != row["originalUrl"]
                    or followup["previousStatus"] != 404 or followup["sourceStatus"] != 200
                    or terms.scheme != "https" or terms.hostname != original.hostname or terms.username or terms.password):
                raise ValueError("Link follow-up must resolve the original reviewed website")
            summary_ko, summary_en = followup["summaryKO"], followup["summaryEN"]
            item.update(title=followup["title"], description=f"{summary_ko}\n\n{summary_en}",
                        sourceUrl=followup["sourceUrl"], sourceName=title, licenseUrl=followup["licenseUrl"],
                        verifiedAt=followup["reviewedAt"], verification="official-original-source-reviewed")
            review.update(sourceSha256=source_sha256(item), resourceType="library", assetType="reference")
            review["evidence"].update(summaryKO=summary_ko, summaryEN=summary_en,
                                      signals=["previous-catalog-link-unavailable", "original-website-reviewed", "link-only"])
            review["evidence"]["artifacts"].append({"path": FOLLOWUP.as_posix(),
                                                       "sha256": sha256(followup_body).hexdigest(),
                                                       "sourceUrl": followup["sourceUrl"]})
        validate_review(review, item=item, root=root)
        items.append(item)
        reviews.append(review)
    if followup and not any(item["id"] == followup["id"] for item in items):
        raise ValueError("Link follow-up did not match a public reference")
    for name, payload in (("getdesign-reference-items.json", items),
                          ("reference-review-getdesign.json", {"version": 1, "reviews": reviews})):
        output = root / "data" / name
        text = json_text(payload)
        if check:
            if read_regular(output, root, limit=256 * 1024) != text.encode("utf-8"):
                raise ValueError(f"Outdated public reference input: {name}")
        else:
            write_text(output, root, text)
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the offline-generated inputs")
    options = parser.parse_args()
    print(f"Verified public reference entries: {build_links(ROOT, check=options.check)}")
