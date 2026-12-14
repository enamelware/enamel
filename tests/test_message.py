# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #67: the message, a part that stands on its own outside any row (0.19.0).

Reads the files directly:
  - both classes are in the components stylesheet, sized and coloured only from
    tokens and component variables, with no fixed size;
  - strong text on the raised surface, with the corners of a row;
  - no accent, no state of any kind (hover, focus, data-focused) and no motion;
  - the error's mark is the message in a row's (red disc, dark mark), in a box
    one line of the message tall, and its text is never red; the neutral
    message has no mark;
  - while empty it takes no space, and its markup is a polite live region that
    takes no focus;
  - the guide check knows every new state and colour pair, and the Resize page
    has it in a frame;
  - DESIGN.md describes it; the 0.19.0 changelog entry is marked visual, renames
    nothing and lists both classes; MIGRATION.md leaves them out;
  - against the v0.17.0 tag (local git history only) no token, component
    variable, state attribute or animation is added, nothing is renamed or
    removed, the script is unchanged, and the only new classes are these two.

How it really shows in the browser (focus, contrast in every accent and look,
full and reduced motion, frames from the smallest box) is checked by
tests/message_check.py.

    scripts/test.sh unit tests.test_message
"""
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_guide  # noqa: E402
import components_page  # noqa: E402
import resize_page  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


CSS = re.sub(r"/\*.*?\*/", "", read("components", "enamel-components.css"), flags=re.S)
CLASSES = ["en-message", "en-message--error"]
LENGTH = re.compile(r"(?<![\w.-])-?\d*\.?\d+(?:px|em|rem|vh|vw|pt|ch|cqi)\b")


def rules(selector_part):
    """[(selector, body)] for every rule whose selector names selector_part."""
    return [(" ".join(s.split()), b) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)
            if re.search(re.escape(selector_part) + r"(?![\w-])", s)]


def decls(body):
    return {p.strip(): v.strip() for p, v in re.findall(r"([-\w]+)\s*:\s*([^;]+)", body)}


class Stylesheet(unittest.TestCase):
    def test_every_class_has_a_rule(self):
        for cls in CLASSES:
            self.assertTrue(rules("." + cls), f".{cls} has no rule")

    def test_only_tokens_and_variables(self):
        defined = set(re.findall(r"(--en-[a-z0-9-]+)\s*:", read("tokens", "enamel.css") + CSS))
        for cls in CLASSES:
            for sel, body in rules("." + cls):
                for prop, value in decls(body).items():
                    with self.subTest(selector=sel, prop=prop):
                        self.assertIsNone(LENGTH.search(value), f"{sel} {prop}: a fixed size ({value})")
                        for ref in re.findall(r"var\((--[\w-]+)\)", value):
                            self.assertIn(ref, defined)

    def test_strong_text_on_the_raised_surface_with_a_rows_corners(self):
        message = decls(dict(rules(".en-message"))[".en-message"])
        row = decls(dict(rules(".en-row"))[".en-row"])
        self.assertEqual(message["background-color"], "var(--en-surface-raised)")
        self.assertEqual(message["color"], "var(--en-text-strong)")
        self.assertEqual(message["border-radius"], row["border-radius"])

    def test_no_accent_anywhere(self):
        for cls in CLASSES:
            for sel, body in rules("." + cls):
                self.assertNotRegex(body, r"--en-(accent|focus-ring|focus-underside)", sel)

    def test_no_state_of_any_kind(self):
        for cls in CLASSES:
            for sel, _ in rules("." + cls):
                self.assertNotRegex(sel, r":hover|:focus|:active|data-focused|data-pressed|aria-", sel)

    def test_no_motion(self):
        for cls in CLASSES:
            for sel, body in rules("." + cls):
                self.assertNotRegex(body, r"\b(transition|animation)", sel)

    def test_only_the_error_mark_is_red_and_the_text_never(self):
        """The red is on the error's mark only, in the colours of a message in a row."""
        for cls in CLASSES:
            for sel, body in rules("." + cls):
                if "--en-danger" in body:
                    self.assertEqual(sel, ".en-message--error .en-icon", "red outside the error mark")
        mark = decls(dict(rules(".en-message--error"))[".en-message--error .en-icon"])
        in_a_row = decls(dict(rules(".en-row__message"))[".en-row__message .en-icon"])
        # Issue #67, after testing: its box is one line of the message tall, so the
        # drawing sits in the middle of the first line; its colours are a row's.
        message = decls(dict(rules(".en-message"))[".en-message"])
        self.assertEqual(message["line-height"], "var(--en-line-height)")
        self.assertEqual(mark.pop("height"), f"calc(var(--en-line-height) * {message['font-size']})")
        self.assertEqual(mark, in_a_row)
        self.assertEqual(mark["color"], "var(--en-danger)")
        self.assertNotIn("color", decls(dict(rules(".en-message--error")).get(".en-message--error", "")))

    def test_empty_takes_no_space(self):
        self.assertEqual(decls(dict(rules(".en-message"))[".en-message:empty"]), {"display": "none"})

    def test_no_new_component_variable_or_token(self):
        """No bar: the error mark needs no line size, so no px token is added."""
        for sel, body in rules(".en-message"):
            for ref in re.findall(r"var\((--en-c-[\w-]+)\)", body):
                self.assertEqual(ref, "--en-c-satin-shadow", sel)


