# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #40: "Try a branch" in the style guide launcher.

The launcher's local server shows either main (the repo folder, as before) or
one issue branch from a separate copy next to the repo folder. These tests
replace git with a stand-in that records every call and plays the copy's part
by writing files into a temporary folder, and check that:

  - trying a branch never changes the repo folder's branch or files: git is
    never asked to switch, reset, commit, merge or clean in the repo folder,
    and nothing in the repo folder is written;
  - the strip naming the branch appears on every page only while a branch is
    shown, and is never written into any file;
  - "Back to main" serves the repo folder again, without the strip;
  - offline, a branch fetched before can still be tried; one never fetched
    gives a plain message and the server stays on main;
  - only issue branches can be picked, and only pages from this server can
    switch (a form posted from another site, or another address name, is refused);
  - the server answers only on 127.0.0.1;
  - issue #67: every answer tells the browser not to keep it, on main and on a
    branch, so a stylesheet from main never styles a branch's page.

    scripts/test.sh unit tests.test_try_branch
"""
import http.client, os, shutil, sys, tempfile, unittest, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import serve  # noqa: E402

PAGE = "<!doctype html><html><head><title>{t}</title></head><body><p>{t}</p></body></html>"
# git commands that may run in the repo folder: none of them changes its branch or files.
READ_ONLY_IN_REPO = {"ls-remote", "fetch", "rev-parse", "worktree", "for-each-ref"}


class FakeGit:
    """Stands in for git. `remote` maps branch names to (commit, page text)."""

    def __init__(self, repo, remote, online=True, fetched=()):
        self.repo, self.remote, self.online = repo, remote, online
        self.fetched = set(fetched)   # branches whose last copy is already here
        self.calls = []
        self.copies = []              # worktree folders this fake made

    def __call__(self, args, cwd):
        self.calls.append((list(args), cwd))
        cmd = args[0]
        if cmd == "ls-remote":
            if not self.online:
                return 128, "fatal: unable to access GitHub"
            return 0, "".join(f"{c}\trefs/heads/{n}\n" for n, (c, _) in self.remote.items())
        if cmd == "for-each-ref":
            return 0, "".join(n + "\n" for n in sorted(self.fetched))
        if cmd == "fetch":
            name = args[-1].split(":")[0].rsplit("/", 1)[1]
            if not self.online or name not in self.remote:
                return 1, "fatal: couldn't find remote ref"
            self.fetched.add(name)
            return 0, ""
        if cmd == "rev-parse":
            name = args[-1].split("^")[0].rsplit("/", 1)[1]
            return (0, self.remote[name][0] + "\n") if name in self.fetched else (1, "")
        if cmd == "worktree" and args[1] == "list":
            return 0, f"worktree {self.repo}\n" + "".join(f"worktree {c}\n" for c in self.copies)
        if cmd == "worktree" and args[1] == "prune":
            return 0, ""
        if cmd == "worktree" and args[1] == "add":
            folder, commit = args[-2], args[-1]
            self.copies.append(folder)
            self._write(folder, commit)
            return 0, ""
        if cmd == "checkout":
            self._write(cwd, args[-1])
            return 0, ""
        return 1, "unexpected git command"

    def _write(self, folder, commit):
        text = next(t for c, t in self.remote.values() if c == commit)
        os.makedirs(os.path.join(folder, "docs"), exist_ok=True)
        with open(os.path.join(folder, "docs", "overview.html"), "w", encoding="utf-8") as f:
            f.write(PAGE.format(t=text))


def snapshot(folder):
    found = {}
    for dirpath, _, files in os.walk(folder):
        for name in files:
            path = os.path.join(dirpath, name)
            with open(path, "rb") as f:
                found[os.path.relpath(path, folder)] = f.read()
    return found


class TryBranchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = os.path.join(self.tmp, "enamel")
        os.makedirs(os.path.join(self.repo, "docs"))
        with open(os.path.join(self.repo, "docs", "overview.html"), "w", encoding="utf-8") as f:
            f.write(PAGE.format(t="Main page"))
        self.git = FakeGit(self.repo, {"issue-12": ("a" * 40, "Branch twelve"),
                                       "issue-7": ("b" * 40, "Branch seven")})
        self.server = serve.make_server(self.repo, self.git)
        self.server.RequestHandlerClass.log_message = lambda *a: None
        import threading
        self.thread = threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True)
        self.thread.start()
        self.host = f"127.0.0.1:{self.server.server_port}"
        self.before = snapshot(self.repo)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp)

    def request(self, method, path, form=None, host=None, origin=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        body = urllib.parse.urlencode(form or {})
        headers = {"Host": host or self.host}
        if origin:
            headers["Origin"] = origin
        if method == "POST":
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=body if method == "POST" else None, headers=headers)
        resp = conn.getresponse()
        text = resp.read().decode("utf-8")
        conn.close()
        return resp.status, resp.getheader("Location"), text

    def page(self):
        return self.request("GET", "/docs/overview.html")[2]

    def assert_repo_untouched(self):
        self.assertEqual(snapshot(self.repo), self.before, "the repo folder's files changed")
        for args, cwd in self.git.calls:
            if os.path.realpath(cwd) == os.path.realpath(self.repo):
                self.assertIn(args[0], READ_ONLY_IN_REPO,
                              f"git {' '.join(args)} ran in the repo folder")
            else:
                self.assertEqual(os.path.dirname(os.path.realpath(cwd)), os.path.realpath(self.tmp))

    def test_main_is_the_default_and_has_no_strip(self):
        text = self.page()
        self.assertIn("Main page", text)
        self.assertNotIn(serve.STRIP_MARK, text)
        self.assertEqual(self.git.calls, [], "git ran before a branch was picked")

    def test_branch_shown_from_a_copy_next_to_the_repo_folder(self):
        status, where, _ = self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.assertEqual((status, where), (303, "/docs/overview.html"))
        copy = os.path.join(self.tmp, "enamel-try-branch")
        self.assertEqual(self.git.copies, [copy])
        text = self.page()
        self.assertIn("Branch twelve", text)
        self.assertIn(serve.STRIP_MARK, text)
        self.assertIn("issue-12", text)
        self.assert_repo_untouched()

    def test_the_same_copy_is_reused_and_brought_up_to_date(self):
        self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.request("POST", serve.TRY, {"branch": "issue-7"})
        self.assertIn("Branch seven", self.page())
        self.git.remote["issue-7"] = ("c" * 40, "Branch seven, pushed again")
        self.request("POST", serve.TRY, {"branch": "issue-7"})
        self.assertIn("Branch seven, pushed again", self.page())
        self.assertEqual(len(self.git.copies), 1, "a second copy was made")
        fetches = [a for a, _ in self.git.calls if a[0] == "fetch"]
        self.assertEqual(len(fetches), 3, "each pick fetches the branch's latest push")
        self.assert_repo_untouched()

    def test_strip_is_never_written_to_a_file(self):
        self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.page()
        for folder in (self.repo, os.path.join(self.tmp, "enamel-try-branch")):
            for name, data in snapshot(folder).items():
                self.assertNotIn(serve.STRIP_MARK.encode(), data, f"strip written into {name}")

    def test_back_to_main_serves_the_repo_folder(self):
        self.request("POST", serve.TRY, {"branch": "issue-12"})
        status, where, _ = self.request("POST", serve.MAIN)
        self.assertEqual((status, where), (303, "/docs/overview.html"))
        text = self.page()
        self.assertIn("Main page", text)
        self.assertNotIn(serve.STRIP_MARK, text)
        self.assertIsNone(self.server.showing.branch)
        self.assertEqual(self.server.showing.root, self.repo)
        self.assert_repo_untouched()

    def test_try_page_lists_issue_branches_and_changes_nothing(self):
        status, _, text = self.request("GET", serve.TRY)
        self.assertEqual(status, 200)
        self.assertLess(text.index("issue-12"), text.index("issue-7"))
        self.assertIn("Back to main", text)
        self.assertEqual({a[0] for a, _ in self.git.calls}, {"ls-remote"})
        self.assert_repo_untouched()

    def test_offline_uses_a_branch_fetched_before(self):
        self.git.online = False
        self.git.fetched = {"issue-7"}
        _, _, text = self.request("GET", serve.TRY)
        self.assertIn("can't be reached", text)
        self.assertIn("issue-7", text)
        self.assertNotIn("issue-12", text)
        self.assertEqual(self.request("POST", serve.TRY, {"branch": "issue-7"})[0], 303)
        page = self.page()
        self.assertIn("Branch seven", page)
        self.assertIn("offline", page)
        self.assert_repo_untouched()

    def test_never_fetched_branch_offline_stays_on_main(self):
        self.git.online = False
        status, _, text = self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.assertEqual(status, 200)
        self.assertIn("never fetched", text)
        self.assertIsNone(self.server.showing.branch)
        self.assertIn("Main page", self.page())

    def test_only_issue_branches(self):
        for name in ("main", "issue-12; rm", "../issue-1", "issue-", "--help"):
            status, _, text = self.request("POST", serve.TRY, {"branch": name})
            self.assertEqual(status, 200)
            self.assertIn("Only issue branches", text)
        self.assertEqual({a[0] for a, _ in self.git.calls}, {"ls-remote"}, "a bad name reached git")

    def test_other_sites_cannot_switch(self):
        for host in ("example.org", f"localhost:{self.server.server_port}"):
            self.assertEqual(self.request("POST", serve.TRY, {"branch": "issue-12"}, host)[0], 403)
            self.assertEqual(self.request("POST", serve.MAIN, host=host)[0], 403)
        self.assertEqual(self.git.calls, [])

    def test_a_form_from_another_site_cannot_switch(self):
        """A page on another site posting to the launcher sends the right Host but its own Origin."""
        for origin in ("https://example.org", "http://127.0.0.1:1", "null"):
            self.assertEqual(self.request("POST", serve.TRY, {"branch": "issue-12"}, origin=origin)[0], 403)
            self.assertEqual(self.request("POST", serve.MAIN, origin=origin)[0], 403)
        self.assertEqual(self.git.calls, [])
        self.assertIsNone(self.server.showing.branch)
        # The launcher's own pages send their own Origin, and are accepted.
        own = "http://" + self.host
        self.assertEqual(self.request("POST", serve.TRY, {"branch": "issue-12"}, origin=own)[0], 303)
        self.assertEqual(self.server.showing.branch, "issue-12")

    def test_a_folder_the_launcher_did_not_make_is_left_alone(self):
        stranger = os.path.join(self.tmp, "enamel-try-branch")
        os.makedirs(stranger)
        with open(os.path.join(stranger, "notes.txt"), "w") as f:
            f.write("not the launcher's")
        _, _, text = self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.assertIn("left alone", text)
        self.assertEqual(snapshot(stranger), {"notes.txt": b"not the launcher's"})
        self.assertIsNone(self.server.showing.branch)

    def test_local_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_hidden_files_still_refused(self):
        self.request("POST", serve.TRY, {"branch": "issue-12"})
        self.assertEqual(self.request("GET", "/.git/config")[0], 404)

    def cache_control(self, method, path, form=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        headers = {"Host": self.host}
        if method == "POST":
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=urllib.parse.urlencode(form or {}) if method == "POST" else None,
                     headers=headers)
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.getheader("Cache-Control")

    def test_the_browser_keeps_no_file_on_main_or_a_branch(self):
        """Issue #67: the same address serves main and then a branch, so a stylesheet the
        browser kept from main would style the branch's page. Every answer is no-store."""
        def files(folder):
            for name in ("site.css", "site.js"):
                with open(os.path.join(folder, "docs", name), "w", encoding="utf-8") as f:
                    f.write("/* a file to keep or not */")

        files(self.repo)
        self.before = snapshot(self.repo)
        paths = ["/docs/overview.html", "/docs/site.css", "/docs/site.js", "/docs/", "/docs/missing.css", serve.TRY]
        for showing in ("main", "issue-12", "back to main"):
            if showing == "issue-12":
                self.assertEqual(self.cache_control("POST", serve.TRY, {"branch": "issue-12"}), "no-store")
                files(os.path.join(self.tmp, "enamel-try-branch"))
            if showing == "back to main":
                self.assertEqual(self.cache_control("POST", serve.MAIN), "no-store")
            for path in paths:
                with self.subTest(showing=showing, path=path):
                    self.assertEqual(self.cache_control("GET", path), "no-store")


class PlainHandlerTest(unittest.TestCase):
    def test_plain_handler_serves_a_folder_as_before(self):
        """The style guide checks serve a folder with serve.Handler; it has no branch part."""
        import functools, http.server, threading
        tmp = tempfile.mkdtemp()
        try:
            with open(os.path.join(tmp, "page.html"), "w", encoding="utf-8") as f:
                f.write(PAGE.format(t="Plain"))
            quiet = type("Quiet", (serve.Handler,), {"log_message": lambda *a: None})
            handler = functools.partial(quiet, directory=tmp)
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                conn.request("GET", "/page.html")
                text = conn.getresponse().read().decode()
                conn.close()
            finally:
                server.shutdown()
                server.server_close()
            self.assertIn("Plain", text)
            self.assertNotIn(serve.STRIP_MARK, text)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
