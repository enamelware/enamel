# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #92, the content column and the section band, in the device's Firefox
(headless, its own temporary profile), at the browser's normal font size and
at twice it:

  - in frames from the smallest supported box to a wide page, two of them just
    either side of the point where two thirds becomes too narrow, the column
    is centred and two thirds of its space, or the space less a gutter at each
    side where two thirds would be narrower than --en-c-column-min, and the
    list rows inside it are as wide as it;
  - the section band runs the frame's full width, its content starts and ends
    where the column does, with --en-space-inset above and below, and it grows
    with its content; the hint bar runs the full width too;
  - the section band is --en-surface-sunken, a plain surface with no edge,
    shadow or satin, and the section band and the column have the same boxes
    and look in both looks, with and without the lighter fallback;
  - a row with a title and a button in the column keeps both side by side,
    neither cut off nor overlapping, and nothing scrolls sideways;
  - on the Resize page, the screen laid out at each fixed width follows the
    same rule.

    scripts/test.sh check layout_check
"""
import functools
import http.server
import json
import os
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import components_page as cp  # noqa: E402
from page_frame import NORMAL_PX  # noqa: E402
from serve import Handler  # noqa: E402

# Frame widths, in rem at the normal font size: the smallest supported box,
# two just either side of 45rem, where two thirds is 30rem (--en-c-column-min),
# and wider ones up to 150rem. The frames keep these pixel widths at twice the
# font size, where they hold half as many rem, so the column fills its space
# in more of them.
WIDTHS = [round(w * NORMAL_PX) for w in (20, 35, 44.75, 45.25, 56.25, 87.5, 150)]
HEIGHT_REM = 40

# A row with a title and a button, as the design's focused row has.
BUTTON_ROW = ('<li><div class="en-row" data-focused="true">Internal storage › Videos › Films'
              '<button class="en-button" data-focused="true">Use this folder</button></div></li>')

DOC = ("""<!doctype html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="../tokens/enamel.css"><link rel="stylesheet" href="../components/enamel-components.css">
</head><body style="margin:0;font-family:var(--en-font);line-height:var(--en-line-height);background:var(--en-surface-page);color:var(--en-text)">
""" + cp.layout(cp.LAYOUT_ROWS).replace("  </ul>", f"    {BUTTON_ROW}\n  </ul>") + "\n</body></html>")

HELPERS = browser_check.FRAME_HELPERS + r"""
  const near = (a, b, by = 1) => Math.abs(a - b) <= by;
  const rect = el => el.getBoundingClientRect();
  const px = (d, value) => { const p = d.createElement('div'); p.style.cssText = `position:absolute;width:${value}`;
    d.body.append(p); const v = p.getBoundingClientRect().width; p.remove(); return v; };
  // The column's width in a space W px wide, as DESIGN.md says.
  const expected = (d, W) => {
    const third = W * parseFloat(d.defaultView.getComputedStyle(d.documentElement).getPropertyValue('--en-size-column')) / 100;
    return third >= px(d, 'var(--en-c-column-min)') ? ['two thirds', third] : ['less the gutters', W - 2 * px(d, 'var(--en-space-gutter)')];
  };
  // The column's rule, inside an element whose own box is the space.
  const checkColumn = (d, space, fail) => {
    const s = rect(space), col = space.querySelector('.en-column'), c = rect(col), [kind, want] = expected(d, s.width);
    if (!near(c.width, want)) fail(`the column is ${c.width}px, not ${kind} (${want}px)`);
    if (!near(c.left - s.left, s.right - c.right)) fail(`the column is not centred (${c.left - s.left}px and ${s.right - c.right}px)`);
    for (const row of col.querySelectorAll('.en-row'))
      if (!near(rect(row).left, c.left) || !near(rect(row).right, c.right)) fail(`"${row.textContent.trim()}" is not as wide as the column`);
    return kind;
  };
