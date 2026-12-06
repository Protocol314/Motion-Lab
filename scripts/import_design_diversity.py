"""Regenerate Design Diversity link references from the pinned public index."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.reference_review import source_sha256, validate_review  # noqa: E402
from motionlab.validation import bounded_int, text_value  # noqa: E402
from scripts.import_getdesign import SLUG, json_text, read_regular  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

REVISION = "4435fb31c22be72eaa52463ede159aef1c18125e"
REPOSITORY = "https://github.com/epoko77-ai/design-diversity"
CATALOG_URL = f"https://raw.githubusercontent.com/epoko77-ai/design-diversity/{REVISION}/catalog.json"
GALLERY = "https://design-diversity.vercel.app"
UPSTREAM = Path("data/upstream/design-diversity")
CATALOG = UPSTREAM / "catalog.json"
CATALOG_SHA = "4ca71f6b4b58457621403b1cbcf22eb1b7077b425a0d8d7b56167be7f3e9a71a"
LICENSE_SHA = "b1615b13728ff38948fb8bd7ee3271a5684317da26c1af0d1f4de9a349a5defb"
DATE = "2026-11-30"
MAX_BYTES = 1024 * 1024
PACK_COUNTS = {"ppt": 60, "web": 30, "deck": 10}
PAGE_COUNTS = {"ppt": 1203, "web": 90, "deck": 187}
AXES = {"color": "색상", "type": "타이포그래피", "layout": "레이아웃", "space": "여백", "motion": "모션"}
FORMATS = {
    "ppt": ("PowerPoint", "PowerPoint 발표 디자인", "PowerPoint slide design", "PPT", "슬라이드"),
    "web": ("웹 디자인", "반응형 웹 디자인", "Responsive website design", "website-design", "뷰포트"),
    "deck": ("HTML 발표", "인터랙티브 HTML 발표", "Interactive HTML presentation", "html-presentation", "슬라이드"),
}
DECK_CLASSIFICATIONS = {
    "deck-acetate-overlay": ("transition", ["slide"], ["layer"]),
    "deck-code-stepper": ("transition", ["slide"], ["text"]),
    "deck-exploded-launch": ("animation", ["slide"], ["shape"]),
    "deck-explorable-lab": ("interaction", [], []),
    "deck-flap-board": ("typography", ["flip", "text"], ["text"]),
    "deck-kinetic-manifesto": ("typography", ["text"], ["text"]),
    "deck-observatory-timeline": ("interaction", [], []),
    "deck-proof-compare": ("interaction", ["mask"], ["mask"]),
    "deck-scrolly-brief": ("interaction", ["slide"], ["layer"]),
    "deck-zoom-atlas": ("transition", ["scale"], []),
}
LIMITATION = "The original presentation or website and its visual references are available in the source gallery."


def pack_reference(pack, artifact, license_text):
    slug = text_value(pack["slug"], "pack slug", 100, allow_empty=False)
    track = pack["track"]
    if track not in FORMATS or not SLUG.fullmatch(slug) or not slug.startswith(track + "-"):
        raise ValueError(f"Invalid Design Diversity track or slug: {slug}")
    title = text_value(pack["display_name"], "pack name", 150, allow_empty=False)
    summary = text_value(pack["summary"], "pack summary", 1200, allow_empty=False)
    family = text_value(pack["family"], "design family", 100, allow_empty=False)
    axes = pack["axes"]
    if pack["status"] != "pass" or set(axes) != set(AXES):
        raise ValueError(f"Unexpected pack status or design axes: {slug}")
    axes = {key: text_value(axes[key], f"{key} axis", 100, allow_empty=False) for key in AXES}
    pages = pack["pages"]
    if not isinstance(pages, list) or not 1 <= len(pages) <= 64:
        raise ValueError(f"Invalid page list: {slug}")
    is_web = track == "web"
    count = len(pages)
    if not is_web and bounded_int(pack["slide_count"], "slide count", 1, 64) != count:
        raise ValueError(f"Slide count differs from the ordered page list: {slug}")
    if is_web and ("slide_count" in pack or [page["id"] for page in pages] != ["desktop", "mobile", "tablet"]):
        raise ValueError(f"Unexpected viewport groups: {slug}")
    labels = [text_value(page["label"], "page label", 100, allow_empty=False) for page in pages]
    format_name, format_ko, format_en, format_tag, page_type_ko = FORMATS[track]
    extent_ko = f"{count}개 {page_type_ko}" if is_web else f"{count}장"
    extent_en = f"{count} viewport groups" if is_web else f"{count} slides"
    order = " · ".join(labels if track != "ppt" else (f"{number:02d} {label}" for number, label in enumerate(labels, 1)))
    axes_ko = " · ".join(f"{name} {axes[key]}" for key, name in AXES.items())
    summary_ko = f"{format_ko} {extent_ko}. {summary}"
    summary_en = f"{format_en} with {extent_en}. Style family {family}. Motion style {axes['motion']}."
    tags = ["design-diversity", format_tag, family, *axes.values()]
    tags.extend(["웹 디자인", "responsive"] if is_web else ["presentation", "슬라이드", "발표 디자인"])
    if track == "deck":
        tags.extend(["motion graphics", "모션그래픽", "인터랙티브 발표"])

    item = {
        "id": f"ref-design-diversity-{slug}", "title": f"{title} · {format_name}",
        "description": f"{summary_ko}\n\n{page_type_ko} 순서 · {order}.\n\n{axes_ko}.\n\n{summary_en}",
        "category": "reference", "tags": list(dict.fromkeys(tags)),
        "sourceUrl": f"{GALLERY}/pack/{slug}/", "sourceName": "Design Diversity",
        "license": "reference-only", "licenseUrl": f"{REPOSITORY}/blob/{REVISION}/LICENSE", "licenseText": license_text,
        "verifiedAt": DATE, "verification": "pinned-public-pack-index-reviewed",
        "kind": "reference", "preview": {"type": "reference", "variant": "link-only"},
        "code": None, "colors": [], "language": "link", "access": "public",
    }
    asset_type, effects, components = (DECK_CLASSIFICATIONS[slug] if track == "deck"
                                        else ("design-system", [], []))
    review = {
        "id": item["id"], "sourceSha256": source_sha256(item),
        "targetDomain": "mixed" if track == "deck" else "design", "resourceType": "example", "assetType": asset_type,
        "effects": effects, "components": components, "useCases": ["reference"],
        "evidence": {
            "basis": "reviewed-source", "confidence": "high", "status": "source-reviewed",
            "summaryKO": summary_ko, "summaryEN": summary_en,
            "signals": [f"source-track:{track}", f"source-motion:{axes['motion']}",
                        f"source-{'viewports' if is_web else 'slides'}:{count}"],
            "artifacts": [artifact],
        },
        "preview": {"mode": "link-only", "limitations": [LIMITATION]},
    }
    return item, review, count


def build_references(root, *, check=False):
    body = read_regular(root / CATALOG, root, limit=MAX_BYTES)
    notice = read_regular(root / UPSTREAM / "LICENSE", root)
    if sha256(body).hexdigest() != CATALOG_SHA or sha256(notice).hexdigest() != LICENSE_SHA:
        raise ValueError("Design Diversity catalog or license differs from the pinned snapshot")
    catalog = json.loads(body)
    if (catalog["version"] != 2 or catalog["updated"] != "2026-11-29"
            or catalog["schema"] != "design-pack-schema v2"
            or len(catalog["packs"]) != sum(PACK_COUNTS.values())):
        raise ValueError("Unexpected Design Diversity catalog schema or pack count")
    artifact = {"path": CATALOG.as_posix(), "sha256": CATALOG_SHA, "sourceUrl": CATALOG_URL}
    license_text = notice.decode("utf-8").strip()
    items, reviews, seen = [], [], set()
    pack_counts, page_counts, artifact_cache = Counter(), Counter(), {}
    for pack in sorted(catalog["packs"], key=lambda row: row["slug"]):
        item, review, count = pack_reference(pack, artifact, license_text)
        if item["id"] in seen:
            raise ValueError(f"Duplicate Design Diversity pack: {item['id']}")
        seen.add(item["id"])
        validate_review(review, item=item, root=root, artifact_cache=artifact_cache)
        items.append(item)
        reviews.append(review)
        pack_counts[pack["track"]] += 1
        page_counts[pack["track"]] += count
    if pack_counts != PACK_COUNTS or page_counts != PAGE_COUNTS:
        raise ValueError("Design Diversity pack or page totals differ from the reviewed index")

    for name, payload in (("design-diversity-reference-items.json", items),
                          ("reference-review-design-diversity.json", {"version": 1, "reviews": reviews})):
        output = root / "data" / name
        text = json_text(payload)
        if check:
            if read_regular(output, root, limit=MAX_BYTES) != text.encode("utf-8"):
                raise ValueError(f"Outdated Design Diversity input: {name}")
        else:
            write_text(output, root, text)
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify existing inputs without rewriting them")
    options = parser.parse_args()
    print(f"Design Diversity pack references: {build_references(ROOT, check=options.check)}")
