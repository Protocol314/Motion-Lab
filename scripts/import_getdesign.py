"""Snapshot the licensed getdesign.md GitHub release and build records offline.

Use --fetch to obtain the one pinned GitHub archive, then --check to reproduce
the catalog input from the retained documents and receipts without networking.
"""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import re
import stat
import sys
import unicodedata
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.package import checked_path  # noqa: E402
from scripts.readme_assets import write_text  # noqa: E402

REPOSITORY = "https://github.com/VoltAgent/awesome-design-md"
REVISION = "fcc70284932276d085f01ef9f83edde90b1258cb"
ARCHIVE_URL = f"https://codeload.github.com/VoltAgent/awesome-design-md/zip/{REVISION}"
ARCHIVE_SHA = "a52e47110e51ba50c11ae7fa27e9fb511ff1156e7139d064b730c53be5e4aca8"
LICENSE_SHA = "6d4bdc9a9cf30e7beb593475fdcdbf29f981ea6bd7923f202866145409f87b44"
README_SHA = "ba50d84d7cfb4b607958e75549eec2cc0db8ef27bd6ce768de1a64c2d51d7e85"
UPSTREAM = Path("data/upstream/expansion12-getdesign")
CLASSIFICATION_REVIEW = UPSTREAM / "classification-review.json"
OUTPUT = Path("data/getdesign-items.json")
DATE = "2026-11-21"
COUNT = 84
MAX_ARCHIVE = 2 * 1024 * 1024
MAX_FILE = 64 * 1024
NEAR_DUPLICATE = .94
SLUG = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*\Z")
CONTROLS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
EMBEDDED_MEDIA = re.compile(r"(?:data:(?:image|font|video|audio|application/)[^\s<>]{0,80};base64,|<(?:img|svg|video|audio|iframe)\b|!\[[^\]\n]*\]\s*(?:\(|\[))", re.I)
SECRET_PATTERN = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})\b")
LICENSE_MARKER = re.compile(r"(?:SPDX-License-Identifier:|^\s*(?:copyright|licen[cs]ed under)\b|https?://creativecommons\.org/licenses/)", re.I | re.M)
LIMITATION = "Static DESIGN.md document shown as plain text. Motion Lab does not render its Markdown, execute snippets, or load linked assets."
RIGHTS = "The MIT notice applies to the published analysis text. It does not license the analyzed brands, logos, fonts, images, or websites."


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("The pinned archive URL redirected")


def digest(body):
    return sha256(body).hexdigest()


def read_regular(path, root, limit=MAX_FILE):
    info = checked_path(path, root)
    if not stat.S_ISREG(info.st_mode) or not 1 <= info.st_size <= limit:
        raise ValueError(f"Invalid bounded file: {path.name}")
    with path.open("rb") as file:
        body = file.read(limit + 1)
    if len(body) > limit:
        raise ValueError(f"File exceeds byte bound: {path.name}")
    return body


def save_snapshot(path, body, root):
    existing = checked_path(path, root, missing=True)
    if existing is not None:
        if read_regular(path, root) != body:
            raise ValueError(f"Conflicting snapshot bytes: {path.name}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    checked_path(path.parent, root)
    with path.open("xb") as file:
        file.write(body)


def archive_members(payload):
    if len(payload) > MAX_ARCHIVE or digest(payload) != ARCHIVE_SHA:
        raise ValueError("Pinned getdesign.md archive size or SHA-256 differs")
    prefix = f"awesome-design-md-{REVISION}/"
    documents = {}
    with ZipFile(BytesIO(payload)) as archive:
        members = archive.infolist()
        if len(members) > 350 or len({info.filename for info in members}) != len(members):
            raise ValueError("Unexpected archive directory")
        by_name = {info.filename: info for info in members}

        def body_for(name):
            info = by_name[name]
            unix_mode = info.external_attr >> 16
            if (not 1 <= info.file_size <= MAX_FILE or info.is_dir()
                    or (unix_mode and not stat.S_ISREG(unix_mode))):
                raise ValueError("Archive member exceeds the file bound or is not a regular file")
            with archive.open(info) as stream:
                body = stream.read(MAX_FILE + 1)
            if len(body) != info.file_size:
                raise ValueError("Archive member size mismatch")
            return body

        for name in by_name:
            match = re.fullmatch(re.escape(prefix) + r"design-md/([^/]+)/DESIGN\.md", name)
            if match:
                slug = match[1]
                if not SLUG.fullmatch(slug) or len(slug) > 80:
                    raise ValueError("Unsupported source slug")
                documents[slug] = body_for(name)
        license_body = body_for(prefix + "LICENSE")
        readme = body_for(prefix + "README.md")
    if len(documents) != COUNT or digest(license_body) != LICENSE_SHA or digest(readme) != README_SHA:
        raise ValueError("Archive inventory or attribution bytes differ from the pinned review")
    return license_body, readme.decode("utf-8"), documents


def parse_names(readme):
    # The pinned root README is useful for brand spelling and source industries.
    # Keep only the factual labels in the receipt, not the promotional copy.
    current = ""
    names = {}
    for line in readme.splitlines():
        if line.startswith("### "):
            current = line[4:].strip()
        match = re.match(r"^- \[\*\*([^*]+)\*\*\]\(https://getdesign\.md/([a-z0-9.-]+)/design-md\)", line)
        if match:
            names[match[2]] = (match[1], current)
    # Slack has an independent DESIGN.md in this revision but no root index link.
    names["slack"] = ("Slack", "Productivity & SaaS")
    return names


def review_text(body):
    text = body.decode("utf-8")
    if CONTROLS.search(text) or EMBEDDED_MEDIA.search(text) or SECRET_PATTERN.search(text) or LICENSE_MARKER.search(text):
        raise ValueError("Source needs a separate rights or safety review before publication")
    return text


def shingle_set(text):
    words = re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())
    return {" ".join(group) for group in zip(words, words[1:], words[2:], words[3:], words[4:])}


