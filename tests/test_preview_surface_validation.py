"""SVG preview surfaces stay a closed native-SVG setting, never a CSS value."""

from copy import deepcopy
import unittest

from scripts.build import validate_item


def native_svg():
    return {
        "id": "native-dark-ink", "title": "Dark ink SVG", "description": "Static native SVG fixture.",
        "category": "shape", "domain": "design", "tags": [], "colors": ["#1e293b"],
        "sourceUrl": "https://example.org/native-svg", "sourceName": "Test fixture",
        "license": "MIT", "verifiedAt": "2026-10-26", "verification": "fixture",
        "access": "public", "kind": "code", "language": "svg",
        "code": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                '<path fill="none" stroke="#1e293b" d="M2 4L20 18"/></svg>',
        "preview": {"type": "svg", "variant": "source", "surface": "light"},
    }


class NativeSvgSurfaceValidationTest(unittest.TestCase):
    def test_light_and_dark_surfaces_preserve_original_svg_code(self):
        for surface in ("light", "dark"):
            with self.subTest(surface=surface):
                item = native_svg()
                item["preview"]["surface"] = surface
                original = deepcopy(item)
                self.assertIs(validate_item(item), item)
                self.assertEqual(item, original)
        legacy = native_svg()
        del legacy["preview"]["surface"]
        self.assertIs(validate_item(legacy), legacy)

    def test_surface_rejects_urls_css_values_and_non_string_values(self):
        for surface in ("url(https://example.org/background.png)", "https://example.org/",
                        "#ffffff", "Light", None, True, {"color": "light"}):
            with self.subTest(surface=surface):
                item = native_svg()
                item["preview"]["surface"] = surface
                with self.assertRaisesRegex(ValueError, "Invalid SVG preview surface"):
                    validate_item(item)

    def test_surface_is_rejected_for_css_reference_and_image_kinds(self):
        cases = [
            {"kind": "code", "language": "css", "code": ".sample{opacity:.5}",
             "preview": {"type": "css", "variant": "source", "surface": "light"}},
            {"kind": "reference", "language": "link", "code": None,
             "preview": {"type": "reference", "variant": "source", "surface": "light"}},
            {"kind": "image", "language": "image", "code": None,
             "preview": {"type": "image", "variant": "source", "surface": "light"}},
        ]
        for changes in cases:
            with self.subTest(kind=changes["kind"], language=changes["language"]):
                item = {**native_svg(), **changes}
                with self.assertRaisesRegex(ValueError, "Invalid SVG preview surface"):
                    validate_item(item)


if __name__ == "__main__":
    unittest.main()
