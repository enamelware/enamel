# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #68, tokens for font weights and a tight line height: the four tokens
are in the tokens file with today's values, in DESIGN.md Part 1 and on the
Token reference page, and the components use them in place of plain numbers;
against the v0.19.0 tag (local git history only) no other token is added,
changed, renamed or removed, and no component name or the script changes.

    scripts/test.sh unit tests.test_weight_tokens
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
import enamel_tokens as en  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


NEW = {"--en-weight-regular": "400", "--en-weight-bold": "700", "--en-weight-heavy": "800",
       "--en-line-height-tight": "1"}
GROUPS = en.load()
CSS = re.sub(r"/\*.*?\*/", "", read("components", "enamel-components.css"), flags=re.S)


def rules():
    """(selector, body) for every rule in the components stylesheet."""
    return [(s.strip(), b) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)]


class Tokens(unittest.TestCase):
    def test_the_four_tokens_have_todays_values_in_group_c(self):
        group_c = {t["name"]: t for g in GROUPS if g["key"] == "C" for t in g["tokens"]}
        for name, value in NEW.items():
            self.assertIn(name, group_c)
            self.assertEqual(group_c[name]["value"], value)
            self.assertEqual(group_c[name]["label"], "Enamel")

    def test_no_look_or_accent_changes_them(self):
        for decls in en.looks().values():
            self.assertFalse(set(NEW) & set(decls))

    def test_they_are_in_design_md_part_1(self):
        part1 = read("DESIGN.md").split("<!-- enamel-tokens:start", 1)[1].split("<!-- enamel-tokens:end -->", 1)[0]
        for name, value in NEW.items():
            self.assertIn(f"| `{name}` | `{value}` | Enamel |", part1)

    def test_they_are_on_the_token_reference_in_the_type_section(self):
        section = read("docs", "index.html").split('<section id="type">', 1)[1].split("</section>", 1)[0]
        for name, value in NEW.items():
            self.assertIn(f'<code class="tok">{name}</code><code class="val">{value}</code>', section)
        for name in ("--en-weight-regular", "--en-weight-bold", "--en-weight-heavy"):
            self.assertIn(f"font-weight: var({name})", section)
        self.assertIn("line-height: var(--en-line-height-tight)", section)


class Components(unittest.TestCase):
    def test_every_weight_is_a_weight_token(self):
        weights = re.findall(r"font-weight\s*:\s*([^;]+);", CSS)
        self.assertTrue(weights)
        for value in weights:
            # semibold since #91, for the section header's name
            self.assertRegex(value.strip(), r"^var\(--en-weight-(regular|semibold|bold|heavy)\)$")
        self.assertNotRegex(CSS, r"\bfont\s*:\s*[^;]*\b[1-9]00\b")

    def test_no_line_height_is_a_plain_number(self):
        heights = re.findall(r"line-height\s*:\s*([^;]+);", CSS)
        self.assertTrue(heights)
        for value in heights:
            self.assertRegex(value.strip(), r"^var\(--en-line-height(-tight)?\)$")

    def test_glyph_letters_and_step_numbers_use_heavy_and_tight(self):
        by_sel = dict(rules())
        for sel in (".en-glyph", ".en-steps > li::before"):
            self.assertIn("font-weight: var(--en-weight-heavy)", by_sel[sel])
            self.assertIn("line-height: var(--en-line-height-tight)", by_sel[sel])

    def test_nothing_looks_different(self):
        """The weights resolve to the numbers the components wrote before, and since #91
        the section header's 600."""
        tokens = {t["name"]: t["value"] for t in en.all_tokens(GROUPS)}
        used = re.findall(r"font-weight\s*:\s*var\((--en-weight-[a-z]+)\)", CSS)
        self.assertEqual({tokens[n] for n in used}, {"400", "600", "700", "800"})


class Release(unittest.TestCase):
    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 20, 0))
        entry = read("CHANGELOG.md").split("## 0.20.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("**Renamed or removed: none.**", entry)
        self.assertIn("Apps need no change.", entry)
        for name in NEW:
            self.assertIn(f"`{name}`", entry)
        self.assertEqual(build_migration.ADDED_SINCE["0.20.0"], list(NEW))

    def test_the_penpot_doc_no_longer_says_enamel_lacks_them(self):
        penpot = read("docs", "penpot.md")
        self.assertNotIn("Enamel has no weight tokens", penpot)
        self.assertNotIn("Enamel has no token for it", penpot)
        self.assertIn("--en-line-height-tight", penpot)


HAVE_GIT = shutil.which("git") is not None and os.path.exists(os.path.join(ROOT, ".git"))


def at_tag(tag, path):
    """A file as it was at a release tag; None if it can't be read here."""
    out = subprocess.run(["git", "show", f"{tag}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def without_stamp(text):
    """The file without its header line naming the version."""
    return "\n".join(line for line in text.split("\n") if not re.search(r"version \d+\.\d+\.\d+", line))


@unittest.skipUnless(HAVE_GIT, "not a git clone")
class NothingElseAddedOrRenamed(unittest.TestCase):
    """Compares 0.20.0 with the release before it, v0.19.0: the v0.20.0 tag once
    it exists, this branch's files while VERSION is still 0.20.0."""

    BASE = "v0.19.0"
    RELEASE = "v0.20.0"

    def setUp(self):
        if at_tag(self.BASE, "VERSION") is None:
            self.skipTest(f"the {self.BASE} tag can't be read here")
        if at_tag(self.RELEASE, "VERSION") is not None:
            self.new = lambda path: at_tag(self.RELEASE, path)
        elif read("VERSION").strip() == "0.20.0":
            self.new = lambda path: read(*path.split("/"))
        else:
            self.skipTest("VERSION has moved past 0.20.0 before its tag was read")
        self.old = lambda path: at_tag(self.BASE, path)

    def custom_properties(self, css):
        return dict(re.findall(r"(--en-[a-z0-9-]+)\s*:\s*([^;]+);", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))

    def test_only_the_four_tokens_are_added_and_none_changes(self):
        old = self.custom_properties(self.old("tokens/enamel.css"))
        new = self.custom_properties(self.new("tokens/enamel.css"))
        self.assertEqual(set(new) - set(old), set(NEW))
        self.assertEqual(set(old) - set(new), set())
        self.assertEqual({n: v for n, v in new.items() if n not in NEW}, old)

    def test_the_script_does_not_change(self):
        path = "components/enamel-components.js"
        self.assertEqual(without_stamp(self.new(path)), without_stamp(self.old(path)))

    def names(self, pattern, css):
        return set(re.findall(pattern, re.sub(r"/\*.*?\*/", "", css, flags=re.S)))

    def test_component_names_do_not_change(self):
        path = "components/enamel-components.css"
        old, new = self.old(path), self.new(path)
        for pattern in (r"\.(en-[A-Za-z0-9_-]+)", r"(--en-c-[a-z0-9-]+)\s*:", r"\[([a-z-]+)[\]=]",
                        r"@keyframes\s+([\w-]+)"):
            self.assertEqual(self.names(pattern, old), self.names(pattern, new), pattern)


if __name__ == "__main__":
    unittest.main()
