# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #58: tools/check_accent.py says in plain words whether an accent and
its ink pass the checks Enamel's own accents must pass.

    scripts/test.sh unit tests.test_check_accent
"""
import os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_accent  # noqa: E402
import enamel_tokens as en  # noqa: E402

INK = "0E141B"


def run(*args, root=ROOT):
    """The exit code, the output and the error output of the checker."""
    r = subprocess.run([sys.executable, os.path.join(root, "tools", "check_accent.py"), *args],
                       capture_output=True, text=True, cwd=tempfile.gettempdir())
    return r.returncode, r.stdout, r.stderr


def failed(out):
    return [line.strip() for line in out.splitlines() if line.startswith("  FAILED")]


class CheckAccent(unittest.TestCase):
    def test_enamels_own_accents_pass(self):
        named = en.accents(en.load())
        self.assertEqual({a["name"] for a in named}, {"coral", "sage"})
        for a in named:
            code, out, err = run(a["value"], a["ink_value"])
            self.assertEqual((code, failed(out), err), (0, [], ""), a["name"])
            self.assertIn("All 7 checks passed", out)

    def test_a_dark_accent_fails_on_every_surface_and_says_by_how_much(self):
        code, out, _ = run("2B3A67", "FFFFFF")
        self.assertEqual(code, 1)
        lines = failed(out)
        self.assertEqual(len(lines), 3, out)
        for line, where in zip(lines, ("on the page", "on raised surfaces", "on controls")):
            self.assertIn(f"The accent {where}", line)
            self.assertRegex(line, r"needs at least (4\.5|3) to 1: too low by \d\.\d\d\. A lighter accent")
        self.assertIn("3 of 7 checks failed", out)

    def test_an_unreadable_ink_fails_alone(self):
        code, out, _ = run("EE8A72", "FFFFFF")
        self.assertEqual(code, 1)
        self.assertEqual(len(failed(out)), 1, out)
        self.assertIn("The ink on the accent: contrast", failed(out)[0])

    def test_an_accent_like_a_status_colour_names_it(self):
        for accent, name, meaning in (("F0634A", "error red", "an error"), ("F5C542", "warning yellow", "a warning"),
                                      ("6CC957", "success green", "success")):
            code, out, _ = run(accent, INK)
            self.assertEqual(code, 1)
            self.assertEqual(len(failed(out)), 1, out)
            self.assertIn(f"The accent next to the {name}: colour difference", failed(out)[0])
            self.assertIn(f"mistaken for {meaning};", failed(out)[0])

    def test_a_value_that_is_not_a_colour_is_refused_plainly(self):
        for bad in ("blue", "#12345", "##EE8A72", "EE8A72FF", "GG8A72", "", "rgb(1,2,3)", "-1"):
            for args in ((bad, INK), ("EE8A72", bad)):
                code, out, err = run(*args)
                self.assertEqual((code, out), (2, ""), args)
                self.assertIn(f"{bad!r} isn't a colour", err)
                self.assertNotIn("Traceback", err)

    def test_missing_colours_explain_how_to_run_it(self):
        for args in ((), ("EE8A72",), ("EE8A72", INK, INK)):
            code, _, err = run(*args)
            self.assertEqual(code, 2)
            self.assertIn("python3 tools/check_accent.py EE8A72 0E141B", err)

    def test_ways_of_writing_a_colour(self):
        for value in ("#ee8a72", "EE8A72", " #EE8A72 "):
            self.assertEqual(check_accent.parse(value), "#EE8A72")
        self.assertEqual(check_accent.parse("#fa8"), "#FFAA88")

    def test_a_near_miss_never_reads_as_a_pass(self):
        with mock.patch.object(en, "accent_checks", return_value=[("on --en-surface-page", 4.4999, 4.5, False)]):
            [(line, ok)] = check_accent.check("#EE8A72", "#0E141B")
        self.assertFalse(ok)
        self.assertIn("contrast 4.49 to 1, needs at least 4.5 to 1: too low by 0.01", line)

    def test_the_limits_are_the_style_guides(self):
        # A changed limit, and each result, come straight from enamel_tokens.
        with mock.patch.object(en, "ACCENT_MIN_DISTANCE", 1000):
            lines = [line for line, ok in check_accent.check("#EE8A72", "#0E141B") if not ok]
        self.assertEqual(len(lines), 3)
        self.assertTrue(all("needs at least 1000" in line for line in lines))

    def test_every_check_has_plain_words(self):
        for line, _ in check_accent.check("#EE8A72", "#0E141B") + check_accent.check("#000000", "#000000"):
            self.assertNotIn("--en-", line)

    def test_it_needs_only_the_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            for rel in ("tools/check_accent.py", "tools/enamel_tokens.py", "tokens/enamel.css"):
                os.makedirs(os.path.join(d, os.path.dirname(rel)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, rel), os.path.join(d, rel))
            self.assertEqual(run("EE8A72", INK, root=d)[0], 0)


if __name__ == "__main__":
    unittest.main()