class Markup(unittest.TestCase):
    def test_a_polite_live_region_that_takes_no_focus(self):
        for html in (components_page.message("Rescanning…"), components_page.message("Failed", error=True),
                     components_page.message("", error=True)):
            self.assertIn('role="status"', html)
            self.assertIn('aria-live="polite"', html)
            self.assertNotRegex(html, r"tabindex|<button|<a\b|<input")

    def test_the_error_has_the_mark_and_the_neutral_none(self):
        error = components_page.message("Failed", error=True)
        self.assertIn('class="en-message en-message--error"', error)
        self.assertIn(components_page.ERROR_ICON, error)
        self.assertIn('aria-hidden="true"', error)
        self.assertLess(error.index("<svg"), error.index("Failed"), "the mark comes first")
        neutral = components_page.message("Rescanning…")
        self.assertIn('class="en-message"', neutral)
        self.assertNotIn("en-icon", neutral)

    def test_an_empty_one_is_empty(self):
        self.assertRegex(components_page.message("", error=True), r"aria-live=\"polite\"></p>$")

    def test_the_components_page_shows_both_and_in_both_looks(self):
        section = next(s for s in components_page.SECTIONS if s[0] == "standalone")
        captions = {x["caption"]: x for x in section[4]}
        for caption in ("Error", "Neutral", "Empty, waiting", "Above a list", "Long text, narrow box"):
            self.assertIn(caption, captions)
        self.assertTrue(captions["Error"]["copy"] and captions["Neutral"]["copy"])
        self.assertEqual(components_page.BOTH_LOOKS["standalone"], ["Error", "Neutral"])
        self.assertIn("standalone", components_page.MOTION)


class GuideCheck(unittest.TestCase):
    def test_every_new_state_is_required_on_the_components_page(self):
        self.assertIn(("en-message", None, "message"), check_guide.STATES)
        self.assertIn(("en-message", 'role="status"', "message, announced"), check_guide.STATES)
        self.assertIn(("en-message--error", None, "message, error"), check_guide.STATES)

    def test_every_new_colour_pair_is_checked(self):
        """The guide check runs every pair in every look and named accent."""
        pairs = {(comp, fg, bg, kind) for comp, _, fg, bg, kind in check_guide.PAIRS}
        self.assertIn(("Message", "--en-text-strong", "--en-surface-raised", "text"), pairs)
        self.assertIn(("Message", "--en-danger", "--en-surface-raised", "graphic"), pairs)
        self.assertIn(("Message", "--en-focus-fill-ink", "--en-danger", "graphic"), pairs)

    def test_resize_page_has_it_in_a_frame(self):
        markup = "".join(m for _, m, *_ in resize_page.BY_HAND)
        self.assertIn('class="en-message"', markup)
        self.assertIn('class="en-message en-message--error"', markup)


