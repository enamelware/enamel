# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #87: a tab's optional icon and second line (0.22.0).

Reads the files directly:
  - the second line's class is styled only from tokens and component variables:
    small, regular, as typed, on one line with an ellipsis, muted and soft on
    the selected tab;
  - no rule gives a tab's icon a colour of its own, and every new rule needs an
    icon or a second line, so a tab with neither keeps the rules it had;
  - the Components page shows a tab with neither, with an icon and with both in
    all three states, one second line cut short, and the drives in both looks;
  - the guide check knows the class and every new colour pair;
  - DESIGN.md says a tab's second line is the one text that is cut short;
  - the 0.22.0 changelog entry names the class and what apps must do;
  - between v0.20.0 and 0.22.0 every rule a tab had stays as it was, and nothing
    is renamed or removed.

How it really shows (sizes, contrast, the ellipsis, narrow spaces, counts, dots
and badges) is checked in Firefox by tests/tab_second_line_check.py.

    scripts/test.sh unit tests.test_tab_second_line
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


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def bare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """[(selector, {property: value})] for every rule, in order."""
    return [(" ".join(s.split()), {p.strip(): v.strip() for p, v in re.findall(r"([-\w]+)\s*:\s*([^;]+)", b)})
            for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", bare(css))]


CSS = rules(read("components", "enamel-components.css"))
NEW = [(s, d) for s, d in CSS if ".en-tab" in s and ("en-tab__meta" in s or "en-icon" in s)]
TABS = {x["caption"]: x for x in next(s for s in components_page.SECTIONS if s[0] == "tabs")[4]}


class Stylesheet(unittest.TestCase):
    def test_the_second_line(self):
        line = dict(CSS)[".en-tab__meta"]
        self.assertEqual({p: line.get(p) for p in ("color", "font-weight", "letter-spacing", "text-transform")},
                         {"color": "var(--en-text-muted)", "font-weight": "var(--en-weight-regular)",
                          "letter-spacing": "normal", "text-transform": "none"})
        self.assertEqual({p: line.get(p) for p in ("overflow", "text-overflow", "white-space")},
                         {"overflow": "hidden", "text-overflow": "ellipsis", "white-space": "nowrap"})
        self.assertNotIn("font-size", line, "it takes the tab's own small size")
        self.assertEqual(dict(CSS)[".en-tab"]["font-size"], "var(--en-text-small)")

    def test_it_gets_brighter_as_a_count_does(self):
        selected = '.en-tab[aria-selected="true"] '
        self.assertEqual(dict(CSS)[selected + ".en-tab__meta"], dict(CSS)[selected + ".en-tab__count"])
        self.assertEqual(dict(CSS)[".en-tab__count"]["color"], dict(CSS)[".en-tab__meta"]["color"])

    def test_the_icon_takes_the_labels_colour(self):
        for selector, body in NEW:
            if selector.endswith(".en-icon"):
                self.assertFalse({"color", "stroke", "fill"} & set(body), f"{selector} colours the icon")
        for icon in (components_page.STORAGE_ICON, components_page.CARD_ICON):
            self.assertIn('stroke="currentColor"', icon)
            self.assertIn('aria-hidden="true"', icon)

    def test_two_lines_never_go_below_the_touch_target(self):
        body = dict(CSS)[".en-tab:has(.en-tab__meta)"]
        self.assertTrue(body["min-height"].startswith("max(var(--en-size-target),"), body["min-height"])
        self.assertFalse([s for s, d in NEW if "height" in d], "a fixed height would not grow with the text")

    def test_only_the_second_line_is_ever_cut_short(self):
        cut = [s for s, d in CSS if "text-overflow" in d]
        self.assertEqual(cut, [".en-tab__meta"])

    def test_only_tokens_and_variables(self):
        self.assertGreaterEqual(len(NEW), 6)
        for selector, body in NEW:
            for prop, value in body.items():
                self.assertNotRegex(value, r"\d(?:px|em|rem|%|vw|cqi)\b|#[0-9A-Fa-f]{3}", f"{selector} {prop}")


class ComponentsPage(unittest.TestCase):
    def tab(self, caption):
        return TABS[caption]["html"]

    def test_every_kind_of_tab_in_every_state(self):
        kinds = {"": (False, False), "Icon": (True, False), "Icon and second line": (True, True)}
        states = {"not selected": ('aria-selected="false"', False), "selected": ('aria-selected="true"', False),
                  "keyboard focus": ('data-demo="focus-visible"', True)}
        for kind, (icon, second) in kinds.items():
            for state, (mark, focus) in states.items():
                caption = f"{kind}, {state}" if kind else state.capitalize()
                with self.subTest(caption=caption):
                    tab = self.tab(caption)
                    self.assertIn(mark, tab)
                    self.assertEqual("focus-visible" in tab, focus)
                    self.assertEqual("en-icon" in tab, icon)
                    self.assertEqual("en-tab__meta" in tab, second)

    def test_one_is_cut_short_and_the_drives_are_the_designs(self):
        self.assertGreater(len(re.search(r'en-tab__meta">([^<]*)', self.tab("Second line cut short")).group(1)), 60)
        drives = self.tab("Row of drives")
        for text in ("Internal storage", "/home · 6 videos", "SD card", "SD512 · 24 videos"):
            self.assertIn(text, drives)
        self.assertLess(drives.index(components_page.STORAGE_ICON), drives.index("Internal storage"))
        self.assertLess(drives.index(components_page.CARD_ICON), drives.index("SD card"))
        self.assertTrue(TABS["Row of drives"]["copy"])
        self.assertIn("Row of drives", components_page.BOTH_LOOKS["tabs"])

    def test_the_label_and_the_second_line_share_one_plain_element(self):
        self.assertIn('</svg><span>SD card <span class="en-tab__meta">24 videos</span></span></button>',
                      components_page.drive_tab("SD card", components_page.CARD_ICON, "24 videos"))


class GuideCheck(unittest.TestCase):
    def test_it_requires_the_class_and_checks_every_new_colour_pair(self):
        self.assertIn(("en-tab__meta", None, "tab second line"), check_guide.STATES)
        pairs = {(fg, bg, kind) for comp, what, fg, bg, kind in check_guide.PAIRS
                 if comp == "Tabs" and ("second line" in what or "icon" in what)}
        self.assertEqual(pairs, {("--en-text-muted", "--en-surface-page", "text"),
                                 ("--en-text-muted", "--en-surface-raised", "text"),
                                 ("--en-text-soft", "--en-surface-control", "text"),
                                 ("--en-text", "--en-surface-page", "graphic"),
                                 ("--en-text", "--en-surface-raised", "graphic"),
                                 ("--en-text-strong", "--en-surface-control", "graphic")})


class Docs(unittest.TestCase):
    def test_design_md_says_it_is_the_exception(self):
        design = read("DESIGN.md")
        tabs = design.split("### Tabs\n", 1)[1].split("\n### ", 1)[0]
        for words in ("`.en-tab__meta`", "`.en-icon`", "the one exception to the rule that text wraps",
                      "put nothing there that a person can't do without", "Screen readers still read the whole line",
                      "never in capitals"):
            self.assertIn(words, tabs)
        rules_part = design.split("## Part 2: Rules", 1)[1].split("\n## ", 1)[0]
        self.assertIn("is cut off, except a tab's second line", rules_part)

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 22, 0))
        entry = read("CHANGELOG.md").split("## 0.22.0, ", 1)[1].split("\n## ", 1)[0]
        for words in ("**Renamed or removed: none.**", "`.en-tab__meta`", "Kettle Video", "Re-sync the three main files."):
            self.assertIn(words, entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.22.0"], ["en-tab__meta"])
        self.assertNotIn("en-tab__meta", read("MIGRATION.md"))


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class NothingElseChanges(unittest.TestCase):
    """Compares 0.22.0 with v0.20.0, the last release when #87 was built: the
    v0.22.0 tag once it exists, this branch's files while VERSION is still 0.22.0."""

    PATH = "components/enamel-components.css"

    def setUp(self):
        self.old, self.new = at("v0.20.0", self.PATH), at("v0.22.0", self.PATH)
        if self.old is None:
            self.skipTest("the v0.20.0 tag can't be read here")
        if self.new is None:
            if read("VERSION").strip() != "0.22.0":
                self.skipTest("VERSION has moved past 0.22.0 before its tag was read")
            self.new = read(*self.PATH.split("/"))

    def test_a_tab_with_neither_keeps_its_rules(self):
        """Every rule that names a tab is as it was, and each new one needs an icon or a second line."""
        tab = lambda css: [(s, d) for s, d in rules(css) if re.search(r"\.en-tabs?(?![\w-])", s)]  # noqa: E731
        old, new = tab(self.old), tab(self.new)
        self.assertEqual([r for r in new if r in old], old)
        added = [s for s, d in new if (s, d) not in old]
        self.assertGreaterEqual(len(added), 6)
        for selector in added:
            for part in selector.split(", "):
                self.assertRegex(part, r"en-tab__meta|en-icon", "a rule that every tab would take")

    def test_nothing_is_renamed_or_removed(self):
        for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-c-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]", r"@keyframes\s+([\w-]+)"):
            self.assertEqual(set(re.findall(pattern, bare(self.old))) - set(re.findall(pattern, bare(self.new))), set())


if __name__ == "__main__":
    unittest.main()
