# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #34: CLAUDE.md holds only what every Enamel session needs.

Everything else about how work is done comes from the Enamelware handbook
plugin (#66), and CLAUDE.md keeps only Enamel's own additions to it. Reads
the file only.

    scripts/test.sh unit tests.test_claude_md_moves
"""
import os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def section(text, heading):
    m = re.search(r"^## " + re.escape(heading) + r"\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


CLAUDE = read("CLAUDE.md")


class ClaudeMdKeeps(unittest.TestCase):
    def test_its_sections(self):
        headings = re.findall(r"^## (.+)$", CLAUDE, re.M)
        self.assertEqual(headings, ["Who uses this", "Workflow in this repo", "Hard rules", "Public writing",
                                    "Reports to the designer"])

    def test_enamel_s_additions_to_the_sizes(self):
        line = next(l for l in CLAUDE.splitlines() if l.startswith("- **Files behind the size limits**"))
        for words in ("a screen here is a component or a style guide page",
                      "`tokens/enamel.css`", "the style guide launcher", "`tools/serve.py`",
                      "`LICENSE` and `NOTICE.md`", "Enamel has no settings file",
                      "keeps no data of its own", "copies in no files from elsewhere",
                      "the ones the build scripts write"):
            with self.subTest(words=words):
                self.assertIn(words, line)

    def test_the_hard_stops_are_the_handbook_s_plus_enamel_s(self):
        line = next(l for l in CLAUDE.splitlines() if l.startswith("- **Extra hard stops,**"))
        for words in ("on top of the handbook's", "Valve", "outside the repo", "security", "contradicting each other"):
            with self.subTest(words=words):
                self.assertIn(words, line)

    def test_the_plugin_and_the_checks_script(self):
        work = section(CLAUDE, "Workflow in this repo")
        self.assertIn("The workflow is the handbook plugin's", work)
        self.assertIn("`.claude/enamelware.json`", work)
        self.assertIn("**Checks** only through `scripts/test.sh`", work)
        self.assertIn("`full` runs everything", work)

    def test_gaps_are_issues_of_their_own(self):
        line = next(l for l in CLAUDE.splitlines() if l.startswith("- **Gaps found by apps**"))
        self.assertIn("one per gap, in Drafted with the label `gap`", line)

    def test_the_failed_phrase_is_a_rule_of_its_own(self):
        lines = [l for l in CLAUDE.splitlines() if '"#N failed: <what happened>"' in l]
        self.assertEqual(len(lines), 1)
        self.assertNotIn("close", lines[0])
        self.assertIn("moves it to More to do, without starting the fix", lines[0])

    def test_public_writing_points_to_the_handbook(self):
        rule = section(CLAUDE, "Public writing")
        self.assertIn("product skill (principle 7)", rule)
        self.assertIn("the hard stop on private details", rule)
        self.assertIn("MIGRATION.md", rule)

    def test_rules_now_kept_elsewhere_are_gone(self):
        for words in ("&&", "git rm", "forget-note", "close-done", "annotated tag", "Install nothing",
                      "No layout is tied to a screen size", "30 minutes", "interactive question prompt",
                      "Columns:", "Problem, Why it matters"):
            with self.subTest(words=words):
                self.assertNotIn(words, CLAUDE)


if __name__ == "__main__":
    unittest.main()
