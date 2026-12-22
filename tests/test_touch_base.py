# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #42: the touch-friendly base. Read from the files, without a browser
(tests/touch_base_check.py measures it in Firefox):

  - the components stylesheet turns selection off on the page's root, keeps
    text fields and data-en-selectable selectable, hides scrollbars both ways
    (scrollbar-width for Firefox and current Chromium, the scrollbar
    pseudo-element for older Chromium), lets lists and shelves pan by finger,
    and hides the pointer only under data-en-pointer="hidden" on the root;
  - the behaviour script stops the long-press menu for touch only, outside
    text fields and marked text, and adds no function or event to EnamelUI;
  - DESIGN.md has a Base entry in Part 3 naming all four, and the Components
    page a Base section with a scrolling list and shelf, text that can't be
    selected beside text marked selectable, and the pointer switch;
  - the version is 0.14.0 with a visual changelog entry that tells apps how
    to keep text selectable and gives the one line that hides the pointer;
  - the two new attributes are the only new names, and are listed as added
    since the rename so MIGRATION.md leaves them out.

    scripts/test.sh unit tests.test_touch_base
"""
import os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_migration  # noqa: E402
import components_page as cp  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def rules(css):
    """(selector, declarations) for each plain rule, comments removed."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(s.strip(), b.strip()) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


def all_decls(css, selector):
    """The declarations of every rule with exactly this selector."""
    return [dict((k.strip(), v.strip()) for k, v in (d.split(":", 1) for d in b.split(";") if ":" in d))
            for s, b in rules(css) if s == selector]


def decls(css, selector):
    found = all_decls(css, selector)
    if not found:
        raise AssertionError(f"no rule for {selector}")
    return found[0]


CSS = read("components", "enamel-components.css")
JS = read("components", "enamel-components.js")


class Stylesheet(unittest.TestCase):
    def test_no_selecting_on_the_root(self):
        # Several :root rules; exactly one of them is the base.
        found = [d for d in all_decls(CSS, ":root") if "user-select" in d]
        self.assertEqual(len(found), 1)
        base = found[0]
        self.assertEqual(base["user-select"], "none")
        self.assertEqual(base["-webkit-user-select"], "none")
        self.assertEqual(base["-webkit-touch-callout"], "none")
        self.assertEqual(base["-webkit-tap-highlight-color"], "transparent")

    def test_text_fields_and_marked_text_stay_selectable(self):
        sel = 'input, textarea, [contenteditable]:not([contenteditable="false"]), [data-en-selectable]'
        d = decls(CSS, sel)
        self.assertEqual(d["user-select"], "text")
        self.assertEqual(d["-webkit-user-select"], "text")

    def test_no_scrollbars_in_firefox_and_chromium(self):
        self.assertEqual(decls(CSS, ":root, :root *")["scrollbar-width"], "none")
        self.assertEqual(decls(CSS, "::-webkit-scrollbar")["display"], "none")

    def test_lists_and_shelves_pan_by_finger(self):
        self.assertEqual(decls(CSS, ".en-rows")["touch-action"], "pan-y pinch-zoom")
        self.assertIn("pan-x pan-y pinch-zoom", [d.get("touch-action") for d in all_decls(CSS, ".en-shelf")])

    def test_pointer_hidden_only_by_the_switch(self):
        d = decls(CSS, ':root[data-en-pointer="hidden"], :root[data-en-pointer="hidden"] *')
        self.assertEqual(d["cursor"], "none")
        self.assertEqual([s for s, b in rules(CSS) if "cursor" in b], [
            ':root[data-en-pointer="hidden"], :root[data-en-pointer="hidden"] *'])


class Script(unittest.TestCase):
    def test_long_press_menu_stopped_for_touch_only(self):
        self.assertIn('addEventListener("contextmenu"', JS)
        part = JS.split('addEventListener("contextmenu"', 1)[1].split("}, true);", 1)[0]
        self.assertIn('type !== "touch" && type !== "pen"', part)
        self.assertIn("[data-en-selectable]", part)
        self.assertIn("input, textarea", part)
        self.assertIn("ev.preventDefault()", part)

    def test_no_new_functions_or_events(self):
        api = JS.split("window.EnamelUI = {", 1)[1]
        self.assertEqual(sorted(set(re.findall(r"(?:^\s+|[{,]\s*)(\w+):", api, re.M))),
                         sorted(["picker", "open", "close", "up", "down", "select", "cancel", "isOpen", "toast",
                                 "show", "update", "hide", "tabs", "previous", "next"]))  # tabs since 0.24.0 (#90)
        self.assertEqual(sorted(set(re.findall(r'CustomEvent\("(en-[a-z-]+)"', JS))), ["en-cancel", "en-select"])


class Docs(unittest.TestCase):
    def test_design_md_base_entry(self):
        part3 = read("DESIGN.md").split("## Part 3: Components", 1)[1]
        self.assertLess(part3.index("### Base"), part3.index("### Hint bar"))
        base = part3.split("### Base", 1)[1].split("\n### ", 1)[0]
        for words in ("**No selecting.**", "**No visible scrollbars.**", "**Drag to scroll.**",
                      "**A switch to hide the pointer.**", "`data-en-selectable`", '`data-en-pointer="hidden"`',
                      "Firefox and in Chromium", "Text fields stay selectable"):
            with self.subTest(words=words):
                self.assertIn(words, base)

    def test_components_page_base_section(self):
        self.assertEqual(cp.MENU_SECTIONS[0], ("base", "Base"))
        page = read("docs", "components.html")
        section = page.split('<section id="base">', 1)[1].split("</section>", 1)[0]
        self.assertIn('class="site-scroller"', section)
        self.assertGreaterEqual(section.count('class="en-row"'), 6)
        self.assertGreaterEqual(section.split('class="en-shelf"', 1)[1].count('class="en-tile"'), 5)
        self.assertIn("<p data-en-selectable>", section)
        self.assertIn("data-pointer-switch", section)
        self.assertIn("data-pointer-switch", read("docs", "site.js"))


class Release(unittest.TestCase):
    def test_version_and_entry(self):
        # VERSION said 0.14.0 when this shipped; later versions keep the entry.
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 14, 0))
        log = read("CHANGELOG.md")
        entry = log.split("## 0.14.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("(visual)", entry.splitlines()[0])
        self.assertIn("**Renamed or removed: none.**", entry)
        self.assertIn("`data-en-selectable`", entry)
        self.assertIn('document.documentElement.setAttribute("data-en-pointer", "hidden");', entry)
        self.assertLess(log.index("## 0.14.0"), log.index("## 0.13.1"))

    def test_only_two_new_names(self):
        self.assertEqual(build_migration.ADDED_SINCE["0.14.0"], ["data-en-selectable", "data-en-pointer"])
        attrs = set(re.findall(r"\b(data-en-[a-z0-9-]+)", CSS))
        self.assertEqual(attrs, {"data-en-lighter", "data-en-motion", "data-en-selectable", "data-en-pointer", "data-en-look"})


if __name__ == "__main__":
    unittest.main()
