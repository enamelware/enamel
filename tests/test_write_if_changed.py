# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #65: the style guide build writes a generated file only when its text
changed, and prints "<file> updated" or "<file> already up to date", word for
word. Covered here with a temporary folder: a file that is missing, one that is
unchanged (left alone, its modification time kept) and one that changed.

    scripts/test.sh unit tests.test_write_if_changed
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_styleguide as sg  # noqa: E402

OLD_TIME = 1_000_000_000  # a modification time well in the past


def name(path):
    return os.path.relpath(path, sg.en.ROOT)


class WriteIfChanged(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="enamel-write-test-")
        self.addCleanup(self.tmp.cleanup)

    def path(self, file):
        return os.path.join(self.tmp.name, file)

    def run_write(self, path, new):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            old = None
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    old = f.read()
            sg.write(path, new, old)
        return out.getvalue()

    def put(self, path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        os.utime(path, (OLD_TIME, OLD_TIME))

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_a_missing_file_is_written_and_reported_as_updated(self):
        path = self.path("page.html")
        printed = self.run_write(path, "<p>Ünïcode page</p>\n")
        self.assertEqual(printed, f"{name(path)} updated\n")
        self.assertEqual(self.read(path), "<p>Ünïcode page</p>\n")

    def test_an_unchanged_file_is_left_alone_and_reported_as_up_to_date(self):
        path = self.path("page.html")
        self.put(path, "<p>Same page</p>\n")
        printed = self.run_write(path, "<p>Same page</p>\n")
        self.assertEqual(printed, f"{name(path)} already up to date\n")
        self.assertEqual(os.stat(path).st_mtime, OLD_TIME, "an unchanged file was rewritten")
        self.assertEqual(self.read(path), "<p>Same page</p>\n")

    def test_a_changed_file_is_rewritten_and_reported_as_updated(self):
        path = self.path("page.html")
        self.put(path, "<p>Old page</p>\n")
        printed = self.run_write(path, "<p>New page</p>\n")
        self.assertEqual(printed, f"{name(path)} updated\n")
        self.assertEqual(self.read(path), "<p>New page</p>\n")


if __name__ == "__main__":
    unittest.main()
