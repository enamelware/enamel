# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #92: the content column and the section band (0.24.0).

Reads the files directly:
  - the three new tokens, with their values, groups and source labels, the
    same in both looks, on the token reference and in DESIGN.md Part 1;
  - the band's surface is darker than the page, only just, and every text
    colour from --en-text-muted up passes 4.5:1 on it;
  - the column is the token's share of its space, centred, and switches to
    the space less the gutters below --en-c-column-min; the band is a plain
    full-width surface whose sides are the column's; neither is touched by
    the baseline look or the lighter fallback, and the old group band's class
    is not reused;
  - the Components page and the Resize page show the band above list rows in
    the column, in both looks and at each fixed width, with the bars outside;
  - the guide check knows both classes and the band's colour pairs;
  - DESIGN.md has a layout part that names both, when to use each and the bars;
  - the 0.24.0 changelog entry names everything new, and nothing is renamed or
    removed since v0.23.0.

How they really lay out, at every width, in both looks and with larger text,
is checked in Firefox by tests/layout_check.py.

    scripts/test.sh unit tests.test_layout
"""
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_migration  # noqa: E402
import build_styleguide  # noqa: E402
import check_guide  # noqa: E402
import components_page  # noqa: E402
import enamel_tokens as en  # noqa: E402
import resize_page  # noqa: E402
from browser_check import FRAMES  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def bare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """[(selector, {property: value})] for every rule, in order."""
    return [(" ".join(s.split()), {p.strip(): " ".join(v.split()) for p, v in re.findall(r"([-\w]+)\s*:\s*([^;]+)", b)})
            for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", bare(css))]


CSS_TEXT = read("components", "enamel-components.css")
CSS = rules(CSS_TEXT)
GROUPS = en.load()
TOKENS = {t["name"]: t for t in en.all_tokens(GROUPS)}
NEW_TOKENS = {"--en-grey-8": ("#0B0F12", "B", "Enamel"), "--en-surface-sunken": ("var(--en-grey-8)", "C", "Enamel"),
              "--en-size-column": ("66.667%", "C", "Enamel")}
LAYOUT = {x["caption"]: x for x in next(s for s in components_page.SECTIONS if s[0] == "layout")[4]}


def colour(name):
    return en.resolve(GROUPS, f"var({name})")


class Tokens(unittest.TestCase):
    def test_the_new_tokens(self):
        for name, (value, group, label) in NEW_TOKENS.items():
            with self.subTest(token=name):
                self.assertEqual(TOKENS[name]["value"], value)
                self.assertEqual(TOKENS[name]["label"], label)
                self.assertIn(name, [t["name"] for g in GROUPS if g["key"] == group for t in g["tokens"]])
                self.assertNotIn(name, en.looks()["baseline"], "the same in both looks")

    def test_on_the_token_reference_and_in_design_md(self):
        index, design = read("docs", "index.html"), read("DESIGN.md")
        for name, (value, _, _) in NEW_TOKENS.items():
            with self.subTest(token=name):
                self.assertIn(f'<code class="tok">{name}</code><code class="val">{value}', index)
                self.assertIn(f"| `{name}` | `{value}`", design)
        placed = {n: sub for _, _, subs in build_styleguide.SECTIONS for sub, names, _ in subs for n in names}
        self.assertEqual((placed["--en-grey-8"], placed["--en-surface-sunken"], placed["--en-size-column"]),
                         ("Grey ramp", "Surfaces", "Sizes"))
        self.assertIn("--en-surface-sunken", build_styleguide.CONTRAST_BG)

    def test_darker_than_the_page_but_only_just(self):
        page, sunken = colour("--en-surface-page"), colour("--en-surface-sunken")
        self.assertLess(en.luminance(en.hex_rgb(sunken)), en.luminance(en.hex_rgb(page)))
        self.assertLess(en.contrast(page, sunken), 1.1)

    def test_text_keeps_its_contrast_on_the_band(self):
        for text in ("--en-text-strong", "--en-text", "--en-text-soft", "--en-text-muted"):
            with self.subTest(text=text):
                on_band = en.contrast(colour(text), colour("--en-surface-sunken"))
                self.assertGreaterEqual(on_band, 4.5)
                self.assertGreaterEqual(on_band, en.contrast(colour(text), colour("--en-surface-page")))


class Stylesheet(unittest.TestCase):
    def test_the_column(self):
        column = dict(CSS)[".en-column"]
        self.assertEqual(column["width"], "var(--en-c-column-width)")
        self.assertEqual(column["margin-inline"], "auto")
        width = next(d for s, d in CSS if s == ":root" and "--en-c-column-width" in d)["--en-c-column-width"]
        self.assertEqual(width, "max(var(--en-size-column), min(100% - 2 * var(--en-space-gutter), "
                                "(var(--en-c-column-min) - var(--en-size-column)) * 10000))")
        minimum = next(d for s, d in CSS if s == ":root" and "--en-c-column-min" in d)["--en-c-column-min"]
        self.assertRegex(minimum, r"^\d+(\.\d+)?rem$", "it grows with larger text")

    def test_the_band(self):
        band = dict(CSS)[".en-sectionband"]
        self.assertEqual(band["background"], "var(--en-surface-sunken)")
        self.assertEqual(band["padding"], "var(--en-space-inset) calc((100% - var(--en-c-column-width)) / 2)")
        for selector, body in CSS:
            if "en-sectionband" in selector:
                self.assertFalse({"box-shadow", "border", "outline", "background-image", "height"} & set(body),
                                 f"{selector}: a plain surface that grows with its content")

    def test_neither_changes_with_the_look_or_the_lighter_fallback(self):
        for selector, body in CSS:
            if "data-en-look" in selector or "data-en-lighter" in selector:
                self.assertNotRegex(selector, r"en-column|en-sectionband")
        for prop in ("--en-c-column-min", "--en-c-column-width"):
            self.assertEqual(len([s for s, d in CSS if prop in d]), 1, f"{prop} is set once, for every look")

    def test_the_old_band_name_is_not_reused(self):
        """The section band is its own class, never the old group band's .en-band, which #91 removes."""
        for selector, body in CSS:
            if re.search(r"\.en-band(?![\w-])", selector):
                self.assertNotIn("--en-surface-sunken", " ".join(body.values()))
            if "--en-surface-sunken" in " ".join(body.values()):
                self.assertEqual(selector, ".en-sectionband")
        self.assertNotRegex("".join(x["html"] for x in LAYOUT.values()), r"en-band(?![\w-])")


