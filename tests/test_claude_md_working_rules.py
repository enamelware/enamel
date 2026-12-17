# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #84: the working rules Claude Code follows here are written in CLAUDE.md.

Four rules for this repo, each in the line it belongs to, and three general ones,
each marked with its handbook candidate. Reads the files only.

    scripts/test.sh unit tests.test_claude_md_working_rules
"""
import os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


CLAUDE = read("CLAUDE.md")


def line(start):
    found = [l for l in CLAUDE.splitlines() if l.startswith(start)]
    if len(found) != 1:
        raise AssertionError(f"expected one CLAUDE.md line starting {start!r}, found {len(found)}")
    return found[0]


class RepoRules(unittest.TestCase):
    def test_focus_is_never_tried_live_in_a_windowless_firefox(self):
        checks = line("- **Checks** only through `scripts/test.sh`")
        self.assertIn("without a window never gets keyboard focus", checks)
        self.assertIn("focus styles are checked in the CSS", checks)

    def test_the_old_repo_never_receives_pushes(self):
        push = line("- Commit and push only as /enamelware:next describes")
        self.assertIn("`enamel-archive`", push)
        self.assertIn("never receives pushes", push)

    def test_testing_comments_say_how_to_open_try_a_branch(self):
        branch = line("- **Trying a branch**")
        self.assertIn("click the launcher's terminal window, then press Enter", branch)

    def test_a_tagged_version_s_report_starts_with_the_manual_steps(self):
        releases = line("- **Releases**")
        self.assertIn("the report starts with the release steps still done by hand", releases)
        self.assertIn("the real version filled in", releases)
        self.assertIn("\"Update Enamel to <version>\" issue in its own repo", releases)
        self.assertIn("only while no `afterRelease` command runs", releases)

    def test_the_release_lines_point_to_a_section_that_exists(self):
        releases = line("- **Releases**")
        self.assertIn("\"How a version is released\" in `docs/release-files.md`", releases)
        self.assertIn("## How a version is released\n", read("docs", "release-files.md"))


class GeneralRules(unittest.TestCase):
    def test_each_is_marked_with_its_own_handbook_candidate(self):
        rules = {"- **`pkill -f`**": "its own command line",
                 "- **Screenshots**": "GitHub command line tool",
                 "- **Moving an issue**": "`owner/repo#N`"}
        numbers = []
        for start, words in rules.items():
            with self.subTest(rule=start):
                text = line(start)
                self.assertIn(words, text)
                mark = re.search(r"\(handbook candidate, handbook#(\d+)\)\.$", text)
                self.assertIsNotNone(mark, text)
                numbers.append(mark.group(1))
        self.assertEqual(len(set(numbers)), 3, numbers)


if __name__ == "__main__":
    unittest.main()
