"""Inventory every registered upstream and retained original without fetching code."""
from collections import Counter, defaultdict
from datetime import date
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build import project_url
from scripts.verify_catalog import original_record_views


def inventory(root, reviewed_at):
    path = root / 'data/catalog.json'
    if path.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('Catalog exceeds inventory limit')
    raw = path.read_bytes()
    catalog = json.loads(raw)
    originals, _ = original_record_views(catalog['items'], catalog['aliases'])
    grouped, canonical = defaultdict(list), Counter()
    for entry in originals.values():
        grouped[project_url(entry['sourceUrl'])].append(entry)
    for entry in catalog['items']:
        canonical[project_url(entry['sourceUrl'])] += 1
    sources, github_index, web_index = [], 0, 0
    for position, source in enumerate(catalog['sources']):
        key = project_url(source['sourceUrl'])
        entries = grouped[key]
        github = key.startswith('https://github.com/')
        if key == 'https://motion-lab.jtech-co.workers.dev/':
            lane = 'own'
        elif github:
            lane = 'github_a' if github_index % 2 == 0 else 'github_b'
            github_index += 1
        else:
            lane = 'web_a' if web_index % 2 == 0 else 'web_b'
            web_index += 1
        pins = {source.get('commit')}
        for entry in entries:
            pins.update((entry.get('upstreamCommit'), entry.get('sourceCommit'),
                         entry.get('evidence', {}).get('sourceCommit'),
                         entry.get('sourceReview', {}).get('revision')))
            pins.update(re.findall(r'/(?:blob|raw|tree)/([a-fA-F0-9]{40})(?:/|$)', entry['sourceUrl']))
        paths = {entry.get('codePath') or entry.get('collectionEvidence', {}).get('original', {}).get('path') for entry in entries}
        sources.append({'index': position, 'sourceId': source['id'],
                        'title': source.get('title', source.get('name', '')), 'url': key,
                        'github': github, 'lane': lane, 'sourceMetadata': source,
                        'originalRecords': len(entries), 'canonicalRecords': canonical[key],
                        'kinds': dict(Counter(entry['kind'] for entry in entries)),
                        'domains': dict(Counter(entry.get('analysis', {}).get('domain') for entry in entries)),
                        'recordIds': [entry['id'] for entry in entries],
                        'existingSourceUrls': sorted({entry['sourceUrl'] for entry in entries}),
                        'baselinePins': sorted(pin for pin in pins if isinstance(pin, str) and pin),
                        'localSourcePaths': sorted(path for path in paths if isinstance(path, str) and path)})
    assert len(sources) == len({source['sourceId'] for source in sources})
    assert set(grouped) == {source['url'] for source in sources}
    assert sum(source['originalRecords'] for source in sources) == len(originals)
    return {'version': 1, 'reviewedAt': reviewed_at,
            'baselineCatalogSha256': hashlib.sha256(raw).hexdigest(),
            'baselineTotal': len(catalog['items']), 'originalIdentities': len(originals),
            'registeredSources': len(sources), 'lanes': dict(Counter(source['lane'] for source in sources)),
            'sources': sources}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True, type=lambda value: date.fromisoformat(value).isoformat())
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = inventory(ROOT, args.date)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({key: result[key] for key in ('registeredSources', 'originalIdentities', 'lanes')}))


if __name__ == '__main__':
    main()
