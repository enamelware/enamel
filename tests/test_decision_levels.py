# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #36: decisions follow the handbook's three levels.

The steps themselves are the handbook plugin's (#66). CLAUDE.md doesn't
repeat them, and the public workflow page describes them. Reads the files
only.

    scripts/test.sh unit tests.test_decision_levels
"""
import os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


CLAUDE = read("CLAUDE.md")
DOCS = read("docs", "how-this-repo-is-built.md")


class ThreeLevels(unittest.TestCase):
    def test_claude_md_does_not_repeat_the_handbook_table(self):
        for words in ("code structure", "test cases", "equivalent approaches", "a default the spec didn't give"):
            with self.subTest(words=words):
                self.assertNotIn(words, CLAUDE)

    def test_the_public_page_says_the_same(self):
        self.assertIn("three levels of the Enamelware handbook", DOCS)
        self.assertIn("are simply made", DOCS)
        self.assertNotIn("so the designer can review all of them together", DOCS)


if __name__ == "__main__":
    unittest.main()
