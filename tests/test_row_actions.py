# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #93: a list row's actions and its message at the end (0.26.0).

Reads the files directly:
  - the actions sit side by side at the row's end, the text keeps at least half
    the row, and a row with them is at least --en-size-row-control tall;
  - the actions and the message are hidden with visibility, so their space is
    kept, and shown on a focused row, or while one of its buttons has the
    focus, a tap's included (a window-less Firefox gets no focus, so this one
    is read from the stylesheet);
  - the message keeps the message in a row's error style and only changes its
    place;
  - they fade over --en-motion-fast, and not at all in either reduced-motion
    block;
  - only tokens, and every new rule needs the actions or the message, so a row
    without them keeps every rule it had in v0.25.0;
  - the Components page shows one button, two buttons and the message, each
    focused and not, a long title next to the buttons and a narrow box, with
    only the first button focused on a focused row;
  - the guide check, DESIGN.md, the changelog and the migration list know both.

How it really shows (places, wrapping, taps, contrast, both looks, the lighter
fallback, larger text, reduced motion) is checked in Firefox by
tests/row_actions_check.py.

    scripts/test.sh unit tests.test_row_actions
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

NEW_CLASSES = ("en-row__actions", "en-row__message--trailing")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def bare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """[(selector, {property: value})] for every rule, in order, @media blocks flattened."""
    css = re.sub(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*)\s*\}", r"\1", bare(css))
    return [(" ".join(s.split()), {p.strip(): v.strip() for p, v in re.findall(r"([-\w]+)\s*:\s*([^;]+)", b)})
            for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


CSS_TEXT = read("components", "enamel-components.css")
CSS = rules(CSS_TEXT)
RULE = dict(CSS)
NEW = [(s, d) for s, d in CSS if any(c in s for c in NEW_CLASSES)]
TEXT = ".en-row > :has(~ :is(.en-row__actions, .en-row__message--trailing))"
FOCUSED = '.en-row:is(:focus-visible, [data-focused="true"])'
INSIDE = ['.en-row:has(> .en-row__actions :is(:focus-visible, [data-focused="true"]))', ".en-row:has(> .en-row__actions :focus)"]
EXAMPLES = {x["caption"]: x for x in next(s for s in components_page.SECTIONS if s[0] == "row")[4]}


def selectors(prop, value):
    """Every selector part whose rule sets prop to value."""
    return {p.strip() for s, d in CSS if d.get(prop) == value for p in re.split(r",(?![^()]*\))", s)}


class Layout(unittest.TestCase):
    def test_the_actions_sit_side_by_side_at_the_end(self):
        actions = RULE[".en-row__actions"]
        self.assertEqual({p: actions.get(p) for p in ("display", "gap", "margin-left", "flex-wrap", "justify-content")},
                         {"display": "flex", "gap": "var(--en-space-gap)", "margin-left": "auto", "flex-wrap": "wrap",
                          "justify-content": "flex-end"})
        self.assertEqual(RULE[".en-row"]["align-items"], "center", "the buttons are in the middle of the row's height")

    def test_the_text_keeps_half_the_row_and_the_buttons_go_under_it(self):
        text = RULE[TEXT]
        self.assertEqual(text["flex"], "1 1 50%")
        self.assertEqual(text["min-width"], "0")
        self.assertEqual(RULE[".en-row__actions"]["flex"], "0 1 auto", "the buttons move to a line of their own, never squeeze the text")
        self.assertEqual(RULE[".en-row:has(> .en-row__actions)"]["flex-wrap"], "wrap")

    def test_a_row_with_actions_is_as_tall_as_a_row_with_a_button(self):
        self.assertEqual(RULE[".en-row:has(> .en-row__actions)"]["min-height"], "var(--en-size-row-control)")
        self.assertEqual(RULE[".en-row:has(> .en-toggle, > .en-button)"]["min-height"], "var(--en-size-row-control)")

    def test_the_message_keeps_its_style_and_only_moves(self):
        """Feedback from testing: beside the text the message is at the row's end and
        centred in the row's whole height; under the text it starts where the text
        starts. So it takes the text's half-the-row rule, the text grows to push it to
        the end, the row centres it, and nothing pushes it right on a line of its own."""
        trailing = RULE[".en-row__message--trailing"]
        self.assertEqual(trailing, {"flex": "0 1 auto", "animation": "none"})
        self.assertEqual(RULE[TEXT]["flex"], "1 1 50%", "the text grows, so the message beside it is at the end")
        self.assertEqual(RULE[".en-row:has(> .en-row__message:not(:empty), > .en-badge)"]["flex-wrap"], "wrap")
        self.assertEqual(RULE[".en-row"]["align-items"], "center", "the message is in the middle of the row's height")
        self.assertFalse({p for s, d in CSS if "en-row__message--trailing" in s
                          for p in d if p.startswith(("margin", "align-self", "justify", "order"))})
        message = RULE[".en-row__message"]
        self.assertEqual({p: message[p] for p in ("color", "font-size", "font-weight")},
                         {"color": "var(--en-text-strong)", "font-size": "var(--en-text-small)",
                          "font-weight": "var(--en-weight-bold)"})


class Showing(unittest.TestCase):
    def test_both_are_hidden_with_their_space_kept(self):
        for cls in NEW_CLASSES:
            self.assertIn(f".{cls}", selectors("visibility", "hidden"))
            self.assertIn(f".{cls}", selectors("opacity", "0"))
        self.assertFalse(selectors("display", "none") & {f".{c}" for c in NEW_CLASSES})

    def test_both_show_on_a_focused_row(self):
        # Only a row's own parts: other components (the top bar's glyphs) show things too.
        shown = {s for s in selectors("visibility", "visible") if "en-row__" in s}
        self.assertIn(f"{FOCUSED} > :is(.en-row__actions, .en-row__message--trailing)", shown)
        for inside in INSIDE:
            self.assertIn(f"{inside} > .en-row__actions", shown)
        self.assertEqual(shown, {s for s in selectors("opacity", "1") if "en-row__" in s})

    def test_a_row_lifts_while_one_of_its_buttons_has_the_focus(self):
        """Including a tap's focus, which isn't :focus-visible: without it, the button
        pressed would be hidden under the finger."""
        self.assertEqual(RULE[", ".join(INSIDE)], RULE[FOCUSED], "it lifts exactly as a focused row does")
        self.assertEqual(RULE[", ".join(f"{i} .en-row__meta" for i in INSIDE)], RULE[f"{FOCUSED} .en-row__meta"])
        self.assertEqual(RULE[", ".join(f"{i} .en-badge" for i in INSIDE)]["background"], "var(--en-surface-page)")
        self.assertIn(f"{FOCUSED} .en-badge", selectors("background", "var(--en-surface-page)"))

    def test_they_fade_and_appear_at_once_in_reduced_motion(self):
        fade = dict(CSS)[".en-row__actions, .en-row__message--trailing"]["transition"]
        self.assertEqual(" ".join(fade.split()), "opacity var(--en-motion-fast) var(--en-ease-standard), "
                                                 "visibility var(--en-motion-fast)")
        for prefix in (':root:not([data-en-motion="full"])', '[data-en-motion="reduced"]'):
            for cls in NEW_CLASSES:
                self.assertIn(f"{prefix} .{cls} {{ transition: none; }}", CSS_TEXT)


class Stylesheet(unittest.TestCase):
    def test_only_tokens(self):
        self.assertGreaterEqual(len(NEW), 8)
        self.assertIn(TEXT, dict(NEW))
        for selector, body in NEW:
            for prop, value in body.items():
                self.assertNotRegex(value, r"\d(?:px|em|rem|vw|cqi)\b|#[0-9A-Fa-f]{3}", f"{selector} {prop}")

    def test_every_new_rule_needs_the_actions_or_the_message(self):
        for selector, _ in NEW:
            for part in re.split(r",(?![^()]*\))", selector):
                self.assertRegex(part, r"en-row__actions|en-row__message--trailing", "a rule that every row would take")


class ComponentsPage(unittest.TestCase):
    def example(self, caption):
        return EXAMPLES[caption]["html"]

    def test_every_example_the_issue_asks_for(self):
        for kind, buttons in (("One button", 1), ("Two buttons", 2)):
            for focused in (True, False):
                caption = f"{kind}, {'focused' if focused else 'not focused'}"
                with self.subTest(caption=caption):
                    row = self.example(caption)
                    self.assertEqual(row.count('class="en-button"'), buttons)
                    self.assertIn('class="en-row__actions"', row)
                    focused_row = r'<li class="en-row" tabindex="-1"(?: [a-z-]+="[^"]*")* data-focused="true">'
                    self.assertEqual(bool(re.search(focused_row, row)), focused)
                    # On a focused row only the first button is focused; on another, none.
                    marks = re.findall(r'<button class="en-button"(?: id="[^"]+")?( data-focused="true")?>', row)
                    self.assertEqual(marks, [' data-focused="true"' if focused else ""] + [""] * (buttons - 1))

    def test_a_one_button_row_is_described_by_its_button(self):
        ids = []
        for focused in (True, False):
            row = self.example(f"One button, {'focused' if focused else 'not focused'}")
            described = re.search(r'<li class="en-row" tabindex="-1" aria-describedby="([^"]+)"', row).group(1)
            self.assertIn(f'<button class="en-button" id="{described}"', row)
            ids.append(described)
        self.assertEqual(len(set(ids)), 2, "each id is used once on the page")
        page = read("docs/components.html")
        for ident in ids:
            self.assertEqual(page.count(f'id="{ident}"'), 1, "each id is used once on the page")

    def test_the_message_has_the_mark_and_no_buttons(self):
        for focused in (True, False):
            row = self.example(f"Message at the end, {'focused' if focused else 'not focused'}")
            self.assertIn('<span class="en-row__message en-row__message--trailing" role="status" aria-live="polite">'
                          + components_page.ERROR_ICON + "Folders can only be used once</span>", row)
            self.assertNotIn("en-button", row)
            self.assertLess(row.index("en-row__meta"), row.index("en-row__message"))
            self.assertEqual('data-focused="true"' in row, focused)

    def test_a_long_title_and_a_narrow_box(self):
        long = self.example("Long title next to the buttons")
        self.assertGreater(len(re.search(r'tabindex="-1"[^>]*><span>([^<]*)', long).group(1)), 60)
        self.assertTrue(EXAMPLES["Long title next to the buttons"]["wide"])
        self.assertFalse(EXAMPLES["Narrow box, buttons under the text"]["wide"])
        self.assertEqual(self.example("Narrow box, buttons under the text").count("en-row__actions"), 2)

    def test_side_by_side_and_under_the_text_for_the_message(self):
        """Both cases of the message the testing feedback asks to see."""
        self.assertTrue(EXAMPLES["Message at the end, focused"]["wide"])
        self.assertFalse(EXAMPLES["Narrow box, message under the text"]["wide"])
        narrow = self.example("Narrow box, message under the text")
        self.assertIn('data-focused="true"', narrow)
        self.assertEqual(narrow.count("en-row__message--trailing"), 1)

    def test_the_text_is_one_plain_span_before_the_actions(self):
        row = components_page.action_row("Films", "2 videos", ("Open",))
        self.assertEqual(row, '<li class="en-row" tabindex="-1"><span>Films <span class="en-row__meta">2 videos</span></span>'
                              '<span class="en-row__actions"><button class="en-button">Open</button></span></li>')

    def test_the_text_is_one_plain_span_before_the_message(self):
        row = components_page.trailing_row("Films", "2 videos", "Used once", badge="Used")
        self.assertEqual(row, '<li class="en-row" tabindex="-1"><span>Films <span class="en-badge">Used</span> '
                              '<span class="en-row__meta">2 videos</span></span>'
                              '<span class="en-row__message en-row__message--trailing" role="status" aria-live="polite">'
                              + components_page.ERROR_ICON + "Used once</span></li>")

    def test_both_looks_and_html_to_copy(self):
        for caption in ("Rows with buttons", "Message at the end, focused"):
            self.assertIn(caption, components_page.BOTH_LOOKS["row"])
            self.assertTrue(EXAMPLES[caption]["copy"])

    def test_the_examples_are_invented(self):
        text = "".join(x["html"] for x in EXAMPLES.values())
        for real in ("Sintel", "Elephants Dream", "Tears of Steel", "Big Buck Bunny", "Caminandes"):
            self.assertNotIn(real, text)


class GuideCheck(unittest.TestCase):
    def test_it_requires_both_and_checks_the_message_on_a_focused_row(self):
        required = {cls for cls, _, _ in check_guide.STATES}
        for cls in NEW_CLASSES:
            self.assertIn(cls, required)
        pairs = {(what, fg, bg, kind) for comp, what, fg, bg, kind in check_guide.PAIRS if comp == "Row message"}
        # A message at a row's end shows only on a focused row, so the focused
        # row's pairs cover it.
        self.assertIn(("text, focused row", "--en-text-strong", "--en-surface-control", "text"), pairs)
        self.assertIn(("mark on its red disc", "--en-focus-fill-ink", "--en-danger", "graphic"), pairs)


class Docs(unittest.TestCase):
    def test_design_md_says_how_to_build_and_focus_them(self):
        row = read("DESIGN.md").split("### List row\n", 1)[1].split("\n### ", 1)[0]
        for words in ("`.en-row__actions`", "`.en-row__message--trailing`", "one plain `<span>`",
                      "keeps at least half the row", "on a line of their own under the text", "--en-size-row-control",
                      "one stop for the focus", "Left and Right move between the buttons",
                      "Up and Down move to the next or previous row's first button", "mark the row focused before",
                      "out of reach for screen readers and taps", "`aria-describedby`", "Tapping a shown button presses it",
                      "in reduced motion they appear and go at once", "`role=\"status\"`",
                      "in the middle of the row's whole height", "starting where the text starts"):
            self.assertIn(words, row)

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 26, 0))
        entry = read("CHANGELOG.md").split("## 0.26.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertTrue(entry.startswith("2026-12-22 (feature)"))
        for words in ("**Renamed or removed: none.**", "`.en-row__actions`", "`.en-row__message--trailing`", "#93",
                      "Kettle Video", "Re-sync the three main files."):
            self.assertIn(words, entry)
        self.assertEqual(set(build_migration.ADDED_SINCE["0.26.0"]), set(NEW_CLASSES))
        for cls in NEW_CLASSES:
            self.assertNotIn(cls, read("MIGRATION.md"))

    def test_the_penpot_file_lists_the_difference(self):
        self.assertIn("`.en-row__actions`, `.en-row__message--trailing`), in Enamel since 0.26.0 (#93)", read("docs", "penpot.md"))


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


class NothingElseChanges(unittest.TestCase):
    """Compares 0.26.0 with v0.25.0, the last release before #93: the v0.26.0
    tag once it exists, this branch's files while VERSION is still 0.26.0."""

    PATH = "components/enamel-components.css"

    def setUp(self):
        self.old, self.new = at("v0.25.0", self.PATH), at("v0.26.0", self.PATH)
        if self.old is None:
            self.skipTest("the v0.25.0 tag can't be read here")
        if self.new is None:
            if read("VERSION").strip() != "0.26.0":
                self.skipTest("VERSION has moved past 0.26.0 before its tag was read")
            self.new = CSS_TEXT

    def test_every_rule_stays_and_each_new_one_needs_them(self):
        old, new = rules(self.old), rules(self.new)
        self.assertEqual([r for r in new if r in old], old)
        for selector, _ in [r for r in new if r not in old]:
            for part in re.split(r",(?![^()]*\))", selector):
                self.assertRegex(part, r"en-row__actions|en-row__message--trailing", "a rule that every row would take")

    def test_nothing_is_renamed_or_removed_and_only_the_two_classes_are_new(self):
        for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-c-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]", r"@keyframes\s+([\w-]+)"):
            old, new = set(re.findall(pattern, bare(self.old))), set(re.findall(pattern, bare(self.new)))
            self.assertEqual(old - new, set())
            self.assertEqual(new - old, set(NEW_CLASSES) if pattern.startswith(r"\.") else set())


if __name__ == "__main__":
    unittest.main()
