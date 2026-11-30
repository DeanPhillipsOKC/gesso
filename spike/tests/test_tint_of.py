"""A lighter or darker version of a paint is labeled the right way round on the page (lesson_page.tint_of)."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import lesson_page  # noqa: E402

# The kit cow's two violets (output/highland-cow_skill_20261127-173112), as the page reads them
HAZY = {"id": "hazy-violet", "name": "Hazy violet", "hex": "#8594c5",
        "mix": {"parts": {"Titanium white": 6, "Ultramarine blue": 3, "Burnt sienna": 1}}}
SLATE = {"id": "slate-violet", "name": "Slate violet", "of": "hazy-violet", "hex": "#66789b",
         "mix": {"parts": {"Titanium white": 1, "Cadmium yellow medium (hue)": 0.2,
                           "Cadmium red medium (hue)": 0.2, "Ultramarine blue": 1}}}


def said(p: dict, paints: list[dict]) -> str:
    return re.sub(r"<[^>]+>", "", lesson_page.tint_of(p, paints)).strip()


class TintOfTests(unittest.TestCase):
    def test_a_darker_version_names_the_tube_its_recipe_adds(self):
        # it said "(Hazy violet plus white)" before 2026-11-30, for a paint darker than Hazy violet
        self.assertEqual(said(SLATE, [HAZY, SLATE]), "(Hazy violet plus a little ultramarine)")

    def test_a_lighter_version_is_plus_white(self):
        pale = dict(SLATE, name="Pale violet", hex="#b4bce0",
                    mix={"parts": {"Titanium white": 12, "Ultramarine blue": 3, "Burnt sienna": 1}})
        self.assertEqual(said(pale, [HAZY, pale]), "(Hazy violet plus white)")

    def test_a_darker_version_with_no_recipe_still_says_it_is_darker(self):
        bare = {k: v for k, v in SLATE.items() if k != "mix"}
        self.assertEqual(said(bare, [HAZY, bare]), "(Hazy violet plus a little of a dark paint)")

    def test_a_plans_own_plus_is_kept_and_other_paints_have_no_label(self):
        own = dict(SLATE, plus="the dark tube")
        self.assertEqual(said(own, [HAZY, own]), "(Hazy violet plus the dark tube)")
        self.assertEqual(lesson_page.tint_of(HAZY, [HAZY, SLATE]), "")


if __name__ == "__main__":
    unittest.main()