"""

FRAMES = r"""
async (args) => {
""" + HELPERS + r"""
  const out = { errors: [], seen: [], rootPx };
  for (const W of JSON.parse(args.widths)) {
    if (W < 20 * rootPx - 0.5) continue;  // below the smallest supported box
    const f = await open(args.doc, W, Math.round(""" + str(HEIGHT_REM) + r""" * rootPx)), w = f.contentWindow, d = f.contentDocument;
    const at = `${Math.round(W / rootPx * 100) / 100}rem`, looks = {};
    for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
      d.documentElement.setAttribute('data-en-look', look); d.documentElement.setAttribute('data-en-lighter', lighter);
      finish(d); await settle(w);
      const mode = `${at}, ${look}${lighter === 'true' ? ', lighter' : ''}`, fail = m => out.errors.push(`${mode}: ${m}`);
      const sectionBand = d.querySelector('.en-sectionband'), b = rect(sectionBand), bs = w.getComputedStyle(sectionBand);
      const col = d.querySelector('.en-column'), c = rect(col), cs = w.getComputedStyle(col);
      const kind = checkColumn(d, d.body, fail);
      if (d.scrollingElement.scrollWidth > W) fail(`the page scrolls sideways (${d.scrollingElement.scrollWidth}px)`);
      // The section band: the full width, its content in the column, the inset above and below.
      if (!near(b.left, 0) || !near(b.width, W)) fail(`the section band is ${b.width}px wide from ${b.left}, not the full ${W}px`);
      const kids = [...sectionBand.children].map(rect), top = Math.min(...kids.map(r => r.top)), bottom = Math.max(...kids.map(r => r.bottom));
      if (!kids.every(r => near(r.left, c.left) && r.right <= c.right + 0.5)) fail("the section band's content is not in the column");
      if (!near(parseFloat(bs.paddingLeft), c.left) || !near(parseFloat(bs.paddingRight), W - c.right)) fail("the section band's sides are not the column's");
      const inset = px(d, 'var(--en-space-inset)');
      if (!near(top - b.top, inset) || !near(b.bottom - bottom, inset)) fail(`the section band has ${top - b.top}px above and ${b.bottom - bottom}px below its content, not ${inset}px`);
      if (sectionBand.scrollHeight > sectionBand.clientHeight + 0.5) fail('the section band cuts off its content');
      // A plain surface a step darker than the page.
      const sunken = (() => { const p = d.createElement('div'); p.style.background = 'var(--en-surface-sunken)'; d.body.append(p);
        const v = w.getComputedStyle(p).backgroundColor; p.remove(); return v; })();
      if (bs.backgroundColor !== sunken || sunken !== 'rgb(11, 15, 18)') fail(`the section band is ${bs.backgroundColor}`);
      if (bs.backgroundImage !== 'none' || bs.boxShadow !== 'none' || parseFloat(bs.borderTopWidth) || parseFloat(bs.borderBottomWidth) || bs.outlineStyle !== 'none')
        fail(`the section band has an edge, a shadow or satin (${bs.backgroundImage}, ${bs.boxShadow})`);
      if (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || cs.backgroundImage !== 'none' || cs.boxShadow !== 'none') fail('the column draws something of its own');
      // The bars run the full width and never use the column.
      const bar = rect(d.querySelector('.en-hintbar'));
      if (!near(bar.left, 0) || !near(bar.width, W)) fail(`the hint bar is ${bar.width}px wide, not the full width`);
      // A row's title and a button side by side, neither cut off nor overlapping.
      const row = d.querySelector('.en-row:has(> .en-button)'), button = row.querySelector('.en-button'), r = rect(row), u = rect(button);
      const range = d.createRange(); range.selectNodeContents(row.firstChild); const title = range.getBoundingClientRect();
      if (u.left < title.right - 0.5) fail('the button overlaps the title or has moved under it');
      if (u.right > r.right + 0.5 || u.left < r.left - 0.5) fail('the button spills out of its row');
      if (button.scrollWidth > button.clientWidth + 0.5 || row.scrollWidth > row.clientWidth + 0.5) fail('the row or its button is cut off');
      looks[mode.slice(at.length + 2)] = JSON.stringify([b, c].map(x => [x.left, x.top, x.width, x.height].map(v => Math.round(v * 10) / 10))
                                                         .concat([bs.backgroundColor, bs.backgroundImage, bs.boxShadow, bs.paddingTop, bs.paddingLeft]));
      if (look === 'enamel' && lighter === 'false') out.seen.push(`${at} ${kind} ${Math.round(c.width / rootPx * 100) / 100}rem`);
    }
    const first = looks['enamel'];
    for (const [mode, value] of Object.entries(looks)) if (value !== first) out.errors.push(`${at}: the section band or the column differs in ${mode}: ${value} against ${first}`);
    d.documentElement.removeAttribute('data-en-look'); d.documentElement.removeAttribute('data-en-lighter');
    f.remove();
  }
  return JSON.stringify(out);
}
"""

RESIZE = r"""
async (args) => {
""" + HELPERS + r"""
  const out = { errors: [], seen: [] };
  for (const el of document.querySelectorAll('.site-fixed--layout')) {
    const at = el.closest('.site-frame').querySelector('figcaption').textContent.trim();
    const sectionBand = el.querySelector('.en-sectionband');
    // The frame's edge is an outline, so its whole box is the space.
    const kind = checkColumn(document, el, m => out.errors.push(`${at}: ${m}`));
    if (!near(rect(sectionBand).width, rect(el).width)) out.errors.push(`${at}: the section band is not the frame's full width`);
    out.seen.push(`${at}: ${kind}`);
  }
  return JSON.stringify(out);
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

    def browser(self, font_px=None):
        ff = browser_check.Firefox(False, font_px)
        self.addCleanup(ff.s.close)
        self.addCleanup(ff.close)
        return ff

    def test_the_column_and_the_band_in_frames(self):
        for font_px in (None, browser_check.LARGE_FONT_PX):
            with self.subTest(font=font_px or "normal"):
                ff = self.browser(font_px)
                ff.load(self.base + "components.html")
                out = ff.run(FRAMES, {"widths": json.dumps(WIDTHS), "doc": DOC}, "the layout frame check")
                errors = out["errors"] + [f"script error: {e}" for e in ff.errors()]
                self.assertEqual(errors, [], "\n".join(errors[:40]))
                self.assertEqual(out["rootPx"], font_px or 16)
                kinds = {s.split(" ")[1] for s in out["seen"]}
                self.assertEqual(kinds, {"two", "less"}, f"both kinds of column should be seen: {out['seen']}")
                print(f"Content column and section band, {out['rootPx']:g}px per rem: {', '.join(out['seen'])}")

    def test_the_resize_page_at_each_fixed_width(self):
        ff = self.browser()
        ff.load(self.base + "resize.html")
        out = ff.run(RESIZE, {}, "the Resize page's layout frames")
        errors = out["errors"] + [f"script error: {e}" for e in ff.errors()]
        self.assertEqual(errors, [], "\n".join(errors))
        self.assertEqual(len(out["seen"]), len(browser_check.FRAMES))
        print("Resize page, the screen laid out at each fixed width: " + "; ".join(out["seen"]))


if __name__ == "__main__":
    unittest.main()