def strict_bounded_text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 100 and not CONTROLS.search(value)


def fetch_snapshot(root):
    opener = build_opener(NoRedirect())
    request = Request(ARCHIVE_URL, headers={"User-Agent": "Motion-Lab-Getdesign-Import/1.0"})
    with opener.open(request, timeout=30) as response:
        payload = response.read(MAX_ARCHIVE + 1)
    license_body, readme, documents = archive_members(payload)
    names = parse_names(readme)
    if set(names) != set(documents) or not all(all(map(strict_bounded_text, pair)) for pair in names.values()):
        raise ValueError("Description index and DESIGN.md file set differ")
    rows = []
    for slug, body in sorted(documents.items()):
        review_text(body)
        title, industry = names[slug]
        rows.append({"slug": slug, "title": title, "industry": industry, "bytes": len(body), "sha256": digest(body)})
    manifest = {"repository": REPOSITORY, "revision": REVISION, "archiveUrl": ARCHIVE_URL,
                "archiveSha256": ARCHIVE_SHA, "noticeSha256": LICENSE_SHA, "reviewDate": DATE, "documents": rows}
    directory = root / UPSTREAM
    for slug, body in sorted(documents.items()):
        save_snapshot(directory / "design-md" / slug / "DESIGN.md", body, root)
    save_snapshot(directory / "LICENSE", license_body, root)
    write_text(directory / "snapshot.json", root, json_text(manifest))


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def load_snapshot(root):
    directory = root / UPSTREAM
    manifest = json.loads(read_regular(directory / "snapshot.json", root))
    if (manifest.get("repository") != REPOSITORY or manifest.get("revision") != REVISION
            or manifest.get("archiveUrl") != ARCHIVE_URL or manifest.get("archiveSha256") != ARCHIVE_SHA
            or manifest.get("noticeSha256") != LICENSE_SHA or manifest.get("reviewDate") != DATE
            or len(manifest.get("documents", [])) != COUNT):
        raise ValueError("Invalid getdesign.md snapshot inventory")
    notice = read_regular(directory / "LICENSE", root)
    if digest(notice) != LICENSE_SHA:
        raise ValueError("MIT notice differs from its source digest")
    documents = {}
    for row in manifest["documents"]:
        slug = row["slug"]
        if not SLUG.fullmatch(slug) or slug in documents or not all(map(strict_bounded_text, (row["title"], row["industry"]))):
            raise ValueError("Invalid document metadata")
        path = UPSTREAM / "design-md" / slug / "DESIGN.md"
        body = read_regular(root / path, root)
        if row["bytes"] != len(body) or row["sha256"] != digest(body):
            raise ValueError(f"Snapshot source bytes no longer match the receipt: {slug}")
        documents[slug] = (row, path, review_text(body))
    return notice.decode("utf-8"), documents


