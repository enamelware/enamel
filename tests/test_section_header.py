# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #91: the section header, a plain header with an optional icon and
detail, in place of the old filled and outlined group headers (0.23.0).

Reads the files directly:
  - --en-weight-semibold is 600 in Group C, in DESIGN.md Part 1 and on the
    Token reference, with the same value, and no look changes it;
  - the section header's rules: no background, outline, border or shadow in any
    rule, and none that a look or the lighter fallback could change; never a
    focus rule; the name in capitals, semibold, letter-spaced, in the strongest
    text colour at a row title's size; the detail muted, small, regular and as
    typed at the right end, ending at a row text's right inset; the detail
    wraps onto its own line; only tokens;
  - nothing of the old component is left in the components, the tokens, the
    script, DESIGN.md, the glossary, the style guide or the tests (its names
    are built from parts here, so this file doesn't use them); the word only
    passes as part of "section band", the layout part #92 adds;
  - the Components page shows the header with and without the icon and the
    detail, above list rows, and a long name with the detail on its own line;
    the guide check requires each class and checks each colour pair;
  - DESIGN.md describes it; the 0.23.0 changelog entry is marked breaking,
    says first what was removed and names what replaces each removed class;
    MIGRATION.md leaves the new names out; the Penpot notes say the file
    changes after the release;
  - against v0.22.0 only the old classes are removed, only the new ones and
    the token added, and no other token, component variable or the script
    changes.

How it really shows (sizes, places, contrast, both looks, the lighter
fallback, narrow boxes and a larger font) is checked in Firefox by
tests/section_header_check.py.

    scripts/test.sh unit tests.test_section_header
"""
import glob
import json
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
import enamel_tokens as en  # noqa: E402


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
BY = dict(CSS)
HEADER = [(s, d) for s, d in CSS if "en-sectionheader" in s]
NEW_CLASSES = ["en-sectionheader", "en-sectionheader__name", "en-sectionheader__detail"]
TOKEN = "--en-weight-semibold"
# The old component's names, built from parts so this file doesn't use them.
OLD_WORD = "ba" + "nd"
OLD_CLASSES = [f"en-{OLD_WORD}", f"en-{OLD_WORD}--outline", f"en-{OLD_WORD}__name", f"en-{OLD_WORD}__count"]
OLD_TITLE = "Group " + OLD_WORD
SECTION = next(s for s in components_page.SECTIONS if s[0] == "sectionheader")
EXAMPLES = {x["caption"]: x for x in SECTION[4]}


class Token(unittest.TestCase):
    def test_it_is_600_in_group_c_labelled_enamel(self):
        group_c = {t["name"]: t for g in en.load() if g["key"] == "C" for t in g["tokens"]}
        self.assertEqual(group_c[TOKEN]["value"], "600")
        self.assertEqual(group_c[TOKEN]["label"], "Enamel")
        names = list(group_c)
        self.assertLess(names.index("--en-weight-regular"), names.index(TOKEN))
        self.assertLess(names.index(TOKEN), names.index("--en-weight-bold"))

    def test_no_look_changes_it(self):
        for decls in en.looks().values():
            self.assertNotIn(TOKEN, decls)

    def test_it_is_in_design_md_and_on_the_token_reference_with_the_same_value(self):
        part1 = read("DESIGN.md").split("<!-- enamel-tokens:start", 1)[1].split("<!-- enamel-tokens:end -->", 1)[0]
        self.assertIn(f"| `{TOKEN}` | `600` | Enamel |", part1)
        section = read("docs", "index.html").split('<section id="type">', 1)[1].split("</section>", 1)[0]
        self.assertIn(f'<code class="tok">{TOKEN}</code><code class="val">600</code>', section)
        self.assertIn(f"font-weight: var({TOKEN})", section)


class Stylesheet(unittest.TestCase):
    def test_no_fill_outline_border_or_shadow(self):
        self.assertGreaterEqual(len(HEADER), 4)
        for selector, body in HEADER:
            for prop in body:
                with self.subTest(selector=selector, prop=prop):
                    self.assertNotRegex(prop, r"^(background|box-shadow|outline|border)", f"{selector} draws a {prop}")
        # Nothing a look or the lighter fallback switches reaches it.
        for selector, body in HEADER:
            for value in body.values():
                self.assertNotRegex(value, r"satin|lift|press|speckle|radius|--en-c-", selector)

    def test_it_never_takes_focus(self):
        for selector, _ in HEADER:
            self.assertNotRegex(selector, r"focus|data-focused|:hover|:active", selector)

    def test_the_name(self):
        header, name = BY[".en-sectionheader"], BY[".en-sectionheader__name"]
        self.assertEqual(header["font-size"], "var(--en-text-body)")
        self.assertEqual(header["font-size"], BY[".en-row"]["font-size"], "the size of a list row's title")
        self.assertEqual(header["font-weight"], f"var({TOKEN})")
        self.assertEqual(header["color"], "var(--en-text-strong)")
        self.assertEqual(name["text-transform"], "uppercase")
        self.assertEqual(name["letter-spacing"], "var(--en-caps-tracking)")
        self.assertEqual(name["gap"], "var(--en-space-icon)", "the icon is --en-space-icon from the name")
        self.assertNotIn("color", name, "the icon takes the name's colour")

    def test_the_detail(self):
        detail = BY[".en-sectionheader__detail"]
        self.assertEqual({p: detail.get(p) for p in ("color", "font-size", "font-weight", "margin-left")},
                         {"color": "var(--en-text-muted)", "font-size": "var(--en-text-small)",
                          "font-weight": "var(--en-weight-regular)", "margin-left": "auto"})
        self.assertNotIn("text-transform", detail, "written as typed")
        self.assertNotIn("letter-spacing", detail)

    def test_the_detail_ends_at_a_row_texts_inset_and_the_name_starts_at_the_edge(self):
        header = BY[".en-sectionheader"]
        self.assertEqual(header["padding"], "0 var(--en-space-inset) 0 0")
        self.assertEqual(BY[".en-row"]["padding"], "0 var(--en-space-inset)")

    def test_the_detail_moves_onto_its_own_line_when_it_does_not_fit(self):
        self.assertEqual(BY[".en-sectionheader"]["flex-wrap"], "wrap")
        self.assertEqual(BY[".en-sectionheader"]["overflow-wrap"], "anywhere", "a long name wraps, never cut off")
        self.assertEqual(BY[".en-sectionheader__name"]["min-width"], "0")

    def test_the_space_above_and_below(self):
        self.assertEqual(BY[".en-sectionheader"]["margin"], "0 0 var(--en-space-gap)")
        self.assertEqual(BY[".en-sectionheader:not(:first-child)"], {"margin-top": "var(--en-space-inset)"})

    def test_only_tokens(self):
        defined = set(re.findall(r"(--en-[a-z0-9-]+)\s*:", read("tokens", "enamel.css") + CSS_TEXT))
        for selector, body in HEADER:
            for prop, value in body.items():
                with self.subTest(selector=selector, prop=prop):
                    self.assertNotRegex(value, r"\d(?:px|em|rem|%|vw|cqi)\b|#[0-9A-Fa-f]{3}|\b[1-9]00\b")
                    for ref in re.findall(r"var\((--[\w-]+)\)", value):
                        self.assertIn(ref, defined)


class NothingOldIsLeft(unittest.TestCase):
    def places(self):
        """Every file of the components, tokens, script, DESIGN.md, the glossary, the style guide and the tests."""
        files = ["components/enamel-components.css", "components/enamel-components.js", "tokens/enamel.css",
                 "DESIGN.md", "docs/glossary.json", "docs/site.css", "docs/site.js", "MIGRATION.md"]
        files += [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "docs", "*.html"))]
        files += [f"tools/{n}.py" for n in ("components_page", "resize_page", "check_guide", "build_styleguide",
                                            "motion_page", "glossary_page", "build_migration")]
        files += [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "tests", "*.py"))]
        return files

    # The section band (#92) keeps the word, always after "section"; on its own,
    # or in a class name such as the old one's, parts included, it still names
    # the old component.
    OLD = re.compile(rf"(?<!section )\b{OLD_WORD}s?(?![^\W_])", re.I)

    def test_no_class_name_or_example_is_left(self):
        self.assertGreater(len(self.places()), 40)
        for rel in self.places():
            with self.subTest(file=rel):
                found = [n for n, line in enumerate(read(*rel.split("/")).splitlines(), 1) if self.OLD.search(line)]
                self.assertEqual(found, [], f"{rel} still names the old component on lines {found}")

    def test_the_section_band_is_told_from_the_old_component(self):
        """Issue #92: the section band and its class pass; the old names and the word on its own don't."""
        for text in (f"The section {OLD_WORD} sets the top part", f"Section {OLD_WORD}s", "en-section" + OLD_WORD,
                     f'<header class="en-section{OLD_WORD}">'):
            with self.subTest(text=text):
                self.assertIsNone(self.OLD.search(text))
        for text in OLD_CLASSES + [OLD_TITLE, f"The {OLD_WORD} is a plain surface", f"{OLD_WORD.title()}s of rows",
                                   f"a {OLD_WORD}'s count"]:
            with self.subTest(text=text):
                self.assertIsNotNone(self.OLD.search(text))

    def test_the_glossary_has_no_entry_for_it(self):
        terms = [e["term"] for g in json.loads(read("docs", "glossary.json"))["groups"] for e in g["entries"]]
        self.assertNotIn(OLD_TITLE, terms)


class ComponentsPage(unittest.TestCase):
    def test_with_and_without_the_icon_and_the_detail(self):
        kinds = {"Name only": (False, False), "With an icon": (True, False), "With a detail": (False, True),
                 "With an icon and a detail": (True, True)}
        for caption, (icon, detail) in kinds.items():
            with self.subTest(caption=caption):
                markup = EXAMPLES[caption]["html"]
                self.assertTrue(markup.startswith('<h2 class="en-sectionheader">'))
                self.assertEqual("en-icon" in markup, icon)
                self.assertEqual("en-sectionheader__detail" in markup, detail)

    def test_above_list_rows_with_the_drive_and_the_card(self):
        x = EXAMPLES["Above list rows"]
        self.assertTrue(x["copy"] and x["wide"])
        markup = x["html"]
        self.assertEqual(markup.count('class="en-sectionheader"'), 2)
        self.assertEqual(len(re.findall(r'</h2>\n<ul class="en-rows">', markup)), 2, "each header is above its rows")
        self.assertLess(markup.index(components_page.STORAGE_ICON), markup.index("Internal storage"))
        self.assertLess(markup.index(components_page.CARD_ICON), markup.index("SD card"))
        self.assertIn("Above list rows", components_page.BOTH_LOOKS["sectionheader"])

    def test_a_long_name_with_the_detail_on_its_own_line(self):
        x = EXAMPLES["Long name, detail on its own line"]
        self.assertFalse(x["wide"], "a narrow box, so the detail can't fit beside the name")
        self.assertIn("en-sectionheader__detail", x["html"])
        self.assertGreater(len(re.search(r"</svg>([^<]*)</span>", x["html"]).group(1)), 20)

    def test_the_markup(self):
        self.assertEqual(components_page.section_header("SD card", "1 folder", components_page.CARD_ICON),
                         f'<h2 class="en-sectionheader"><span class="en-sectionheader__name">{components_page.CARD_ICON}'
                         'SD card</span><span class="en-sectionheader__detail">1 folder</span></h2>')
        for icon in (components_page.STORAGE_ICON, components_page.CARD_ICON):
            self.assertIn('stroke="currentColor"', icon)
            self.assertIn('aria-hidden="true"', icon)


class GuideCheck(unittest.TestCase):
    def test_it_requires_each_class(self):
        required = {cls for cls, _, _ in check_guide.STATES}
        for cls in NEW_CLASSES:
            self.assertIn(cls, required)

    def test_it_checks_each_colour_pair(self):
        pairs = {(what, fg, bg, kind) for comp, what, fg, bg, kind in check_guide.PAIRS if comp == "Section header"}
        self.assertEqual(pairs, {("name", "--en-text-strong", "--en-surface-page", "text"),
                                 ("icon", "--en-text-strong", "--en-surface-page", "graphic"),
                                 ("detail", "--en-text-muted", "--en-surface-page", "text")})


class Docs(unittest.TestCase):
    def test_design_md_describes_it(self):
        part3 = read("DESIGN.md").split("## Part 3: Components", 1)[1]
        self.assertNotIn(f"### {OLD_TITLE}\n", part3)
        section = part3.split("### Section header\n", 1)[1].split("\n### ", 1)[0]
        for words in ("`.en-sectionheader`", "`.en-sectionheader__name`", "`.en-sectionheader__detail`",
                      "It never takes focus", "no fill, outline, background or shadow", TOKEN, "`--en-text-strong`",
                      "`--en-text-body`", "`--en-text-muted`", "`--en-text-small`", "`--en-space-inset`",
                      "`--en-space-icon`", "the detail moves onto a line of its own", "never by colour alone",
                      "- Motion: none."):
            self.assertIn(words, section)

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 23, 0))
        m = re.search(r"^## 0\.23\.0, [\d-]+ \(breaking\)\n(.*?)(?=^## )", read("CHANGELOG.md"), re.S | re.M)
        self.assertIsNotNone(m, "no 0.23.0 entry marked breaking")
        entry = m.group(1)
        bold = re.findall(r"^\*\*([^*]+)\*\*", entry, re.M)
        self.assertEqual(bold[0], "Removed (breaking):", "the entry says first what was removed")
        removed = entry.split("**Removed (breaking):**", 1)[1].split("\n\n", 1)[0]
        replaced = {f"`.{OLD_CLASSES[0]}`": "`.en-sectionheader`", f"`.{OLD_CLASSES[2]}`": "`.en-sectionheader__name`",
                    f"`.{OLD_CLASSES[3]}`": "`.en-sectionheader__detail`", f"`.{OLD_CLASSES[1]}`": "replaced by nothing"}
        for old, new in replaced.items():
            line = next((x for x in removed.splitlines() if x.startswith(f"- {old}")), "")
            self.assertIn(new, line, f"what replaces {old}")
        for words in (OLD_TITLE, "Kettle Video", "Re-sync the three main files.", f"`{TOKEN}` (600)"):
            self.assertIn(words, entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.23.0"], [TOKEN] + NEW_CLASSES)
        migration = read("MIGRATION.md")
        for name in [TOKEN] + NEW_CLASSES:
            self.assertNotIn(f"`{name}`", migration)

    def test_the_penpot_notes_say_the_file_changes_after_the_release(self):
        penpot = read("docs", "penpot.md")
        differences = penpot.split("## Differences from the code", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(differences, r"since 0\.23\.0 \(#91\) the code has Section header")
        self.assertIn("the next update of the file replaces them by Section header", differences)


def at(ref, path):
    """A file as it was at a git ref; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def without_stamp(text):
    return "\n".join(line for line in text.split("\n") if not re.search(r"version \d+\.\d+\.\d+", line))


class NothingElseChanges(unittest.TestCase):
    """Compares 0.23.0 with v0.22.0: the v0.23.0 tag once it exists, this
    branch's files while VERSION is still 0.23.0."""

    def setUp(self):
        if at("v0.22.0", "VERSION") is None:
            self.skipTest("the v0.22.0 tag can't be read here")
        if at("v0.23.0", "VERSION") is not None:
            self.new = lambda path: at("v0.23.0", path)
        elif read("VERSION").strip() == "0.23.0":
            self.new = lambda path: read(*path.split("/"))
        else:
            self.skipTest("VERSION has moved past 0.23.0 before its tag was read")
        self.old = lambda path: at("v0.22.0", path)

    def props(self, css):
        return dict(re.findall(r"(--en-[a-z0-9-]+)\s*:\s*([^;]+);", bare(css)))

    def test_only_the_semibold_token_is_added(self):
        old, new = self.props(self.old("tokens/enamel.css")), self.props(self.new("tokens/enamel.css"))
        self.assertEqual(set(new) - set(old), {TOKEN})
        self.assertEqual({n: v for n, v in new.items() if n != TOKEN}, old)

    def test_only_the_old_classes_go_and_the_new_ones_come(self):
        path = "components/enamel-components.css"
        names = lambda css: set(re.findall(r"\.(en-[A-Za-z0-9_-]+)", bare(css)))  # noqa: E731
        old, new = names(self.old(path)), names(self.new(path))
        self.assertEqual(old - new, set(OLD_CLASSES))
        self.assertEqual(new - old, set(NEW_CLASSES))
        for pattern in (r"(--en-c-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]", r"@keyframes\s+([\w-]+)"):
            self.assertEqual(set(re.findall(pattern, bare(self.old(path)))), set(re.findall(pattern, bare(self.new(path)))))

    def test_every_other_rule_stays_as_it_was(self):
        path = "components/enamel-components.css"
        keep = lambda css: [r for r in rules(css) if not re.search(r"en-(sectionheader|" + OLD_WORD + ")", r[0])]  # noqa: E731
        self.assertEqual(keep(self.new(path)), keep(self.old(path)))

    def test_the_script_does_not_change(self):
        path = "components/enamel-components.js"
        self.assertEqual(without_stamp(self.new(path)), without_stamp(self.old(path)))


if __name__ == "__main__":
    unittest.main()
