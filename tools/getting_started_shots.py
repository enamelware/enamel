# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The two screenshots in the getting-started guide (#60): the example page,
examples/minimal.html, in the Enamel look and in the baseline look, saved as
docs/getting-started/enamel-look.png and docs/getting-started/baseline-look.png.

The example loads Enamel from the CDN at a released version. For the
screenshots it is served with the repo's own files in place of the CDN's
(serve_local), so they show the code they sit beside and need no connection.
They are taken in the device's Firefox (headless, its own temporary profile),
with the "Save the list" button focused. Run it again by hand when the look
changes; nothing else writes these files.

    python3 tools/getting_started_shots.py

tests/getting_started_check.py uses serve_local too. Standard library only.
"""
import base64, functools, http.server, os, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import browser_check  # noqa: E402
import getting_started_page as gs  # noqa: E402
from serve import Handler  # noqa: E402

OUT = os.path.join(gs.ROOT, "docs", "getting-started")
LOCAL = "/examples/minimal-local.html"   # the example with the repo's own files, served only here
# The part of the page the screenshots show, in CSS pixels.
VIEW = {"width": 1024, "height": 640}


def local_example():
    """The example page, loading the repo's own files instead of the CDN's."""
    with open(gs.EXAMPLE, encoding="utf-8") as f:
        text = f.read()
    for version in gs.pinned(text):
        text = text.replace(f"{gs.CDN}v{version}/", "/")
    return text


def serve_local():
    """A server for the repo on 127.0.0.1 that also answers LOCAL with local_example().
    Returns the server; its address is http://127.0.0.1:<server.server_port>/."""
    class Local(Handler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.split("?", 1)[0] != LOCAL:
                return super().do_GET()
            body = local_example().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Local, directory=gs.ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


SET_UP = r"""
async (args) => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  document.documentElement.setAttribute('data-en-look', args.look);
  // A headless window never has focus, so it hears no focus events: give the one the page listens for.
  const save = document.getElementById('save');
  save.focus();
  save.dispatchEvent(new FocusEvent('focusin', { bubbles: true }));
  await frame();
  await new Promise(r => setTimeout(r, 400));
  document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} });
  await frame();
  return JSON.stringify({ focused: document.activeElement.id, marked: document.getElementById('save').getAttribute('data-focused') });
}
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    server = serve_local()
    ff = None
    try:
        ff = browser_check.Firefox(False)
        ff.s.call("browsingContext.setViewport", _limit=browser_check.LOAD_LIMIT, context=ff.ctx, viewport=VIEW)
        for look in ("enamel", "baseline"):
            ff.load(f"http://127.0.0.1:{server.server_port}{LOCAL}")
            state = ff.run(SET_UP, {"look": look}, f"setting up the {look} look")
            if state != {"focused": "save", "marked": "true"} or ff.errors():
                sys.exit(f"the example did not set up in the {look} look: {state}, {ff.errors()}")
            time.sleep(0.2)
            r = ff.s.call("browsingContext.captureScreenshot", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                          origin="viewport")
            path = os.path.join(OUT, f"{look}-look.png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(r["data"]))
            print(f"{os.path.relpath(path, gs.ROOT)} written")
    finally:
        if ff:
            ff.close()
            ff.s.close()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
