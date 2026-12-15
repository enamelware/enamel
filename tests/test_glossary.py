# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #56, How to read this guide: the page docs/how-to-read.html, second in
the menu, and the glossary it shares with DESIGN.md, both made from one data
file, docs/glossary.json, by tools/glossary_page.py. Checks that the check in
tools/check_guide.py finds what it must (an entry with no meaning, example or
place, a place or link that goes nowhere, a value typed into an example, a
token or class that doesn't exist, a value format with no entry), that the
examples' values are read from the tokens, that DESIGN.md matches the page,
and that the version is the series' next one, marked "docs".
tests/glossary_check.py checks the page's layout in Firefox.

    scripts/test.sh unit tests.test_glossary
"""
import copy, os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_design_md  # noqa: E402
import build_styleguide as sg  # noqa: E402
import check_guide as cg  # noqa: E402
import enamel_tokens as en  # noqa: E402
import glossary_page as gp  # noqa: E402
import glossary_links as gl  # noqa: E402
import release_files as rf  # noqa: E402

PERSON = re.compile(r"\b(?:I|me|my|we|We|us|our|Our|you|You|your|Your|yours)\b")
GROUPS = ["Value formats", "Token words", "States and switches", "Layout and scaling", "Enamel's own words"]
CTX = gp.Context()


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def entry(data, term):
    return next(x for x in gp.entries(data) if x["term"] == term)


def problems(data):
    return gp.problems(data, sg.MENU_PAGES, CTX)


class ThePage(unittest.TestCase):
    def setUp(self):
        self.page = read("docs/how-to-read.html")
        self.data = gp.load()

    def test_it_is_second_in_every_page_menu(self):
        self.assertEqual(sg.MENU_PAGES[0][0], "overview.html")
        self.assertEqual(sg.MENU_PAGES[1][:2], ("how-to-read.html", "How to read this guide"))
        self.assertEqual(cg.PAGES[1], "how-to-read.html")
        version = read("VERSION").strip()
        for page in cg.PAGES:
            with self.subTest(page=page):
                links = re.findall(r'<li><a class="en-menu__item" href="([^"#]+)"', sg.menu(version, page))
                self.assertEqual(links[:2], ["overview.html", "how-to-read.html"])
                self.assertIn('href="how-to-read.html"', read(f"docs/{page}"))

    def test_it_is_made_from_the_glossary_file(self):
        self.assertIn("from docs/glossary.json and tools/glossary_page.py. Do not edit by hand.", self.page)
        _, _, version = sg.build()
        self.assertEqual(self.page, sg.finish(gp.page(sg.menu(version, gp.PAGE), sg.MENU_PAGES), gp.PAGE))

    def test_it_has_both_parts_and_every_entry(self):
        self.assertIn('<section id="reading">', self.page)
        for head in ("Token tables", "Component sections", "Motion demos", "The switches"):
            self.assertIn(f"<h3>{head}</h3>", self.page)
        self.assertIn('<h2 id="glossary">Glossary</h2>', self.page)
        for x in gp.entries(self.data):
            with self.subTest(term=x["term"]):
                self.assertIn(f'id="{gp.anchor(x["term"])}"', self.page)

    def test_the_reading_part_names_what_the_pages_really_have(self):
        # The menu's four switches, the Motion page's Replay button and the Components page's parts.
        text = " ".join(p for _, paras in gp.READING for p in paras)
        for label in ("Accent", "Look", "Motion", "Lighter fallback"):
            self.assertIn(f'<p class="site-switch__label">{label}</p>', sg.menu("0", "index.html"))
            self.assertIn(f"**{label}**", text)
        self.assertIn(">Replay</button>", read("docs/motion.html"))
        self.assertIn("Press Replay", text)
        components = read("docs/components.html")
        self.assertIn('<pre class="site-code">', components)
        self.assertIn("HTML to copy", text)
        self.assertIn('class="site-looks"', components)
        index = read("docs/index.html")
        for part in ('class="tok"', 'class="val"', 'class="label"', "&rarr;"):
            self.assertIn(part, index)

    def test_the_groups_are_the_five_asked_for_each_in_alphabetical_order(self):
        self.assertEqual([g["name"] for g in self.data["groups"]], GROUPS)
        for g in gp.groups(self.data):
            keys = [gp.sort_key(x["term"]) for x in g["entries"]]
            self.assertEqual(keys, sorted(keys), g["name"])
        # On the page too, in the same order.
        on_page = re.findall(r'<div class="site-entry" id="([^"]+)">', self.page)
        self.assertEqual(on_page, [gp.anchor(x["term"]) for g in gp.groups(self.data) for x in g["entries"]])

    def test_the_menu_lists_its_parts(self):
        self.assertEqual(gp.MENU_SECTIONS, [("reading", "Reading the guide")] +
                         [(g["id"], g["name"]) for g in self.data["groups"]])

    def test_the_change_log_labels_all_have_an_entry(self):
        terms = [x["term"].lower() for x in gp.entries(self.data)]
        for label in ("visual", "breaking", "feature", "docs"):
            with self.subTest(label=label):
                self.assertIn(f"{label} (a change log label)", terms)
                self.assertTrue(any(label in labels for _, labels in gp.changelog_labels()), label)

    def test_the_steam_baseline_entry_uses_the_notices_wording(self):
        x = entry(self.data, "Steam baseline (a source label)")
        self.assertIn("designed to match Steam's Gaming Mode", read("NOTICE.md"))
        self.assertIn("designed to match Steam's Gaming Mode", x["meaning"])
        self.assertIn("not affiliated with Valve", x["meaning"])
        # The baseline look is never named after Steam or SteamOS.
        for y in gp.entries(self.data):
            text = " ".join((y["term"], y["meaning"], y["example"]))
            self.assertNotRegex(text, r"(?i)steam(?:os)?\s+look|look\s+of\s+steam", y["term"])
        self.assertNotIn("Steam", entry(self.data, "data-en-look")["meaning"])

    def test_it_speaks_as_the_project_in_plain_words(self):
        texts = [p for _, paras in gp.READING for p in paras]
        texts += [x[f] for x in gp.entries(self.data) for f in ("term", "meaning", "example")]
        for text in texts:
            self.assertNotRegex(text, PERSON)
        section = read("DESIGN.md").split(build_design_md.GLOSSARY_START, 1)[1]
        self.assertNotRegex(section, PERSON)

    def test_no_screen_size_or_device_is_named(self):
        self.assertIn(os.path.join(ROOT, "docs", "glossary.json"), cg.screen_files())
        for rel in ("docs/glossary.json", "docs/how-to-read.html"):
            self.assertEqual(cg.screen_mentions(read(rel)), [], rel)
        self.assertEqual(cg.screen_mentions(read("DESIGN.md")), [])

    def test_a_change_to_the_glossary_runs_the_page_in_firefox(self):
        for f in ("docs/glossary.json", "tools/glossary_page.py"):
            self.assertIn("how-to-read.html", cg.touched_pages([f])[0], f)


class TheCheck(unittest.TestCase):
    def setUp(self):
        self.data = gp.load()

    def test_the_glossary_has_no_problems(self):
        self.assertEqual(problems(self.data), [])

    def broken(self, term, **change):
        data = copy.deepcopy(self.data)
        entry(data, term).update(change)
        return problems(data)

    def assertFound(self, found, words):
        self.assertTrue(any(words in p for p in found), f"{words!r} not in {found}")

    def test_an_entry_without_a_meaning_an_example_or_a_place_fails(self):
        self.assertFound(self.broken("px", meaning=""), "'px': has no meaning")
        self.assertFound(self.broken("px", example=" "), "'px': has no example")
        self.assertFound(self.broken("px", where=[]), "'px': says nowhere where it appears")

    def test_a_place_that_is_not_in_the_guide_fails(self):
        self.assertFound(self.broken("px", where=["index.html#nowhere"]), "names index.html#nowhere")
        self.assertFound(self.broken("px", where=["missing.html"]), "names missing.html")
        self.assertFound(self.broken("px", where=["how-to-read.html"]), "names how-to-read.html")

    def test_a_link_to_no_entry_fails(self):
        self.assertFound(self.broken("px", meaning="See [[no such term]]."), "[[no such term]] links to no entry")
        self.assertEqual(self.broken("px", meaning="See [[REM|the other unit]]."), [])

    def test_a_value_typed_into_an_example_fails(self):
        for typed in ("4px", "0.75rem", "100ms", "1.2s", "#EE8A72", "42%", "0.17.0"):
            with self.subTest(typed=typed):
                self.assertFound(self.broken("px", example=f"`--en-focus-ring-width` is {typed}."), "types in")

    def test_a_token_or_class_that_does_not_exist_fails(self):
        self.assertFound(self.broken("px", example="{value:--en-no-such}."), "--en-no-such is not a token")
        self.assertFound(self.broken("px", example="`--en-no-such` is it."), "names --en-no-such, which is not a token")
        self.assertFound(self.broken("Row", example="`.en-no-such`."), "names the class en-no-such")
        self.assertFound(self.broken("px", example="{changelog:nonsense}."), "no change log entry is marked nonsense")
        self.assertFound(self.broken("px", example="{nonsense}."), "unknown placeholder")

    def test_a_value_format_in_the_token_tables_with_no_entry_fails(self):
        for term, fmt in (("px", "px"), ("rgba(...)", "rgba"), ("cubic-bezier(...)", "ease-in-out"),
                          ("#RRGGBB", "#RRGGBBAA"), ("ms and s", "s")):
            with self.subTest(format=fmt):
                x = entry(self.data, term)
                found = self.broken(term, formats=[f for f in x["formats"] if f != fmt])
                self.assertFound(found, f"the value format {fmt!r}")

    def test_the_value_formats_are_read_from_the_values(self):
        self.assertEqual(gp.formats_in("clamp(1.5rem, 1rem + 0.5vw, 1.8rem)"), {"clamp", "rem", "vw"})
        self.assertEqual(gp.formats_in("0px 2px 2px 0px #0000003D"), {"px", "#RRGGBBAA"})
        self.assertEqual(gp.formats_in("linear-gradient(180deg, rgba(255, 255, 255, 0.04) 0%, transparent 60%)"),
                         {"linear-gradient", "deg", "rgba", "%", "transparent"})
        self.assertEqual(gp.formats_in("ease-in-out"), {"ease-in-out"})
        self.assertEqual(gp.formats_in("steps(4) 1fr #ABC ease"), {"steps", "fr", "#RGB", "ease"})
        self.assertEqual(gp.formats_in("var(--en-grey-7)"), set())
        self.assertEqual(gp.formats_in('url("data:image/svg+xml,%3Csvg width=\'256\'%3E") 4px'), {"px"})
        self.assertEqual(gp.formats_in("1.024"), set())

    def test_check_guide_runs_the_glossary_check(self):
        self.assertIn("check_glossary()", read("tools/check_guide.py").split("def main():", 1)[1])


class Examples(unittest.TestCase):
    def test_each_value_shown_is_the_tokens_own(self):
        page = read("docs/how-to-read.html")
        design = read("DESIGN.md")
        tokens = {t["name"]: t["value"] for t in en.all_tokens(en.load())}
        shown = 0
        for x in gp.entries(gp.load()):
            for kind, arg in re.findall(r"\{(value|final):([^}]+)\}", x["example"]):
                value = tokens[arg] if kind == "value" else en.resolve(en.load(), tokens[arg])
                with self.subTest(term=x["term"], token=arg):
                    self.assertIn(f"<code>{value.replace('&', '&amp;').replace('<', '&lt;')}</code>", page)
                    self.assertIn(f"`{value}`", design)
                shown += 1
        self.assertGreater(shown, 30)

    def test_an_example_follows_a_changed_token(self):
        ctx = gp.Context()
        ctx.tokens = {**ctx.tokens, "--en-space-gap": {**ctx.tokens["--en-space-gap"], "value": "1rem"}}
        self.assertEqual(gp.render("`--en-space-gap` is {value:--en-space-gap}.", ctx, gp.load()),
                         "<code>--en-space-gap</code> is <code>1rem</code>.")
        self.assertEqual(gp.render("{px:--en-space-gap}", ctx, gp.load()), "16px")
        self.assertEqual(gp.render("{version}", ctx, gp.load()), read("VERSION").strip())
        self.assertEqual(gp.render("{count:tokens}", ctx, gp.load()), str(len(ctx.tokens)))

    def test_links_and_marks_become_html_and_markdown(self):
        data = gp.load()
        self.assertEqual(gp.render("[[rem|grows]] and **Look** and `a<b`", CTX, data),
                         '<a class="site-term" href="#term-rem">grows</a> and <b>Look</b> and <code>a&lt;b</code>')
        self.assertEqual(gp.render("[[rem|grows]] and `a<b` {value:--en-radius}", CTX, data, md=True),
                         "grows and `a<b` `2px`")


class DesignMd(unittest.TestCase):
    def test_the_glossary_in_design_md_matches_the_page(self):
        design = read("DESIGN.md")
        self.assertEqual(design.count(build_design_md.GLOSSARY_START), 1)
        self.assertEqual(build_design_md.expected(design), design, "run python3 tools/build_design_md.py")
        section = design.split(build_design_md.GLOSSARY_START, 1)[1].split(build_design_md.GLOSSARY_END, 1)[0]
        page = read("docs/how-to-read.html")
        data = gp.load()
        md_terms = re.findall(r"^- \*\*(.+?)\*\*: ", section, re.M)
        page_terms = re.findall(r'<div class="site-entry" id="[^"]+"><dt>(.+?)</dt>', page)
        self.assertEqual(md_terms, [x["term"] for g in gp.groups(data) for x in g["entries"]])
        self.assertEqual(len(page_terms), len(md_terms))
        self.assertEqual(re.findall(r"^### (.+)$", section, re.M), GROUPS)

    def test_a_second_build_changes_nothing(self):
        design = read("DESIGN.md")
        self.assertEqual(build_design_md.expected(build_design_md.expected(design)), design)


class Version(unittest.TestCase):
    def test_it_is_the_series_next_minor_version_marked_docs(self):
        # 0.18.0 is the series' version; later versions have entries of their own.
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 18, 0))
        entry_ = rf.changelog_entry("0.18.0")
        self.assertEqual(entry_["kind"], "docs")
        self.assertIn("#56", entry_["notes"])
        self.assertIn("**Renamed or removed: none.**", entry_["notes"])
        self.assertIn("Apps need to change nothing", entry_["notes"])


class TheOverviewPage(unittest.TestCase):
    def test_only_its_menu_changed(self):
        # #57 adds its links to the glossary and its intro line by hand: those are
        # taken out on both sides too (tests/test_glossary_links.py checks them).
        main = subprocess.run(["git", "show", "origin/main:docs/overview.html"], cwd=ROOT, capture_output=True,
                              text=True)
        if main.returncode != 0:
            self.skipTest("no origin/main in this clone")
        outside = lambda t: gl.unlinked(re.sub(re.escape(sg.MENU_START) + ".*?" + re.escape(sg.MENU_END), "", t,
                                               flags=re.S))
        self.assertEqual(outside(read("docs/overview.html")), outside(main.stdout))


if __name__ == "__main__":
    unittest.main()
