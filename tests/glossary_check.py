# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #56, the How to read this guide page in the device's Firefox
(headless, its own temporary profile): the page is responsive. In both looks,
at every width the browser check uses, from the smallest supported box up,
and again with a larger browser font size:

  - the page never scrolls sideways, and nothing in it reaches past its
    content column;
  - every entry shows its term, its meaning, its example and its places;
  - every link inside the page lands on an entry or a part of it, and every
    place an entry names is a page of the guide that has that section.

    scripts/test.sh check glossary_check
"""
import functools, http.server, os, re, sys, threading, unittest, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import glossary_page as gp  # noqa: E402
from serve import Handler  # noqa: E402

LAYOUT = r"""
async (args) => {
  const errors = [], fail = m => { if (errors.length < 20) errors.push(m); };
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  document.documentElement.setAttribute('data-en-look', args.look);
  await frame();
  const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth + 1) fail(`the page scrolls sideways (${doc.scrollWidth}px wide in ${doc.clientWidth}px)`);
  const main = document.querySelector('main');
  const style = getComputedStyle(main);
  const box = main.getBoundingClientRect();
  const left = box.left + parseFloat(style.paddingLeft), right = box.right - parseFloat(style.paddingRight);
  for (const el of main.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.left < left - 1 || r.right > right + 1)
      fail(`${el.tagName.toLowerCase()}.${el.className || ''} "${el.textContent.trim().slice(0, 40)}" reaches past the column (${Math.round(r.left)}-${Math.round(r.right)} in ${Math.round(left)}-${Math.round(right)})`);
  }
  const entries = [...main.querySelectorAll('.site-entry')];
  for (const e of entries) {
    const parts = [e.querySelector('dt'), ...e.querySelectorAll('dd')];
    if (parts.length !== 4 || parts.some(p => !p || !p.textContent.trim() || p.getBoundingClientRect().height === 0))
      fail(`${e.id}: does not show its term, meaning, example and places`);
  }
  for (const a of main.querySelectorAll('a[href^="#"]'))
    if (!document.getElementById(a.getAttribute('href').slice(1))) fail(`a link to ${a.getAttribute('href')} lands nowhere`);
  const places = [...main.querySelectorAll('.site-entry dd:last-child a')].map(a => a.getAttribute('href'));
  return JSON.stringify({ errors, entries: entries.length, places: [...new Set(places)], width: innerWidth });
}
"""


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/docs/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_widths(self, font_px=None):
        ff = browser_check.Firefox(False, font_px)
        out, places = [], set()
        try:
            for width, height in browser_check.FRAMES:
                px = round(width * (font_px or 16))   # the frame's rem width at this font size
                ff.s.call("browsingContext.setViewport", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                          viewport={"width": px, "height": round(height * (font_px or 16))})
                for look in ("enamel", "baseline"):
                    ff.load(self.base + gp.PAGE)
                    r = ff.run(LAYOUT, {"look": look}, f"the layout check at {width:g}rem ({look} look)")
                    out += [f"{width:g}rem wide, {look} look{', font ' + str(font_px) + 'px' if font_px else ''}: {m}"
                            for m in r["errors"] + ff.errors()]
                    self.assertEqual(r["entries"], len(gp.entries(gp.load())))
                    self.assertEqual(r["width"], px, "the window did not take the width asked for")
                    places |= set(r["places"])
        finally:
            ff.close()
            ff.s.close()
        return out, places

    def test_the_page_fits_every_width_in_both_looks(self):
        problems, places = self.run_widths()
        more, _ = self.run_widths(browser_check.LARGE_FONT_PX)
        self.assertEqual(problems + more, [], "\n".join(problems + more))
        for place in sorted(places):
            page, _, sid = place.partition("#")
            with urllib.request.urlopen(self.base + page, timeout=10) as r:
                text = r.read().decode()
            if sid:
                self.assertRegex(text, rf'\sid="{re.escape(sid)}"', place)
        widths = ", ".join(f"{w:g}" for w, _ in browser_check.FRAMES)
        print(f"How to read this guide: fits at {widths}rem in both looks, at the normal and a larger font size; "
              f"every entry shows all four parts; {len(places)} places in the guide exist")


if __name__ == "__main__":
    unittest.main(verbosity=2)
