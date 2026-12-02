# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #42: the touch-friendly base, measured in the device's Firefox
(headless, its own temporary profile; Steam is never touched), and in a
Chromium browser too if one is already installed (nothing is ever installed
for it; without one, that part is skipped and says so).

In each browser, on the Components page:
  - the page's root turns selection off and nothing on the page turns it back
    on, except text fields, the text marked data-en-selectable, and the guide's
    own code (kept selectable for visitors who copy names and HTML);
  - a long-press menu from a touchscreen is stopped on plain text, and left
    alone in a text field, on marked text, and for a mouse's right click;
  - the Base section's list and shelf, and the guide's own menu, scroll with
    no scrollbar and none of their width or height taken by one;
  - moving the focus to the last row or tile scrolls it fully into view;
  - lists pan up and down by finger, shelves sideways and up and down, and a
    pinch still zooms over both;
  - data-en-pointer="hidden" on <html> hides the pointer over rows, tiles,
    text and text fields, and nothing hides it without the switch.

In Firefox, with real input:
  - a double click selects nothing in plain text, and selects a word in the
    marked text and in a text field;
  - the mouse wheel scrolls the list down and the shelf sideways;
  - the pointer switch hides the pointer when clicked, a click still works
    while it is hidden, and the second click brings it back.

    scripts/test.sh check touch_base_check
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
from serve import Handler  # noqa: E402

CHROMIUM = ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable"]

# The measurement, the same in every browser. It runs synchronously, so it
# can also run from the page itself as it loads (for Chromium).
MEASURE = r"""
() => {
  const errors = [], seen = {}, fail = m => errors.push(m);
  const cs = el => getComputedStyle(el);
  const sel = el => cs(el).userSelect || cs(el).webkitUserSelect;
  const root = document.documentElement, sec = document.getElementById('base');
  if (!sec) return JSON.stringify({ errors: ['the Components page has no Base section'], seen });
  const plain = [...sec.querySelectorAll('p')].find(p => p.textContent.startsWith('Copper Tide Rising, 1995'));
  const marked = sec.querySelector('p[data-en-selectable]');
  const input = document.createElement('input'), area = document.createElement('textarea');
  input.value = 'Copper Tide Rising'; area.value = 'Quiet Harbour';
  marked.after(input, area);

  // No selecting, except text fields, marked text and the guide's code.
  if (sel(root) !== 'none') fail(`the page's root has user-select ${sel(root)}, not none`);
  const allowed = el => el.closest('input, textarea, [data-en-selectable], code, pre');
  let turnedOn = 0;
  for (const el of document.body.querySelectorAll('*')) {
    const v = sel(el);
    if (v !== 'none' && v !== 'auto' && !allowed(el)) { turnedOn++; if (turnedOn < 4) fail(`${el.tagName.toLowerCase()}.${el.className} turns selection back on (${v})`); }
  }
  seen.checked = document.body.querySelectorAll('*').length;
  for (const [el, what] of [[marked, 'the marked text'], [input, 'a text field'], [area, 'a text area']])
    if (sel(el) !== 'text') fail(`${what} has user-select ${sel(el)}, not text`);

  // The long-press menu: stopped for touch on plain text only.
  const menu = (el, type) => { const ev = new PointerEvent('contextmenu', { bubbles: true, cancelable: true, pointerType: type });
    el.dispatchEvent(ev); return ev.defaultPrevented; };
  if (!menu(plain, 'touch')) fail('a long press on plain text still opens the menu');
  if (!menu(sec.querySelector('.en-row'), 'touch')) fail('a long press on a row still opens the menu');
  if (menu(marked, 'touch')) fail('a long press on the marked text opens no menu');
  if (menu(input, 'touch')) fail('a long press in a text field opens no menu');
  if (menu(plain, 'mouse')) fail("a mouse's right click is stopped");

  // No scrollbars, and nothing taken by one; the focus still scrolls into view.
  const list = sec.querySelector('.site-scroller'), shelf = sec.querySelector('.en-shelf');
  const side = document.querySelector('.site-menu');
  for (const [el, what] of [[list, 'the list'], [shelf, 'the shelf'], [side, "the guide's menu"]]) {
    if (cs(el).scrollbarWidth !== 'none') fail(`${what} has scrollbar-width ${cs(el).scrollbarWidth}`);
    const b = cs(el), across = el.offsetWidth - el.clientWidth - parseFloat(b.borderLeftWidth) - parseFloat(b.borderRightWidth);
    const down = el.offsetHeight - el.clientHeight - parseFloat(b.borderTopWidth) - parseFloat(b.borderBottomWidth);
    if (across > 0.5 || down > 0.5) fail(`${what} gives ${Math.max(across, down)}px to a scrollbar`);
  }
  if (!(list.scrollHeight > list.clientHeight + 1)) fail('the list does not overflow its box, so it cannot show scrolling');
  if (!(shelf.scrollWidth > shelf.clientWidth + 1)) fail('the shelf does not overflow its box, so it cannot show scrolling');
  const inside = (a, b) => a.top >= b.top - 0.5 && a.bottom <= b.bottom + 0.5 && a.left >= b.left - 0.5 && a.right <= b.right + 0.5;
  list.scrollTop = 0;
  const lastRow = [...list.querySelectorAll('.en-row')].pop();
  lastRow.focus();
  if (!(list.scrollTop > 0)) fail('focusing the last row did not scroll the list');
  if (!inside(lastRow.getBoundingClientRect(), list.getBoundingClientRect())) fail('the focused last row is not fully in view');
  shelf.scrollLeft = 0;
  const lastTile = [...shelf.querySelectorAll('.en-tile')].pop();
  lastTile.focus();
  if (!(shelf.scrollLeft > 0)) fail('focusing the last tile did not scroll the shelf');
  if (!inside(lastTile.getBoundingClientRect(), shelf.getBoundingClientRect())) fail('the focused last tile is not fully in view');
  lastTile.blur();
  seen.scrolled = { list: list.scrollTop, shelf: shelf.scrollLeft };

  // Drag to scroll.
  if (cs(list.querySelector('.en-rows')).touchAction !== 'pan-y pinch-zoom') fail(`a list has touch-action ${cs(list.querySelector('.en-rows')).touchAction}`);
  if (cs(shelf).touchAction !== 'pan-x pan-y pinch-zoom') fail(`a shelf has touch-action ${cs(shelf).touchAction}`);

  // The pointer switch.
  const parts = [[lastRow, 'a row'], [lastTile, 'a tile'], [plain, 'plain text'], [input, 'a text field'],
                 [sec.querySelector('[data-pointer-switch]'), 'the switch']];
  for (const [el, what] of parts) if (cs(el).cursor === 'none') fail(`the pointer is hidden over ${what} without the switch`);
  root.setAttribute('data-en-pointer', 'hidden');
  for (const [el, what] of parts.concat([[root, 'the page']])) if (cs(el).cursor !== 'none') fail(`the switch leaves the pointer over ${what} as ${cs(el).cursor}`);
  root.removeAttribute('data-en-pointer');

  input.remove(); area.remove();
  return JSON.stringify({ errors, seen });
}
"""

