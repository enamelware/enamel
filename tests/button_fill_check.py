# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #86, a button's see-through fills in the device's Firefox (headless, its
own temporary profile), in both looks, with and without the lighter fallback, as
#99 left them (tests/on_row_check.py has the rest of #99):

  - on every style guide page that shows buttons, each resting button is lighter
    than what is really behind it and its label has at least 4.5:1; each disabled
    one is never lighter, and its label has 3.8:1 on a focused row, 4.5:1 elsewhere;
  - a resting, icon, disabled and disabled primary button on a focused row and a
    row (On row buttons there), the page and the action bar have the colours #86
    lists, a resting one on the page and the action bar the solid control grey;
    on both kinds of row the disabled fill is darker than the row;
  - focused and pressed buttons keep their solid fill and dark text there;
  - the Components page's focused row shows its two buttons side by side at its end.

The colours are the solid ones, without the satin light's faint white.

    scripts/test.sh check button_fill_check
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
  // A computed colour as [red, green, blue, strength]: rgb(), rgba() or color(srgb ...).
  const parse = v => {
    const n = v.match(/-?[\d.]+(?:e-?\d+)?/g).map(Number);
    if (/^rgb/.test(v)) return [n[0], n[1], n[2], n[3] ?? 1];
    if (/^color\(srgb /.test(v)) return [n[0] * 255, n[1] * 255, n[2] * 255, n[3] ?? 1];
    throw new Error('a colour the check cannot read: ' + v);
  };
  const over = (top, base) => [0, 1, 2].map(i => top[3] * top[i] + (1 - top[3]) * base[i]).concat(1);
  const token = v => { const p = document.createElement('div'); p.style.backgroundColor = v; document.body.append(p); const c = parse(cs(p).backgroundColor); p.remove(); return c; };
  const hex = c => '#' + c.slice(0, 3).map(x => Math.round(x).toString(16).padStart(2, '0')).join('').toUpperCase();
  const light = c => { const [r, g, b] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const contrast = (a, b) => { const [x, y] = [light(a), light(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  // What is behind an element: every ancestor's fill, down to the first solid one.
  const behind = el => {
    const layers = [];
    for (let p = el.parentElement; p; p = p.parentElement) {
      const c = parse(cs(p).backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
    }
    if (!layers.length || layers[layers.length - 1][3] !== 1) throw new Error('nothing solid behind ' + el.outerHTML.slice(0, 80));
    return layers.reduceRight((base, c) => over(c, base));
  };
  const drawn = el => over(parse(cs(el).backgroundColor), behind(el));
  const BASES = { 'a focused row': token('var(--en-surface-control)'), 'a row': token('var(--en-surface-raised)'),
                  'the page': token('var(--en-surface-page)'), 'the action bar': token('var(--en-surface-bar)') };
  const seen = {};

  // Every kind of button on every background, added for the check.
  const kinds = '<button class="en-button" data-k="rest">Use folder</button>' +
    '<button class="en-button en-button--icon" data-k="rest" aria-label="More">+</button>' +
    '<button class="en-button" data-k="off" disabled>Remove</button>' +
    '<button class="en-button en-button--primary" data-k="off" disabled>Scan</button>' +
    '<button class="en-button" data-k="focus" data-focused="true">Open</button>' +
    '<button class="en-button" data-k="press" data-focused="true" data-pressed="true">Open</button>';
  // On rows they are On row buttons (#99): in a focused row's actions, and with
  // the variant's class on a row at rest, whose actions would be hidden.
  const box = document.createElement('div');
  box.style.backgroundColor = 'var(--en-surface-page)';
  box.innerHTML = `<div class="en-row" data-focused="true" data-on="a focused row"><span>Films</span><span class="en-row__actions">${kinds}</span></div>` +
    `<div class="en-row" data-on="a row">${kinds.replaceAll('class="en-button', 'class="en-button en-button--on-row')}</div>` +
    `<div data-on="the page">${kinds}</div>` +
    `<header class="en-actionbar" style="position: static" data-on="the action bar">${kinds}</header>`;
  document.querySelector('main').append(box);
  // A resting Default is the solid control grey (null here) since #99; On row
  // and disabled buttons have the colours #86 lists.
  const WANT = { 'a focused row': ['#5A606A', '#313640'], 'a row': ['#44474D', '#1C1E25'],
                 'the page': [null, '#0B1016'], 'the action bar': [null, '#000000'] };
  const near = (a, b) => [1, 3, 5].every(i => Math.abs(parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)) <= 1);

  for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
    root.setAttribute('data-en-look', look); root.setAttribute('data-en-lighter', lighter); await settle();
    const mode = `${look}${lighter === 'true' ? ', lighter' : ''}`, fail = m => errors.push(`${mode}: ${m}`);
    const FOCUS = token('var(--en-focus-fill)'), PRESS = token('var(--en-focus-fill-pressed)'), INK = token('var(--en-focus-fill-ink)');
    const GREY = token('var(--en-surface-control)');
    for (const [where, [rest, off]] of Object.entries(WANT)) for (const el of box.querySelectorAll(`[data-on="${where}"] .en-button`)) {
      const k = el.dataset.k, got = drawn(el), text = parse(cs(el).color), name = `${el.className} (${k}) on ${where}`;
      if (hex(behind(el)) !== hex(BASES[where])) fail(`${name}: behind it is ${hex(behind(el))}`);
      if (k === 'rest' && rest && !near(hex(got), rest)) fail(`${name} is ${hex(got)}, not ${rest}`);
      if (k === 'rest' && !rest && (hex(got) !== hex(GREY) || parse(cs(el).backgroundColor)[3] !== 1)) fail(`${name} is ${cs(el).backgroundColor}, not the solid control grey`);
      if (k === 'off' && !near(hex(got), off)) fail(`${name} is ${hex(got)}, not ${off}`);
      if (k === 'off' && where.endsWith('row') && !(light(got) < light(behind(el)))) fail(`${name} is not darker than the row`);
      if (k === 'focus' && (hex(got) !== hex(FOCUS) || parse(cs(el).backgroundColor)[3] !== 1 || hex(text) !== hex(INK))) fail(`${name} is ${hex(got)} with ${hex(text)} text`);
      if (k === 'press' && (hex(got) !== hex(PRESS) || parse(cs(el).backgroundColor)[3] !== 1 || hex(text) !== hex(INK))) fail(`${name} is ${hex(got)} with ${hex(text)} text`);
    }
    // Every button on the page, the added ones included, on what is really behind it.
    for (const el of document.querySelectorAll('.en-button:not([data-focused="true"], [data-pressed="true"])')) {
      if (el.classList.contains('en-button--primary') && !el.disabled) continue;
      const base = behind(el), got = drawn(el), r = contrast(parse(cs(el).color), got);
      const where = Object.keys(BASES).find(k => hex(BASES[k]) === hex(base)) || hex(base);
      const name = `"${el.textContent.trim().slice(0, 30) || el.getAttribute('aria-label')}"${el.disabled ? ', disabled,' : ''} on ${where}`;
      const need = el.disabled && where === 'a focused row' ? 3.8 : 4.5;
      if (r < need) fail(`${name}: its label is ${r.toFixed(2)}:1, below ${need}:1`);
      if (!el.disabled && !(light(got) > light(base))) fail(`${name} is not lighter than what is behind it`);
      if (el.disabled && light(got) > light(base)) fail(`${name} is lighter than what is behind it`);
      if (!box.contains(el)) seen[where] = (seen[where] || 0) + 1;
    }
  }
  box.remove();
  for (const a of ['data-en-look', 'data-en-lighter']) root.removeAttribute(a);
  await settle();

  if (args.example) {
    const row = document.querySelector('#button .en-row[data-focused="true"]'), [open, use] = row.querySelectorAll('.en-row__actions .en-button');
    const a = open.getBoundingClientRect(), b = use.getBoundingClientRect(), r = row.getBoundingClientRect();
    const px = v => { const p = document.createElement('div'); p.style.width = v; document.body.append(p); const w = p.getBoundingClientRect().width; p.remove(); return w; };
    if (Math.abs(b.left - a.right - px('var(--en-space-gap)')) > 0.5) errors.push(`the example's buttons are ${b.left - a.right}px apart`);
    if (Math.abs(r.right - b.right - px('var(--en-space-inset)')) > 0.5) errors.push(`the example's buttons end ${r.right - b.right}px from the row's end`);
  }
  return JSON.stringify({ errors, seen });
}
"""


class ButtonFill(unittest.TestCase):
    def test_every_button_shows_on_what_is_behind_it(self):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ff = None
        try:
            ff = browser_check.Firefox(False)
            seen = {}
            for page in PAGES:
                ff.load(f"http://127.0.0.1:{server.server_port}/docs/{page}")
                out = ff.run(MEASURE, {"example": "yes" if page == "components.html" else None}, f"the button check on {page}")
                errors = out["errors"] + ([f"script errors: {ff.errors()}"] if ff.errors() else [])
                self.assertEqual(errors, [], f"{page}:\n" + "\n".join(errors))
                for where, count in out["seen"].items():
                    seen[where] = seen.get(where, 0) + count
            self.assertEqual(set(seen), {"a focused row", "a row", "the page", "the action bar"},
                             "the style guide shows buttons on another background; add it to check_guide.PAIRS")
            print("Button fills: right in both looks, with and without the lighter fallback; the style guide's own "
                  "buttons measured on " + ", ".join(f"{k} ({v})" for k, v in sorted(seen.items())))
        finally:
            if ff:
                ff.close()
                ff.s.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
