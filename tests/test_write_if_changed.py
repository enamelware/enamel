# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #65: the style guide build writes a generated file only when its text
changed, and prints "<file> updated" or "<file> already up to date", word for
word. One helper, build_styleguide.write, does it for the pages, the stamped
files and the example images. Covered here with a temporary folder: a file that
is missing, one that is unchanged (left alone, its modification time kept) and
one that changed, as text and as image bytes.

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
            sg.write(path, new)
        return out.getvalue()

    def put(self, path, content):
        binary = isinstance(content, bytes)
        with open(path, "wb") if binary else open(path, "w", encoding="utf-8") as f:
            f.write(content)
        os.utime(path, (OLD_TIME, OLD_TIME))

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def read_bytes(self, path):
        with open(path, "rb") as f:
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

    # The example images are bytes, compared and written as bytes. These bytes
    # are not valid UTF-8 and hold "\r\n", so any decoding or newline
    # translation on the way would show.
    IMAGE = b"\x89PNG\r\n\x1a\n\xff\xfe\x00\r\n"
    OTHER_IMAGE = b"\x89PNG\r\n\x1a\n\x00\xff\xfe\r\n"

    def test_a_missing_image_is_written_as_bytes_and_reported_as_updated(self):
        path = self.path("capsule.png")
        printed = self.run_write(path, self.IMAGE)
        self.assertEqual(printed, f"{name(path)} updated\n")
        self.assertEqual(self.read_bytes(path), self.IMAGE)

    def test_an_unchanged_image_is_left_alone_and_reported_as_up_to_date(self):
        path = self.path("capsule.png")
        self.put(path, self.IMAGE)
        printed = self.run_write(path, self.IMAGE)
        self.assertEqual(printed, f"{name(path)} already up to date\n")
        self.assertEqual(os.stat(path).st_mtime, OLD_TIME, "an unchanged image was rewritten")
        self.assertEqual(self.read_bytes(path), self.IMAGE)

    def test_a_changed_image_is_rewritten_as_bytes_and_reported_as_updated(self):
        path = self.path("capsule.png")
        self.put(path, self.OTHER_IMAGE)
        printed = self.run_write(path, self.IMAGE)
        self.assertEqual(printed, f"{name(path)} updated\n")
        self.assertEqual(self.read_bytes(path), self.IMAGE)


if __name__ == "__main__":
    unittest.main()
