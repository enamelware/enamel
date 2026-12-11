# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #52: the Penpot export tool, tools/penpot_export.py. Runs it against
a small stand-in for Penpot's API on this machine (nothing leaves it) and
checks:

  - without the token it stops with its plain message, which says where in
    Penpot to make one, and writes nothing, both for the export and for the
    check's freshness part;
  - every test writes only to a temporary folder, never to the repo's
    exports folder (--out picks the folder from the command line);
  - with the token it writes exports/enamel-design-system-<VERSION>.penpot,
    a zip with a manifest that holds the file's pages, both when Penpot sends
    the file directly and when it sends an event stream with a link;
  - an export whose pages differ from the file, that holds no readable pages,
    that has a corrupted page, or that isn't a zip, is not kept, and nothing
    is left behind;
  - the check flags a missing export and one older than the Penpot file, and
    passes a newer one;
  - every call goes to Penpot's documented address (/api/main/methods/) with
    a client name other than Python's default one, which the server refuses;
  - the token is blamed only when Penpot itself refuses it: a 403 from the
    protection against bots (a web page, or its own JSON) gets its own plain
    message, and any other 403 blames nothing;
  - a token with a line break or an unusual character in it stops with a plain
    message that repeats no part of it, before anything is sent;
  - a PENPOT_URL that isn't a web address, a change date that can't be read
    and a folder that can't be written to each get a plain message;
  - the token is sent to no other server, by a link or by a redirect;
  - the token appears in no output and no written file, nor in any tracked
    file; the file id is kept in one place and the exports folder is ignored;
  - the docs describe the tool, the check and the hand attachment, and say
    how to set up the token (made where the tool's message says; set for every
    new terminal on SteamOS, or for one run; never in the repo or a chat).
    The docs' examples hold only a "..." placeholder for the token.

    scripts/test.sh unit tests.test_penpot_export
"""
import contextlib, io, json, os, subprocess, sys, tempfile, threading, time, unittest, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import penpot_export as pe  # noqa: E402

FAKE_KEY = "invented-token-5f2c9a71d3"
FILE_ID = "00000000-0000-0000-0000-000000000052"
TOKEN_REFUSED = b'{"type":"authentication","code":"authentication-required"}'
BOT_PAGE = b"<!DOCTYPE html><html><head><title>Just a moment...</title></head></html>"
BOT_JSON = b'{"type":"https://example.com/error-1010/","title":"Error 1010: Access denied","cloudflare_error":true}'
PAGES = ["Read me", "Overview", "Token reference", "Components", "Resize", "App artwork"]


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def penpot_zip(pages=PAGES):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifest.json", json.dumps({"type": "penpot/export-files", "version": 1}))
        z.writestr(f"files/{FILE_ID}.json", json.dumps({"id": FILE_ID, "name": "Enamel - Design System"}))
        for i, name in enumerate(pages):
            z.writestr(f"files/{FILE_ID}/pages/p{i}.json", json.dumps({"id": f"p{i}", "name": name}))
    return buf.getvalue()


class FakePenpot:
    """A stand-in for Penpot's API: get-file, export-binfile and the asset link,
    answering as Penpot's documentation and published code say it does."""

    def __init__(self):
        self.changed = "2026-12-01T10:00:00.000Z"
        self.export = penpot_zip()
        self.stream = True
        self.seen = []
        self.refusal = None
        self.link = None
        self.redirect = None
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, code, kind, body):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _signed_in(self):
                fake.seen.append((self.path, self.headers.get("Authorization")))
                if fake.refusal:
                    self._send(*fake.refusal)
                    return False
                if self.headers.get("User-Agent", "").startswith("Python-urllib"):
                    self._send(403, "application/json", BOT_JSON)
                    return False
                if self.headers.get("Authorization") != f"Token {FAKE_KEY}":
                    self._send(401, "application/json", TOKEN_REFUSED)
                    return False
                return True

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if not self._signed_in():
                    return
                if self.path == "/api/main/methods/get-file":
                    assert body == {"id": FILE_ID}, body
                    info = {"id": FILE_ID, "name": "Enamel - Design System", "modifiedAt": fake.changed,
                            "data": {"pages": [f"p{i}" for i in range(len(PAGES))],
                                     "pagesIndex": {f"p{i}": {"name": n} for i, n in enumerate(PAGES)}}}
                    self._send(200, "application/json", json.dumps(info).encode())
                elif self.path == "/api/main/methods/export-binfile":
                    assert body == {"fileId": FILE_ID, "type": "merge-libraries"}, body
                    if fake.stream:
                        link = json.dumps({"~#uri": fake.link or fake.url + "/assets/by-id/abc"})
                        events = ('event: progress\ndata: {"~:section":"~:file"}\n\n'
                                  f"event: end\ndata: {link}\n\n")
                        self._send(200, "text/event-stream", events.encode())
                    else:
                        self._send(200, "application/octet-stream", fake.export)
                else:
                    self._send(404, "application/json", b"{}")

            def do_GET(self):
                if self.path == "/assets/by-id/abc" and self._signed_in():
                    if fake.redirect:
                        self.send_response(307)
                        self.send_header("Location", fake.redirect)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    self._send(200, "application/zip", fake.export)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


