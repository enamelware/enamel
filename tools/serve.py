"""Serve the repo over http on 127.0.0.1 and open the style guide.

A sandboxed Firefox (for example a Flatpak install) can't read
../tokens/enamel.css from a page opened as a file, so a double-clicked page
shows up unstyled and the docs are viewed over http instead. Binds to
127.0.0.1 only, on a free port, and opens /docs/overview.html (or
/docs/index.html if there is no overview yet) in the default browser. Stops
on Ctrl+C or when its terminal window is closed. Standard library only.

    python3 tools/serve.py            # serve and open the browser
    python3 tools/serve.py --no-open  # serve only, print the URL

Try a branch: the page /_enamel/try (its address is printed, and pressing
Enter in the launcher's window opens it) lists the issue branches on GitHub,
or the ones already fetched when GitHub can't be reached. Picking one fetches
its latest pushed commit and shows the style guide from one separate copy in
a folder next to the repo folder ("enamel-try-branch" beside "enamel"),
reused for every branch. The repo folder, its branch and its files are never
changed, so an app that copies Enamel from that folder never sees a branch.
While a branch is shown, every page carries a strip naming it, added as the
page is sent and never written to a file. "Back to main" serves the repo
folder exactly as before. Nothing is fetched until a branch is picked.

Every answer tells the browser not to keep it (Cache-Control: no-store), the
stylesheets and scripts included. The same address serves main or a branch,
so a kept stylesheet from main would otherwise style a branch's page.
"""
import html, http.server, io, os, re, signal, subprocess, sys, threading
import urllib.parse, webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRY = "/_enamel/try"
MAIN = "/_enamel/main"
BRANCH_NAME = re.compile(r"^issue-[0-9]+$")
STRIP_MARK = "data-try-branch-strip"


def run_git(args, cwd):
    """Run git in cwd; return (exit code, output). Never asks for a login."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True,
                              text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return done.returncode, done.stdout + done.stderr


def start_page(root=ROOT):
    for name in ("overview.html", "index.html"):
        if os.path.exists(os.path.join(root, "docs", name)):
            return f"/docs/{name}"
    sys.exit("no docs/overview.html or docs/index.html to open")


class Showing:
    """What the server shows: the repo folder (main), or one branch from the copy."""

    def __init__(self, repo, git=run_git, copy=None):
        self.repo = repo
        self.git = git
        self.copy = copy or os.path.join(os.path.dirname(repo),
                                         os.path.basename(repo) + "-try-branch")
        self.branch = None   # None means main: the repo folder, as before
        self.commit = None
        self.offline = False
        self.lock = threading.Lock()

    @property
    def root(self):
        return self.copy if self.branch else self.repo

    def branches(self):
        """(issue branch names, True if GitHub could be reached). Changes nothing."""
        code, out = self.git(["ls-remote", "--heads", "origin", "issue-*"], self.repo)
        if code == 0:
            names = [line.split("refs/heads/", 1)[1] for line in out.splitlines()
                     if "refs/heads/" in line]
            online = True
        else:
            code, out = self.git(["for-each-ref", "--format=%(refname:lstrip=3)",
                                  "refs/remotes/origin/issue-*"], self.repo)
            names = out.split() if code == 0 else []
            online = False
        names = [n.strip() for n in names if BRANCH_NAME.match(n.strip())]
        return sorted(set(names), key=lambda n: int(n.split("-")[1]), reverse=True), online

    def try_branch(self, name):
        """Show branch `name` from the copy. Returns None, or a plain message why not."""
        if not BRANCH_NAME.match(name or ""):
            return "Only issue branches can be tried, named like issue-12."
        with self.lock:
            ref = f"refs/remotes/origin/{name}"
            fetched, _ = self.git(["fetch", "--no-tags", "origin",
                                   f"+refs/heads/{name}:{ref}"], self.repo)
            code, out = self.git(["rev-parse", "--verify", "--quiet", ref + "^{commit}"],
                                 self.repo)
            if code != 0:
                if fetched != 0:
                    return (f"{name} couldn't be fetched, and it was never fetched before. "
                            "Check the connection and the branch name.")
                return f"{name} isn't on GitHub."
            commit = out.strip()
            problem = self._update_copy(commit)
            if problem:
                return problem
            self.branch, self.commit, self.offline = name, commit, fetched != 0
        return None

    def back_to_main(self):
        with self.lock:
            self.branch = self.commit = None
            self.offline = False

    def _update_copy(self, commit):
        code, out = self.git(["worktree", "list", "--porcelain"], self.repo)
        known = code == 0 and any(
            os.path.realpath(line[len("worktree "):]) == os.path.realpath(self.copy)
            for line in out.splitlines() if line.startswith("worktree "))
        if known and os.path.isdir(self.copy):
            code, out = self.git(["checkout", "--detach", "--force", "--quiet", commit],
                                 self.copy)
        elif os.path.exists(self.copy):
            return (f"The folder {os.path.basename(self.copy)} next to the repo folder "
                    "isn't the copy this launcher made, so it was left alone. "
                    "Move it away to try a branch.")
        else:
            self.git(["worktree", "prune"], self.repo)
            code, out = self.git(["worktree", "add", "--detach", "--quiet", self.copy, commit],
                                 self.repo)
        if code != 0:
            last = out.strip().splitlines()[-1] if out.strip() else ""
            return "The branch copy couldn't be updated. " + last
        return None


def strip_html(showing):
    """The strip every page carries while a branch is shown."""
    name = html.escape(showing.branch)
    note = " (offline: the copy fetched last time)" if showing.offline else ""
    tall = "calc(var(--en-size-target) + 2 * var(--en-space-tight))"
    return f"""
