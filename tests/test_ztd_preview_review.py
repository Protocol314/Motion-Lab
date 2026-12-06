"""Regression checks for reviewed ZTD and Polyfork previews."""

import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from motionlab.reference_review import validate_preview_code, validate_review


ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


class ReviewedZtdPreviews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = ROOT / 'data/upstream/expansion12-ztd-charts/accepted-manifest.json'
        cls.specs = [entry['sourceSpec'] for entry in json.loads(manifest.read_text(encoding='utf-8'))]

    def test_previews_are_bounded_animated_diagrams_with_complete_default_poster(self):
        self.assertEqual(len(self.specs), 29)
        self.assertEqual(len({spec['id'] for spec in self.specs}), 29)
        for spec in self.specs:
            with self.subTest(item=spec['id']):
                self.assertEqual(spec['classification']['domain'], 'motion')
                preview = {'language': 'svg', 'code': spec['previewCode']}
                validate_preview_code(preview)
                svg = ET.fromstring(preview['code'])
                tracks = [node for node in svg.iter() if node.tag in (SVG + 'animate', SVG + 'animateTransform')]
                self.assertTrue(tracks)
                for track in tracks:
                    duration = float(track.attrib['dur'].removesuffix('s'))
                    times = [float(value) for value in track.attrib['keyTimes'].split(';')]
                    # PreviewRenderer pauses source illustrations at 0.8 seconds.
                    # All entrances must have settled, while the hold is still visible.
                    self.assertLessEqual(duration * times[-3], 0.8)
                    self.assertGreater(duration * times[-2], 0.8)

    def test_3d_references_remain_static_and_have_separate_validated_previews(self):
        references = json.loads((ROOT / 'data/polyfork-reference-items.json').read_text(encoding='utf-8'))
        reviews = json.loads((ROOT / 'data/reference-review-polyfork.json').read_text(encoding='utf-8'))['reviews']
        self.assertEqual(len(references), 4)
        by_id = {item['id']: item for item in references}
        self.assertEqual(set(by_id), {review['id'] for review in reviews})
        for review in reviews:
            with self.subTest(item=review['id']):
                item = by_id[review['id']]
                self.assertEqual(item['kind'], 'reference')
                self.assertIsNone(item['code'])
                self.assertEqual(review['targetDomain'], 'design')
                validate_review(review, item=item, root=ROOT)


if __name__ == '__main__':
    unittest.main()
