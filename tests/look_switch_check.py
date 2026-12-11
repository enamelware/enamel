# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #54, the style guide's Look switch and the two looks on the Components
page, in the device's Firefox (headless, its own temporary profile):

  - on every page, the menu shows four switches: Accent, Look, Motion and
    Lighter fallback. Baseline puts the look on the whole page, and Enamel
    takes it off again;
  - the accent, the motion and the lighter fallback switch without touching
    the look, and the other way round;
  - on the Components page, whatever the switches say, each pair's Enamel
    example is in the Enamel look and its Baseline example in the baseline
    look; with the lighter fallback on, neither has a lift;
  - a pair sits side by side, Enamel first, and stacks in a narrow space,
    with nothing wider than its column.

    scripts/test.sh check look_switch_check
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
from check_guide import PAGES  # noqa: E402
from serve import Handler  # noqa: E402

SWITCHES = r"""
async () => {
  const root = document.documentElement, errors = [], fail = m => errors.push(m);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const box = [...document.querySelectorAll('.site-menu .site-switch')];
  const shown = box.filter(b => b.getBoundingClientRect().height > 0).map(b => b.querySelector('.site-switch__label').textContent);
  if (shown.join() !== 'Accent,Look,Motion,Lighter fallback') fail(`the menu shows ${shown.join()}`);
  const choose = async (label, name) => {
    const b = box.find(x => x.querySelector('.site-switch__label').textContent === label);
    const tab = b && [...b.querySelectorAll('.en-tab')].find(t => t.textContent === name);
    if (!tab) return fail(`no ${name} on the ${label} switch`);
    tab.click(); await frame();
    const on = [...b.querySelectorAll('[aria-selected="true"]')].map(t => t.textContent).join();
    if (on !== name) fail(`after choosing ${name}, the ${label} switch marks ${on}`);
  };
  const fill = () => getComputedStyle(root).getPropertyValue('--en-focus-fill').trim();
  const state = () => ['look', 'accent', 'motion', 'lighter'].map(a => root.getAttribute('data-en-' + a)).join();
  const want = (what, value) => { if (state() !== value) fail(`${what}: look, accent, motion and lighter are ${state()}, not ${value}`); };
  const enamel = fill();
  await choose('Look', 'Baseline');
  if (fill() === enamel || fill() !== '#FFFFFF') fail(`with Baseline chosen, the focus fill is ${fill()}`);
  await choose('Accent', 'Sage'); want('changing the accent', 'baseline,sage,,');
  await choose('Motion', 'Reduced'); want('reducing motion', 'baseline,sage,reduced,');
  await choose('Lighter fallback', 'Lighter'); want('the lighter fallback', 'baseline,sage,reduced,true');
  await choose('Look', 'Enamel'); want('back to Enamel', 'enamel,sage,reduced,true');
  if (fill() !== enamel) fail('choosing Enamel does not bring the Enamel look back');
  return JSON.stringify(errors);
}
"""