<style>.site-menu {{ bottom: {tall}; }}</style>
<div {STRIP_MARK} role="status" style="position:fixed;left:0;right:0;bottom:0;z-index:2147483647;
 box-sizing:border-box;min-height:{tall};
 display:flex;flex-wrap:wrap;align-items:center;gap:var(--en-space-gap);
 padding:var(--en-space-tight) var(--en-space-inset);background:var(--en-warning);
 color:var(--en-focus-fill-ink);font-family:var(--en-font);font-size:var(--en-text-small);
 line-height:var(--en-line-height);box-shadow:var(--en-shadow-2)">
<strong style="flex:1 1 auto">Trying branch {name} at {html.escape(showing.commit[:7])}{note}. Not main.</strong>
<a href="{TRY}" style="color:inherit;min-height:var(--en-size-target);display:inline-flex;align-items:center">Try another branch</a>
<form method="post" action="{MAIN}" style="margin:0"><button type="submit"
 style="font:inherit;color:var(--en-warning);background:var(--en-focus-fill-ink);border:none;border-radius:var(--en-radius-face);
 min-height:var(--en-size-target);padding:0 var(--en-space-inset);cursor:pointer">Back to main</button></form>
</div>
<div {STRIP_MARK}-space aria-hidden="true" style="height:{tall}"></div>
"""


def add_strip(page, showing):
    """Return the page's html with the strip added before </body>."""
    strip = strip_html(showing)
    at = page.lower().rfind("</body>")
    return page + strip if at < 0 else page[:at] + strip + page[at:]


def try_page(showing, message=None):
    names, online = showing.branches()
    now = (f"Showing branch <strong>{html.escape(showing.branch)}</strong>"
           if showing.branch else "Showing <strong>main</strong>, the repo folder")
    rows = "\n".join(
        f'<li><form method="post" action="{TRY}"><input type="hidden" name="branch" '
        f'value="{html.escape(n)}"><button class="en-button" type="submit">{html.escape(n)}'
        f'</button></form></li>' for n in names) or "<li>No issue branches.</li>"
    where = ("Issue branches on GitHub:" if online else
             "GitHub can't be reached. Issue branches fetched before:")
    msg = f'<p role="alert"><strong>{html.escape(message)}</strong></p>' if message else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Try a branch</title>
<link rel="stylesheet" href="/tokens/enamel.css">
<link rel="stylesheet" href="/components/enamel-components.css">
<script src="/components/enamel-components.js" defer></script>
<style>
html {{ background: var(--en-surface-page); }}
body {{ margin: 0; padding: var(--en-space-gutter); background: var(--en-surface-page);
  color: var(--en-text); font-family: var(--en-font); font-size: var(--en-text-body);
  line-height: var(--en-line-height); }}
