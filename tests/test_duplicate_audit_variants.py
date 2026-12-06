"""Direction equivalence must preserve motion, alpha, topology and exact digits."""
import json
import unittest

from scripts.duplicate_audit_css import record
from scripts.duplicate_audit_variants import (MATS, canonical_css, canonical_svg,
                                             css_transform, h, path, signed)


def css(source, identity="sample"):
    return {"id": identity, "kind": "code", "language": "css", "code": source,
            "sourceName": "Test", "preview": {"type": "css", "dom": {"tag": "div", "className": "sample"}}}


def svg(body):
    return {"id": "test", "kind": "code", "language": "svg", "sourceName": "Test",
            "code": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">' + body + '</svg>'}


def css_signature(item):
    parsed = json.loads(record(item)["canonical"])
    return min(h(canonical_css(parsed, matrix)) for matrix in MATS)


def svg_signature(item):
    return min(h(canonical_svg(item, matrix)) for matrix in MATS)


class DirectionAuditTests(unittest.TestCase):
    def test_global_axis_reflection_preserves_css_program(self):
        first = css('@keyframes m {from {transform:translateX(-20px)} to {transform:translateX(0)}} .sample {animation:m 2s ease infinite}')
        other = css('@keyframes m {from {transform:translateY(20px)} to {transform:translateY(0)}} .sample {animation:m 2s ease infinite}')
        self.assertEqual(css_signature(first), css_signature(other))
        other["code"] = other["code"].replace('2s', '3s')
        self.assertNotEqual(css_signature(first), css_signature(other))

    def test_opacity_endpoints_and_mask_transparency_are_not_recoloring(self):
        first = css('.sample {mask-image:linear-gradient(to right,black 50%,transparent 50%)}')
        second = css('.sample {mask-image:linear-gradient(to right,transparent 50%,black 50%)}')
        self.assertNotEqual(css_signature(first), css_signature(second))
        first = svg('<path d="M1 2L3 4" fill="#123456" fill-opacity="1"/>')
        second = svg('<path d="M1 2L3 4" fill="#654321" fill-opacity="0.2"/>')
        self.assertNotEqual(canonical_svg(first, None, True), canonical_svg(second, None, True))
        second = svg('<path d="M1 2L3 4" fill="none"/>')
        self.assertNotEqual(canonical_svg(first, None, True), canonical_svg(second, None, True))

    def test_css_unsupported_expressions_and_origins_remain_outside_subset(self):
        with self.assertRaises(ValueError):
            css_transform(['translateX', '(', 'calc', '(', '20px', '*', '2', ')', ')'], MATS[0])
        item = css('.sample {transform-origin:left top;transform:translateX(20px)}')
        with self.assertRaises(ValueError):
            canonical_css(json.loads(record(item)["canonical"]), MATS[0])
        with self.assertRaises(ValueError):
            css_transform(['rotateY', '(', '20deg', ')'], MATS[0])

    def test_numeric_precision_never_rounds_similar_coordinates(self):
        self.assertNotEqual(signed('0.1234567890123456789012345678901px', 1),
                            signed('0.1234567890123456789012345678902px', 1))

    def test_svg_exact_path_expansion_and_reflection_preserve_dash_motion(self):
        first = svg('<path d="M21 12h-17.5" stroke="currentColor" stroke-dasharray="20"><animate attributeName="stroke-dashoffset" values="20;0" dur="0.3s"/></path>')
        second = svg('<path d="M3 12h17.5" stroke="currentColor" stroke-dasharray="20"><animate attributeName="stroke-dashoffset" values="20;0" dur="0.3s"/></path>')
        self.assertEqual(svg_signature(first), svg_signature(second))
        second["code"] = second["code"].replace('20;0', '0;20')
        self.assertNotEqual(svg_signature(first), svg_signature(second))
        self.assertEqual(path('M1 2h3v4z', MATS[0], (12, 12)),
                         path('M1 2L4 2L4 6Z', MATS[0], (12, 12)))

    def test_global_transform_does_not_rearrange_only_one_subshape(self):
        first = svg('<path d="M2 3L6 9"/><circle cx="8" cy="7" r="2"/>')
        second = svg('<path d="M22 3L18 9"/><circle cx="8" cy="7" r="2"/>')
        self.assertNotEqual(svg_signature(first), svg_signature(second))

    def test_arcs_gradients_transforms_and_animated_geometry_are_not_guessed(self):
        for source in ('<path d="M1 2A3 4 0 0 1 8 9"/>',
                       '<g transform="rotate(5)"><path d="M1 2L3 4"/></g>',
                       '<linearGradient id="g"/>',
                       '<circle cx="2" cy="3" r="1"><animate attributeName="cx" values="2;3"/></circle>'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                canonical_svg(svg(source), MATS[0])


if __name__ == '__main__':
    unittest.main()