# Where an element is, in the viewport, after scrolling it to the centre.
PLACE = r"""
async (args) => {
  const el = args.sel === 'input' ? document.getElementById('touch-input') : document.querySelector(args.sel);
  el.scrollIntoView({ block: 'center', inline: 'nearest' });
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const r = el.getBoundingClientRect();
  return JSON.stringify({ x: Math.round(r.left + Math.min(r.width / 2, 40)), y: Math.round(r.top + r.height / 2) });
}
"""

READ = r"""
async (args) => {
  await new Promise(r => setTimeout(r, 300));
  const input = document.getElementById('touch-input'), list = document.querySelector('#base .site-scroller');
  const shelf = document.querySelector('#base .en-shelf'), sw = document.querySelector('[data-pointer-switch]');
  return JSON.stringify({ text: String(getSelection()), field: input ? input.selectionEnd - input.selectionStart : null,
    list: list.scrollTop, shelf: shelf.scrollLeft, pressed: sw.getAttribute('aria-pressed'),
    pointer: document.documentElement.getAttribute('data-en-pointer'), cursor: getComputedStyle(sw).cursor });
}
"""

ADD_INPUT = r"""
async () => {
  const i = document.createElement('input'); i.id = 'touch-input'; i.value = 'Copper Tide Rising';
  document.querySelector('#base p[data-en-selectable]').after(i);
  getSelection().removeAllRanges();
  document.querySelector('#base .site-scroller').scrollTop = 0;
  document.querySelector('#base .en-shelf').scrollLeft = 0;
  return JSON.stringify({});
}
"""


