# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #99: Button / Default solid at rest again, and its see-through fill as
the On row variant (0.27.0).

Reads the files directly:
  - a resting Default button is the solid control grey, and no look, fallback or
    other rule sets a button's resting fill;
  - `.en-button--on-row`, and every button in a row's actions with no class of
    its own, take `--en-c-button-fill`, and nothing else does; both rules come
    before the primary, focused, pressed and disabled ones, which win over them,
    so focused, pressed and disabled On row buttons look like Default;
  - the Components page shows Default on the page, in the action bar and over a
    picture, and On row on a focused row, its first button focused, and on a
    resting row; the row's markup has no class for it, and no page uses the
    variant's class outside the Button section;
  - the guide check knows the variant and checks a Default label on its grey;
  - DESIGN.md lists On row under Button, and List row says its actions use it;
  - the 0.27.0 changelog entry is marked visual and says what changes for apps,
    VERSION is at least 0.27.0, and against v0.26.0 the variant's class is the
    only name added and nothing is renamed or removed.

How they compute in Firefox is checked by tests/on_row_check.py.

    scripts/test.sh unit tests.test_on_row
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_migration  # noqa: E402
import check_guide as cg  # noqa: E402
import components_page  # noqa: E402

REST, GREY = "--en-c-button-fill", "--en-surface-control"
ON_ROW, IN_ACTIONS = ".en-button--on-row", ".en-row__actions .en-button"


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


CSS_TEXT = read("components", "enamel-components.css")
CSS = cg.strip_comments(CSS_TEXT)
ORDER = [(" ".join(s.split()), dict(cg.declarations(b))) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)]
RULES = dict(ORDER)
SELECTORS = [s for s, _ in ORDER]
BUTTON = next(s for s in components_page.SECTIONS if s[0] == "button")
EXAMPLES = {x["caption"]: x for x in BUTTON[4]}


class Stylesheet(unittest.TestCase):
    def test_default_is_the_solid_control_grey(self):
        self.assertEqual(RULES[".en-button"]["background-color"], f"var({GREY})")

    def test_on_row_and_a_rows_actions_take_the_see_through_fill(self):
        for rule in (ON_ROW, IN_ACTIONS):
            self.assertEqual(RULES[rule], {"background-color": f"var({REST})"}, rule)

    def test_nothing_else_uses_the_fill_or_the_class(self):
        self.assertEqual([s for s, d in ORDER if f"var({REST})" in d.values()], [ON_ROW, IN_ACTIONS])
        self.assertEqual([s for s in SELECTORS if "en-button--on-row" in s], [ON_ROW])

    def test_no_look_or_fallback_changes_a_resting_button(self):
        fills = [s for s, d in ORDER if "en-button" in s and ("background-color" in d or "background" in d)]
        self.assertEqual(set(fills), {".en-button", ON_ROW, IN_ACTIONS, ".en-button--primary:not(:disabled)",
                                      '.en-button:not(:disabled):is(:focus-visible, [data-focused="true"])',
                                      '.en-button:not(:disabled):is(:active, [data-pressed="true"])',
                                      ".en-button:disabled"})

    def test_focused_pressed_primary_and_disabled_win_over_on_row(self):
        """They come later with at least the same specificity (two classes or more)."""
        last = max(SELECTORS.index(ON_ROW), SELECTORS.index(IN_ACTIONS))
        for rule in (".en-button--primary:not(:disabled)",
                     '.en-button:not(:disabled):is(:focus-visible, [data-focused="true"])',
                     '.en-button:not(:disabled):is(:active, [data-pressed="true"])', ".en-button:disabled"):
            self.assertGreater(SELECTORS.index(rule), last, rule)
        self.assertLess(SELECTORS.index(".en-button"), SELECTORS.index(ON_ROW))