REPO_EXPORTS = os.path.join(ROOT, "exports")
_HAD_EXPORTS = os.path.exists(REPO_EXPORTS)


def tearDownModule():
    """The tests write only to temporary folders: a run must not leave an exports folder in the repo."""
    if not _HAD_EXPORTS and os.path.exists(REPO_EXPORTS):
        raise AssertionError("a test wrote into the repo's exports folder")


class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.penpot = FakePenpot()

    @classmethod
    def tearDownClass(cls):
        cls.penpot.close()

    def setUp(self):
        self.penpot.changed = "2026-12-01T10:00:00.000Z"
        self.penpot.export = penpot_zip()
        self.penpot.stream = True
        self.penpot.seen.clear()
        self.penpot.refusal = self.penpot.link = self.penpot.redirect = None
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = os.path.join(tmp.name, "exports")
        patches = [mock.patch.object(pe, "EXPORTS", self.out), mock.patch.object(pe, "FILE_ID", FILE_ID),
                   mock.patch.dict(os.environ, {pe.URL_VAR: self.penpot.url}, clear=False)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop(pe.TOKEN_VAR, None)

    def run_main(self, *args, token=None):
        env = {pe.TOKEN_VAR: token} if token else {}
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pe.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def target(self):
        return pe.export_path(pe.version(), self.out)

    def written(self):
        found = []
        for folder, _, files in os.walk(os.path.dirname(self.out)):
            found += [os.path.join(folder, f) for f in files]
        return found

    def test_no_token_stops_plainly_and_writes_nothing(self):
        code, said = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn(f"{pe.TOKEN_VAR} is not set", said)
        self.assertIn("Penpot › Your account › Integrations › Personal access tokens", said)
        self.assertIn("Nothing was written", said)
        self.assertEqual(self.written(), [])
        self.assertEqual(self.penpot.seen, [], "nothing should be sent without a token")

    def test_no_token_from_the_command_line_either(self):
        env = {k: v for k, v in os.environ.items() if k != pe.TOKEN_VAR}
        run = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "penpot_export.py"), "--out", self.out],
                             capture_output=True, text=True, env=env, cwd=os.path.dirname(self.out))
        self.assertEqual(run.returncode, 1)
        self.assertIn(f"{pe.TOKEN_VAR} is not set", run.stderr)
        self.assertIn("Penpot › Your account › Integrations › Personal access tokens", run.stderr)
        self.assertEqual(self.written(), [])

    def test_out_folder_from_the_command_line(self):
        other = os.path.join(os.path.dirname(self.out), "elsewhere")
        with mock.patch.object(pe, "EXPORTS", os.path.join(os.path.dirname(self.out), "default")):
            code, said = self.run_main("--out", other, token=FAKE_KEY)
            self.assertEqual(code, 0, said)
            self.assertEqual(self.written(), [pe.export_path(pe.version(), other)])
            self.assertEqual(self.run_main("--check", "--out", other, token=FAKE_KEY)[0], 0)

    def test_export_from_an_event_stream(self):
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 0, said)
        self.assert_good_export(said)

    def test_export_sent_directly(self):
        self.penpot.stream = False
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 0, said)
        self.assert_good_export(said)

    def assert_good_export(self, said):
        path = self.target()
        self.assertTrue(os.path.basename(path).startswith("enamel-design-system-"))
        self.assertTrue(path.endswith(f"-{pe.version()}.penpot"))
        self.assertEqual(self.written(), [path], "only the export is written")
        self.assertTrue(zipfile.is_zipfile(path))
        self.assertEqual(pe.export_pages(path), PAGES)
        self.assertIn("Pages: " + ", ".join(PAGES), said)
        self.assertIn("by hand", said)
        self.assert_token_hidden(said)

    def test_wrong_pages_are_not_kept(self):
        self.penpot.export = penpot_zip(PAGES[:-1])
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("aren't the file's pages", said)
        self.assertEqual(self.written(), [])

    def test_manifest_without_pages_is_not_kept(self):
        self.penpot.export = penpot_zip([])
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("No pages could be read", said)
        self.assertNotIn("Pages:", said)
        self.assertEqual(self.written(), [])

    def test_unreadable_page_is_not_kept(self):
        for bad in (b"{not json", b"\xff\xfe\x00broken", b"[]"):
            with self.subTest(page=bad):
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w") as z:
                    z.writestr("manifest.json", "{}")
                    z.writestr(f"files/{FILE_ID}/pages/p0.json", bad)
                self.penpot.export = buf.getvalue()
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("can't be read, so it wasn't kept", said)
                self.assertNotIn("Traceback", said)
                self.assertEqual(self.written(), [])

    def test_corrupted_page_is_not_kept(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("manifest.json", "{}")
            z.writestr(f"files/{FILE_ID}/pages/p0.json", '{"name": "Read me"}')
        data = buf.getvalue()
        self.assertEqual(data.count(b"Read me"), 1)
        self.penpot.export = data.replace(b"Read me", b"Read mX")
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("can't be read, so it wasn't kept", said)
        self.assertNotIn("Traceback", said)
        self.assertEqual(self.written(), [])

    def test_not_a_zip_is_not_kept(self):
        self.penpot.export = b"not a penpot file"
        code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("isn't a .penpot file", said)
        self.assertEqual(self.written(), [])

    def test_refused_token_is_plain_and_hidden(self):
        code, said = self.run_main(token=FAKE_KEY + "-wrong")
        self.assertEqual(code, 1)
        self.assertIn("refused the access token", said)
        self.assertNotIn(FAKE_KEY, said)
        self.assertEqual(self.written(), [])

    def test_every_call_uses_the_documented_address(self):
        self.assertEqual(self.run_main(token=FAKE_KEY)[0], 0)
        self.assertEqual([path for path, _ in self.penpot.seen],
                         ["/api/main/methods/get-file", "/api/main/methods/export-binfile", "/assets/by-id/abc"])

    def test_bot_protection_does_not_blame_the_token(self):
        for kind, body in (("text/html; charset=UTF-8", BOT_PAGE), ("application/json", BOT_JSON)):
            with self.subTest(kind=kind):
                self.penpot.refusal = (403, kind, body)
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("protection against bots", said)
                self.assertIn("token is not the cause", said)
                self.assertNotIn("refused the access token", said)
                self.assertNotIn(pe.TOKEN_PLACE, said)
                self.assertEqual(self.written(), [])
                os.makedirs(self.out, exist_ok=True)
                with open(self.target(), "wb") as f:
                    f.write(penpot_zip())
                code, said = self.run_main("--check", token=FAKE_KEY)
                self.assertEqual(code, 2)
                self.assertIn("protection against bots", said)
                os.remove(self.target())

    def test_only_penpots_own_refusal_blames_the_token(self):
        for status, body, blamed in ((401, TOKEN_REFUSED, True), (403, b'{"type":"authorization"}', True),
                                     (403, b'{"type":"something-else"}', False), (403, b"", False),
                                     (403, b"[]", False), (500, b'{"type":"authentication"}', False)):
            with self.subTest(status=status, body=body):
                self.penpot.refusal = (status, "application/json", body)
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn(str(status), said)
                self.assertEqual("refused the access token" in said, blamed, said)
                self.assertNotIn("protection against bots", said)

    def test_token_never_goes_to_another_server(self):
        other = FakePenpot()
        self.addCleanup(other.close)
        elsewhere = other.url + "/assets/by-id/abc"
        for name in ("link", "redirect"):
            with self.subTest(by=name):
                self.penpot.link = self.penpot.redirect = None
                setattr(self.penpot, name, elsewhere)
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("another server", said)
                self.assertEqual(other.seen, [])
                self.assertEqual(self.written(), [])

    def test_end_event_without_a_link_is_plain(self):
        for data in ("null", "{}", '"text"', "not json"):
            with self.subTest(data=data), self.assertRaisesRegex(pe.PenpotError, "without a link"):
                pe._download_link(f"event: end\ndata: {data}\n\n")

    def test_unreachable_penpot_is_plain(self):
        with mock.patch.dict(os.environ, {pe.URL_VAR: "http://127.0.0.1:9"}):
            code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("can't be reached", said)
        self.assert_token_hidden(said)

    def test_malformed_token_is_never_sent_or_shown(self):
        os.makedirs(self.out)
        for split in ("\n", "\r\n", "\n ", " ", "…", "é", "\x7f"):
            with self.subTest(split=split):
                token = f"invented-first{split}invented-last"
                code, said = self.run_main(token=token)
                self.assertEqual(code, 1)
                self.assertIn(pe.BAD_TOKEN, said)
                self.assertNotIn("invented", said)
                self.assertEqual(self.written(), [])
                with open(self.target(), "wb") as f:
                    f.write(penpot_zip())
                code, said = self.run_main("--check", token=token)
                self.assertEqual(code, 2)
                self.assertIn(pe.BAD_TOKEN, said)
                self.assertNotIn("invented", said)
                os.remove(self.target())
                self.assertEqual(self.penpot.seen, [])

    def test_malformed_token_from_the_command_line_is_not_shown(self):
        env = {**os.environ, pe.TOKEN_VAR: "invented-first\ninvented-last"}
        run = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "penpot_export.py"), "--out", self.out],
                             capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, 1)
        self.assertIn(pe.BAD_TOKEN, run.stderr)
        self.assertNotIn("invented", run.stdout + run.stderr)
        self.assertNotIn("Traceback", run.stderr)

    def test_unusable_address_is_plain(self):
        for url in ("design.penpot.app", "localhost:9001", "ftp://127.0.0.1", "https://", "https://[bad",
                    "http://127.0.0.1:port", "http://127.0.0.1:9/caf\u00e9"):
            with self.subTest(url=url), mock.patch.dict(os.environ, {pe.URL_VAR: url}):
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn(pe.BAD_URL, said)
                self.assert_token_hidden(said)
        self.assertEqual(self.written(), [])

    def test_unusable_link_is_plain(self):
        for link in ("https://[bad", self.penpot.url + "/caf\u00e9"):
            with self.subTest(link=link):
                self.penpot.link = link
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("Penpot's export link", said)
                self.assertNotIn(pe.URL_VAR, said)
                self.assertEqual(self.written(), [])

    def test_unreadable_change_date_is_plain(self):
        os.makedirs(self.out)
        for date in ("yesterday", 12, ["2026"]):
            with self.subTest(date=date):
                self.penpot.changed = date
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("date for the file's last change can't be read", said)
                self.assertEqual(self.written(), [])
                with open(self.target(), "wb") as f:
                    f.write(penpot_zip())
                code, said = self.run_main("--check", token=FAKE_KEY)
                self.assertEqual(code, 2)
                self.assertIn("date for the file's last change can't be read", said)
                os.remove(self.target())

    def test_unwritable_folder_is_plain(self):
        blocker = os.path.join(os.path.dirname(self.out), "a-file")
        with open(blocker, "w"):
            pass
        for folder in (blocker, os.path.join(blocker, "exports")):
            with self.subTest(folder=folder):
                code, said = self.run_main("--out", folder, token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("can't be written to the folder", said)
                self.assertEqual(self.written(), [blocker])
        for name in ("tempfile.mkstemp", "os.replace"):
            with self.subTest(refused=name), mock.patch(name, side_effect=PermissionError(13, "Permission denied")):
                code, said = self.run_main(token=FAKE_KEY)
                self.assertEqual(code, 1)
                self.assertIn("can't be written to the folder", said)
                self.assertIn("Permission denied", said)
                self.assertEqual(self.written(), [blocker])

    def test_missing_file_id_stops(self):
        with mock.patch.object(pe, "FILE_ID", ""):
            code, said = self.run_main(token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("FILE_ID", said)
        self.assertEqual(self.written(), [])

    def test_check_flags_a_missing_export(self):
        code, said = self.run_main("--check", token=FAKE_KEY)
        self.assertEqual(code, 1)
        self.assertIn("Missing", said)
        code, said = self.run_main("--check")
        self.assertEqual(code, 1, "a missing export is flagged even without the token")

    def test_check_flags_an_older_export_and_passes_a_newer_one(self):
        self.assertEqual(self.run_main(token=FAKE_KEY)[0], 0)
        code, said = self.run_main("--check", token=FAKE_KEY)
        self.assertEqual(code, 0, said)
        self.assertIn("Up to date", said)
        self.penpot.changed = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + 3600))
        code, said = self.run_main("--check", token=FAKE_KEY)
        self.assertEqual(code, 1, said)
        self.assertIn("Out of date", said)
        self.assert_token_hidden(said)

    def test_check_without_token_cannot_tell(self):
        os.makedirs(self.out)
        with open(self.target(), "wb") as f:
            f.write(penpot_zip())
        code, said = self.run_main("--check")
        self.assertEqual(code, 2)
        self.assertIn(f"{pe.TOKEN_VAR} is not set", said)
        self.assertIn(pe.TOKEN_PLACE, said)

    def assert_token_hidden(self, said):
        self.assertNotIn(FAKE_KEY, said)
        for path in self.written():
            with open(path, "rb") as f:
                self.assertNotIn(FAKE_KEY.encode(), f.read(), path)


