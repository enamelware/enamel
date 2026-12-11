# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #53, the baseline look: the tokens it changes, the components reading
them, the checker's rules for looks and its 2px corners, contrast in both looks,
and the documents. How it looks in a browser is checked by
tests/baseline_look_check.py.

    scripts/test.sh unit tests.test_baseline_look
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import build_design_md  # noqa: E402
import build_migration  # noqa: E402
import build_speckle  # noqa: E402
import check_guide as cg  # noqa: E402
import enamel_tokens as en  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


GROUPS = en.load()
TOKENS = {t["name"]: t["value"] for t in en.all_tokens(GROUPS)}
BASELINE = en.looks()["baseline"]
IN_BASELINE = en.in_look(GROUPS, BASELINE)
CSS = re.sub(r"/\*.*?\*/", "", read("components", "enamel-components.css"), flags=re.S)
NOTHING = "0 0 transparent"
NEW = {"--en-focus-rise": "var(--en-lift)", "--en-focus-glow": "100%",
       "--en-focus-fill-pressed": "var(--en-cream-pressed)", "--en-toggle-knob": "var(--en-cream)"}


class Values(unittest.TestCase):
    def test_flat(self):
        for name in ("--en-satin-edge", "--en-satin-shadow", "--en-lift-shadow", "--en-press-shadow", "--en-sunken"):
            self.assertEqual(BASELINE[name], NOTHING, name)
        self.assertEqual(BASELINE["--en-satin-light"], "none")

    def test_no_speckle(self):
        self.assertEqual(BASELINE["--en-speckle-fill"], "none")
        self.assertEqual(BASELINE["--en-speckle-page"], "none")
        # A mask of "none" would tint the whole area with the accent.
        self.assertEqual(BASELINE["--en-speckle-page-accent"], "linear-gradient(transparent, transparent)")

    def test_focus_is_white_with_dark_text_and_nothing_moves(self):
        self.assertEqual(BASELINE["--en-focus-fill"], "#FFFFFF")
        self.assertEqual(en.resolve(IN_BASELINE, "var(--en-focus-fill-ink)"), TOKENS["--en-grey-7"])
        for name in ("--en-focus-underside", "--en-focus-rise"):
            self.assertEqual(BASELINE[name], "0px", name)
        self.assertEqual(BASELINE["--en-focus-glow"], "0%")

    def test_corners_are_2px(self):
        for name in ("--en-radius-face", "--en-radius-panel"):
            self.assertEqual(en.resolve(IN_BASELINE, f"var({name})"), "2px", name)

    def test_the_accent_sizes_and_motion_are_not_touched(self):
        for name in BASELINE:
            self.assertNotRegex(name, r"^--en-(accent|size|space|text|motion|ease|pulse|surface|lift$|root)", name)

    def test_the_new_tokens_keep_the_enamel_look_as_it_was(self):
        for name, value in NEW.items():
            self.assertEqual(TOKENS[name], value, name)
            self.assertIn(name, BASELINE)


class Components(unittest.TestCase):
    def test_nothing_uses_the_cream_directly(self):
        self.assertNotIn("var(--en-cream", CSS)

    def test_the_rise_and_the_glow_come_from_the_look(self):
        self.assertRegex(CSS, r":root\s*\{[^}]*--en-c-rise:\s*var\(--en-focus-rise\);")
        self.assertIn("color-mix(in srgb, var(--en-accent-glow) var(--en-focus-glow), transparent)", CSS)

    def test_the_lighter_fallback_comes_after_and_wins(self):
        look, lighter = CSS.index('[data-en-look="baseline"]'), CSS.index('[data-en-lighter="true"]')
        self.assertLess(look, lighter)

    def test_every_variable_made_of_a_look_token_is_worked_out_again(self):
        root = re.search(r":root\s*\{([^}]*)\}", CSS).group(1)
        again = re.search(r'\[data-en-look="baseline"\]\s*\{([^}]*)\}', CSS).group(1)
        decls = lambda body: dict(re.findall(r"(--en-c-[\w-]+):\s*([^;]+);", body))
        want = {n: v for n, v in decls(root).items() if any(t in BASELINE for t in en.VAR_RE.findall(v))}
        self.assertEqual(decls(again), want)


class TheTokensFile(unittest.TestCase):
    """en.load refuses a look that could go wrong."""

    def load(self, change):
        css = change(read("tokens", "enamel.css"))
        path = os.path.join(ROOT, "tokens", "enamel.css")
        with mock.patch("builtins.open", mock.mock_open(read_data=css)):
            return en.load(path)

    def refuse(self, message, old, new):
        with self.assertRaisesRegex(en.TokenError, message):
            self.load(lambda css: css.replace(old, new))

    def test_it_reads_the_real_one(self):
        self.load(lambda css: css)

    def test_an_unknown_token(self):
        self.refuse("not a token", "  --en-focus-rise: 0px;", "  --en-focus-ryse: 0px;")

    def test_a_value_that_changes_nothing(self):
        self.refuse("already has", "  --en-focus-rise: 0px;", "  --en-focus-rise: var(--en-lift);")

    def test_a_token_that_follows_the_accent(self):
        self.refuse("accent", "  --en-focus-rise: 0px;", "  --en-focus-ring: #FFFFFF;")
        self.refuse("accent", "  --en-toggle-knob: #FFFFFF;", "  --en-toggle-knob: var(--en-accent);")

    def test_a_token_left_pointing_at_the_old_value(self):
        self.refuse("must set it too", "  --en-focus-rise: 0px;", "  --en-lift: 0px;")

    def test_an_undefined_reference(self):
        self.refuse("undefined", "  --en-toggle-knob: #FFFFFF;", "  --en-toggle-knob: var(--en-nothing);")

    def test_an_unknown_or_missing_look(self):
        self.refuse("expected one data-en-look rule", '[data-en-look="baseline"] {', '[data-en-look="other"] {')