PAIRS = r"""
async () => {
  const root = document.documentElement, errors = [], fail = m => { if (errors.length < 20) errors.push(m); };
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); };
  const PROPS = ['backgroundColor', 'backgroundImage', 'color', 'boxShadow', 'borderRadius', 'transform', 'outlineColor', 'maskImage', 'width', 'height'];
  const drawn = fig => [...fig.querySelectorAll('.site-stage *')].map(el => [null, '::before', '::after'].map(p => {
    const s = getComputedStyle(el, p); return PROPS.map(k => s[k]).join(';'); }).join('|'));
  const figs = [...document.querySelectorAll('.site-looks > figure')];
  const set = async (look, lighter) => {
    look ? root.setAttribute('data-en-look', look) : root.removeAttribute('data-en-look');
    lighter ? root.setAttribute('data-en-lighter', lighter) : root.removeAttribute('data-en-lighter');
    await settle();
    return figs.map(drawn);
  };
  const rise = el => { const t = getComputedStyle(el).transform; return t === 'none' ? 0 : new DOMMatrix(t).m42; };
  root.setAttribute('data-en-motion', 'full');
  for (const lighter of [null, 'true']) {
    const on = lighter ? ' with the lighter fallback' : '';
    const first = await set(null, lighter);
    if (lighter) for (const b of document.querySelectorAll('.site-looks .en-button, .site-looks .en-picker__row'))
      if (Math.abs(rise(b)) > 0.01) fail(`${b.className} lifts${on}`);
    const second = await set('baseline', lighter);
    figs.forEach((f, i) => { const at = first[i].findIndex((v, n) => v !== second[i][n]);
      if (at >= 0) fail(`${f.querySelector('figcaption').textContent}${on} follows the page's look: ${first[i][at]} and ${second[i][at]}`); });
  }
  await set(null, null);
  // The pairs really differ, and each is in the look it is labelled with.
  const face = look => document.querySelector(`.site-looks [data-en-look="${look}"] .en-button[data-focused="true"]`);
  const colour = v => { const p = document.createElement('i'); p.style.backgroundColor = v; document.body.append(p); const c = getComputedStyle(p).backgroundColor; p.remove(); return c; };
  if (getComputedStyle(face('enamel')).backgroundColor !== colour('var(--en-cream)')) fail('the Enamel button is not cream');
  if (Math.abs(rise(face('enamel')) + 4) > 0.01) fail('the focused Enamel button does not rise');
  if (getComputedStyle(face('baseline')).backgroundColor !== colour('var(--en-text-strong)')) fail('the Baseline button is not white');
  if (Math.abs(rise(face('baseline'))) > 0.01) fail('the focused Baseline button rises');

  const layout = (columns) => {
    for (const grid of document.querySelectorAll('.site-looks')) {
      const own = [...grid.children];
      for (let i = 0; i < own.length; i += 2) {
        const [e, b] = [own[i], own[i + 1]].map(f => f.getBoundingClientRect());
        const name = own[i].querySelector('figcaption').textContent;
        const beside = Math.abs(e.top - b.top) < 1 && b.left >= e.right;
        if (columns === 2 && !beside) fail(`${name}: the two looks are not side by side`);
        if (columns === 1 && b.top < e.bottom) fail(`${name}: the two looks do not stack`);
        if (columns === 2 && Math.abs(e.width - b.width) > 1) fail(`${name}: the two looks have different widths`);
      }
      for (const f of own) if (f.scrollWidth > f.clientWidth + 1) fail(`${f.querySelector('figcaption').textContent}: wider than its column`);
    }
  };
  const main = document.querySelector('main');
  layout(2);
  main.style.width = '30rem'; await frame();
  layout(1);
  main.style.width = '20rem'; await frame();
  layout(1);
  main.style.width = '';
  return JSON.stringify({ errors, count: figs.length });
}
"""


class LookSwitch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/docs/"
        cls.ff = browser_check.Firefox(False)

    @classmethod
    def tearDownClass(cls):
        cls.ff.close()
        cls.ff.s.close()
        cls.server.shutdown()
        cls.server.server_close()

    def test_the_switches_on_every_page(self):
        for page in PAGES:
            self.ff.load(self.base + page)
            errors = self.ff.run(SWITCHES, {}, f"the look switch check on {page}") + self.ff.errors()
            self.assertEqual(errors, [], f"{page}: {errors}")

    def test_the_pairs_on_the_components_page(self):
        self.ff.load(self.base + "components.html")
        out = self.ff.run(PAIRS, {}, "the check of both looks")
        self.assertEqual(out["errors"] + self.ff.errors(), [])
        self.assertGreater(out["count"], 40)
        print(f"Look switch: right on {len(PAGES)} pages; {out['count'] // 2} examples in both looks hold theirs")


if __name__ == "__main__":
    unittest.main()