class Repo(unittest.TestCase):
    def test_tool_reads_the_token_only_from_the_environment(self):
        source = read("tools", "penpot_export.py")
        self.assertIn('TOKEN_VAR = "PENPOT_ACCESS_TOKEN"', source)
        self.assertNotRegex(source, r"Token [A-Za-z0-9_-]{16,}")
        self.assertNotIn("print(token", source)

    def test_no_token_in_tracked_files(self):
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        for rel in files:
            if rel == "tests/test_penpot_export.py":
                continue
            try:
                text = read(rel)
            except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
                continue
            self.assertNotIn(FAKE_KEY, text, rel)
            # Only the docs' placeholder, "...", may follow the variable's name.
            self.assertNotRegex(text, r'PENPOT_ACCESS_TOKEN\s*=\s*(?!"\.\.\."(?:\s|$))\S', rel)

    def test_file_id_lives_in_one_place(self):
        source = read("tools", "penpot_export.py")
        self.assertEqual(len([l for l in source.splitlines() if l.startswith("FILE_ID = ")]), 1)
        self.assertRegex(pe.FILE_ID, r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
        self.assertEqual(sum(text.count(pe.FILE_ID) for text in (source, read("docs", "penpot.md"),
                                                                  read("docs", "how-this-repo-is-built.md"))), 1)

    def test_exports_folder_is_ignored(self):
        self.assertIn("exports/", read(".gitignore").splitlines())

    def test_docs_describe_the_tool(self):
        penpot = read("docs", "penpot.md").split("## Keeping it in step", 1)[1]
        for words in ("tools/penpot_export.py", "--check", "by hand", "PENPOT_ACCESS_TOKEN"):
            self.assertIn(words, penpot)
        built = read("docs", "how-this-repo-is-built.md")
        self.assertIn("tools/penpot_export.py", built)
        self.assertIn("--check", built)

    def test_docs_say_how_to_set_up_the_token(self):
        self.assertIn('docs/penpot.md "Set up the token"', pe.NO_TOKEN)
        section = read("docs", "penpot.md").split("### Set up the token\n", 1)[1].split("\n#", 1)[0]
        self.assertIn(pe.TOKEN_PLACE, section)
        self.assertIn("SteamOS", section)
        self.assertIn("`.bashrc` in the home folder", section)
        self.assertIn('export PENPOT_ACCESS_TOKEN="..."', section)
        self.assertIn("every new terminal", section)
        self.assertIn('PENPOT_ACCESS_TOKEN="..." python3 tools/penpot_export.py', section)
        self.assertIn("one run only", section)
        self.assertIn("never goes in the repo", section)
        self.assertIn("never in a chat", section)


if __name__ == "__main__":
    unittest.main()
