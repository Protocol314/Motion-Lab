"""Rebuild reviewed discovery records from pinned, bounded offline evidence.

Original code is data. This module never imports, evaluates or runs it.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.source_review import validate_source_review  # noqa: E402
from scripts.build import validate_discovery_item, write_json  # noqa: E402
from scripts.expansion import verify_collection_evidence  # noqa: E402
from scripts.package import checked_path  # noqa: E402

COLLECTIONS = {
    'discovery': ('expansion12-discovery', 'expansion12-discovery-items.json', 10_000),
    'lucian': ('expansion12-lucian-uxui', 'expansion12-lucian-items.json', 200),
    'whitespace': ('expansion12-whitespace', 'whitespace-source-items.json', 1),
    'lucian-updates': ('expansion12-lucian-updates', 'expansion12-lucian-update-items.json', 200),
    'lucian-icons': ('expansion12-lucian-icons', 'expansion12-lucian-icons-items.json', 211),
    'source-refresh': ('expansion12-source-refresh', 'expansion12-source-refresh-items.json', 10_000),
    'refresh-november': ('expansion12-refresh-november', 'refresh-november-items.json', 10_000),
    'refresh-december': ('expansion12-refresh-december', 'expansion12-refresh-december-items.json', 10_000),
    'ztd-charts': ('expansion12-ztd-charts', 'ztd-charts-items.json', 100),
}

PREVIEW_NOTICE = (
    "Independently authored Motion Lab concept illustration. Dedicated to the public domain "
    "under CC0 1.0 Universal. This dedication covers only this illustration, not the original "
    "source code, referenced work, input media or dependencies."
)
PREVIEW_LIMITATIONS = [
    "Independent concept illustration; original source code and dependencies are not executed.",
    "The illustration isolates the reviewed mechanism and does not reproduce the full original rendering.",
]


def digest(body):
    return hashlib.sha256(body).hexdigest()


def bounded_file(path, root=ROOT, maximum=16_777_216):
    path, root = Path(path), Path(root).resolve()
    checked_path(path, root)
    if not path.is_file() or not 1 <= path.stat().st_size <= maximum:
        raise ValueError("Discovery evidence must be a bounded regular file")
    with path.open('rb') as stream:
        body = stream.read(maximum + 1)
    if len(body) > maximum:
        raise ValueError("Discovery evidence exceeds its bound")
    return body


def svg_canvas(body, defs=''):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">'
            + ('<defs>' + defs + '</defs>' if defs else '')
            + '<rect width="320" height="200" fill="#071018"/>' + body + '</svg>')


def make_source_item(spec, *, root=ROOT):
    """Create a reviewed source record; exact upstream bytes stay authoritative.

    spec keys: id, title, sourceName, sourceUrl, license, licenseUrl,
    originalPath, noticePath, revision, language, classification,
    summaryKO, summaryEN, previewCode; optional startLine/endLine,
    dependencies, limitations, signals, tags, previewLanguage/previewDom,
    previewMode/previewLicense/previewNotice/previewAttribution.
    All source ranges are inclusive and retain original line endings.
    """
    root = Path(root).resolve()
    original = bounded_file(root / spec['originalPath'], root)
    notice = bounded_file(root / spec['noticePath'], root, 120_000)
    lines = original.decode('utf-8-sig').splitlines(keepends=True)
    # UTF-8 BOM is not silently removed from source ranges.
    if original.startswith(b'\xef\xbb\xbf'):
        lines = original.decode('utf-8').splitlines(keepends=True)
    start = spec.get('startLine', 1)
    end = spec.get('endLine', len(lines))
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
        raise ValueError("Invalid discovery source range")
    code = ''.join(lines[start - 1:end])
    classification = spec['classification']
    sha256 = digest(code.encode('utf-8'))
    preview = {
        'mode': spec.get('previewMode', 'illustration'), 'language': spec.get('previewLanguage', 'svg'),
        'code': spec['previewCode'], 'license': spec.get('previewLicense', 'CC0-1.0'),
        'notice': spec.get('previewNotice', PREVIEW_NOTICE),
        'attribution': spec.get('previewAttribution', 'Motion Lab'),
        'limitations': spec.get('previewLimitations', PREVIEW_LIMITATIONS),
    }
    if 'previewDom' in spec:
        preview['dom'] = spec['previewDom']
    item = {
        'id': spec['id'], 'title': spec['title'], 'category': classification['assetType'],
        'kind': 'code', 'domain': classification['domain'], 'language': spec['language'],
        'sourceName': spec['sourceName'], 'sourceUrl': spec['sourceUrl'],
        'license': spec['license'], 'licenseUrl': spec['licenseUrl'],
        'licenseText': notice.decode('utf-8-sig').strip() + spec.get('additionalNotice', ''),
        'access': 'public', 'verifiedAt': spec.get('verifiedAt', '2026-10-11'),
        'verification': 'source-and-license-reviewed',
        'description': spec['summaryKO'] + '\n\n' + spec['summaryEN'],
        'tags': list(dict.fromkeys(spec.get('tags', []) + classification['effects'] + classification['components'])),
        'colors': [], 'code': code, 'preview': {'type': 'reference', 'variant': 'reviewed-source-text'},
        'collectionEvidence': {'version': 1,
            'original': {'path': spec['originalPath'], 'sha256': digest(original)},
            'notice': {'path': spec['noticePath'], 'sha256': digest(notice)}, 'storedSha256': sha256},
        'sourceReview': {'version': 1, 'sourceSha256': sha256, 'revision': spec['revision'],
            'sourceRange': {'startLine': start, 'endLine': end}, 'classification': classification,
            'evidence': {'basis': 'reviewed-source', 'confidence': 'high',
                'summaryKO': spec['summaryKO'], 'summaryEN': spec['summaryEN'],
                'signals': list(dict.fromkeys(['pinned-source:' + spec['originalPath'],
                    f'exact-source-lines:{start}-{end}', *spec.get('signals', [])]))},
            'dependencies': spec.get('dependencies', []),
            'limitations': spec.get('limitations', ['Requires the original host and dependencies; stored as source text only.']),
            'preview': preview},
    }
    validate_discovery_item(item)
    validate_source_review(item, root=root)
    return item


def rebuild(root=ROOT, *, collection='discovery'):
    root = Path(root).resolve()
    if not isinstance(collection, str) or collection not in COLLECTIONS:
        raise ValueError("Unknown reviewed source collection")
    directory, output, maximum_records = COLLECTIONS[collection]
    manifest = root / 'data/upstream' / directory / 'accepted-manifest.json'
    specs = json.loads(bounded_file(manifest, root, 16_777_216))
    if not isinstance(specs, list) or len(specs) > maximum_records:
        raise ValueError("Invalid bounded discovery manifest")
    records = []
    identifiers = set()
    for entry in specs:
        if not isinstance(entry, dict) or bool(entry.get('sourceSpec')) == bool(entry.get('record')):
            raise ValueError("A discovery entry must provide one sourceSpec or record")
        if entry.get('sourceSpec'):
            record = make_source_item(entry['sourceSpec'], root=root)
        else:
            record = entry['record']
            validate_discovery_item(record)
            verify_collection_evidence(record, root)
            if record.get('sourceReview'):
                validate_source_review(record, root=root)
        if record['id'] in identifiers:
            raise ValueError("Duplicate discovery record identity")
        identifiers.add(record['id'])
        records.append(record)
    write_json(root / 'data' / output, records)
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--collection', choices=tuple(COLLECTIONS), default='discovery')
    options = parser.parse_args()
    print(json.dumps({'rebuilt': len(rebuild(options.root, collection=options.collection))}))
