# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #54, the baseline look in the style guide: the Look switch in every
page's menu, apart from the lighter fallback's; each component in both looks on
the Components page; and the Overview page's section. How they behave is
checked in Firefox by tests/look_switch_check.py."""
import html
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_styleguide as sg  # noqa: E402
import components_page as cp  # noqa: E402
import enamel_tokens as en  # noqa: E402
import glossary_links as gl  # noqa: E402

PAGES = ["overview.html", "index.html", "components.html", "motion.html", "resize.html", "artwork.html"]


def read(*parts):
    """A file's text; a page without its links to the glossary and their intro line (#57)."""
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        text = f.read()
    return gl.unlinked(text) if parts[-1].endswith(".html") else text


def switches(text):
    """[(label, [(attribute, value, chosen, name)])] for each switch in a page's menu."""
    menu = text.split(sg.MENU_START, 1)[1].split(sg.MENU_END, 1)[0]
    return [(re.search(r'site-switch__label">([^<]+)<', box).group(1),
             re.findall(r'aria-selected="(true|false)" data-([a-z]+)="([^"]+)">([^<]+)<', box))
            for box in menu.split('<div class="site-switch ')[1:]]


class Switch(unittest.TestCase):
    def test_every_page_has_a_look_switch_beside_accent_and_motion(self):
        for page in PAGES:
            found = switches(read("docs", page))
            self.assertEqual([label for label, _ in found], ["Accent", "Look", "Motion", "Lighter fallback"], page)
            choices = dict(found)
            self.assertEqual(choices["Look"], [("true", "look", "enamel", "Enamel"), ("false", "look", "baseline", "Baseline")])
            self.assertEqual(choices["Lighter fallback"],
                             [("true", "lighter", "false", "Full"), ("false", "lighter", "true", "Lighter")])

    def test_no_page_calls_the_lighter_fallback_the_look_switch(self):
        section = read("docs", "components.html").split('<section id="lighter">', 1)[1].split("</section>", 1)[0]
        self.assertIn("Lighter fallback switch", section)
        self.assertNotIn("Look switch", section)


class BothLooks(unittest.TestCase):
    def test_every_component_is_drawn_in_both_looks(self):
        page = read("docs", "components.html")
        for sid, name, _, _, examples in cp.SECTIONS:
            section = page.split(f'<section id="{sid}">', 1)[1].split("</section>", 1)[0]
            pairs = re.findall(r'<figure class="[^"]*" data-en-look="([^"]+)"><div class="([^"]*)">\n(.*?)\n</div>'
                               r"<figcaption>(.*?)</figcaption>", section, flags=re.S)
            if sid in ("base", "lighter"):  # not components
                self.assertEqual(pairs, [], sid)
                continue
            self.assertTrue(pairs, f"{name} is not drawn in both looks")
            live = {x["html"] for x in examples}
            for enamel, baseline in zip(pairs[::2], pairs[1::2], strict=True):
                self.assertEqual((enamel[0], baseline[0]), ("enamel", "baseline"), sid)
                self.assertEqual(enamel[1:3], baseline[1:3], f"{name}: the two looks show different examples")
                self.assertIn(enamel[2], live)
                self.assertEqual(enamel[3].removesuffix(", Enamel"), baseline[3].removesuffix(", Baseline"))
                self.assertIn(html.unescape(enamel[3].removesuffix(", Enamel")), cp.BOTH_LOOKS[sid])

    def test_what_takes_focus_is_drawn_focused(self):
        for sid in ("row", "tile", "button", "toggle", "menu", "actionbar", "picker", "destructive"):
            section = next(s for s in cp.SECTIONS if s[0] == sid)
            self.assertIn('data-focused="true"', "".join(cp.both_looks(sid, section[4])), sid)

    def test_the_enamel_examples_are_given_every_value_the_look_changes(self):
        tokens = {t["name"]: t["value"] for t in en.all_tokens(en.load())}
        styles = cp.enamel_again()
        self.assertIn(styles, read("docs", "components.html"))
        given = dict(re.findall(r"^  (--en-[a-z0-9-]+): (.*);$", styles, flags=re.M))
        for name in en.looks()["baseline"]:
            self.assertEqual(given.pop(name), tokens[name])
        components = read("components", "enamel-components.css")
        rule = re.search(r'^\[data-en-look="baseline"\] \{(.*?)\}', components, flags=re.M | re.S).group(1)
        self.assertEqual(set(given), set(re.findall(r"(--en-c-[a-z-]+):", rule)))

    def test_the_lighter_fallback_keeps_its_variables(self):
        rules = re.findall(r"^(\S+ [^{]+) \{\n(.*?)\n\}", cp.enamel_again(), flags=re.M | re.S)
        always = [body for sel, body in rules if ":not([data-en-lighter" not in sel]
        self.assertEqual((len(rules), len(always)), (2, 1))
        lighter = re.search(r'^\[data-en-lighter="true"\] \{(.*?)\}', read("components", "enamel-components.css"),
                            flags=re.M | re.S).group(1)
        for name in re.findall(r"(--en-c-[a-z-]+):", lighter):
            self.assertNotIn(name + ":", always[0])

    def test_only_the_style_guide_can_switch_back(self):
        # In the files apps copy, nothing inside the baseline look switches back (DESIGN.md, "Looks").
        for path in (("tokens", "enamel.css"), ("components", "enamel-components.css")):
            self.assertNotRegex(re.sub(r"/\*.*?\*/", "", read(*path), flags=re.S), r'data-en-look="enamel"')


class Overview(unittest.TestCase):
    def setUp(self):
        self.text = read("docs", "overview.html")
        self.section = self.text.split('<section class="part" id="looks">', 1)[1].split("</section>", 1)[0]

    def test_it_has_the_line_that_switches_the_look_on(self):
        self.assertIn('<code>&lt;html data-en-look="baseline"&gt;</code>', self.section)
        self.assertIn('<a class="en-menu__item" href="#looks">Baseline look</a>', self.text)

    def test_it_says_what_the_look_changes(self):
        for needle in ("flat", "speckle", "white fill with dark text", "Nothing lifts", "ring", "2px", "accent"):
            self.assertIn(needle, self.section)

    def test_it_is_content_only(self):
        self.assertNotIn("style", self.section.replace("style Enamel", ""))
        known = set(re.findall(r"\.([a-z][\w-]*)", self.text.split("<style>", 1)[1].split("</style>", 1)[0]))
        for names in re.findall(r'class="([^"]+)"', self.section):
            self.assertTrue(set(names.split()) <= known, names)

    def test_the_look_is_never_named_after_valves_products(self):
        pairs = "".join(re.findall(r'<p class="site-note">In both looks:.*?(?=<pre)', read("docs", "components.html"), flags=re.S))
        for text in (self.section, pairs):
            self.assertNotRegex(text, r"(?i)steam|valve")


if __name__ == "__main__":
    unittest.main()