def load_classification_review(root, documents):
    review = json.loads(read_regular(root / CLASSIFICATION_REVIEW, root))
    if set(review) != {"revision", "subjects", "featureLines"} or review["revision"] != REVISION:
        raise ValueError("Classification review must identify the current pinned revision")
    subjects = {}
    for group in review["subjects"]:
        if set(group) != {"labelEN", "labelKO", "documents"} or not all(
            map(strict_bounded_text, (group["labelEN"], group["labelKO"]))
        ):
            raise ValueError("Invalid reviewed document subject")
        for slug in group["documents"]:
            if slug in subjects:
                raise ValueError(f"Repeated document in the classification review: {slug}")
            subjects[slug] = (group["labelEN"], group["labelKO"])
    if subjects.keys() != documents.keys():
        raise ValueError("The classification review must cover every original document")
    evidence = review["featureLines"]
    for slug, features in evidence.items():
        if slug not in documents or not features or set(features) - {"grid", "motion-guidelines"}:
            raise ValueError(f"Unexpected document feature evidence: {slug}")
        lines = documents[slug][2].splitlines()
        if any(type(line) is not int or not 1 <= line <= len(lines) or not lines[line - 1].strip()
               for line in features.values()):
            raise ValueError(f"Invalid document feature line: {slug}")
    return subjects, evidence


def classify(source, features):
    headings = set()
    for match in re.finditer(r"^#{2,3}[ \t]+(?:\d+\.[ \t]+)?([^\r\n]+)", source, re.M):
        headings.add(match[1].casefold().strip())
    labels = {
        "color-tokens": ("colors", "color palette", "color system"),
        "typography": ("typography", "font famil"),
        "layout": ("layout", "spacing"),
        "components": ("components", "component styl"),
        "elevation": ("elevation", "depth"),
        "shapes": ("shapes", "geometry", "corner radius", "border radius", "radii"),
        "responsive-design": ("responsive",),
    }
    topics = [label for label, terms in labels.items() if any(term in header for term in terms for header in headings)]
    _, _, frontmatter = source.partition("---\n")
    frontmatter, boundary, _ = frontmatter.partition("\n---\n")
    if "shapes" not in topics and source.startswith("---\n") and boundary and re.search(r"^rounded:", frontmatter, re.M):
        topics.append("shapes")
    if "motion-guidelines" in features:
        topics.append("motion-guidelines")
    return topics


def make_item(row, path, source, notice, subject, features):
    slug, name = row["slug"], row["title"]
    label_en, label_ko = subject
    topics = classify(source, features)
    visible_topics = {"color-tokens": "color tokens", "typography": "typography", "layout": "layout and spacing",
                      "components": "components", "elevation": "elevation", "shapes": "shapes",
                      "responsive-design": "responsive rules", "motion-guidelines": "motion guidance"}
    ko_topics = {"color-tokens": "색상 토큰", "typography": "타이포그래피", "layout": "레이아웃 및 간격",
                 "components": "컴포넌트", "elevation": "깊이 표현", "shapes": "형상",
                 "responsive-design": "반응형 규칙", "motion-guidelines": "모션 지침"}
    topic_summary = ", ".join(visible_topics[key] for key in topics)
    description = f"VoltAgent's independent DESIGN.md analysis of {name} ({label_en}), covering {topic_summary}."
    base_url = f"{REPOSITORY}/blob/{REVISION}"
    components = [component for topic, component in (("color-tokens", "color"), ("typography", "text"),
                                                      ("shapes", "shape")) if topic in topics]
    if "grid" in features:
        components.append("grid")
    signals = [f"pinned-design-md:{slug}", *[f"document-topic:{topic}" for topic in topics]]
    signals.extend(f"document-feature:{feature}:line-{line}" for feature, line in sorted(features.items()))
    return {
        "id": "getdesign-" + slug.replace(".", "-") + "-design-md", "title": f"{name} - DESIGN.md",
        "description": description, "category": "design-system", "domain": "design", "kind": "code",
        "language": "markdown", "tags": ["getdesign.md", "VoltAgent", "DESIGN.md", "design-system", label_en, *topics],
        "colors": [], "sourceUrl": f"{base_url}/design-md/{slug}/DESIGN.md", "sourceName": "getdesign.md / VoltAgent",
        "license": "MIT", "licenseUrl": f"{base_url}/LICENSE", "licenseText": notice,
        "verifiedAt": DATE, "verification": "source-and-license-reviewed", "access": "public",
        "preview": {"type": "reference", "variant": "design-document"}, "code": source,
        "collectionEvidence": {"version": 1, "original": {"path": path.as_posix(), "sha256": row["sha256"]},
                               "notice": {"path": (UPSTREAM / "LICENSE").as_posix(), "sha256": LICENSE_SHA},
                               "storedSha256": row["sha256"]},
        "sourceReview": {
            "version": 1, "sourceSha256": row["sha256"], "revision": REVISION,
            "sourceRange": {"startLine": 1, "endLine": len(source.splitlines())},
            "classification": {"domain": "design", "assetType": "design-system", "effects": [], "components": components,
                               "useCases": ["design-kit", "reference"], "techniques": ["static-design"]},
            "evidence": {"basis": "reviewed-source", "confidence": "high", "summaryEN": description,
                         "summaryKO": f"VoltAgent가 {name}({label_ko})의 공개 디자인을 독립 분석한 DESIGN.md입니다. 문서에 {', '.join(ko_topics[key] for key in topics)} 항목이 있습니다.",
                         "signals": signals},
            "dependencies": [], "limitations": [RIGHTS],
            "preview": {"mode": "document", "limitations": [LIMITATION]},
        },
    }


