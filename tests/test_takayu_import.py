"""Pinned reference coverage and safe previews must survive future rebuilds."""
from collections import Counter
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from motionlab.reference_review import validate_preview_code, validate_reference_study
from scripts.takayu_reviewed import diagram, validate_bindings
from scripts.import_takayu import validate_playback_review

ROOT=Path(__file__).resolve().parents[1]


class TakayuImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
        cls.source=read('data/upstream/takayu-reference/records.json')['records']
        cls.items=read('data/takayu-reference-items.json')
        cls.reviews=[row for name in ['data/reference-review-takayu-001.json','data/reference-review-takayu-002.json']
                     for row in read(name)['reviews']]
        cls.groups=read('data/upstream/takayu-reference/study-groups.json')['groups']
        cls.audit=read('data/upstream/takayu-reference/preview-audit.json')

    def test_every_routed_source_is_in_one_study_without_asset_inflation(self):
        source_ids={row['id'] for row in self.source}
        self.assertEqual(len(source_ids),782)
        members=[m['id'] for item in self.items for m in item['referenceStudy']['members']]
        self.assertEqual(set(members),source_ids)
        self.assertTrue(all(count==1 for count in Counter(members).values()))
        self.assertLess(len(self.items),len(source_ids))
        for item in self.items:
            self.assertEqual(item['kind'],'reference')
            self.assertEqual(item['license'],'reference-only')
            self.assertIsNone(item['code'])
            validate_reference_study(item)
        self.assertEqual({r['id'] for r in self.reviews},{r['id'] for r in self.items})

    def test_generated_sketches_fit_the_actual_svg_renderer_and_keep_rights_separate(self):
        # Match production SVG primitive support: notably, raw text/font elements
        # would silently disappear, so typography uses original geometric paths.
        allowed={'svg','title','g','path','circle','ellipse','rect','line','polyline','polygon','defs',
                 'clipPath','mask','animate','animateTransform','set','linearGradient','radialGradient','stop',
                 'filter','feGaussianBlur','feColorMatrix','feBlend','feFlood','feOffset','feComposite','feMorphology'}
        modes=set()
        for review in self.reviews:
            self.assertEqual(review['evidence']['basis'],'reviewed-source')
            self.assertEqual(review['evidence']['confidence'],'medium')
            preview=review['preview']
            self.assertEqual(preview['license'],'CC0-1.0')
            self.assertEqual(preview['attribution'],'Motion Lab')
            for candidate in [preview]+preview['memberVariants']:
                validate_preview_code({'language':'svg','code':candidate['code']})
                tree=ET.fromstring(candidate['code'])
                self.assertTrue(all(n.tag.rsplit('}',1)[-1] in allowed for n in tree.iter()))
                self.assertLessEqual(sum(1 for _ in tree.iter()),700)
                stack=[(tree,0)]
                while stack:
                    node,depth=stack.pop()
                    self.assertLessEqual(depth,12)
                    self.assertTrue(all(len(value)<=22000 for value in node.attrib.values()),candidate.get('sourceId',review['id']))
                    self.assertFalse(node.tag.rsplit('}',1)[-1]=='animate' and node.get('attributeName')=='transform',
                                     'Transforms require animateTransform with explicit interpolation type')
                    stack.extend((child,depth+1) for child in node)
            modes.update(signal for signal in review['evidence']['signals'] if signal.startswith('independent-sketch-mode:'))
        self.assertGreater(len(modes),15)

    def test_original_programs_and_expressive_prose_are_not_in_the_fact_snapshot(self):
        forbidden={'code','recipes','description','descriptionEn','focus','focusEn','tips','tipsEn'}
        for record in self.source:
            self.assertFalse(set(record)&forbidden)
            self.assertTrue(record['sourceRuntimeVerified'])
            self.assertFalse(record['originalSourceRedistributionAllowed'])
            self.assertNotIn('\ufffd',record['summaryKO'])

    def test_clip_geometry_uses_valid_direct_children_and_retains_its_counter(self):
        shapes={'path','circle','ellipse','rect','line','polyline','polygon'}
        animation={'animate','animateTransform','set'}
        checked=0
        for review in self.reviews:
            for preview in [review['preview']]+review['preview']['memberVariants']:
                tree=ET.fromstring(preview['code'])
                for node in tree.iter():
                    tag=node.tag.rsplit('}',1)[-1]
                    if tag=='clipPath':
                        # A group inside clipPath has no valid clipping geometry.
                        self.assertTrue(all(child.tag.rsplit('}',1)[-1] in shapes|animation|{'title'}
                                            for child in node),preview.get('sourceId',review['id']))
                        checked+=1
                    elif tag in shapes:
                        self.assertTrue(all(child.tag.rsplit('}',1)[-1] in animation|{'title'}
                                            for child in node),preview.get('sourceId',review['id']))
                if preview.get('sourceId')=='tx-text-window-zoom' or review['id'].startswith('ref-takayu-zoom-through-glyph-window-'):
                    paths=tree.findall('.//{http://www.w3.org/2000/svg}clipPath/{http://www.w3.org/2000/svg}path')
                    self.assertTrue(any(path.get('clip-rule')=='evenodd' for path in paths),
                                    'The glyph counter must remain a hole in the clipping path')
        self.assertGreater(checked,300)

    def test_exact_dispatch_covers_all_studies_and_members_without_keyword_fallback(self):
        validate_bindings(self.groups)
        decisions={row['studyId']:row for row in self.audit['studies']}
        reviews={row['id']:row for row in self.reviews}
        source={row['id']:row for row in self.source}
        total=0
        for group in self.groups:
            decision=decisions[group['id']]
            self.assertEqual(set(decision['sourceIdsReviewed']),set(group['memberIds']))
            self.assertEqual({entry['sourceId'] for entry in decision['sourceEvidence']},set(group['memberIds']))
            preview=reviews[group['id']]['preview']
            variants={v['sourceId']:v for v in preview['memberVariants']}
            self.assertEqual(set(variants),set(group['memberIds'])-{group['primaryId']})
            for identifier in group['memberIds']:
                row=source[identifier]
                code,mode=diagram('Reviewed fixture',group['key'],identifier,row['assetType'],row['effects'],row['components'])
                self.assertTrue(code.startswith('<svg'))
                self.assertTrue(mode)
                total+=1
        self.assertEqual(total,782)
        for key,identifier in [('not-a-real-glitch-key','glitch-in'),(self.groups[0]['key'],'outside-source')]:
            with self.assertRaises(ValueError):
                diagram('Unknown',key,identifier,'animation',[],[])

    def test_circular_completion_retains_clockwise_progress_and_matching_number(self):
        item=next(item for item in self.items if item['id']=='ref-takayu-circular-progress-d563b899')
        member=item['referenceStudy']['members'][0]
        code,mode=diagram(item['title'],'circular-progress',member['id'],member['assetType'],member['effects'],member['components'])
        validate_preview_code({'language':'svg','code':code})
        tree=ET.fromstring(code)
        ns={'svg':'http://www.w3.org/2000/svg'}
        rings=tree.findall('.//svg:circle',ns)
        fill=next(ring for ring in rings if 'stroke-dasharray' in ring.attrib)
        self.assertEqual(fill.get('transform'),f"rotate(-90 {fill.get('cx')} {fill.get('cy')})")
        progress=fill.find('svg:animate[@attributeName="stroke-dasharray"]',ns)
        self.assertIsNotNone(progress)
        self.assertGreater(len(progress.get('values').split(';')),2)
        final_length,circumference=map(float,progress.get('values').split(';')[-1].split())
        self.assertAlmostEqual(final_length/circumference,.75,places=4)
        self.assertFalse(tree.findall('.//svg:animate[@attributeName="width"]',ns))
        # The reference is progress, not a spinning whole ring or a linear bar.
        self.assertTrue(tree.findall('.//svg:path',ns),'Independent numeric glyph paths remain visible')

    def test_word_fade_moves_whole_words_with_separate_delays(self):
        row=next(row for row in self.source if row['id']=='tx-fade-up-words')
        code,_=diagram('Word entrance','staggered-fade-slide',row['id'],row['assetType'],row['effects'],row['components'])
        tree=ET.fromstring(code);ns={'svg':'http://www.w3.org/2000/svg'}
        moving=[node for node in tree.iter() if node.find('svg:animateTransform',ns) is not None]
        self.assertEqual(len(moving),2,'Words enter as two chunks rather than six independent letters')
        for node in moving:
            self.assertGreaterEqual(len(node.findall('.//svg:path',ns)),4)
            self.assertIsNotNone(node.find('svg:animate[@attributeName="opacity"]',ns))
        delays={node.find('svg:animateTransform',ns).get('keyTimes') for node in moving}
        self.assertEqual(len(delays),2,'Each word retains its own entrance delay')

    def test_live_review_cannot_claim_unplayed_or_duplicate_sources(self):
        playback=validate_playback_review(self.audit,self.source)
        self.assertEqual(len(playback['reviews']),782)
        for changes in [
            {'reviews':playback['reviews'][:-1]},
            {'reviews':playback['reviews'][:-1]+playback['reviews'][:1]},
            {'reviews':[{**playback['reviews'][0],'originalPlaybackVerified':False}]+playback['reviews'][1:]},
        ]:
            with self.assertRaises(ValueError):
                validate_playback_review({'playbackReview':{**playback,**changes}},self.source)

    def test_curve_glyphs_keep_spacing_and_stop_leader_before_tracking_rebound(self):
        ns={'svg':'http://www.w3.org/2000/svg'}
        source={row['id']:row for row in self.source}
        def positions(identifier):
            row=source[identifier]
            code,_=diagram('Curve spacing','text-on-changing-curve',identifier,row['assetType'],row['effects'],row['components'])
            tree=ET.fromstring(code)
            tracks=tree.findall('.//svg:animateTransform[@type="translate"]',ns)
            return [[tuple(map(float,p.split())) for p in track.get('values').split(';')] for track in tracks]
        tracks=positions('tx-text-along-path')
        self.assertEqual(len(tracks),6)
        for a,b in zip(tracks,tracks[1:]):
            self.assertGreater(((a[32][0]-b[32][0])**2+(a[32][1]-b[32][1])**2)**.5,20,
                               'Distinct glyphs must not collapse into an overlapping cluster')
        tracks=positions('tx-path-inertia')
        self.assertEqual(len(tracks),6)
        self.assertEqual(tracks[-1][40],tracks[-1][60],'The leading glyph stops at its marker')
        gap=lambda frame:((tracks[-1][frame][0]-tracks[-2][frame][0])**2+(tracks[-1][frame][1]-tracks[-2][frame][1])**2)**.5
        self.assertLess(gap(40),gap(55),'Following glyph spacing compresses then rebounds after the leader stops')

    def test_line_reveal_uses_stationary_windows_and_whole_line_motion(self):
        row=next(row for row in self.source if row['id']=='tx-line-mask-rise')
        code,_=diagram('Line reveal','per-unit-masked-entry',row['id'],row['assetType'],row['effects'],row['components'])
        tree=ET.fromstring(code);ns={'svg':'http://www.w3.org/2000/svg'}
        clips=tree.findall('.//svg:clipPath',ns)
        self.assertEqual(len(clips),2)
        self.assertTrue(all(not clip.findall('.//svg:animateTransform',ns) for clip in clips))
        moving=[node for node in tree.iter() if node.find('svg:animateTransform[@type="translate"]',ns) is not None]
        self.assertEqual(len(moving),2)
        self.assertTrue(all(len(node.findall('.//svg:path',ns))>=4 for node in moving))

    def test_back_in_reverses_departure_without_overshooting_arrival(self):
        ns={'svg':'http://www.w3.org/2000/svg'}
        for source_id,reverse_departure,overshoot_arrival in (
                ('e-inback',True,False),('e-outback',False,True),('e-inoutback',True,True)):
            with self.subTest(source_id=source_id):
                row=next(row for row in self.source if row['id']==source_id)
                group=next(group for group in self.groups if source_id in group['memberIds'])
                code,_=diagram('Back easing comparison',group['key'],source_id,
                               row['assetType'],row['effects'],row['components'])
                tree=ET.fromstring(code)
                parents={child:parent for parent in tree.iter() for child in parent}
                mover=next(node for node in tree.iter()
                           if node.find('svg:rect[@width="32"]',ns) is not None
                           and node.find('svg:animateTransform[@type="translate"]',ns) is not None)
                start=float(parents[mover].get('transform').split('(',1)[1].split()[0])
                target=next(float(line.get('x1')) for line in tree.findall('.//svg:line',ns)
                            if line.get('x1')==line.get('x2') and line.get('stroke-dasharray'))
                motion=mover.find('svg:animateTransform[@type="translate"]',ns)
                positions=[start+float(value.split()[0]) for value in motion.get('values').split(';')]
                self.assertEqual(min(positions)<start-.1,reverse_departure)
                self.assertEqual(max(positions)>target+.1,overshoot_arrival)
                self.assertAlmostEqual(positions[-1],target,places=3)
                if source_id=='e-inback':
                    turning_point=positions.index(min(positions))
                    self.assertTrue(all(a<=b+.001 for a,b in zip(positions[turning_point:],positions[turning_point+1:])),
                                    'Back In moves toward its target after the initial reverse preparation')


if __name__=='__main__':
    unittest.main()
