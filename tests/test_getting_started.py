# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #60, easy to adopt: the getting-started guide (docs/getting-started.md),
its style guide page, the example page (examples/minimal.html) and the README's
"Use Enamel in a project" section. Everything here runs without a
connection; tests/getting_started_check.py loads the example from the CDN and
in Firefox, and follows the links that leave the repo.

    scripts/test.sh unit tests.test_getting_started
"""
import html.parser, os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_styleguide as sg  # noqa: E402
import check_guide as cg  # noqa: E402
import getting_started_page as gs  # noqa: E402
import release_check  # noqa: E402

FILES = ["tokens/enamel.css", "components/enamel-components.css", "components/enamel-components.js"]
PERSON = re.compile(r"\b(?:I|me|my|we|We|us|our|Our|you|You|your|Your|yours)\b")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30)


def tags():
    """The released versions, as (major, minor, patch), from the tags this clone has."""
    out = git("tag", "--list", "v*").stdout.split()
    return sorted(tuple(int(n) for n in t[1:].split(".")) for t in out if re.fullmatch(r"v\d+\.\d+\.\d+", t))


def version(text):
    return tuple(int(n) for n in text.strip().split("."))


def readme_section():
    return read("README.md").split("## Use Enamel in a project", 1)[1].split("\n## ", 1)[0]


def links(text):
    """Every [text](address) in Markdown, images included."""
    return re.findall(r"!?\[[^\]]*\]\(([^)\s]+)\)", text)


def anchors(rel):
    """The heading anchors GitHub gives a Markdown file, or the ids in a page."""
    text = read(rel)
    if rel.endswith(".html"):
        return set(re.findall(r'\sid="([^"]+)"', text))
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}


class Loads(html.parser.HTMLParser):
    """What a page loads: stylesheets, scripts and images, with their addresses."""

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "stylesheet" or tag in ("script", "img", "iframe", "source"):
            if a.get("href") or a.get("src"):
                self.found.append((tag, a.get("href") or a.get("src")))


def loads(text):
    p = Loads()
    p.feed(text)
    return p.found


def tag_commit(v):
    """The commit the tag of version v points at, or None if there is no such tag."""
    out = git("rev-parse", "--verify", "--quiet", f"v{v}^{{commit}}")
    return out.stdout.strip() if out.returncode == 0 else None


class PinnedVersion(unittest.TestCase):
    def setUp(self):
        self.guide, self.example = read("docs/getting-started.md"), read("examples/minimal.html")

    def test_the_guide_and_the_example_load_and_name_one_and_the_same_version(self):
        guide, example = gs.pinned(self.guide), gs.pinned(self.example)
        self.assertEqual(len(guide), 1, f"the guide loads Enamel from more than one commit, or none: {guide}")
        self.assertEqual(guide, example, "the guide and the example load different commits")
        self.assertEqual(len(gs.named(self.guide)), 1, f"the guide names more than one version: {gs.named(self.guide)}")
        self.assertEqual(gs.named(self.guide), gs.named(self.example), "the guide and the example name different versions")
        self.assertIn(f"`v{gs.named(self.guide)[0]}`", self.guide, "the guide doesn't name the tag it loads")

    def test_they_load_the_commit_of_the_version_they_name_which_has_the_baseline_look(self):
        if not tags():
            self.skipTest("this clone has no tags: run git fetch --tags origin to check the pinned version")
        v, commit = gs.named(self.example)[0], gs.pinned(self.example)[0]
        self.assertIsNotNone(tag_commit(v), f"v{v} was never tagged, so it was never released")
        self.assertEqual(commit, tag_commit(v), f"the CDN lines load {commit}, not the commit tagged v{v}")
        for rel in FILES:
            with self.subTest(file=rel):
                self.assertEqual(git("cat-file", "-e", f"{commit}:{rel}").returncode, 0, f"{rel} is not in v{v}")
        self.assertIn('[data-en-look="baseline"]', git("show", f"{commit}:tokens/enamel.css").stdout,
                      f"v{v} has no baseline look")

    def test_the_version_is_the_newest_release_before_this_one(self):
        known = tags()
        if not known:
            self.skipTest("this clone has no tags: run git fetch --tags origin to check the pinned version")
        newest = max(t for t in known if t < version(read("VERSION")))
        self.assertEqual(version(gs.named(self.example)[0]), newest,
                         "the guide and the example must load the newest released version before VERSION "
                         f"({'.'.join(map(str, newest))}): move both to it, as docs/release-files.md says")

    def test_the_cdn_lines_load_the_three_files_in_order(self):
        for rel, text in (("docs/getting-started.md", self.guide), ("examples/minimal.html", self.example)):
            found = re.findall(re.escape(gs.CDN) + r"[0-9a-f]{40}/([\w/.-]+)", text)
            with self.subTest(file=rel):
                self.assertEqual(found[:3], FILES)
        commit = gs.pinned(self.example)[0]
        self.assertEqual([a for _, a in loads(self.example)], [f"{gs.CDN}{commit}/{f}" for f in FILES],
                         "the example loads something besides Enamel's three files from the CDN")

    def test_the_tags_and_versions_read_back(self):
        self.assertEqual(gs.pinned(f"{gs.CDN}{'a' * 40}/x {gs.CDN}v1.2.3/y"), ["a" * 40])
        self.assertEqual(gs.named("Enamel 1.2.3 and Enamel 1.2.3, not Enamel's 2.0.0"), ["1.2.3"])


class Guide(unittest.TestCase):
    def setUp(self):
        self.guide = read("docs/getting-started.md")

    def test_it_covers_every_part_the_issue_asks_for(self):
        titles = [t for _, t in gs.sections(self.guide)]
        self.assertEqual(titles, ["Loading Enamel", "The smallest page that works", "Marking focus",
                                  "Accent, motion and look", "What Enamel does and doesn't do", "Pinning a version",
                                  "Where to get it", "Tested in", "The notice"])

    def section(self, title):
        return self.guide.split(f"## {title}\n", 1)[1].split("\n## ", 1)[0]

    def test_loading_says_what_the_cdn_sees_and_how_to_avoid_it(self):
        part = self.section("Loading Enamel")
        self.assertIn("contacts jsDelivr", part)
        self.assertIn("copy the files instead", part)
        self.assertIn("releases/latest", part)

    def test_focus_names_both_ways(self):
        part = self.section("Marking focus")
        self.assertIn(":focus-visible", part)
        self.assertIn('data-focused="true"', part)

    def test_accent_motion_and_look(self):
        part = self.section("Accent, motion and look")
        for words in ("data-en-accent", "--en-accent:", "--en-accent-ink:", "data-en-motion", 'data-en-look="baseline"',
                      "getting-started/enamel-look.png", "getting-started/baseline-look.png"):
            self.assertIn(words, part)

    def test_what_it_does_and_leaves_to_each_app(self):
        part = self.section("What Enamel does and doesn't do")
        self.assertIn("**Read controllers.**", part)
        self.assertIn("**Move focus.**", part)
        self.assertIn("picker and the toast", part)

    def test_where_to_get_it_says_not_on_npm_and_marks_the_penpot_placeholder(self):
        part = self.section("Where to get it")
        self.assertIn("isn't on npm", part)
        self.assertIn('"Enamel - Design System"', part)
        self.assertIn(gs.PENPOT_PLACEHOLDER, part)
        self.assertIn("https://enamelware.github.io/enamel/", part)

    def test_tested_in_names_browsers_never_a_device_and_says_safari_is_untested(self):
        part = self.section("Tested in")
        self.assertRegex(part, r"\*\*Firefox \d+ ")
        self.assertIn("**Safari:** untested", part)
        self.assertIn("color-mix()", part)
        self.assertIn("CSS zoom", part)
        self.assertEqual(cg.screen_mentions(part), [])

    def test_the_notice(self):
        part = self.section("The notice")
        self.assertIn("designed to match Steam's Gaming Mode, and is not affiliated with Valve", part)
        self.assertIn(cg.TRADEMARK, part)

    def test_the_plain_look_is_called_baseline_never_after_steam(self):
        for rel in ("docs/getting-started.md", "examples/minimal.html", "README.md"):
            with self.subTest(file=rel):
                self.assertNotRegex(read(rel), r"(?i)\bsteam(?:os)?(?:'s)?\s+(?:look|style|theme)\b")

    def test_it_speaks_as_the_project(self):
        found = [line for line in self.guide.splitlines() if PERSON.search(line)]
        self.assertEqual(found, [])

    def test_every_link_inside_the_repo_works(self):
        for text, base in ((self.guide, "docs"), (readme_section(), "")):
            for address in links(text):
                if re.match(r"[a-z]+:", address):
                    continue
                path, _, anchor = address.partition("#")
                rel = os.path.normpath(os.path.join(base, path)) if path else None
                with self.subTest(link=address):
                    self.assertTrue(rel and os.path.exists(os.path.join(ROOT, rel)), f"{address}: no such file")
                    if anchor:
                        self.assertIn(anchor, anchors(rel))


class Page(unittest.TestCase):
    def setUp(self):
        self.page = read("docs/getting-started.html")

    def test_it_is_in_every_page_menu(self):
        self.assertIn("getting-started.html", cg.PAGES)
        for page in cg.PAGES:
            with self.subTest(page=page):
                self.assertIn('href="getting-started.html"', read(f"docs/{page}"))
        # Third, after the Overview and How to read this guide (#56).
        self.assertEqual(sg.MENU_PAGES[2][:2], ("getting-started.html", "Getting started"))

    def test_it_is_made_from_the_guide(self):
        self.assertIn("from docs/getting-started.md. Do not edit by hand.", self.page)
        for sid, title in gs.sections(read("docs/getting-started.md")):
            self.assertIn(f'<section id="{sid}">', self.page)
        self.assertIn(gs.PENPOT_PLACEHOLDER, self.page)

    def test_it_loads_only_its_own_files(self):
        for tag, address in loads(self.page):
            with self.subTest(address=address):
                self.assertNotRegex(address, r"^[a-z]+:|^/", "the style guide loads only its own files")
                self.assertTrue(os.path.exists(os.path.normpath(os.path.join(ROOT, "docs", address))))

    def test_links_to_other_repo_files_open_on_github(self):
        self.assertEqual(gs.href("../DESIGN.md"), gs.REPO_FILES + "DESIGN.md")
        self.assertEqual(gs.href("release-files.md"), gs.REPO_FILES + "docs/release-files.md")
        self.assertEqual(gs.href("components.html"), "components.html")
        self.assertEqual(gs.href("../examples/minimal.html"), "../examples/minimal.html")
        self.assertEqual(gs.href("https://example.com/a.md"), "https://example.com/a.md")
        for address in re.findall(r'href="' + re.escape(gs.REPO_FILES) + r'([^"#]+)', self.page):
            with self.subTest(file=address):
                self.assertTrue(os.path.exists(os.path.join(ROOT, address)))

    def test_its_prose_speaks_as_the_project(self):
        prose = re.sub(r"<pre.*?</pre>", "", self.page, flags=re.S)
        found = [t for t in re.findall(r"<(?:p|li|h\d|figcaption)>(.*?)</", prose, re.S) if PERSON.search(t)]
        self.assertEqual(found, [])

    def test_the_markdown_parts_it_reads(self):
        out = gs.blocks(["Text with `code`, **bold** and [a link](https://example.com/).", "",
                         "- one", "  more of one", "- two", "", "1. first", "2. second", "", "```", "<b>", "```"])
        self.assertEqual(out, '<p>Text with <code>code</code>, <strong>bold</strong> and '
                              '<a href="https://example.com/">a link</a>.</p>\n'
                              "<ul>\n<li>one more of one</li>\n<li>two</li>\n</ul>\n"
                              "<ol>\n<li>first</li>\n<li>second</li>\n</ol>\n"
                              '<pre class="site-code"><code>&lt;b&gt;</code></pre>')

    def test_two_screenshots_of_different_looks(self):
        shots = [os.path.join(ROOT, "docs", "getting-started", f"{look}-look.png") for look in ("enamel", "baseline")]
        data = []
        for path in shots:
            with open(path, "rb") as f:
                data.append(f.read())
            self.assertTrue(data[-1].startswith(b"\x89PNG"), path)
            self.assertIn(os.path.relpath(path, ROOT), release_check.ASSETS)
        self.assertNotEqual(data[0], data[1])

    def test_the_screenshots_stand_one_above_the_other_across_the_column(self):
        """#60 feedback: side by side in the App artwork page's grid, each screenshot
        got a quarter of the column. tests/getting_started_check.py measures them in Firefox."""
        figures = re.findall(r'<div class="([^"]+)">\s*((?:<figure.*?</figure>\s*)+)</div>', self.page, re.S)
        self.assertEqual(len(figures), 1)
        self.assertEqual(figures[0][0], "site-arts site-arts--stacked")
        self.assertEqual(len(re.findall(r'<img src="getting-started/(?:enamel|baseline)-look\.png"', figures[0][1])), 2)
        rules = dict((sel.strip(), body) for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", cg.strip_comments(read("docs/site.css"))))
        self.assertIn("grid-template-columns: minmax(0, 1fr)", rules[".site-arts--stacked"])
        self.assertIn("max-width: 100%", rules[".site-arts--stacked .site-art__frame img"])
        self.assertIn("width: auto", rules[".site-arts--stacked .site-art__frame img"])


class Example(unittest.TestCase):
    def setUp(self):
        self.page = read("examples/minimal.html")

    def test_it_shows_each_part(self):
        for words in ('class="en-rows"', 'class="en-row"', 'class="en-button en-button--primary"', 'class="en-toggle"',
                      'class="en-dialog"', 'class="en-picker"', "EnamelUI.toast.show", "EnamelUI.picker.open",
                      'class="en-hintbar"'):
            self.assertIn(words, self.page)

    def test_its_arrow_keys_move_focus_and_leave_the_open_picker_alone(self):
        script = self.page.split("<script>", 1)[1]
        for words in ("ArrowDown", "ArrowUp", "ArrowLeft", "ArrowRight", "EnamelUI.picker.isOpen()", ".focus()",
                      'setAttribute("data-focused", "true")'):
            self.assertIn(words, script)

    def test_it_loads_nothing_but_enamel_from_the_cdn(self):
        addresses = re.findall(r"https?://[^\s\"'<>)]+", self.page)
        self.assertTrue(addresses)
        for address in addresses:
            self.assertTrue(address.startswith(gs.CDN), address)

    def test_its_content_is_invented_and_names_nothing_of_valve(self):
        self.assertNotRegex(self.page, r"(?i)\b(?:steam|valve|gaming mode)\b")
        self.assertIn("Seed library", self.page)

    def test_it_carries_the_licence_header(self):
        self.assertIn("SPDX-License-Identifier: MIT", self.page)


class CdnCheck(unittest.TestCase):
    """The slower check (tests/getting_started_check.py) tells "no connection", which it skips and says so, from
    a CDN that answers wrongly, which fails."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        import getting_started_check
        self.gc = getting_started_check
        self.real = self.gc.urllib.request.urlopen

    def tearDown(self):
        self.gc.urllib.request.urlopen = self.real

    def answer(self, error):
        def urlopen(url, timeout=None):
            raise error
        self.gc.urllib.request.urlopen = urlopen
        return self.gc.cdn_problem()

    def test_no_connection_is_not_run(self):
        import urllib.error
        no_connection, said = self.answer(urllib.error.URLError("Name or service not known"))
        self.assertTrue(no_connection)
        self.assertIn("Name or service not known", said)

    def test_a_wrong_answer_fails(self):
        import io, urllib.error
        no_connection, said = self.answer(urllib.error.HTTPError(gs.CDN, 502, "Bad Gateway", {},
                                                                 io.BytesIO(b"Failed to fetch version info")))
        self.assertFalse(no_connection)
        self.assertIn("502 Failed to fetch version info", said)


class Readme(unittest.TestCase):
    def test_use_enamel_in_a_project_links_everything(self):
        section = readme_section()
        for words in ("docs/getting-started.md", "examples/minimal.html", "https://enamelware.github.io/enamel/",
                      '"Enamel - Design System"', gs.PENPOT_PLACEHOLDER):
            self.assertIn(words, section)

    def test_the_release_steps_move_the_guide_and_the_example(self):
        steps = read("docs/release-files.md").split("## How a version is released", 1)[1]
        self.assertIn("docs/getting-started.md", steps)
        self.assertIn("examples/minimal.html", steps)

    def test_the_changelog_entry_names_this_issue(self):
        entry = read("CHANGELOG.md").split("## 0.17.0", 1)[1].split("\n## ", 1)[0]
        self.assertIn("#60", entry)


if __name__ == "__main__":
    unittest.main()
