"""Build reference studies from reviewed facts, without importing upstream programs."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from motionlab.analysis_schema import ASSET_TYPES, COMPONENTS, EFFECTS, USE_CASES
from motionlab.reference_review import source_sha256, validate_review
from motionlab.validation import validate_id
from scripts.build import MAX_GENERATED_CATALOG_BYTES, read_json, validate_item, write_json
from scripts.takayu_reviewed import diagram, validate_bindings

SOURCE='https://motion-reference.takayustudio.jp/'
SOURCE_NAME='TakayuStudio Motion Reference'
UPSTREAM=Path('data/upstream/takayu-reference')
NOTICE=('Motion Lab independently authored this explanatory geometric sketch and dedicates it to the public domain '
        'under CC0 1.0. The original reference retains its own rights.')
LIMITATIONS=[
    'Independent mechanism sketch, not original source, original artwork or frame-accurate playback.',
    'All 782 current source examples were played on the publisher website and compared with these independently authored sketches.',
    'Normalized illustrative timing and simple geometry replace the original composition, fonts, shading, sound and input handling.',
    'Examples in a study retain their separate contexts and state sequences; grouping is not a claim that every example is identical.',
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_playback_review(audit,records):
    playback=audit.get('playbackReview',{})
    rows=playback.get('reviews',[])
    expected={row['id'] for row in records}
    if (len(rows)!=len(expected) or {row.get('sourceId') for row in rows}!=expected
            or not playback.get('completed') or not playback.get('fullOriginalPlaybackVerified')):
        raise ValueError('Actual original playback must cover every source exactly once')
    for row in rows:
        if (row.get('verdict') not in {'pass','fix'} or not row.get('originalPlaybackVerified')
                or not row.get('ownPreviewPlaybackVerified')
                or not all(isinstance(row.get(field),str) and row[field].strip()
                           for field in ('originalObserved','ownObserved','reason','reviewedPreviewCodeSha256'))):
            raise ValueError('Missing individual original/own playback observation')
    return playback


def poster_time_ms(code):
    """Select a normalized explanatory still; this is not source timing."""
    durations=[float(node.attrib['dur'][:-1]) for node in ET.fromstring(code).iter()
               if node.get('dur','').endswith('s')]
    return round(max(durations,default=1.6)*550)


def import_takayu(root=ROOT):
    root=Path(root).resolve()
    upstream=root/UPSTREAM
    lock=read_json(upstream/'source-lock.json',{})
    if set(lock['files'])!={'records.json','study-groups.json','rights.json','preview-audit.json'}:
        raise ValueError('Reviewed source lock must pin all facts and the complete preview audit')
    for name,receipt in lock['files'].items():
        if name not in ('records.json','study-groups.json','rights.json','preview-audit.json'):
            raise ValueError('Unexpected reviewed source input')
        path=upstream/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=receipt['bytes'] or digest(path)!=receipt['sha256']:
            raise ValueError('Reviewed source facts changed')
    records=read_json(upstream/'records.json',{})['records']
    groups=read_json(upstream/'study-groups.json',{})['groups']
    audit=read_json(upstream/'preview-audit.json',{})
    decisions={row['studyId']:row for row in audit['studies']}
    validate_bindings(groups)
    if len(decisions)!=528 or set(decisions)!={row['id'] for row in groups}:
        raise ValueError('All reference studies require their own source comparison')
    if len(records)!=782 or lock['inventory']['current']!=782:
        raise ValueError('The reviewed source inventory must contain 782 routed examples')
    by_id={x['id']:x for x in records}
    playback=validate_playback_review(audit,records)
    verified_at=playback['verifiedAt'][:10]
    members=[identifier for group in groups for identifier in group['memberIds']]
    if len(by_id)!=len(records) or len(members)!=len(set(members)) or set(members)!=set(by_id):
        raise ValueError('Studies must partition all source examples exactly once')
    catalog=read_json(root/'data/catalog.json',{},maximum_bytes=MAX_GENERATED_CATALOG_BYTES)
    existing={x['id']:x for x in catalog.get('items',[]) if not x['id'].startswith('ref-takayu-')}
    artifacts=[{'path':(UPSTREAM/name).as_posix(),'sha256':digest(upstream/name),'sourceUrl':SOURCE}
               for name in ('records.json','rights.json','source-lock.json','preview-audit.json')]
    items,reviews,modes=[],[],Counter()
    artifact_cache={}
    for group in groups:
        validate_id(group['id'])
        rows=[by_id[identifier] for identifier in group['memberIds']]
        first=by_id[group['primaryId']]
        decision=decisions[group['id']]
        if (set(decision['sourceIdsReviewed'])!=set(group['memberIds'])
                or decision['verdict'] not in ('pass','fix')
                or {entry['sourceId'] for entry in decision['sourceEvidence']}!=set(group['memberIds'])):
            raise ValueError('Incomplete source-member evidence for this study')
        for row in rows:
            validate_id(row['id'])
            if row['studyId']!=group['id'] or row['assetType'] not in ASSET_TYPES:
                raise ValueError('Invalid reviewed study ownership/type')
            for field,vocabulary in (('effects',EFFECTS),('components',COMPONENTS),('useCases',USE_CASES)):
                if not isinstance(row[field],list) or not set(row[field])<=set(vocabulary):
                    raise ValueError('Unrecognized study vocabulary')
        # Use one primary browsing category; every member retains its exact classification.
        asset_type=Counter(row['assetType'] for row in rows).most_common(1)[0][0]
        effects=list(dict.fromkeys(effect for row in rows for effect in row['effects']))
        components=list(dict.fromkeys(component for row in rows for component in row['components']))
        uses=list(dict.fromkeys(case for row in rows for case in row['useCases']))
        related=list(dict.fromkeys(identifier for row in rows for identifier in row['comparisonAssetIds']))
        if len(related)>12 or any(identifier not in existing or existing[identifier]['kind']=='reference' for identifier in related):
            raise ValueError('Invalid stored comparison target')
        fields=('id','title','titleJA','url','sourceCategory','summaryKO','summaryEN',
                'declaredDurationMs','sourceDemoCycleMs','declaredEasing','assetType','effects','components','useCases')
        examples=[{key:row[key] for key in fields if key in row} for row in rows]
        title=group['key'].replace('-',' ').capitalize()+' - motion study'
        examples_text='\n'.join(row['title']+' / '+row['titleJA']+'\n'+row['summaryKO']+' '+row['summaryEN'] for row in rows)
        summary_ko=f"{len(rows)}개 원본 예제를 관련 기법의 학습 묶음으로 정리했습니다. "+first['summaryKO']
        summary_en=f"A mechanism study retaining {len(rows)} separately described source example(s). "+first['summaryEN']
        item={'id':group['id'],'title':title,'description':summary_ko+'\n\n'+summary_en+'\n\n'+examples_text,
              'category':asset_type,'tags':list(dict.fromkeys(['takayu','motion-reference','reference-only','mechanism-study',
                        group['key']]+effects+components+[row['id'] for row in rows]))[:64],
              'sourceUrl':first['url'],'sourceName':SOURCE_NAME,'license':'reference-only',
              'licenseNote':'The author presents original demos for personal learning. No corpus/source redistribution grant was found. '
                  'Motion Lab retains independently written factual annotations and public links only; original code, recipes, prose, '
                  'graphics, fonts, screenshots, video and audio are not redistributed. Its own concept sketches are separately CC0-1.0.',
              'verifiedAt':verified_at,'verification':'all 782 current original examples played on the publisher website and compared with independent own SVG previews',
              'kind':'reference','preview':{'type':'reference','variant':'grid'},'code':None,'colors':[],
              'language':'link','access':'public','sourceStatus':'Public original playback and per-example own-preview comparison verified; original content remains reference-only',
              'referenceStudy':{'version':1,'primaryId':first['id'],'members':examples,'relatedAssetIds':related}}
        validate_item(item)
        code,mode=diagram(title,group['key'],first['id'],first['assetType'],first['effects'],first['components'])
        member_variants=[]
        for row in rows:
            if row['id']==first['id']:
                continue
            variant_code,variant_mode=diagram(title+' / '+row['title'],group['key'],row['id'],row['assetType'],row['effects'],row['components'])
            member_variants.append({'sourceId':row['id'],'mode':variant_mode,'code':variant_code,
                                    'posterTimeMs':poster_time_ms(variant_code)})
        contracts={entry['sourceId']:entry for entry in decision['previewContracts']}
        generated=[{'sourceId':first['id'],'mode':mode,'code':code}]+member_variants
        if (set(contracts)!=set(group['memberIds']) or any(contracts[entry['sourceId']]['mode']!=entry['mode']
                or contracts[entry['sourceId']]['codeSha256']!=hashlib.sha256(entry['code'].encode()).hexdigest() for entry in generated)):
            raise ValueError('Generated preview differs from the reviewed member contract')
        modes[mode]+=1
        limitations=LIMITATIONS+(['Audio-dependent behavior is represented visually only; no audio is stored or generated.']
                                if any(row.get('requiresAudioForFullBehavior') for row in rows) else [])
        review={'id':item['id'],'sourceSha256':source_sha256(item),'targetDomain':'motion','resourceType':'learning',
                'assetType':asset_type,'effects':effects,'components':components,'useCases':uses,
                'evidence':{'basis':'reviewed-source','confidence':'medium','status':'source-reviewed',
                    'summaryKO':summary_ko,'summaryEN':summary_en,
                    'signals':['source-HTTP-status:200','source-inventory:782 routed examples',
                        'verification-date:'+verified_at,'source-programs-executed-locally:false','full-original-visual-playback-verified:true',
                        'original-playback-environment:publisher website in browser','original-own-live-comparisons:782 individual examples',
                        'effective-renderer-static-review:all source members','preview-dispatch:exact study and source identifiers',
                        'source-examples-in-study:'+str(len(rows)),'independent-sketch-mode:'+mode,
                        'grouping:learning family; differing contexts and state sequences preserved',
                        'source-content-redistribution:false','existing-comparisons:mechanism candidates, not source duplicates'],
                    'artifacts':artifacts},
                'preview':{'mode':'illustration','language':'svg','code':code,'license':'CC0-1.0',
                           'notice':NOTICE,'attribution':'Motion Lab','limitations':limitations,'memberVariants':member_variants,
                           'posterTimeMs':poster_time_ms(code)}}
        validate_review(review,root=root,item=item,by_id=existing,artifact_cache=artifact_cache)
        items.append(item);reviews.append(review)
    if len(items)>1000 or len({item['title'] for item in items})!=len(items):
        raise ValueError('Study identifiers/titles must be unique within the bounded import')
    write_json(root/'data/takayu-reference-items.json',items)
    for index in range(2):
        write_json(root/f'data/reference-review-takayu-{index+1:03}.json',{'version':1,'reviews':reviews[index*500:(index+1)*500]})
    report={'version':3,'verifiedAt':verified_at,'source':SOURCE,'rights':(UPSTREAM/'rights.json').as_posix(),
        'sourceInventory':lock['inventory'],'sourceExamplesCovered':len(records),'referenceStudiesAdded':len(items),
        'sameSourceRendererReuse':sum(count>1 for count in Counter(row['sourceDemoId'] for row in records).values()),
        'groupingPolicy':'Mechanism learning families retain separate per-example facts and links. Direction, timing or context '
                         'changes do not add stored assets. Grouped learning examples are not all asserted to be exact duplicates.',
        'existingComparisonLinks':sum(len(row['comparisonAssetIds']) for row in records),
        'comparisonPolicy':'Candidate mechanism comparisons only; original source/frame equivalence is not claimed.',
        'newStoredCodeAssets':0,'originalMediaOrProgramsRedistributed':False,'originalProgramsExecutedLocally':False,
        'fullOriginalPlaybackVerified':True,
        'originalPlaybackReview':{key:playback[key] for key in ('verifiedAt','sourceExamples','beforeCorrectionVerdicts','classificationCorrectionRecords','method')},
        'localPreviews':len(items),'previewModes':dict(sorted(modes.items())),
        'sourceSpecificPreviews':len(records),'additionalMemberPreviews':len(records)-len(items),
        'previewAudit':{'path':(UPSTREAM/'preview-audit.json').as_posix(),'studiesReviewed':len(decisions),
                        'sourceMembersReviewed':len(records),'reviewMethod':'effective renderer static comparison',
                        'beforeCorrectionVerdicts':dict(Counter(row['verdict'] for row in decisions.values()))},
        'before':{'total':len(existing),'storedAssets':sum(item['kind']!='reference' for item in existing.values()),
                  'references':sum(item['kind']=='reference' for item in existing.values())},
        'expectedAfter':{'total':len(existing)+len(items),
                         'storedAssets':sum(item['kind']!='reference' for item in existing.values()),
                         'references':sum(item['kind']=='reference' for item in existing.values())+len(items)},
        'reproduce':['python -B scripts/import_takayu.py','python -B scripts/build.py'],
        'gitCommitPerformed':False,'gitPushPerformed':False,'cloudflareDeploymentPerformed':False}
    write_json(root/'data/takayu-import-report.json',report)
    return report


if __name__=='__main__':
    result=import_takayu()
    print(json.dumps({key:result[key] for key in ('sourceExamplesCovered','referenceStudiesAdded','newStoredCodeAssets','localPreviews','expectedAfter','previewModes')}))