class SpeckleScript(unittest.TestCase):
    def test_it_rewrites_the_enamel_images_and_leaves_the_look_alone(self):
        real = read("tokens", "enamel.css")
        stale, n = re.subn(r"^  --en-speckle-fill: url[^;]*;", "  --en-speckle-fill: url(old);", real, flags=re.M)
        self.assertEqual(n, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "enamel.css")
            with open(path, "w", encoding="utf-8") as f:
                f.write(stale)
            with mock.patch.object(en, "CSS", path), contextlib.redirect_stdout(io.StringIO()):
                build_speckle.main()
            with open(path, encoding="utf-8") as f:
                self.assertEqual(f.read(), real)


class Checker(unittest.TestCase):
    def test_the_corner_exception_is_listed_with_its_reason(self):
        self.assertTrue(any("baseline look's 2px corners (" in x for x in cg.GRID_EXCEPTIONS))

    def test_it_accepts_2px_corners_and_nothing_else(self):
        self.assertEqual(cg.baseline_corner_problems(GROUPS, BASELINE), [])
        for value in ("3px", "8px", "var(--en-radius-pill)"):
            self.assertEqual(cg.baseline_corner_problems(GROUPS, {**BASELINE, "--en-radius-face": value}),
                             [("--en-radius-face", value)])
        self.assertEqual(cg.baseline_corner_problems(GROUPS, {"--en-radius-face": "2px"}), [("--en-radius-panel", None)])

    def test_contrast_is_checked_in_both_looks(self):
        out = io.StringIO()
        with mock.patch.object(cg, "PAIRS", [("Button", "focused", "--en-focus-fill-ink", "--en-focus-fill", "text")]), \
                contextlib.redirect_stdout(out):
            cg.check_contrast()
        for a in en.accents(GROUPS):
            for look in ("Enamel", "baseline"):
                self.assertIn(f"Contrast in the {look} look with the {a['name']} accent", out.getvalue())
        self.assertGreater(len(set(re.findall(r"([\d.]+):1  text", out.getvalue()))), 1, "both looks gave one value")

    def test_contrast_that_only_fails_in_the_baseline_look_fails(self):
        saved = list(cg.failures)
        del cg.failures[:]
        try:
            with mock.patch.object(en, "looks", lambda: {"baseline": {"--en-focus-fill": "#0E141B"}}), \
                    mock.patch.object(cg, "PAIRS", [("Button", "focused", "--en-focus-fill-ink", "--en-focus-fill", "text")]), \
                    contextlib.redirect_stdout(io.StringIO()):
                cg.check_contrast()
            self.assertEqual(len(cg.failures), len(en.accents(GROUPS)))
            self.assertIn("baseline look", cg.failures[0])
        finally:
            cg.failures[:] = saved

    def test_the_browser_check_covers_the_look(self):
        looks = {(reduced, look) for _, _, _, reduced, look in browser_check.MODES}
        self.assertTrue({(False, "baseline"), (True, "baseline")} <= looks)
        for doc in (browser_check.FRAME_DOC, browser_check.COMPONENT_DOC, browser_check.SMALLEST_DOC):
            self.assertIn('<html data-en-look="baseline" ', browser_check.in_look(doc, "baseline"))
            self.assertEqual(browser_check.in_look(doc, None), doc)


class Docs(unittest.TestCase):
    def test_every_value_is_in_design_md_and_on_the_token_reference(self):
        table = build_design_md.tables(GROUPS).split("### The baseline look", 1)[1]
        self.assertIn(table, read("DESIGN.md"))
        section = read("docs", "index.html").split('<section id="looks">', 1)[1].split("</section>", 1)[0]
        for name, value in BASELINE.items():
            self.assertIn(f"| `{name}` | `{value}`", table)
            self.assertIn(f"<code>{name}</code>", section)

    def test_the_look_is_described_and_never_named_after_valves_products(self):
        looks = read("DESIGN.md").split("\n## Looks\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn('data-en-look="baseline"', looks)
        self.assertIn("Every difference is a token", looks)
        entry = read("CHANGELOG.md").split("## 0.16.0, ", 1)[1].split("\n## ", 1)[0]
        decision = read("DECISIONS.md").split(", the baseline look (", 1)[1].split("\n## ", 1)[0]
        section = read("docs", "index.html").split('<section id="looks">', 1)[1].split("</section>", 1)[0]
        tokens = read("tokens", "enamel.css").split(" * The baseline look: ", 1)[1]
        components = read("components", "enamel-components.css").split("/* The baseline look. ", 1)[1].split("}", 1)[0]
        for text in (looks, entry, decision, section, tokens, components, *cg.GRID_EXCEPTIONS[:2]):
            self.assertNotRegex(text, r"(?i)steam|valve")

    def test_the_release_entry(self):
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 16, 0))
        entry = read("CHANGELOG.md").split("## 0.16.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("(visual)", entry.splitlines()[0])
        self.assertIn("**Renamed or removed: none.**", entry)
        self.assertIn('<html data-en-look="baseline">', entry)
        for name in NEW:
            self.assertIn(f"`{name}`", entry)
        self.assertEqual(set(build_migration.ADDED_SINCE["0.16.0"]), set(NEW) | {"--en-c-underside-spread", "data-en-look"})


if __name__ == "__main__":
    unittest.main()