class StyleGuide(unittest.TestCase):
    def test_the_components_page(self):
        main = LAYOUT["Section band above list rows, in the column"]
        markup = main["html"]
        self.assertTrue(main["copy"] and main["wide"])
        self.assertLess(markup.index('class="en-sectionband"'), markup.index('class="en-column"'))
        self.assertIn('<ul class="en-rows">', markup.split('class="en-column"', 1)[1])
        self.assertIn('class="en-steplabel"', markup.split('class="en-column"', 1)[0])
        self.assertGreater(markup.index('class="en-hintbar"'), markup.index("</div>", markup.index('class="en-column"')),
                           "the hint bar is outside the column")
        self.assertFalse(LAYOUT["Narrow space"]["wide"])
        self.assertIn("Section band above list rows, in the column", components_page.BOTH_LOOKS["layout"])

    def test_the_resize_page(self):
        captions = [x[0] for x in resize_page.BY_HAND]
        self.assertIn("Section band and content column", captions)
        page = read("docs", "resize.html")
        for width, _ in FRAMES:
            self.assertIn(f'<div class="site-fixed site-fixed--layout" style="width: {width:g}rem">', page)

    def test_the_guide_check_knows_them(self):
        for state in (("en-column", None, "content column"), ("en-sectionband", None, "section band")):
            self.assertIn(state, check_guide.STATES)
        pairs = {(fg, bg) for comp, _, fg, bg, kind in check_guide.PAIRS if comp == "Section band" and kind == "text"}
        self.assertIn(("--en-text-muted", "--en-surface-sunken"), pairs)
        self.assertIn(("--en-text-strong", "--en-surface-sunken"), pairs)


class Docs(unittest.TestCase):
    def test_design_md_has_a_layout_part(self):
        design = read("DESIGN.md")
        part = design.split("## Part 4: Layout\n", 1)[1].split("\n## ", 1)[0]
        for words in ("`.en-column`", "`.en-sectionband`", "`--en-size-column`", "`--en-surface-sunken`",
                      "`--en-c-column-min`", "`--en-space-gutter`", "`--en-space-inset`", "never a size taken from a screen",
                      "run the full width and never use the column", "pass 4.5:1", "both looks and with the lighter fallback"):
            self.assertIn(words, part)
        self.assertLess(design.index("## Part 3: Components"), design.index("## Part 4: Layout"))
        self.assertLess(design.index("## Part 4: Layout"), design.index("## Scaling"))

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 23, 0))
        entry = read("CHANGELOG.md").split("## 0.24.0, ", 1)[1].split("\n## ", 1)[0]
        for words in ("**Renamed or removed: none.**", "`.en-column`", "`.en-sectionband`", "`--en-grey-8`",
                      "`--en-surface-sunken`", "`--en-size-column`", "Kettle Video", "Re-sync the three main files."):
            self.assertIn(words, entry)
        self.assertEqual(set(build_migration.ADDED_SINCE["0.24.0"]) & {"en-column", "en-sectionband", *NEW_TOKENS},
                         {"en-column", "en-sectionband", *NEW_TOKENS})


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class NothingRenamedOrRemoved(unittest.TestCase):
    def test_since_v0_23_0(self):
        for path in ("components/enamel-components.css", "tokens/enamel.css"):
            old = at("v0.23.0", path)
            if old is None:
                self.skipTest("the v0.23.0 tag can't be read here")
            new = read(*path.split("/"))
            for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]",
                            r"@keyframes\s+([\w-]+)"):
                with self.subTest(path=path, pattern=pattern):
                    self.assertEqual(set(re.findall(pattern, bare(old))) - set(re.findall(pattern, bare(new))), set())


if __name__ == "__main__":
    unittest.main()
