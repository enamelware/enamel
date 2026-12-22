# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #90: the Top bar, a pinned bar of centred tabs with L1 and R1 at its
ends and an optional title strip (0.23.0).

Reads the files directly:
  - the bar is styled only from tokens and its two component variables; its
    tab row has the layout of Kettle Video's Home bar, written in tokens; the
    three stages are one attribute, and a bar with a title strip is pinned;
  - with the lighter fallback it has no blur and no shadow, and is solid;
  - since the testing feedback: 60% black, its own text and marks white with
    content under it, and bright artwork in the scrolling examples;
  - every new rule names the top bar, so nothing else looks different;
  - the behaviour script offers "previous tab" and "next tab";
  - the Components page shows it with and without a title strip, with plain
    tabs and with drives, in its three stages and without room for L1 and R1,
    and the Resize page has it in a frame;
  - the guide check knows its classes and states and checks its colour pairs
    in every stage, over white content too;
  - DESIGN.md, the changelog and the migration list say what is new;
  - between v0.22.0 and 0.23.0 nothing is renamed or removed.

How it really behaves (the stages while scrolling, the glyphs, contrast, the
tab functions, the scroll padding) is checked in Firefox by
tests/top_bar_check.py.

    scripts/test.sh unit tests.test_top_bar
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
import check_guide  # noqa: E402
import components_page  # noqa: E402
import resize_page  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def bare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """[(selector, {property: value})] for every rule, in order."""
    return [(" ".join(s.split()), {p.strip(): v.strip() for p, v in re.findall(r"([-\w]+)\s*:\s*([^;]+)", b)})
            for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", bare(css))]


CSS_TEXT = read("components", "enamel-components.css")
CSS = rules(CSS_TEXT)
BAR = [(s, d) for s, d in CSS if "en-topbar" in s]
SHOWN = ':is([data-stage="pinned"], [data-stage="under"], :has(> .en-topbar__title))'
SECTION = next(s for s in components_page.SECTIONS if s[0] == "topbar")
EXAMPLES = {x["caption"]: x for x in SECTION[4]}


def one(selector):
    found = [d for s, d in CSS if s == selector]
    if len(found) != 1:
        raise AssertionError(f"{len(found)} rules for {selector}")
    return found[0]


class Stylesheet(unittest.TestCase):
    def test_pinned_to_the_top(self):
        bar = one(".en-topbar")
        self.assertEqual((bar["position"], bar["top"]), ("sticky", "0"))
        self.assertNotIn("width", bar, "a block spans the whole width of what holds it")
        self.assertNotIn("background-color", bar, "at rest it has no background")
        self.assertNotIn("box-shadow", bar)

    def test_the_tab_row_is_kettle_videos_home_bar(self):
        """Kettle Video's Home bar (read through the peek tool, commit a5cfd2b):
        centred tabs a gap apart, a gap all round, at least a tab plus a gap
        above and below; L1 and R1 out of the layout, centred, at the gutters."""
        row = one(".en-topbar__tabs")
        self.assertEqual({p: row.get(p) for p in ("display", "align-items", "justify-content", "padding", "min-height")},
                         {"display": "flex", "align-items": "center", "justify-content": "center",
                          "padding": "var(--en-space-gap)",
                          "min-height": "calc(var(--en-size-target) + 2 * var(--en-space-gap))"})
        self.assertEqual(one(".en-topbar__tabs > .en-tabs"), {"gap": "var(--en-space-gap)"})
        glyph = one(".en-topbar__tabs > .en-glyph")
        self.assertEqual({p: glyph.get(p) for p in ("position", "inset-block", "margin-block", "visibility")},
                         {"position": "absolute", "inset-block": "0", "margin-block": "auto", "visibility": "hidden"})
        self.assertEqual(one(".en-topbar__tabs > .en-glyph:first-child"), {"left": "var(--en-space-gutter)"})
        self.assertEqual(one(".en-topbar__tabs > .en-glyph:last-child"), {"right": "var(--en-space-gutter)"})

    def test_the_title_strip(self):
        title = one(".en-topbar__title")
        self.assertEqual({p: title.get(p) for p in ("padding", "color", "font-size", "font-weight")},
                         {"padding": "var(--en-space-gap) var(--en-space-gutter)", "color": "var(--en-text-strong)",
                          "font-size": "var(--en-text-heading)", "font-weight": "var(--en-weight-bold)"})

    def test_three_stages(self):
        pinned = one(".en-topbar" + SHOWN)
        self.assertEqual(pinned, {
            "background-color": "color-mix(in srgb, var(--en-surface-bar) var(--en-c-topbar-strength), transparent)",
            "box-shadow": "var(--en-shadow-2)"})
        self.assertEqual(one('.en-topbar[data-stage="under"]'),
                         {"backdrop-filter": "blur(var(--en-c-topbar-blur))", "box-shadow": "var(--en-shadow-3)"})
        self.assertEqual(one(".en-topbar" + SHOWN + ':not([data-glyphs-fit="false"]) > .en-topbar__tabs > .en-glyph'),
                         {"visibility": "visible"})

    def test_the_lighter_fallback_is_solid(self):
        lighter = one(':is([data-en-lighter="true"] .en-topbar, .en-topbar[data-en-lighter="true"])' + SHOWN)
        self.assertEqual(lighter, {
            "background-color": "color-mix(in srgb, var(--en-surface-bar) var(--en-c-topbar-strength), "
                                "var(--en-surface-page))",
            "backdrop-filter": "none", "box-shadow": "none"})

    def test_its_own_two_variables(self):
        """Since the testing feedback on #90: 60% black, as measured on Gaming
        Mode, with the 8px blur."""
        root = dict(check_guide.declarations(CSS_TEXT))
        self.assertEqual((root["--en-c-topbar-strength"], root["--en-c-topbar-blur"]), ("60%", "8px"))

    def test_with_content_under_it_its_own_text_turns_white(self):
        """The testing feedback on #90: with content under it, everything drawn
        straight on the bar is white, the selected tab keeps its own colours,
        and the lighter fallback, whose bar is solid, changes nothing."""
        under = '.en-topbar[data-stage="under"]:not([data-en-lighter="true"], [data-en-lighter="true"] *)'
        tab = under + ' .en-tab:not([aria-selected="true"])'
        self.assertEqual(one(f"{tab}, {tab} :is(.en-tab__count, .en-tab__meta)"), {"color": "var(--en-text-strong)"})
        self.assertEqual(one(f"{tab} .en-dot"), {"background": "var(--en-text-strong)"})
        self.assertEqual(one(f"{under} .en-tab:focus-visible"), {"outline-color": "var(--en-text-strong)"})
        # The icon takes its colour from the label.
        self.assertIn('stroke="currentColor"', components_page.STORAGE_ICON)
        white = [s for s, d in BAR if "var(--en-text-strong)" in d.values() and "en-tab" in s]
        self.assertEqual(len(white), 3)
        for selector in white:
            self.assertTrue(selector.startswith(under), selector)

    def test_only_tokens_and_variables(self):
        self.assertGreaterEqual(len(BAR), 10)
        for selector, body in BAR:
            for prop, value in body.items():
                self.assertNotRegex(value, r"(?<![-\w])\d+(?:\.\d+)?(?:px|em|rem|%|vw|vh|cqi)\b|#[0-9A-Fa-f]{3}",
                                    f"{selector} {prop}")

    def test_no_motion_of_its_own(self):
        for selector, body in BAR:
            self.assertFalse({"transition", "animation"} & set(body), selector)


class Script(unittest.TestCase):
    def test_previous_and_next_tab(self):
        js = read("components", "enamel-components.js")
        api = js.split("window.EnamelUI = {", 1)[1]
        self.assertRegex(api, r"tabs: \{\s*previous: function \(scope, press\) \{ return turnTab\(-1, scope, press\); \},"
                              r"\s*next: function \(scope, press\) \{ return turnTab\(1, scope, press\); \}")
        self.assertIn("if (press && press.repeat) return null;", js)
        self.assertIn("(at + step + list.length) % list.length", js, "it goes round at the ends")

    def test_it_sets_only_the_two_attributes_and_the_scroll_padding(self):
        topbar = read("components", "enamel-components.js").split("// ---- Top bar", 1)[1].split("// ---- Base", 1)[0]
        self.assertEqual(set(re.findall(r'setAttr\(\w+, "([a-z-]+)"', topbar)),
                         {"data-stage", "data-glyphs-fit", "aria-selected"})
        self.assertEqual(set(re.findall(r'style\.(?:setProperty|removeProperty)\("([a-z-]+)"', topbar)),
                         {"scroll-padding-top"})


class Pages(unittest.TestCase):
    def test_with_and_without_a_title_strip_plain_tabs_and_drives(self):
        for caption, title, drives in (("With a title strip", True, True), ("Without a title strip", False, False),
                                       ("Without a title strip, drives", False, True)):
            with self.subTest(caption=caption):
                bar = EXAMPLES[caption]["html"]
                self.assertEqual("en-topbar__title" in bar, title)
                self.assertEqual("SD512 · 24 videos" in bar, drives)
                self.assertEqual(bar.count("en-glyph--shoulder"), 2)
        design = EXAMPLES["With a title strip"]["html"]
        for words in ("Choose the folder with your movies", "Internal storage", "/home · 6 videos", "SD card"):
            self.assertIn(words, design)
        self.assertTrue(EXAMPLES["With a title strip"]["copy"])
        self.assertTrue(EXAMPLES["Without a title strip"]["copy"])

    def test_the_three_stages_and_no_room(self):
        self.assertNotIn("data-stage", EXAMPLES["At rest"]["html"])
        self.assertIn("en-shelf", EXAMPLES["At rest"]["html"].split("en-topbar", 1)[0])
        self.assertIn('data-stage="pinned"', EXAMPLES["Pinned"]["html"])
        self.assertIn('data-stage="under"', EXAMPLES["Content under it"]["html"])
        self.assertIn('data-glyphs-fit="false"', EXAMPLES["No room for L1 and R1"]["html"])
        self.assertEqual(components_page.BOTH_LOOKS["topbar"], ["With a title strip", "Content under it"])

    def test_bright_artwork_scrolls_under_the_bar(self):
        """The testing feedback on #90: the scrolling examples pass bright
        artwork under the bar as well as rows; the HTML offered for copying
        stays free of the guide's own picture."""
        for caption, x in EXAMPLES.items():
            with self.subTest(caption=caption):
                self.assertEqual(components_page.POSTER in x["html"], not x["copy"])
                if not x["copy"]:
                    self.assertLess(x["html"].index("site-poster"), x["html"].index('class="en-row"'))
        self.assertEqual(components_page.TOPBAR_TRY.count(components_page.POSTER), 2)
        css = rules(read("docs", "site.css"))
        poster = [d for s, d in css if s == ".site-poster"][0]
        self.assertEqual(poster["height"], "var(--site-poster-height)")
        for token in ("--en-text-strong", "--en-yellow", "--en-accent", "--en-cream"):
            self.assertIn(f"var({token})", poster["background"])

    def test_the_glyphs_are_signs_only(self):
        self.assertEqual(components_page.SHOULDER.format("L1"),
                         '<span class="en-glyph en-glyph--shoulder" aria-hidden="true">L1</span>')

    def test_a_live_bar_and_a_frame(self):
        page = read("docs", "components.html")
        self.assertIn('id="try-topbar"', page)
        self.assertIn('data-turn-tab="previous"', page)
        self.assertIn('data-turn-tab="next"', page)
        self.assertIn("Top bar", [caption for caption, *_ in resize_page.BY_HAND])


class GuideCheck(unittest.TestCase):
    def test_it_requires_the_classes_and_states(self):
        for state in (("en-topbar", None), ("en-topbar__title", None), ("en-topbar__tabs", None),
                      ("en-topbar", 'data-stage="pinned"'), ("en-topbar", 'data-stage="under"'),
                      ("en-topbar", 'data-glyphs-fit="false"')):
            self.assertIn(state, [(c, a) for c, a, _ in check_guide.STATES])

    def test_every_part_in_every_stage_over_white_too(self):
        pairs = {(fg, bg, kind) for comp, _, fg, bg, kind in check_guide.PAIRS if comp == "Top bar"}
        for fg, kind in (("--en-text-strong", "text"), ("--en-text", "text"), ("--en-text-muted", "text"),
                         ("--en-focus-fill", "graphic")):
            self.assertIn((fg, check_guide.BAR_PINNED, kind), pairs)
        # With content under it, the bar's own text is white (the testing feedback).
        for fg, kind in (("--en-text-strong", "text"), ("--en-text-strong", "graphic"), ("--en-focus-fill", "graphic")):
            self.assertIn((fg, check_guide.BAR_UNDER, kind), pairs)
        self.assertEqual(check_guide.BAR_UNDER, ("topbar", "--en-text-strong"))
        self.assertAlmostEqual(check_guide.topbar_strength(), 0.6)

    def test_with_content_under_it_the_bars_own_marks_are_white(self):
        """The testing feedback on #90: over white seen through 60% black, only
        white keeps the contrast, so every part drawn on the bar is checked white."""
        under = {what: fg for comp, what, fg, bg, _ in check_guide.PAIRS
                 if comp == "Top bar" and bg == check_guide.BAR_UNDER}
        for what in ("title, content under it", "tab, content under it", "count or second line, content under it",
                     "icon, content under it", "new dot, content under it", "keyboard focus ring, content under it"):
            self.assertEqual(under[what], "--en-text-strong", what)
        self.assertEqual(under["L1 and R1, content under it"], "--en-focus-fill")


class Docs(unittest.TestCase):
    def test_design_md(self):
        design = read("DESIGN.md")
        bar = design.split("### Top bar\n", 1)[1].split("\n### ", 1)[0]
        for words in ("`.en-topbar`", "`.en-topbar__title`", "`.en-topbar__tabs`", '`data-stage="pinned"`',
                      '`data-stage="under"`', '`data-glyphs-fit="false"`', "organism made of Tabs",
                      "Use the action bar instead", "`--en-c-topbar-strength`", "`--en-c-topbar-blur`",
                      "`--en-shadow-2`", "`--en-shadow-3`", "pinned from the start", "`EnamelUI.tabs.next()`",
                      "With the lighter fallback", "In the baseline look"):
            self.assertIn(words, bar)
        script = design.split("### Behaviour script\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("two measurements", script)
        self.assertNotIn("one measurement", script)
        self.assertIn("`tabs.previous(scope, press)`, `tabs.next(scope, press)`", script)

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 23, 0))
        entry = read("CHANGELOG.md").split("## 0.23.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertTrue(entry.split("\n", 1)[0].endswith("(feature)"))
        for words in ("**Renamed or removed: none.**", "`.en-topbar`", "`data-stage`", "`data-glyphs-fit`",
                      "`--en-c-topbar-strength`", "`EnamelUI.tabs.previous(scope, press)`", "Kettle Video",
                      "Re-sync the three main files."):
            self.assertIn(words, entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.23.0"],
                         ["en-topbar", "en-topbar__title", "en-topbar__tabs", "--en-c-topbar-strength",
                          "--en-c-topbar-blur"])
        self.assertNotIn("en-topbar", read("MIGRATION.md"))


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class NothingElseChanges(unittest.TestCase):
    """Compares 0.23.0 with v0.22.0: the v0.23.0 tag once it exists, this
    branch's files while VERSION is still 0.23.0."""

    def files(self, path):
        old, new = at("v0.22.0", path), at("v0.23.0", path)
        if old is None:
            self.skipTest("the v0.22.0 tag can't be read here")
        if new is None:
            if read("VERSION").strip() != "0.23.0":
                self.skipTest("VERSION has moved past 0.23.0 before its tag was read")
            new = read(*path.split("/"))
        return old, new

    def test_every_new_rule_names_the_top_bar(self):
        old, new = self.files("components/enamel-components.css")
        old_rules = rules(old)
        added = [s for s, d in rules(new) if (s, d) not in old_rules and not s.startswith(":root")]
        self.assertGreaterEqual(len(added), 10)
        for selector in added:
            self.assertIn("en-topbar", selector, "a rule something else would take")
        self.assertEqual([r for r in rules(new) if r in old_rules and not r[0].startswith(":root")],
                         [r for r in old_rules if not r[0].startswith(":root")])

    def test_nothing_is_renamed_or_removed(self):
        old, new = self.files("components/enamel-components.css")
        for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-c-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]", r"@keyframes\s+([\w-]+)"):
            self.assertEqual(set(re.findall(pattern, bare(old))) - set(re.findall(pattern, bare(new))), set())
        old_js, new_js = self.files("components/enamel-components.js")
        api = lambda js: js.split("window.EnamelUI = {", 1)[1]  # noqa: E731
        for name in re.findall(r"\b(\w+): ", api(old_js)):
            self.assertIn(name + ": ", api(new_js))


if __name__ == "__main__":
    unittest.main()
