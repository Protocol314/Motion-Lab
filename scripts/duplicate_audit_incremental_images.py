"""Bounded new-image comparison against retained originals; never compare old pairs again."""
from collections import Counter
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import stat
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.package import checked_path
from scripts.verify_catalog import original_record_views
from scripts.duplicate_audit_image import (decode_image, image_features, image_structure,
    near_image, compare_image_structure, structure_orientations)
from motionlab.validation import validate_id


def file_bytes(path, root):
    info=checked_path(path,root)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>4*1024*1024:
        raise ValueError('Image audit requires a bounded ordinary file')
    return path.read_bytes()


def cached_features(entries):
    """Reject malformed caches before their arrays can amplify comparison work."""
    if not isinstance(entries, list) or len(entries) > 3000:
        raise ValueError('Feature cache entry limit')
    result = {}
    sizes = {'quantiles': 15, 'grayQuantiles': 5, 'spectrum': 7, 'mean': 3}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError('Invalid feature cache record')
        identifier = validate_id(entry.get('id'))
        digest = entry.get('canonicalSha256')
        feature = entry.get('features')
        if (identifier in result or not isinstance(digest, str)
                or not re.fullmatch(r'[a-f0-9]{64}', digest)
                or not isinstance(feature, dict)
                or set(feature) != {'hashes', 'edge', *sizes}):
            raise ValueError('Invalid feature cache identity or fields')
        hashes = feature['hashes']
        if (not isinstance(hashes, list) or len(hashes) != 8
                or any(type(value) is not int or not 0 <= value < 2 ** 64 for value in hashes)):
            raise ValueError('Invalid feature cache hash bounds')
        for name, size in sizes.items():
            values = feature[name]
            if (not isinstance(values, list) or len(values) != size
                    or any(type(value) not in (int, float) or not math.isfinite(value)
                           or not -1 <= value <= 1 for value in values)):
                raise ValueError('Invalid feature cache array bounds')
        if (type(feature['edge']) not in (int, float) or not math.isfinite(feature['edge'])
                or not 0 <= feature['edge'] <= 2):
            raise ValueError('Invalid feature cache edge bounds')
        result[identifier] = entry
    return result


def audit(root, candidates, cache=None):
    path=root/'data/catalog.json'
    if path.stat().st_size>256*1024*1024:raise ValueError('Catalogue limit')
    raw=path.read_bytes();catalog=json.loads(raw)
    originals,_=original_record_views(catalog['items'],catalog['aliases'])
    baseline=[entry for entry in originals.values() if entry['kind']=='image']
    if len(baseline)>3000 or not isinstance(candidates,list) or not 1<=len(candidates)<=500:
        raise ValueError('Incremental image bounds')
    if len({entry['record']['id'] for entry in candidates})!=len(candidates):
        raise ValueError('Repeated candidate image identity')
    cached=cached_features(cache if cache is not None else [])
    old=[];new=[];structures={};hashes={};checks=[]
    for item in baseline:
        descriptor=item['image'];body=file_bytes(root/'dist'/descriptor['path'],root)
        digest=hashlib.sha256(body).hexdigest()
        if digest!=descriptor['sha256']:raise ValueError('Baseline image digest changed')
        previous=cached.get(item['id'])
        feature=previous['features'] if previous and previous['canonicalSha256']==digest else image_features(decode_image(body))
        old.append((item['id'],feature,root/'dist'/descriptor['path']))
        hashes.setdefault(digest,[]).append(item['id'])
    for candidate in candidates:
        item=candidate['record'];validate_id(item['id'])
        body=file_bytes(root/candidate['workImagePath'],root)
        digest=hashlib.sha256(body).hexdigest()
        if digest!=item['image']['sha256']:raise ValueError('Candidate image digest changed')
        decoded=decode_image(body);feature=image_features(decoded);structure=image_structure(decoded)
        new.append((item['id'],feature,structure,digest))
        checks.append({'id':item['id'],'sha256':digest,'sourceSha256':item['image']['sourceSha256'],
            'width':decoded.width,'height':decoded.height,'features':feature,
            'exactStoredMatches':hashes.get(digest,[]),'positionStructure':{'spatialStd':structure['spatialStd'],
                'normalizedLuminanceSha256':structure['normalizedLuminanceSha256']}})
    pairs=[];coarse=Counter();old_compared=0;new_compared=0
    for identifier,feature,structure,digest in new:
        orientations=structure_orientations(structure)
        for previous,other,path in old:
            old_compared+=1
            reason=near_image(feature,other)
            hamming=min((left^right).bit_count() for left in feature['hashes'] for right in other['hashes'])
            if not reason and hamming>8:continue
            reason=reason or 'color-independent-D4-hash'
            coarse[reason]+=1
            if previous not in structures:structures[previous]=image_structure(decode_image(file_bytes(path,root)))
            comparison=compare_image_structure(structure,structures[previous],orientations=orientations)
            pairs.append({'ids':[identifier,previous],'scope':'new-to-existing','coarseReason':reason,
                          'hamming':hamming,**comparison})
    for index,(identifier,feature,structure,digest) in enumerate(new):
        orientations=structure_orientations(structure)
        for other,other_feature,other_structure,other_digest in new[index+1:]:
            new_compared+=1
            comparison=compare_image_structure(structure,other_structure,orientations=orientations)
            pairs.append({'ids':[identifier,other],'scope':'new-to-new','exactBytes':digest==other_digest,
                          'coarseReason':near_image(feature,other_feature),**comparison})
    return {'version':1,'catalogSha256':hashlib.sha256(raw).hexdigest(),'sourceExecution':False,'browserRendering':False,
            'coverage':{'baselineImages':len(baseline),'newImages':len(new),'oldToOldComparisons':0,
                        'newToExistingPairs':old_compared,'newToNewPairs':new_compared,
                        'baselineFileHashesVerified':len(old),'structurePairs':len(pairs),'coarseReasons':dict(coarse)},
            'method':'Reuse only SHA-bound feature data. Check all new-to-existing coarse/colour-independent D4 hashes, then normalized positional correlation over D4 orientations and periodic shifts. Inspect every new-to-new structural pair. No automatic deletion/admission.',
            'limitations':['Noise, crop, scale or changed material grain can evade positional equivalence. Source-declared families and manual quality review remain required.',
                           'A coarse colour/texture alert alone is not a duplicate. Low-information colour maps need separate quality review.'],
            'items':checks,'pairs':pairs,'confirmedPairs':[entry for entry in pairs if entry['confirmed']]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidates',type=Path,required=True)
    parser.add_argument('--baseline-features',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.candidates.stat().st_size>16*1024*1024:raise ValueError('Candidate manifest limit')
    candidates=json.loads(args.candidates.read_text(encoding='utf-8'))
    cached=[]
    if args.baseline_features:
        if args.baseline_features.stat().st_size>16*1024*1024:raise ValueError('Feature archive limit')
        with gzip.open(args.baseline_features,'rt',encoding='utf-8') as stream:
            text=stream.read(64*1024*1024+1)
        if len(text)>64*1024*1024:raise ValueError('Expanded feature archive limit')
        cached=json.loads(text)['baseAudit']['items']
    result=audit(ROOT,candidates,cached)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('w',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps({'coverage':result['coverage'],'confirmedPairs':len(result['confirmedPairs'])}))


if __name__=='__main__':main()