class Docs(unittest.TestCase):
    def test_design_md_describes_it(self):
        part3 = read("DESIGN.md").split("## Part 3: Components", 1)[1]
        self.assertIn("### Message\n", part3)
        section = part3.split("### Message\n", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
        for cls in CLASSES:
            self.assertIn(f"`.{cls}`", section)
        for words in ('role="status"', 'aria-live="polite"', "never takes focus", "never red", "no accent",
                      "- Motion: none."):
            self.assertIn(words, section)

    def test_changelog_entry(self):
        m = re.search(r"^## 0\.19\.0,[^\n]*\(visual\)\n(.*?)(?=^## )", read("CHANGELOG.md"), re.S | re.M)
        self.assertIsNotNone(m, "no 0.19.0 entry marked visual")
        body = m.group(1)
        self.assertIn("**Renamed or removed: none.**", body)
        self.assertIn("**Who should adopt it, and when:** Kettle Video", body)
        for cls in CLASSES:
            self.assertIn(f"`.{cls}`", body)

    def test_migration_leaves_new_names_out(self):
        text = read("MIGRATION.md")
        for name in CLASSES:
            self.assertNotIn(f"`{name}`", text)

    def test_version_is_at_least_this_release(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 19, 0))


HAVE_GIT = shutil.which("git") is not None and os.path.exists(os.path.join(ROOT, ".git"))


def at_tag(tag, path):
    """A file as it was at a release tag; None if it can't be read here."""
    out = subprocess.run(["git", "-C", ROOT, "show", f"{tag}:{path}"], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def without_stamp(text):
    """The file without its header line naming the version."""
    return "\n".join(line for line in text.split("\n") if not re.search(r"version \d+\.\d+\.\d+", line))


@unittest.skipUnless(HAVE_GIT, "not a git clone")
class NothingRenamed(unittest.TestCase):
    """Compares this branch with the release it is built on, so it only means
    something while VERSION is 0.19.0 and the newest tag is v0.17.0; a later
    release may add names of its own."""

    BASE = "v0.17.0"

    def setUp(self):
        if read("VERSION").strip() != "0.19.0":
            self.skipTest("about the 0.19.0 release only")
        self.old_css = at_tag(self.BASE, "components/enamel-components.css")
        if self.old_css is None:
            self.skipTest(f"the {self.BASE} tag can't be read here")
        if at_tag("v0.18.0", "VERSION") is not None:
            self.skipTest(f"0.18.0 is released, so its own names are new since {self.BASE} too")

    def test_no_token_changes(self):
        self.assertEqual(without_stamp(read("tokens", "enamel.css")), without_stamp(at_tag(self.BASE, "tokens/enamel.css")))

    def test_the_script_does_not_change(self):
        self.assertEqual(without_stamp(read("components", "enamel-components.js")),
                         without_stamp(at_tag(self.BASE, "components/enamel-components.js")))

    def names(self, pattern, css):
        return set(re.findall(pattern, re.sub(r"/\*.*?\*/", "", css, flags=re.S)))

    def test_classes(self):
        pattern = r"\.(en-[A-Za-z0-9_-]+)"
        old, new = self.names(pattern, self.old_css), self.names(pattern, CSS)
        self.assertEqual(old - new, set(), "a component class was renamed or removed")
        self.assertEqual(new - old, set(CLASSES), "the new component classes are not the ones this issue lists")

    def test_component_variables(self):
        pattern = r"(--en-c-[a-z0-9-]+)\s*:"
        self.assertEqual(self.names(pattern, self.old_css), self.names(pattern, CSS))

    def test_state_attributes_and_animations(self):
        for pattern in (r"\[([a-z-]+)[\]=]", r"@keyframes\s+([\w-]+)"):
            self.assertEqual(self.names(pattern, self.old_css), self.names(pattern, CSS), pattern)


if __name__ == "__main__":
    unittest.main()