def build_snapshot(root, *, check=False):
    notice, documents = load_snapshot(root)
    subjects, evidence = load_classification_review(root, documents)
    items, fingerprints, shingles = [], {}, {}
    excluded = []
    for slug, (row, path, source) in sorted(documents.items()):
        normalized_sha = digest(" ".join(unicodedata.normalize("NFKC", source).casefold().split()).encode("utf-8"))
        if normalized_sha in fingerprints:
            excluded.append({"slug": slug, "sameAs": fingerprints[normalized_sha], "reason": "normalized duplicate"})
            continue
        fingerprints[normalized_sha] = slug
        shingles[slug] = shingle_set(source)
        items.append(make_item(row, path, source, notice, subjects[slug], evidence.get(slug, {})))
    maximum = 0.0
    closest = []
    for (left, left_set), (right, right_set) in combinations(shingles.items(), 2):
        overlap = len(left_set & right_set)
        similarity = overlap / max(1, len(left_set) + len(right_set) - overlap)
        if similarity > maximum:
            maximum, closest = similarity, [left, right]
        if similarity >= NEAR_DUPLICATE:
            raise ValueError(f"Review near-duplicate source documents before adding them: {left} and {right}")
    audit = {"reviewedAt": DATE, "websiteCatalogListed": 550, "publicGitHubDocuments": len(documents),
             "storedDesignDocuments": len(items), "excluded": excluded, "revision": REVISION,
             "documentTopicCounts": dict(sorted(Counter(topic for item in items for topic in item["tags"][5:]).items())),
             "documentSubjectCounts": dict(sorted(Counter(item["tags"][4] for item in items).items())),
             "documentComponentCounts": dict(sorted(Counter(
                 component for item in items for component in item["sourceReview"]["classification"]["components"]
             ).items())),
             "classificationEvidence": CLASSIFICATION_REVIEW.as_posix(),
             "baselineOverlapReview": {"catalogItems": 13494,
                                       "catalogSha256": "3e36220717e5b55401b20ea76c62cab442e5269eb9b7089ba75665e1cb2615ae",
                                       "method": "Compared original hashes against existing canonical items, variants and repaired originals, and reviewed normalized title and source URL matches.",
                                       "exactMatches": 0, "markdownDocuments": 0, "sameSourceUrls": 0},
             "sourceTextScreening": "All accepted bodies passed UTF-8 decoding and checks for control characters, embedded media markup or data URIs, private key and token-like patterns, and separate license markers. Links remain inert text.",
             "deduplication": {"comparedPairs": len(shingles) * (len(shingles) - 1) // 2,
                               "method": "Normalized exact-text SHA-256 and five-word shingle Jaccard similarity.",
                               "closestPair": closest, "maximumSimilarity": round(maximum, 4), "nearDuplicateThreshold": NEAR_DUPLICATE},
             "rightsScope": {"terms": "https://getdesign.md/terms", "license": f"{REPOSITORY}/blob/{REVISION}/LICENSE",
                             "included": "MIT-licensed DESIGN.md documents in the pinned official repository, with complete notice.",
                             "excluded": "Web-only catalog and paid assets, source websites, screenshots, video, logos, fonts, and downloads referenced in documents."}}
    for path, value in ((root / OUTPUT, items), (root / UPSTREAM / "review.json", audit)):
        content = json_text(value)
        if check:
            if read_regular(path, root, limit=8 * 1024 * 1024) != content.encode("utf-8"):
                raise ValueError(f"Generated file does not match reviewed snapshot: {path.name}")
        else:
            write_text(path, root, content)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fetch", action="store_true", help="Snapshot the single verified GitHub archive")
    mode.add_argument("--check", action="store_true", help="Verify reproducible offline output")
    args = parser.parse_args()
    if args.fetch:
        fetch_snapshot(ROOT)
    print(json_text(build_snapshot(ROOT, check=args.check)), end="")


if __name__ == "__main__":
    main()
