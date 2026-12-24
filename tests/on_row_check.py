# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #99, Button / Default solid at rest again and the On row variant, in the
device's Firefox (headless, its own temporary profile), in both looks, with and
without the lighter fallback:

  - a resting Default button, text and icon, on the page, in the action bar, in
    a dialog, in a picker and over a picture computes the solid control grey;
  - a resting button in a row's actions computes the see-through On row fill, on
    a focused row and on a row at rest, with no class of its own, and
    `.en-button--on-row` on its own gives the same fill;
  - a focused On row button computes the same colours, edge and lift as a
    focused Default one, and while it has the focus the other button on its row
    keeps the On row fill; pressed and disabled ones match Default's too;
  - on the Components page, the Button section's Default examples are solid and
    its On row ones see-through, and no page uses the variant's class anywhere
    else.

tests/test_on_row.py reads the same from the files.

    scripts/test.sh check on_row_check
"""
import functools
import http.server
import os
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
from serve import Handler  # noqa: E402

PAGES = ["components.html", "motion.html", "resize.html"]

MEASURE = r"""
async (args) => {
  const root = document.documentElement, errors = [], cs = el => getComputedStyle(el);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); };
  const fill = v => { const p = document.createElement('div'); p.style.backgroundColor = v; document.body.append(p); const c = cs(p).backgroundColor; p.remove(); return c; };
  const LOOK = ['background-color', 'color', 'box-shadow', 'transform', 'background-image'];
  const looks = el => Object.fromEntries(LOOK.map(p => [p, cs(el).getPropertyValue(p)]));
  const same = (a, b) => LOOK.filter(p => a[p] !== b[p]).map(p => `${p} ${a[p]} vs ${b[p]}`);

  const kinds = '<button class="en-button" data-k="rest">Use folder</button>' +
    '<button class="en-button en-button--icon" data-k="rest" aria-label="More">+</button>';
  const box = document.createElement('div');
  box.innerHTML =
    `<div data-on="the page">${kinds}</div>` +
    `<header class="en-actionbar" style="position: static" data-on="the action bar">${kinds}</header>` +
    `<dialog class="en-dialog" open aria-label="Choose" data-on="a dialog">${kinds}</dialog>` +
    `<div class="en-picker" data-on="a picker">${kinds}</div>` +
    `<div class="site-poster" data-on="a picture">${kinds}</div>` +
    `<div class="en-row" data-on="a resting row's actions" data-row="on"><span>Films</span><span class="en-row__actions">${kinds}</span></div>` +
    `<div class="en-row" data-focused="true" data-on="a focused row's actions" data-row="on"><span>Films</span><span class="en-row__actions">${kinds}</span></div>` +
    `<div data-on="the variant on its own" data-row="on"><button class="en-button en-button--on-row" data-k="rest">Use folder</button></div>` +
    `<div data-pair="default"><button class="en-button" data-k="focus" data-focused="true">Open</button>` +
    `<button class="en-button" data-k="press" data-focused="true" data-pressed="true">Open</button>` +
    `<button class="en-button" data-k="off" disabled>Open</button></div>` +
    `<div class="en-row" data-pair="on row"><span>Films</span><span class="en-row__actions">` +
    `<button class="en-button" data-k="focus" data-focused="true">Open</button>` +
    `<button class="en-button" data-k="other">Use folder</button></span></div>` +
    `<div class="en-row" data-pair="on row"><span>Films</span><span class="en-row__actions">` +
    `<button class="en-button" data-k="press" data-focused="true" data-pressed="true">Open</button>` +
    `<button class="en-button" data-k="off" disabled>Use folder</button></span></div>`;
  document.querySelector('main').append(box);
  const counted = {};

  for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
    root.setAttribute('data-en-look', look); root.setAttribute('data-en-lighter', lighter); await settle();
    const mode = `${look}${lighter === 'true' ? ', lighter' : ''}`, fail = m => errors.push(`${mode}: ${m}`);
    const GREY = fill('var(--en-surface-control)'), SEE = fill('var(--en-c-button-fill)');
    if (GREY === SEE) fail('the control grey and the On row fill compute the same');
    for (const el of box.querySelectorAll('[data-on] .en-button')) {
      const where = el.closest('[data-on]'), want = where.dataset.row ? SEE : GREY, got = cs(el).backgroundColor;
      counted[where.dataset.on] = (counted[where.dataset.on] || 0) + 1;
      if (got !== want) fail(`${el.className} in ${where.dataset.on} is ${got}, not ${want}`);
    }
    const ref = Object.fromEntries([...box.querySelectorAll('[data-pair="default"] .en-button')].map(el => [el.dataset.k, looks(el)]));
    for (const el of box.querySelectorAll('[data-pair="on row"] .en-button')) {
      const k = el.dataset.k;
      if (k === 'other') { if (cs(el).backgroundColor !== SEE) fail(`the other button on a row whose button has the focus is ${cs(el).backgroundColor}, not ${SEE}`); continue; }
      const diff = same(looks(el), ref[k]);
      if (diff.length) fail(`an On row button (${k}) differs from Default: ${diff.join('; ')}`);
    }
    if (args.page === 'components.html') {
      const section = document.querySelector('#button');
      const want = { 'Default': GREY, 'Default, in the action bar': GREY, 'Default, over a picture': GREY,
                     'On row, on a focused row, the first button focused': SEE, 'On row, on a resting row': SEE };
      const seen = new Set();
      for (const fig of section.querySelectorAll('figure')) {
        const cap = fig.querySelector('figcaption')?.textContent.trim();
        if (!(cap in want)) continue;
        seen.add(cap);
        const resting = [...fig.querySelectorAll('.en-button:not([data-focused="true"], :disabled)')];
        if (!resting.length) fail(`the example "${cap}" has no resting button`);
        for (const el of resting) if (cs(el).backgroundColor !== want[cap]) fail(`"${cap}": a resting button is ${cs(el).backgroundColor}, not ${want[cap]}`);
      }
      for (const cap of Object.keys(want)) if (!seen.has(cap)) fail(`the Button section has no example "${cap}"`);
    }
  }
  box.remove();
  for (const a of ['data-en-look', 'data-en-lighter']) root.removeAttribute(a);
  await settle();
  const outside = [...document.querySelectorAll('.en-button--on-row')].filter(el => !el.closest('#button'));
  if (outside.length) errors.push(`${outside.length} button(s) use .en-button--on-row outside the Button section`);
  return JSON.stringify({ errors, counted });
}
"""


class OnRow(unittest.TestCase):
    def test_default_is_solid_and_on_row_is_see_through(self):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ff = None
        try:
            ff = browser_check.Firefox(False)
            for page in PAGES:
                ff.load(f"http://127.0.0.1:{server.server_port}/docs/{page}")
                out = ff.run(MEASURE, {"page": page}, f"the On row check on {page}")
                errors = out["errors"] + ([f"script errors: {ff.errors()}"] if ff.errors() else [])
                self.assertEqual(errors, [], f"{page}:\n" + "\n".join(errors))
                self.assertEqual(len(out["counted"]), 8, out["counted"])
            print("On row: Default solid on the page, in the action bar, a dialog, a picker and over a picture; "
                  "On row see-through in rows and on its own, and focused, pressed and disabled like Default, "
                  "in both looks, with and without the lighter fallback")
        finally:
            if ff:
                ff.close()
                ff.s.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