class ComponentsPage(unittest.TestCase):
    def example(self, caption):
        self.assertIn(caption, EXAMPLES)
        return EXAMPLES[caption]

    def test_default_on_the_page_in_the_action_bar_and_over_a_picture(self):
        page = self.example("Default")
        self.assertNotIn("raised", page["stage"].split())
        self.assertIn('class="en-actionbar"', self.example("Default, in the action bar")["html"])
        self.assertIn('class="site-poster"', self.example("Default, over a picture")["html"])
        for caption in ("Default", "Default, in the action bar", "Default, over a picture"):
            self.assertNotIn("en-button--on-row", self.example(caption)["html"])
            self.assertNotIn("en-row", self.example(caption)["html"])

    def test_on_row_on_a_focused_and_a_resting_row(self):
        focused = self.example("On row, on a focused row, the first button focused")["html"]
        self.assertRegex(focused, r'<li class="en-row" tabindex="-1" data-focused="true">')
        actions = focused.split('<span class="en-row__actions">', 1)[1].split("</span>", 1)[0]
        self.assertEqual(re.findall(r"<button ([^>]*)>", actions), ['class="en-button" data-focused="true"', 'class="en-button"'])
        resting = self.example("On row, on a resting row")["html"]
        self.assertIn('<div class="en-row">', resting)
        self.assertNotIn("data-focused", resting)
        self.assertIn('class="en-button en-button--on-row"', resting)

    def test_no_page_uses_the_class_outside_the_button_section(self):
        for path in glob.glob(os.path.join(ROOT, "docs", "*.html")):
            text = read(path)
            if os.path.basename(path) == "components.html":
                section = text.split('<section id="button">', 1)[1].split("</section>", 1)[0]
                self.assertIn("en-button--on-row", section)
                text = text.replace(section, "")
            self.assertNotIn('en-button--on-row"', text, path)

    def test_the_guide_check_knows_it(self):
        self.assertIn(("en-button--on-row", None, "On row button"), cg.STATES)
        pairs = {(fg, bg, kind) for _, _, fg, bg, kind in cg.PAIRS}
        self.assertIn(("--en-text", GREY, "text"), pairs)
        for base in ("--en-surface-raised", GREY):
            self.assertIn(("--en-text", ("fill", REST, base), "text"), pairs)
        self.assertNotIn(("--en-text", ("fill", REST, "--en-surface-page"), "text"), pairs)
        self.assertNotIn(("--en-text", ("fill", REST, "--en-surface-bar"), "text"), pairs)


class Docs(unittest.TestCase):
    def test_design_md(self):
        design = read("DESIGN.md")
        button = design.split("\n### Button\n", 1)[1].split("\n### ", 1)[0]
        for words in ("`.en-button--on-row`", "**On row**", "used only inside a row", f"`{GREY}`", f"`{REST}`",
                      "the row picks it", "looks exactly like Default"):
            self.assertIn(words, button)
        row = design.split("\n### List row\n", 1)[1].split("\n### ", 1)[0]
        actions = next(line for line in row.splitlines() if line.startswith("- **Actions at the end:**"))
        self.assertIn("On row variant", actions)

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 27, 0))
        entry = read("CHANGELOG.md").split("## 0.27.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("(visual)", entry.splitlines()[0])
        for words in ("**Renamed or removed: none.**", "`.en-button--on-row`", f"`{REST}`", f"`{GREY}`",
                      "Kettle Video", "Re-sync the three main files."):
            self.assertIn(words, entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.27.0"], ["en-button--on-row"])

    def test_the_penpot_doc_names_the_variant_until_the_file_has_it(self):
        self.assertIn("`.en-button--on-row`", read("docs", "penpot.md"))


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class Names(unittest.TestCase):
    BASE, RELEASE = "v0.26.0", "v0.27.0"

    def test_the_class_is_the_only_name_added_and_nothing_is_renamed_or_removed(self):
        """The v0.27.0 tag once it exists, this branch's files while VERSION is 0.27.0."""
        if at(self.BASE, "VERSION") is None:
            self.skipTest(f"the {self.BASE} tag can't be read here")
        if at(self.RELEASE, "VERSION") is not None:
            new = lambda path: at(self.RELEASE, path)
        elif read("VERSION").strip() == "0.27.0":
            new = lambda path: read(*path.split("/"))
        else:
            self.skipTest("VERSION has moved past 0.27.0 before its tag was read")
        added = set()
        for path in ("tokens/enamel.css", "components/enamel-components.css", "components/enamel-components.js"):
            for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]",
                            r"@keyframes\s+([\w-]+)"):
                old, now = (set(re.findall(pattern, cg.strip_comments(text))) for text in (at(self.BASE, path), new(path)))
                with self.subTest(path=path, pattern=pattern):
                    self.assertEqual(old - now, set(), "renamed or removed")
                added |= now - old
        self.assertEqual(added, {"en-button--on-row"})


if __name__ == "__main__":
    unittest.main()
