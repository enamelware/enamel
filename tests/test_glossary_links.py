# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #57, glossary links: the first use of each glossary term on every
style guide page links to its entry on "How to read this guide", and each
page's intro has the line "New to these terms? See How to read this guide."
(tools/glossary_links.py, run by tools/build_styleguide.py; added by hand to
the Overview page). Checks that every page passes, that the check in
tools/check_guide.py fails on a page that uses a term without linking its
first use and on a link to an entry that doesn't exist, where links don't go
(headings, the menu, code, the HTML to copy, working examples, text already a
link, the glossary's own entry titles), that an everyday word the glossary's
wordings leave out is left alone, that the links are plain links with a quiet
dotted underline that is never the accent colour and never sit on an accent
background (where the accent focus ring would vanish), and that the Overview page
changed only by its links and its intro line. Issue #76 adds TheGlossaryPage:
on the glossary page no entry links to itself, and its intro and "Reading the
guide" link each term once.
tests/glossary_links_check.py checks the links in Firefox.

    scripts/test.sh unit tests.test_glossary_links
"""
import copy, os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_styleguide as sg  # noqa: E402
import check_guide as cg  # noqa: E402
import glossary_links as gl  # noqa: E402
import glossary_page as gp  # noqa: E402
import release_files as rf  # noqa: E402

DATA = gp.load()


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def page(body, intro=True):
    """A small test page: a title, an intro paragraph, the intro line and then body."""
    return (f"<!doctype html><html><head><title>Token test</title></head><body><nav>Tokens and focus</nav>"
            f"<main><h1>Test</h1><p>A page for the test.</p>{chr(10) + gl.INTRO if intro else ''}"
            f"<h2>Part</h2>{body}</main></body></html>")


def link(term, words=None, page_name="index.html"):
    return f'<a class="site-term" href="{gl.href_for(term, page_name)}">{words or term}</a>'


class EveryPage(unittest.TestCase):
    def test_every_page_links_the_first_use_of_each_term(self):
        for p in cg.PAGES:
            with self.subTest(page=p):
                text = read(f"docs/{p}")
                self.assertEqual(gl.problems(text, p, DATA), [])
                self.assertGreater(len(gl.linked_terms(text, p, DATA)), 3)

    def test_every_page_but_the_glossary_has_the_intro_line(self):
        self.assertEqual(gl.INTRO, '<p>New to these terms? See <a href="how-to-read.html">How to read this guide</a>.</p>')
        for p in cg.PAGES:
            with self.subTest(page=p):
                text = read(f"docs/{p}")
                self.assertEqual(text.count(gl.INTRO), 0 if p == gp.PAGE else 1)
                if p != gp.PAGE:
                    self.assertLess(text.index("</h1>"), text.index(gl.INTRO))

    def test_the_build_writes_the_links_and_a_second_run_changes_nothing(self):
        page_text, _, version = sg.build()
        self.assertIn('<a class="site-term" href="how-to-read.html#term-token">token</a>', page_text)
        for path, text in [(sg.OUT, page_text)] + sg.other_pages(version):
            name = os.path.basename(path)
            with self.subTest(page=name):
                self.assertEqual(read(f"docs/{name}"), text)
                again = gl.link_page(text, name, DATA)
                self.assertEqual(again, text)

    def test_check_guide_runs_the_link_check_and_a_change_runs_every_page_in_firefox(self):
        self.assertIn("check_glossary_links()", read("tools/check_guide.py").split("def main():", 1)[1])
        self.assertEqual(cg.touched_pages(["tools/glossary_links.py"])[0], cg.PAGES)
        self.assertIn("how-to-read.html", cg.touched_pages(["docs/glossary.json"])[0])


class TheCheck(unittest.TestCase):
    def assertFound(self, found, words):
        self.assertTrue(any(words in p for p in found), f"{words!r} not in {found}")

    def test_a_term_used_without_linking_its_first_use_fails(self):
        text = page("<p>Every token has a name.</p>")
        self.assertFound(gl.problems(text, "index.html", DATA), "uses the glossary term 'Token' without linking its first use")
        # Linking a later use is not enough: the first use must be the link.
        later = page(f"<p>Every token has a name.</p><p>A {link('Token')} again.</p>")
        self.assertFound(gl.problems(later, "index.html", DATA), "'Token' without linking its first use")
        self.assertEqual(gl.problems(gl.link_page(text, "index.html", DATA), "index.html", DATA), [])

    def test_a_link_to_an_entry_that_does_not_exist_fails(self):
        text = page('<p>A <a class="site-term" href="how-to-read.html#term-no-such-thing">thing</a>.</p>')
        self.assertFound(gl.problems(text, "index.html", DATA), "which is no glossary entry")
        # On another page, a link to the entry has to name the glossary's page.
        text = page('<p>A <a class="site-term" href="#term-token">token</a>.</p>')
        self.assertFound(gl.problems(text, "index.html", DATA), "which is no glossary entry")

    def test_a_term_linked_twice_fails(self):
        text = page(f"<p>{link('Token', 'token')} and {link('Token', 'tokens')}.</p>")
        self.assertFound(gl.problems(text, "index.html", DATA), "links 'Token' 2 times")

    def test_a_link_in_a_heading_an_example_or_code_fails(self):
        for where in ("<h3>{}</h3>", '<div class="site-stage">{}</div>', '<div class="en-sectionheader">{}</div>',
                      "<code>{}</code>"):
            with self.subTest(where=where):
                text = page(where.format(link("Token", "token")))
                self.assertFound(gl.problems(text, "index.html", DATA), "which is not ordinary text")

    def test_a_missing_intro_line_fails_and_the_glossary_page_has_none(self):
        self.assertFound(gl.problems(page("<p>Plain words.</p>", intro=False), "index.html", DATA),
                         "does not have the line")
        self.assertFound(gl.problems(page("<p>Plain words.</p>"), gp.PAGE, DATA), "leads to the page itself")
        self.assertEqual(gl.problems(page("<p>Plain words.</p>", intro=False), gp.PAGE, DATA), [])


class WhereLinksGo(unittest.TestCase):
    def linked(self, body, page_name="index.html"):
        out = gl.link_page(page(body), page_name, DATA)
        return re.findall(r'<a class="site-term" href="([^"]*)">([^<]*)</a>', out), out

    def test_only_the_first_use_is_linked(self):
        links, _ = self.linked("<p>A token, a token and two tokens.</p>")
        self.assertEqual(links, [("how-to-read.html#term-token", "token")])

    def test_never_in_headings_the_menu_code_examples_buttons_or_links(self):
        body = ("<h3>Token</h3><pre class=\"site-code\"><code>token</code></pre><code>token</code>"
                '<div class="site-stage"><p>token</p></div><div class="en-sectionheader">token</div>'
                '<button>token</button><a href="index.html">token</a><div role="img">token</div>'
                '<figure class="site-state"><figcaption>Tokens</figcaption></figure>')
        links, _ = self.linked(body)
        # The menu holds "Tokens and focus" and the title "Token test": neither is linked.
        self.assertEqual(links, [("how-to-read.html#term-token", "Tokens")])

    def test_an_everyday_word_the_wordings_leave_out_is_not_linked(self):
        x = next(e for e in gp.entries(DATA) if e["term"] == "Gap")
        self.assertNotIn("gaps", x["wordings"])
        links, out = self.linked("<p>Gaps are filed as issues.</p>")
        self.assertEqual(links, [])
        self.assertEqual(gl.problems(out, "index.html", DATA), [])
        links, _ = self.linked("<p>The gap between tiles.</p>")
        self.assertEqual([w for _, w in links], ["gap", "tiles"])
        # A row in a table is not a list row.
        links, _ = self.linked("<p>The accent row of the table.</p>")
        self.assertEqual([w for _, w in links], ["accent"])

    def test_the_longest_wording_wins_and_the_first_letter_is_either_case(self):
        links, _ = self.linked("<p>Destructive row, then a list row. Focus, then focus.</p>")
        self.assertEqual(links, [("how-to-read.html#term-destructive-row", "Destructive row"),
                                 ("how-to-read.html#term-row", "list row"), ("how-to-read.html#term-focus", "Focus")])
        links, _ = self.linked("<p>FOCUS in capitals is not a wording.</p>")
        self.assertEqual(links, [])

    def test_whole_words_only_and_the_text_is_kept_as_written(self):
        links, out = self.linked("<p>The user&#x27;s text size, 16px, focus-visible, aria-pressed.</p>")
        self.assertIn(link("User's text size", "user&#x27;s text size"), out)
        self.assertEqual([w for _, w in links], ["user&#x27;s text size", "focus-visible", "aria-pressed"])

    def test_on_the_glossary_page_links_stay_on_the_page_and_entry_titles_are_not_linked(self):
        body = '<dl><div class="site-entry" id="term-token"><dt>Token</dt><dd>A named value.</dd></div></dl><p>A token.</p>'
        links, _ = self.linked(body, gp.PAGE)
        self.assertEqual(links, [("#term-token", "token")])
        text = read(f"docs/{gp.PAGE}")
        self.assertNotRegex(text, r"<dt>[^<]*<a ")
        self.assertNotIn('href="how-to-read.html#term-', text)


def glossary_page(reading, entries=""):
    """A small glossary page: its intro, a "Reading the guide" section, then its entries."""
    return page(f'<section id="reading"><h2>Reading the guide</h2>{reading}</section>'
                f'<h2 id="glossary">Glossary</h2><dl class="site-glossary">{entries}</dl>', intro=False)


def entry(term, meaning):
    return f'<div class="site-entry" id="{gp.anchor(term)}"><dt>{term}</dt><dd>{meaning}</dd></div>'


class TheGlossaryPage(unittest.TestCase):
    """Issue #76, from the series review of #56 and #57: on the glossary page no
    entry links to itself, and its intro and "Reading the guide" link each term
    once; links between different entries stay."""

    def assertFound(self, found, words):
        self.assertTrue(any(words in p for p in found), f"{words!r} not in {found}")

    def links(self, text):
        return re.findall(r'<a class="site-term" href="([^"]*)">([^<]*)</a>', text)

    def test_the_built_page_has_no_self_link_and_one_link_per_term_outside_its_entries(self):
        text = read(f"docs/{gp.PAGE}")
        for anchor, inside in re.findall(r'<div class="site-entry" id="([^"]+)">(.*?)</div>', text):
            with self.subTest(entry=anchor):
                self.assertNotIn(f'href="#{anchor}"', inside)
        outside = re.sub(r'<div class="site-entry".*?</div>', "", text.split("<main", 1)[1], flags=re.S)
        hrefs = [href for href, _ in self.links(outside)]
        self.assertEqual(sorted(set(h for h in hrefs if hrefs.count(h) > 1)), [])
        # The words the review found still read the same, without their extra links.
        for words in ("Every size is a multiple of 4:", "A version marked breaking renames", "<dd>Milliseconds and seconds",
                      "starts with --en-, so", "only one element has the focus at a time", "(the lighter fallback)"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_a_self_link_fails(self):
        body = glossary_page("", entry("Token", f'A named value. See {link("Token", "token", gp.PAGE)}.'))
        self.assertFound(gl.problems(body, gp.PAGE, DATA), "links 'token' inside its own entry, 'Token'")
        fine = glossary_page(f"<p>Each {link('Token', 'token', gp.PAGE)}.</p>",
                             entry("Token", "A named value.") + entry("Semantic token",
                                                                      f'A {link("Token", "token", gp.PAGE)} for a job.'))
        self.assertEqual(gl.problems(fine, gp.PAGE, DATA), [])

    def test_a_term_linked_twice_in_the_intro_or_reading_the_guide_fails(self):
        twice = glossary_page(f"<p>{link('Token', 'tokens', gp.PAGE)} and {link('Token', 'token', gp.PAGE)}.</p>")
        self.assertFound(gl.problems(twice, gp.PAGE, DATA),
                         "links 'Token' 2 times in its intro and \"Reading the guide\"")
        in_intro = page(f'<p>Read the {link("Token", "tokens", gp.PAGE)}.</p><section id="reading"><h2>Reading the guide'
                        f'</h2><p>Each {link("Token", "token", gp.PAGE)}.</p></section>', intro=False)
        self.assertFound(gl.problems(in_intro, gp.PAGE, DATA), "links 'Token' 2 times")
        # Links between entries are not counted.
        between = glossary_page(f"<p>Each {link('Token', 'token', gp.PAGE)}.</p>",
                                entry("Semantic token", f'A {link("Token", "token", gp.PAGE)}.')
                                + entry("Ink", f'Not a {link("Token", "token", gp.PAGE)} name.'))
        self.assertEqual(gl.problems(between, gp.PAGE, DATA), [])

    def test_the_linker_never_links_a_term_inside_its_own_entry(self):
        body = glossary_page("", entry("Token", "A named value: a token.") + entry("Semantic token", "A token for a job."))
        out = gl.link_page(body, gp.PAGE, DATA)
        self.assertEqual(self.links(out), [("#term-token", "token")])
        self.assertIn("A named value: a token.", out)
        self.assertIn(f'A {link("Token", "token", gp.PAGE)} for a job.', out)
        self.assertEqual(gl.problems(out, gp.PAGE, DATA), [])

    def test_the_linker_keeps_only_the_first_link_outside_the_entries(self):
        hand = link("Token", "tokens", gp.PAGE)
        body = glossary_page(f"<p>The tokens.</p><p>Each of the {hand} again, and {hand}.</p>",
                             entry("Semantic token", f'A {link("Token", "token", gp.PAGE)}.'))
        out = gl.link_page(body, gp.PAGE, DATA)
        self.assertIn(f"<p>The {link('Token', 'tokens', gp.PAGE)}.</p><p>Each of the tokens again, and tokens.</p>", out)
        # The link between entries stays.
        self.assertIn(f'A {link("Token", "token", gp.PAGE)}.', out)
        self.assertEqual(gl.problems(out, gp.PAGE, DATA), [])
        self.assertEqual(gl.link_page(out, gp.PAGE, DATA), out)
        # On other pages, hand-written links are left as they are; the check reports any repeat there.
        other = page(f"<p>{link('Token', 'tokens')} and {link('Token', 'tokens')}.</p>")
        self.assertEqual(gl.link_page(other, "index.html", DATA), other)


class TheWordings(unittest.TestCase):
    def test_every_entry_has_wordings_and_none_is_shared(self):
        self.assertEqual(gl.wording_problems(DATA), [])
        data = copy.deepcopy(DATA)
        gp.entries(data)[0]["wordings"] = []
        self.assertTrue(any("has no wordings" in p for p in gl.wording_problems(data)))
        data = copy.deepcopy(DATA)
        gp.entries(data)[0]["wordings"] = ["token"]
        self.assertTrue(any("the wording 'token' also belongs to" in p for p in gl.wording_problems(data)))

    def test_the_everyday_words_are_narrowed(self):
        words = {x["term"]: x["wordings"] for x in gp.entries(DATA)}
        self.assertEqual(words["Gap"], ["gap"])
        self.assertNotIn("row", words["Row"])
        self.assertIn("focus", words["Focus"])
        self.assertIn("tile", words["Tile"])


class TheLinksLook(unittest.TestCase):
    def rule(self, selector):
        css = cg.strip_comments(read("docs/site.css"))
        m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
        self.assertIsNotNone(m, selector)
        return m.group(1)

    def test_a_quiet_dotted_underline_never_in_the_accent(self):
        rule = self.rule("a.site-term")
        self.assertIn("text-decoration-style: dotted", rule)
        self.assertIn("text-decoration-color: var(--en-text-muted)", rule)
        self.assertIn("color: inherit", rule)
        self.assertNotIn("accent", rule)
        self.assertNotIn("focus", rule)

    def test_focus_shows_the_ring(self):
        rule = self.rule("a.site-term:focus-visible")
        self.assertIn("outline: var(--en-focus-ring-width) solid var(--en-focus-ring)", rule)

    @staticmethod
    def accent_classes(css):
        """The classes a stylesheet paints with the accent as their background (the last part of each selector)."""
        out = set()
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", cg.strip_comments(css)):
            if re.search(r"background(?:-color)?\s*:\s*var\(--en-accent\)", body):
                for one in sel.split(","):
                    last = re.split(r"[\s>+~]+", one.strip())[-1]
                    out |= set(re.findall(r"\.([\w-]+)", last))
        return out

    def links_on_the_accent(self, text):
        """The words of each link to the glossary that sits inside an element with an accent background."""
        hot = self.accent_classes(read("docs/site.css") + "".join(re.findall(r"<style>(.*?)</style>", text, re.S)))
        stack, out = [], []
        for m in gl.TOKEN.finditer(text):
            if not m.group(2):
                continue
            closing, tag, rest = m.group(1) == "/", m.group(2).lower(), m.group(3)
            if closing:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        del stack[i:]
                        break
                continue
            if tag in gl.VOID or rest.rstrip().endswith("/"):
                continue
            classes = set((gl.attrs(rest).get("class") or "").split())
            if tag == "a" and gl.CLASS in classes and any(s[1] & hot for s in stack):
                out.append(re.sub(r"<[^>]+>", "", text[m.end():text.find("</a>", m.end())]))
            stack.append((tag, classes))
        return out

    def test_no_link_sits_on_an_accent_background(self):
        # The focus ring is the accent, so on an accent background it would disappear.
        self.assertIn("coral-block", self.accent_classes(read("docs/overview.html")))
        for p in cg.PAGES:
            with self.subTest(page=p):
                self.assertEqual(self.links_on_the_accent(read(f"docs/{p}")), [])
        # The test itself catches one, and the links never go there.
        hot = page(f'<style>.hot {{ background: var(--en-accent); }}</style><div class="hot"><p>A {link("Token", "token")}.</p></div>')
        self.assertEqual(self.links_on_the_accent(hot), ["token"])
        self.assertNotIn("site-term", gl.link_page(page('<div class="coral-block"><span>Labels use the accent ink.</span></div>'),
                                                   "index.html", DATA))

    def test_plain_links_that_work_without_scripts(self):
        ids = set(re.findall(r'\sid="([^"]+)"', read(f"docs/{gp.PAGE}")))
        for p in cg.PAGES:
            text = read(f"docs/{p}")
            for tag, href in re.findall(r'(<a class="site-term" href="([^"]*)"[^>]*>)', text):
                with self.subTest(page=p, href=href):
                    self.assertNotRegex(tag, r"\son\w+=")
                    self.assertIn(href.split("#", 1)[1], ids)
        self.assertNotIn("site-term", read("docs/site.js"))
        self.assertNotIn("site-term", read("components/enamel-components.js"))


class TheOverviewPage(unittest.TestCase):
    def test_only_its_links_and_intro_line_were_added(self):
        text = read("docs/overview.html")
        self.assertIn('<a class="site-term" href="how-to-read.html#term-accent">accent</a>', text)
        before = subprocess.run(["git", "show", "origin/main:docs/overview.html"], cwd=ROOT, capture_output=True,
                                text=True)
        if before.returncode != 0:
            self.skipTest("no origin/main in this clone")
        outside = lambda t: re.sub(re.escape(sg.MENU_START) + ".*?" + re.escape(sg.MENU_END), "", t, flags=re.S)
        self.assertEqual(outside(gl.unlinked(text)), outside(gl.unlinked(before.stdout)))
        # The build never rewrites it: it only writes the menu.
        self.assertNotIn("overview.html", [os.path.basename(p) for p, _ in sg.other_pages("0")])


class Version(unittest.TestCase):
    def test_the_series_version_says_what_this_adds(self):
        notes = rf.changelog_entry("0.18.0")["notes"]
        self.assertEqual(rf.changelog_entry("0.18.0")["kind"], "docs")
        self.assertIn("#57", notes)
        self.assertIn("Apps need to change nothing", notes)


if __name__ == "__main__":
    unittest.main()
