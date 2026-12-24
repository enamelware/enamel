# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #86, a resting button stays visible on a focused row, as #99 left it
(a resting Default is solid again; the see-through white is the On row fill,
which a row's buttons take; tests/test_on_row.py has the rest of #99):

  - the On row fill is see-through white at 15% and the disabled one see-through
    black at 20%, each a component variable no look and no fallback changes;
  - mixed over a focused row, a row, the page and the action bar, in both looks,
    they give the colours #86 lists, lighter or darker than what is behind,
    and the labels reach their contrast minimums;
  - focused, pressed and primary buttons, and everything else on the control grey,
    keep their colours;
  - the contrast check mixes the colours itself and fails when a label is too faint;
  - the Components page shows a resting On row button by a focused one on a
    focused row;
  - the 0.21.0 entry is marked visual, and against the v0.20.0 tag (local git
    history only) the two variables are the only names added.

tests/button_fill_check.py measures the drawn colours in Firefox.

    scripts/test.sh unit tests.test_button_fill
"""
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_migration  # noqa: E402
import check_guide as cg  # noqa: E402
import components_page  # noqa: E402
import enamel_tokens as en  # noqa: E402

REST, OFF = "--en-c-button-fill", "--en-c-button-fill-disabled"
FOCUSED_ROW, ROW, PAGE, BAR = "--en-surface-control", "--en-surface-raised", "--en-surface-page", "--en-surface-bar"


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


CSS = cg.strip_comments(read("components", "enamel-components.css"))
RULES = {" ".join(s.split()): dict(cg.declarations(b)) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)}
GROUPS = en.load()
LOOKS = {"Enamel": GROUPS, **{name: en.in_look(GROUPS, values) for name, values in en.looks().items()}}
FOCUS = '.en-button:not(:disabled):is(:focus-visible, [data-focused="true"])'
PRESS = '.en-button:not(:disabled):is(:active, [data-pressed="true"])'


def mixed(fill, base, groups):
    token, strength = cg.see_through(fill)
    colour = lambda n: en.resolve(groups, f"var({n})")
    return cg.blend(colour(token), strength, colour(base))


class Fills(unittest.TestCase):
    def test_white_at_15_and_black_at_20(self):
        for groups in LOOKS.values():
            for name, colour, strength in ((REST, "#FFFFFF", 0.15), (OFF, "#000000", 0.2)):
                token, got = cg.see_through(name)
                self.assertEqual((en.resolve(groups, f"var({token})"), got), (colour, strength))

    def test_each_is_set_once_so_no_look_or_fallback_changes_it(self):
        for name in (REST, OFF):
            self.assertEqual(len(re.findall(rf"{name}\s*:", CSS)), 1, name)

    def test_on_row_uses_them_at_rest_and_every_button_disabled_and_nothing_else_does(self):
        self.assertEqual(RULES[".en-button"]["background-color"], "var(--en-surface-control)")
        for rule in (".en-button--on-row", ".en-row__actions .en-button"):
            self.assertEqual(RULES[rule], {"background-color": f"var({REST})"}, rule)
        self.assertEqual(RULES[".en-button:disabled"]["background-color"], f"var({OFF})")
        self.assertEqual(CSS.count(f"var({REST})"), 2)
        self.assertEqual(CSS.count(f"var({OFF})"), 1)

    def test_a_disabled_primary_button_takes_the_disabled_fill(self):
        self.assertNotIn(".en-button--primary", RULES)
        self.assertIn(".en-button--primary:not(:disabled)", RULES)

    def test_the_mixed_colours_are_the_ones_the_issue_lists(self):
        wanted = {(REST, FOCUSED_ROW): "#5A606A", (REST, ROW): "#44474D", (REST, PAGE): "#32373D",
                  (OFF, FOCUSED_ROW): "#313640", (OFF, ROW): "#1C1E25", (OFF, PAGE): "#0B1016", (OFF, BAR): "#000000"}
        for look, groups in LOOKS.items():
            for (fill, base), colour in wanted.items():
                with self.subTest(look=look, fill=fill, base=base):
                    self.assertEqual(mixed(fill, base, groups), colour)

    def test_lighter_at_rest_and_darker_disabled_than_what_is_behind(self):
        light = lambda c: en.luminance(en.hex_rgb(c))
        for look, groups in LOOKS.items():
            behind = lambda base: light(en.resolve(groups, f"var({base})"))
            for base in (FOCUSED_ROW, ROW):
                with self.subTest(look=look, base=base):
                    self.assertGreater(light(mixed(REST, base, groups)), behind(base))
            for base in (FOCUSED_ROW, ROW, PAGE):
                with self.subTest(look=look, base=base, disabled=True):
                    self.assertLess(light(mixed(OFF, base, groups)), behind(base))


class Unchanged(unittest.TestCase):
    def test_focus_and_press_keep_their_colours(self):
        for rule, fill in ((FOCUS, "--en-focus-fill"), (PRESS, "--en-focus-fill-pressed")):
            self.assertEqual(RULES[rule]["background-color"], f"var({fill})")
            self.assertEqual(RULES[rule]["color"], "var(--en-focus-fill-ink)")
        self.assertEqual(RULES[".en-button--primary:not(:disabled)"],
                         {"background-color": "var(--en-accent)", "color": "var(--en-accent-ink)"})

    def test_the_labels_keep_their_colours(self):
        self.assertEqual(RULES[".en-button"]["color"], "var(--en-text)")
        self.assertEqual(RULES[".en-button:disabled"]["color"], "var(--en-text-muted)")

    def test_what_shared_the_grey_keeps_it(self):
        row = '.en-row:is(:focus-visible, [data-focused="true"])'
        self.assertEqual(RULES[row]["background-color"], "var(--en-surface-control)")
        self.assertEqual(RULES['.en-tab[aria-selected="true"]']["background-color"], "var(--en-surface-control)")
        self.assertEqual(RULES[".en-toggle"]["background"], "var(--en-surface-control)")
        self.assertIn("var(--en-surface-control)", RULES[".en-badge"].values())


class ContrastCheck(unittest.TestCase):
    def failures(self, **patches):
        saved = list(cg.failures)
        del cg.failures[:]
        try:
            with mock.patch.multiple(cg, **patches), contextlib.redirect_stdout(io.StringIO()):
                cg.check_contrast()
            return list(cg.failures)
        finally:
            cg.failures[:] = saved

    def test_every_background_is_checked_at_its_minimum(self):
        pairs = {(fg, bg, kind) for _, _, fg, bg, kind in cg.PAIRS}
        self.assertIn(("--en-text", FOCUSED_ROW, "text"), pairs)  # a resting Default, on its solid grey
        for base in (ROW, FOCUSED_ROW):
            self.assertIn(("--en-text", ("fill", REST, base), "text"), pairs)
        for base in (PAGE, ROW, FOCUSED_ROW, BAR):
            self.assertIn(("--en-text-muted", ("fill", OFF, base), "disabled" if base == FOCUSED_ROW else "text"), pairs)
        self.assertEqual(cg.DISABLED, 3.8)
        self.assertEqual(len([p for p in cg.PAIRS if p[4] == "disabled"]), 1)

    def test_todays_fills_pass(self):
        self.assertEqual(self.failures(DISABLED=3.8), [])

    def test_a_fill_that_leaves_a_label_too_faint_fails(self):
        real = cg.see_through
        lighter = lambda name: ("--en-text-strong", 0.2) if name == REST else real(name)
        found = self.failures(see_through=lighter)
        self.assertTrue(any("label, on a focused row" in f and "needs 4.5:1" in f for f in found), found)
        # No fill at all: the disabled label is on the focused row's own grey, 3.12:1.
        nothing = lambda name: ("--en-surface-bar", 0) if name == OFF else real(name)
        found = self.failures(see_through=nothing)
        self.assertTrue(any("disabled label, on a focused row" in f and "needs 3.8:1" in f for f in found), found)

    def test_a_solid_fill_is_not_taken_for_a_see_through_one(self):
        with self.assertRaises(ValueError):
            cg.see_through("--en-c-button-padding")


class Page(unittest.TestCase):
    def test_a_resting_button_by_a_focused_one_on_a_focused_row(self):
        section = read("docs", "components.html").split('<section id="button">', 1)[1].split("</section>", 1)[0]
        rows = section.split('<li class="en-row" tabindex="-1" data-focused="true">')[1:]
        self.assertEqual(len(rows), 1)
        actions = rows[0].split('<span class="en-row__actions">', 1)[1].split("</span>", 1)[0]
        self.assertEqual(re.findall(r"<button ([^>]*)>([^<]*)<", actions),
                         [('class="en-button" data-focused="true"', "Open"), ('class="en-button"', "Use folder")])

    def test_design_md_says_what_the_fills_do(self):
        part = read("DESIGN.md").split("\n### Button\n", 1)[1].split("\n### ", 1)[0]
        for words in (f"`{REST}`", f"`{OFF}`", "white at 15%", "black at 20%", "focused or not", "`--en-surface-control`"):
            self.assertIn(words, part)


HAVE_GIT = shutil.which("git") is not None and os.path.exists(os.path.join(ROOT, ".git"))


def at_tag(tag, path):
    """A file as it was at a release tag; None if it can't be read here."""
    out = subprocess.run(["git", "show", f"{tag}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class Release(unittest.TestCase):
    BASE, RELEASE = "v0.20.0", "v0.21.0"

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 21, 0))
        entry = read("CHANGELOG.md").split("## 0.21.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("(visual)", entry.splitlines()[0])
        self.assertIn("**Renamed or removed: none.**", entry)
        for name in (REST, OFF):
            self.assertIn(f"`{name}`", entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.21.0"], [REST, OFF])

    def test_the_penpot_doc_names_the_difference_until_the_file_is_updated(self):
        self.assertIn(REST, read("docs", "penpot.md"))

    @unittest.skipUnless(HAVE_GIT, "not a git clone")
    def test_the_two_variables_are_the_only_names_added(self):
        """The v0.21.0 tag once it exists, this branch's files while VERSION is 0.21.0."""
        if at_tag(self.BASE, "VERSION") is None:
            self.skipTest(f"the {self.BASE} tag can't be read here")
        if at_tag(self.RELEASE, "VERSION") is not None:
            new = lambda path: at_tag(self.RELEASE, path)
        elif read("VERSION").strip() == "0.21.0":
            new = lambda path: read(*path.split("/"))
        else:
            self.skipTest("VERSION has moved past 0.21.0 before its tag was read")
        added = set()
        for path in ("tokens/enamel.css", "components/enamel-components.css"):
            for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]",
                            r"@keyframes\s+([\w-]+)"):
                old, now = (set(re.findall(pattern, cg.strip_comments(css))) for css in (at_tag(self.BASE, path), new(path)))
                self.assertEqual(old - now, set(), "renamed or removed")
                added |= now - old
        self.assertEqual(added, {REST, OFF})


if __name__ == "__main__":
    unittest.main()
