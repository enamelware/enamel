# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #28: where Enamel and the handbook disagreed, Enamel follows the handbook.
Since #66 the workflow itself is the handbook plugin's, so only the visitors'
page still describes the sizes here.

    scripts/test.sh unit tests.test_handbook_rules
"""
import os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SizeSLimits(unittest.TestCase):
    def test_data_formats_and_the_settings_format_make_an_s_an_m(self):
        with open(os.path.join(ROOT, "docs", "how-this-repo-is-built.md"), encoding="utf-8") as f:
            line = next(line for line in f.read().splitlines() if "| S |" in line)
        for words in ("data formats", "settings format"):
            with self.subTest(words=words):
                self.assertIn(words, line)


if __name__ == "__main__":
    unittest.main()
