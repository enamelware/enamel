# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #67: after the launcher switches from main to a branch, and back, the
device's Firefox (headless, its own temporary profile; Steam is never touched)
shows each page with the stylesheet and script of what is shown now, never one
it kept from before.

The style guide checks open every page in a fresh browser straight from one
folder, so they never saw this: when #67 was tried, the browser kept main's
stylesheets, and the branch's page showed the error mark as a plain grey
circle. Here a made-up main and branch share the same addresses, each with a
stylesheet and a script of its own; main's files are dated days earlier, as in
a repo folder, so a browser allowed to keep them would.

    scripts/test.sh check try_branch_switch_check
"""
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import serve  # noqa: E402

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{name}</title>
<link rel="stylesheet" href="site.css"></head>
<body><p class="probe">{name}</p><script src="site.js"></script></body></html>"""
COLOUR = {"main": "rgb(10, 20, 30)", "branch": "rgb(200, 100, 50)"}

READ = r"""
async () => JSON.stringify({ colour: getComputedStyle(document.querySelector('.probe')).color,
                             script: window.shownFrom || null })
"""


def write(folder, which, date=None):
    docs = os.path.join(folder, "docs")
    os.makedirs(docs, exist_ok=True)
    files = {"overview.html": PAGE.format(name="Overview"), "components.html": PAGE.format(name="Components"),
             "site.css": f".probe {{ color: {COLOUR[which]}; }}", "site.js": f'window.shownFrom = "{which}";'}
    for name, text in files.items():
        path = os.path.join(docs, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        if date:
            os.utime(path, (date, date))


class FakeGit:
    """Plays git's part: the branch copy is written by "worktree add" or "checkout"."""

    def __init__(self, repo):
        self.repo, self.copies = repo, []

    def __call__(self, args, cwd):
        if args[0] == "rev-parse":
            return 0, "a" * 40 + "\n"
        if args[:2] == ["worktree", "list"]:
            return 0, f"worktree {self.repo}\n" + "".join(f"worktree {c}\n" for c in self.copies)
        if args[:2] == ["worktree", "add"]:
            self.copies.append(args[-2])
            write(args[-2], "branch")
        if args[0] == "checkout":
            write(cwd, "branch")
        return 0, ""


class SwitchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = os.path.join(self.tmp, "enamel")
        write(self.repo, "main", date=time.time() - 3 * 86400)
        self.server = serve.make_server(self.repo, FakeGit(self.repo))
        self.server.RequestHandlerClass.log_message = lambda *a: None
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}/docs/"
        self.ff = browser_check.Firefox(False)

    def tearDown(self):
        self.ff.close()
        self.ff.s.close()
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp)

    def seen(self, page):
        self.ff.load(self.base + page)
        return self.ff.run(READ, {}, f"reading {page}")

    def assert_shows(self, which, page, when):
        got = self.seen(page)
        self.assertEqual(got["colour"], COLOUR[which],
                         f"{when}, {page} is styled by {'main' if got['colour'] == COLOUR['main'] else 'something else'}'s stylesheet")
        self.assertEqual(got["script"], which, f"{when}, {page} runs another script than {which}'s")

    def test_each_page_has_the_files_of_what_is_shown_now(self):
        # As the designer does: main's pages first, then the branch, then back to main.
        self.assert_shows("main", "overview.html", "on main")
        self.assert_shows("main", "components.html", "on main")
        self.assertIsNone(self.server.showing.try_branch("issue-67"))
        self.assert_shows("branch", "overview.html", "after switching to a branch")
        self.assert_shows("branch", "components.html", "after switching to a branch")
        self.server.showing.back_to_main()
        self.assert_shows("main", "components.html", "back on main")


if __name__ == "__main__":
    unittest.main()
