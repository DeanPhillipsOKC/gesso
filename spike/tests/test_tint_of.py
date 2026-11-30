"""A lighter or darker version of a paint is labeled by how its recipe is mixed from its base's (lesson_page.tint_of).
Until 2026-11-30 every version in a version 3 lesson read "plus white", darker ones too."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import lesson_page  # noqa: E402

W, U, S, Y, R = ("Titanium white", "Ultramarine blue", "Burnt sienna", "Cadmium yellow medium (hue)",
                 "Cadmium red medium (hue)")
# The kit cow's two violets (output/highland-cow_skill_20261127-173112), as the page reads them
HAZY = {"id": "hazy-violet", "name": "Hazy violet", "hex": "#8594c5",
        "mix": {"parts": {W: 6, U: 3, S: 1}, "mixed_hex": "#8b96ca"}}
SLATE = {"id": "slate-violet", "name": "Slate violet", "of": "hazy-violet", "hex": "#66789b",
         "mix": {"parts": {W: 1, Y: 0.2, R: 0.2, U: 1}, "mixed_hex": "#75819e"}}


def said(p: dict, base: dict = HAZY) -> str:
    return re.sub(r"<[^>]+>", "", lesson_page.tint_of(p, [base, p])).strip()


def version(name: str, hex_: str, parts: dict, mixed: str) -> dict:
    return {"id": name.lower(), "name": name, "of": "hazy-violet", "hex": hex_,
            "mix": {"parts": parts, "mixed_hex": mixed}}


class TintOfTests(unittest.TestCase):
    def test_a_darker_version_names_the_dark_tube_its_recipe_adds(self):
        # it read "(Hazy violet plus white)": the owner's "it doesn't say how", on the kit cow's step 4
        self.assertEqual(said(SLATE), "(Hazy violet plus ultramarine)")

    def test_a_small_rise_is_a_little(self):
        deep = version("Deep", "#7280b0", {W: 5, U: 3, S: 1}, "#7a86b8")
        self.assertEqual(said(deep), "(Hazy violet plus a little ultramarine)")

    def test_a_lighter_version_is_plus_white_when_its_recipe_adds_white(self):
        pale = version("Pale", "#b4bce0", {W: 12, U: 3, S: 1}, "#b6bee2")
        self.assertEqual(said(pale), "(Hazy violet plus white)")

    def test_a_lighter_version_with_less_white_names_what_it_adds(self):
        # the review's Ginger: lighter, no white in its recipe, and it read "plus white"
        rust = {"id": "rust", "name": "Rust brown", "hex": "#8c4320",
                "mix": {"parts": {S: 3, R: 1, W: 0.2}, "mixed_hex": "#8a4524"}}
        ginger = {"id": "ginger", "name": "Ginger", "of": "rust", "hex": "#b8692c",
                  "mix": {"parts": {R: 3, U: 2, Y: 1}, "mixed_hex": "#b06a30"}}
        self.assertEqual(said(ginger, rust), "(Rust brown plus red)")  # red goes up most of the tubes that lighten it

    def test_when_no_tube_goes_up_it_is_only_a_version(self):
        same = version("Same", "#7280b0", {W: 6, U: 3, S: 1}, "#8b96ca")
        self.assertEqual(said(same), "(a version of Hazy violet)")

    def test_with_no_recipes_only_a_lighter_version_is_plus_white(self):
        base = {k: v for k, v in HAZY.items() if k != "mix"}
        dark = {k: v for k, v in SLATE.items() if k != "mix"}
        light = dict(dark, hex="#c0c8e8")
        self.assertEqual(said(dark, base), "(a version of Hazy violet)")
        self.assertEqual(said(light, base), "(Hazy violet plus white)")

    def test_a_plans_own_plus_is_kept_and_other_paints_have_no_label(self):
        own = dict(SLATE, plus="the dark tube")
        self.assertEqual(said(own), "(Hazy violet plus the dark tube)")
        self.assertEqual(lesson_page.tint_of(HAZY, [HAZY, SLATE]), "")

    def test_a_version_1_page_with_no_colors_reads_as_before(self):
        self.assertEqual(said({"id": "v", "name": "V", "of": "hazy-violet"}, {"id": "hazy-violet", "name": "Hazy violet"}),
                         "(Hazy violet plus white)")


if __name__ == "__main__":
    unittest.main()