class Server(Handler):
    """The repo, plus the Components page with the measurement run as it
    loads, for a browser this check can only load and read back."""
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/docs/touch-base-check.html":
            return super().do_GET()
        with open(os.path.join(ROOT, "docs", "components.html"), encoding="utf-8") as f:
            page = f.read()
        script = ("<script>addEventListener('DOMContentLoaded', () => {"
                  "const out = document.createElement('pre'); out.id = 'touch-result';"
                  f"out.textContent = ({MEASURE})(); document.body.append(out); }});</script>")
        body = page.replace("</body>", script + "</body>").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class TouchBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Server, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/docs/"
        cls.ff = None
        try:
            cls.ff = browser_check.Firefox(False)
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        if cls.ff:
            cls.ff.close()
            cls.ff.s.close()
            cls.ff = None
        cls.server.shutdown()
        cls.server.server_close()

    def check(self, out, browser):
        self.assertEqual(out["errors"], [], f"{browser}:\n" + "\n".join(out["errors"]))
        self.assertGreater(out["seen"]["checked"], 500)

    def test_in_firefox(self):
        self.ff.load(self.base + "components.html")
        out = self.ff.run(MEASURE, {}, "the touch base check")
        if self.ff.errors():
            out["errors"].append(f"script errors: {self.ff.errors()}")
        self.check(out, "Firefox")

    def test_in_chromium(self):
        found = next((shutil.which(b) for b in CHROMIUM if shutil.which(b)), None)
        if not found:
            self.skipTest("no Chromium browser is installed, so the Chromium part is skipped")
        run = subprocess.run([found, "--headless", "--disable-gpu", "--no-first-run", "--dump-dom",
                              self.base + "touch-base-check.html"], capture_output=True, text=True, timeout=120)
        dom = run.stdout
        self.assertIn('<pre id="touch-result">', dom, "Chromium did not run the measurement")
        text = dom.split('<pre id="touch-result">', 1)[1].split("</pre>", 1)[0]
        text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")
        self.check(json.loads(text), "Chromium")

    def act(self, *actions, kind="pointer"):
        source = ({"type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"}, "actions": list(actions)}
                  if kind == "pointer" else {"type": "wheel", "id": "wheel", "actions": list(actions)})
        self.ff.s.call("input.performActions", _limit=browser_check.LOAD_LIMIT, context=self.ff.ctx, actions=[source])

    def at(self, sel):
        return self.ff.run(PLACE, {"sel": sel}, f"placing {sel}")

    def double_click(self, sel):
        p = self.at(sel)
        click = [{"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0}]
        self.act({"type": "pointerMove", "x": p["x"], "y": p["y"], "origin": "viewport", "duration": 0}, *click, *click)
        return self.ff.run(READ, {}, "reading the selection")

    def click(self, sel):
        p = self.at(sel)
        self.act({"type": "pointerMove", "x": p["x"], "y": p["y"], "origin": "viewport", "duration": 0},
                 {"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0})
        return self.ff.run(READ, {}, "reading the switch")

    def test_real_input_in_firefox(self):
        self.ff.load(self.base + "components.html")
        self.ff.run(ADD_INPUT, {}, "adding a text field")
        with self.subTest("plain text"):
            self.assertEqual(self.double_click("#base .site-states p:not([data-en-selectable])")["text"], "")
        with self.subTest("marked text"):
            self.assertNotEqual(self.double_click("#base p[data-en-selectable]")["text"].strip(), "")
        with self.subTest("a text field"):
            self.assertGreater(self.double_click("input")["field"], 0)
        with self.subTest("the wheel"):
            for sel, dx, dy, key in (("#base .site-scroller", 0, 200, "list"), ("#base .en-shelf", 200, 0, "shelf")):
                p = self.at(sel)
                self.act({"type": "scroll", "x": p["x"], "y": p["y"], "deltaX": dx, "deltaY": dy, "origin": "viewport"},
                         kind="wheel")
                self.assertGreater(self.ff.run(READ, {}, "reading the scroll")[key], 0, f"the wheel did not scroll the {key}")
        with self.subTest("the pointer switch"):
            on = self.click("[data-pointer-switch]")
            self.assertEqual((on["pressed"], on["pointer"], on["cursor"]), ("true", "hidden", "none"))
            off = self.click("[data-pointer-switch]")
            self.assertEqual((off["pressed"], off["pointer"]), ("false", None))
            self.assertNotEqual(off["cursor"], "none")
        self.assertEqual(self.ff.errors(), [])


if __name__ == "__main__":
    unittest.main()