ul {{ list-style: none; padding: 0; display: flex; flex-direction: column; gap: var(--en-space-gap); }}
form {{ margin: 0; }}
</style>
</head>
<body>
<h1>Try a branch</h1>
{msg}
<p>{now}.</p>
<form method="post" action="{MAIN}"><button class="en-button en-button--primary" type="submit">Back to main</button></form>
<p>{where}</p>
<ul>
{rows}
</ul>
<p>A branch is shown from a separate copy next to the repo folder. The repo folder itself never changes.</p>
</body>
</html>
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves one folder, as before; the style guide checks use it too."""

    def send_head(self):
        # Don't serve hidden files or folders such as .git.
        parts = self.path.split("?", 1)[0].split("/")
        if any(p.startswith(".") and p not in (".", "..") for p in parts):
            self.send_error(404)
            return None
        return super().send_head()

    def end_headers(self):
        # Never kept by the browser: after a switch between main and a branch, the
        # same address must give the files of what is shown now (issue #67).
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class TryHandler(Handler):
    """The launcher's handler: main or a tried branch, and the Try a branch page."""
    showing = None   # set by make_server

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=self.showing.root, **kwargs)

    def _host_ok(self):
        # Only pages from this server may switch branches: the address name must be
        # this server's, and a browser's Origin (sent with every form another site
        # posts) must be this server too.
        own = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        return self.headers.get("Host", "") == own and origin in (None, "http://" + own)

    def _send(self, code, body, kind="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return io.BytesIO(data)

    def _redirect(self, where):
        self.send_response(303)
        self.send_header("Location", where)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if not self._host_ok() or path not in (TRY, MAIN):
            self.send_error(403 if path in (TRY, MAIN) else 404)
            return
        try:
            length = max(0, min(int(self.headers.get("Content-Length") or 0), 1024))
        except ValueError:
            length = 0
        form = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
        if path == MAIN:
            self.showing.back_to_main()
            self._redirect(start_page(self.showing.repo))
            return
        problem = self.showing.try_branch((form.get("branch") or [""])[0])
        if problem:
            self.copyfile(self._send(200, try_page(self.showing, problem)), self.wfile)
        else:
            self._redirect(start_page(self.showing.root))

    def send_head(self):
        path = self.path.split("?", 1)[0]
        if path == TRY:
            return self._send(200, try_page(self.showing))
        if self.showing.branch and not any(p.startswith(".") and p not in (".", "..")
                                           for p in path.split("/")):
            local = self.translate_path(self.path)
            if os.path.isdir(local) and path.endswith("/"):
                local = os.path.join(local, "index.html")
            if local.endswith(".html") and os.path.isfile(local):
                with open(local, encoding="utf-8", errors="replace") as f:
                    return self._send(200, add_strip(f.read(), self.showing))
        return super().send_head()


def make_server(repo=ROOT, git=run_git, copy=None, port=0):
    showing = Showing(repo, git, copy)
    handler = type("BoundTryHandler", (TryHandler,), {"showing": showing})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.showing = showing
    return server


def main():
    page = start_page()
    server = make_server()
    base = f"http://127.0.0.1:{server.server_port}"
    url = base + page

    def stop(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGHUP, stop)   # terminal window closed
    signal.signal(signal.SIGTERM, stop)

    print(f"Enamel style guide: {url}", flush=True)
    print(f"Try a branch: {base}{TRY}", flush=True)
    print("Close this window (or press Ctrl+C) to stop the server.", flush=True)
    opening = "--no-open" not in sys.argv[1:]
    if opening:
        webbrowser.open(url)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        if opening and sys.stdin.isatty():
            print("Press Enter to choose a branch to try.", flush=True)
            try:
                while True:
                    input()
                    webbrowser.open(base + TRY)
            except EOFError:
                pass   # no keyboard any more: keep serving until stopped
        thread.join()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
        print("Server stopped.", flush=True)


if __name__ == "__main__":
    main()
