# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #53, the baseline look in the device's Firefox (headless, its own
temporary profile):

  - with data-en-look="baseline" on <html>, every component example on the
    Components page is flat: no shadow but the outlined band's line, no
    picture, corners of 2px or round;
  - a focused or pressed button and picker row: a white or light grey fill,
    dark text, no underside drawn at all (the page is drawn exactly as with no
    shadow), and no movement; a focused destructive row keeps its red face;
  - a focused tile keeps its ring and growth, without the glow;
  - the toggle's knob is white, and the accent still switches;
  - every component keeps its size, at rest and focused;
  - the lighter fallback on top changes nothing; reduced motion works;
  - issue #90, the one exception: a pinned top bar keeps its shadow,
    see-through black and blur, and the lighter fallback makes it solid
    near black with no shadow and no blur; with content under it, its
    unselected tabs' text is white, and on the lighter fallback's solid bar
    it has the colours it has when pinned;
  - on an element instead of <html>, everything inside it follows;
  - data-en-look="enamel" is the same as no attribute;
  - with no attribute, what the look switches (underside, rise, fills, glow
    and knob) is drawn as it was before the look existed.

    scripts/test.sh check baseline_look_check
"""
import functools
import http.server
import os
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
from serve import Handler  # noqa: E402

MEASURE = r"""
async () => {
  const root = document.documentElement, out = { errors: [] }, cs = (el, p) => getComputedStyle(el, p);
  const fail = m => out.errors.push(m);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); };
  const colour = v => { const p = document.createElement('div'); p.style.backgroundColor = v; document.body.append(p); const c = cs(p).backgroundColor; p.remove(); return c; };
  const WHITE = colour('var(--en-text-strong)'), PRESSED = colour('var(--en-grey-1)'), INK = colour('var(--en-grey-7)');
  const RED = colour('var(--en-danger)'), CREAM = colour('var(--en-cream)');
  // Left out: examples with a fallback or look of their own (the pairs, tests/look_switch_check.py).
  const OWN = '[data-en-lighter]:not(html), figure[data-en-look]';
  const all = [...document.querySelectorAll('main [class*="en-"]')].filter(el => !el.closest(OWN) && [...el.classList].some(c => c.startsWith('en-')));
  const PSEUDO = [null, '::before', '::after'];
  // A top bar past its rest stage: the one exception to "no shadow" and "the lighter fallback changes nothing".
  const pinnedBar = el => el.matches('.en-topbar:is([data-stage="pinned"], [data-stage="under"], :has(> .en-topbar__title))');
  // An unselected tab, or a part of one, on a top bar with content under it: white there in both looks
  // (the testing feedback on #90), and the colour it has when pinned on the lighter fallback's solid bar.
  const ownText = el => !!el.closest('.en-topbar[data-stage="under"] .en-tab:not([aria-selected="true"])');
  const look = () => all.map(el => PSEUDO.map(p => { const s = cs(el, p);
    return [s.backgroundColor, s.backgroundImage, s.color, s.boxShadow, s.borderRadius, s.transform, s.outlineColor, s.maskImage].join(';'); }).join('|'));
  const sizes = () => all.map(el => el.offsetWidth + 'x' + el.offsetHeight);
  // The shadows in a box-shadow value that draw something.
  const drawn = v => v === 'none' ? [] : v.split(/,(?![^()]*\))/).filter(s =>
    !/\/ 0\)|rgba\([^)]*, 0\)|transparent/.test(s) && !/ 0px 0px 0px (0|-1)px$/.test(s.trim()));
  root.setAttribute('data-en-motion', 'full'); await settle();
  const enamel = look(), enamelSizes = sizes();
  if (!all.some(el => drawn(cs(el).boxShadow).length > 1)) fail('the check found no satin to begin with');

  // With no attribute, everything the look switches is drawn as it was before the look existed.
  const shadow = v => { const p = document.createElement('div'); p.style.boxShadow = v; document.body.append(p); const c = cs(p).boxShadow; p.remove(); return c; };
  const was = (what, is, want) => { if (is !== want) fail(`the Enamel look has changed: ${what} is ${is}, not ${want}`); };
  const set = async (el, attrs) => { const had = Object.keys(attrs).map(a => [a, el.getAttribute(a)]);
    for (const [a, v] of Object.entries(attrs)) v === null ? el.removeAttribute(a) : el.setAttribute(a, v);
    await settle();
    return () => had.forEach(([a, v]) => v === null ? el.removeAttribute(a) : el.setAttribute(a, v)); };
  const UNDERSIDE = shadow('0 var(--en-focus-underside) 0 var(--en-focus-ring), var(--en-lift-shadow)');
  for (const sel of ['.en-button:not(:disabled)', '.en-picker__row', '.en-row--destructive', '.en-picker__row--destructive']) {
    const el = [...document.querySelectorAll('main ' + sel)].find(x => !x.closest(OWN));
    if (!el) { fail(`no ${sel} on the page`); continue; }
    let back = await set(el, { 'data-focused': 'true', 'data-pressed': null });
    was(`a focused ${sel}'s underside`, cs(el).boxShadow, UNDERSIDE);
    was(`a focused ${sel}'s rise`, new DOMMatrix(cs(el).transform).m42, -4);
    if (!sel.includes('destructive')) was(`a focused ${sel}'s fill`, cs(el).backgroundColor, CREAM);
    back();
    back = await set(el, { 'data-focused': 'true', 'data-pressed': 'true' });
    if (!sel.includes('destructive')) was(`a pressed ${sel}'s fill`, cs(el).backgroundColor, colour('var(--en-cream-pressed)'));
    back();
  }
  const firstTile = document.querySelector('main .en-tile'), tileBack = await set(firstTile, { 'data-focused': 'true' });
  was('a focused tile\'s glow', cs(firstTile, '::after').boxShadow,
      shadow('0 0 var(--en-c-tile-glow) calc(var(--en-focus-ring-offset) + var(--en-focus-ring-width)) var(--en-accent-glow)'));
  tileBack();
  was('an off toggle\'s knob', cs(document.querySelector('main .en-toggle[aria-pressed="false"]'), '::before').backgroundColor, CREAM);
  await settle();

  root.setAttribute('data-en-look', 'enamel'); await settle();
  if (look().join() !== enamel.join()) fail('data-en-look="enamel" is not the same as no attribute');

  root.setAttribute('data-en-look', 'baseline'); await settle();
  const baseline = look();
  // Issue #90: a pinned top bar keeps Gaming Mode's own shadow, see-through black and blur in the
  // baseline look, and the lighter fallback makes it solid near black with no shadow and no blur.
  const bars = all.filter(pinnedBar);
  if (!bars.length) fail('no pinned top bar on the page');
  const barShadow = el => shadow(el.getAttribute('data-stage') === 'under' ? 'var(--en-shadow-3)' : 'var(--en-shadow-2)');
  const BAR_SEE_THROUGH = colour('color-mix(in srgb, var(--en-surface-bar) var(--en-c-topbar-strength), transparent)');
  const BAR_SOLID = colour('color-mix(in srgb, var(--en-surface-bar) var(--en-c-topbar-strength), var(--en-surface-page))');
  for (const el of bars) {
    const s = cs(el), under = el.getAttribute('data-stage') === 'under';
    if (s.boxShadow !== barShadow(el)) fail(`a pinned top bar in the baseline look has the shadow ${s.boxShadow}, not ${barShadow(el)}`);
    if (s.backgroundColor !== BAR_SEE_THROUGH) fail(`a pinned top bar in the baseline look is ${s.backgroundColor}, not ${BAR_SEE_THROUGH}`);
    if (under !== (s.backdropFilter !== 'none')) fail(`a top bar in the baseline look has the blur ${s.backdropFilter} at the stage ${el.getAttribute('data-stage')}`);
  }
  const texts = all.filter(ownText);
  if (!texts.length) fail('no unselected tab on a top bar with content under it');
  const ink = el => el.classList.contains('en-dot') ? cs(el).backgroundColor : cs(el).color;
  for (const el of texts) if (ink(el) !== WHITE) fail(`on a top bar with content under it, ${el.className} is ${ink(el)} in the baseline look, not white`);
  if (sizes().join() !== enamelSizes.join()) fail('the baseline look changes a component\'s size');
  for (const el of all) for (const p of PSEUDO) {
    const s = cs(el, p), name = el.className + (p || '');
    if (p && s.content === 'none') continue;
    if (drawn(s.boxShadow).length && !el.classList.contains('en-band--outline') && !(pinnedBar(el) && !p)) fail(`${name} has a shadow: ${s.boxShadow}`);
    if (s.backgroundImage.includes('url(')) fail(`${name} is speckled`);
    if (s.backgroundImage !== 'none' && !el.classList.contains('en-menu__item')) fail(`${name} has a picture: ${s.backgroundImage}`);
    if (s.maskImage.includes('url(')) fail(`${name} has accent flecks`);
    if ([s.backgroundColor, s.color].includes(CREAM)) fail(`${name} is still cream`);
    for (const corner of s.borderRadius.split(/[ /]+/))
      if (!['0px', '2px', '999px'].includes(corner) && !el.classList.contains('en-glyph--shoulder')) fail(`${name} has a ${corner} corner`);
    if (s.transform !== 'none' && !el.classList.contains('en-tile') && new DOMMatrix(s.transform).m42 !== 0) fail(`${name} has moved: ${s.transform}`);
  }
  // The speckle: an empty mask, not no mask (which would tint the whole area).
  const speckle = document.querySelector('main .en-speckle');
  if (cs(speckle, '::before').maskImage === 'none') fail('the accent flecks\' mask is gone, so the whole area is tinted');

  for (const el of document.querySelectorAll('main .en-button:not(:disabled), main .en-picker__row, main .en-row--destructive')) {
    if (el.closest(OWN)) continue;
    const was = [el.getAttribute('data-focused'), el.getAttribute('data-pressed')];
    const red = /--destructive/.test(el.className), name = el.className;
    el.removeAttribute('data-pressed'); el.setAttribute('data-focused', 'true');
    await frame();
    if (Math.abs(new DOMMatrix(cs(el).transform).m42) > 0.001) fail(`${name}: focus moves it`);
    await settle();
    if (cs(el).backgroundColor !== (red ? RED : WHITE)) fail(`${name}: focused it is ${cs(el).backgroundColor}`);
    if (cs(el).color !== (red ? WHITE : INK)) fail(`${name}: its focused text is ${cs(el).color}`);
    if (Math.abs(new DOMMatrix(cs(el).transform).m42) > 0.001) fail(`${name}: focused, it has risen`);
    if (drawn(cs(el).boxShadow).length) fail(`${name}: focused, it has a shadow: ${cs(el).boxShadow}`);
    el.setAttribute('data-pressed', 'true'); await settle();
    if (Math.abs(new DOMMatrix(cs(el).transform).m42) > 0.001) fail(`${name}: pressing moves it`);
    if (drawn(cs(el).boxShadow).length) fail(`${name}: pressed, it has a shadow: ${cs(el).boxShadow}`);
    if (cs(el).backgroundColor !== (red ? RED : PRESSED)) fail(`${name}: pressed it is ${cs(el).backgroundColor}`);
    ['data-focused', 'data-pressed'].forEach((a, i) => was[i] === null ? el.removeAttribute(a) : el.setAttribute(a, was[i]));
  }
  const tile = document.querySelector('main .en-tile'), had = tile.hasAttribute('data-focused');
  tile.setAttribute('data-focused', 'true'); await settle();
  const ring = cs(tile, '::after');
  if (ring.outlineStyle !== 'solid' || ring.outlineColor !== colour('var(--en-accent)')) fail('a focused tile has lost its ring');
  if (drawn(ring.boxShadow).length) fail(`a focused tile still glows: ${ring.boxShadow}`);
  if (!(new DOMMatrix(cs(tile).transform).a > 1)) fail('a focused tile no longer grows');
  if (!had) tile.removeAttribute('data-focused');
  const off = document.querySelector('main .en-toggle[aria-pressed="false"]');
  if (cs(off, '::before').backgroundColor !== WHITE) fail('the off toggle\'s knob is not white');
  await settle();

  // The accent still switches.
  const on = document.querySelector('main .en-toggle[aria-pressed="true"]');
  root.setAttribute('data-en-accent', 'sage'); await settle();
  if (cs(on).backgroundColor !== colour('var(--en-accent-sage)')) fail('the accent does not switch in the baseline look');
  root.removeAttribute('data-en-accent'); await settle();

  // The lighter fallback changes nothing more, on any part of it, but a pinned top bar: that turns solid,
  // with no shadow and no blur.
  root.setAttribute('data-en-lighter', 'true'); await settle();
  const lighter = look();
  all.forEach((el, i) => { if (lighter[i] !== baseline[i] && !pinnedBar(el) && !ownText(el)) fail(`the lighter fallback changes ${el.className}: ${baseline[i]} to ${lighter[i]}`); });
  for (const el of texts) if (ink(el) === WHITE) fail(`with the lighter fallback, ${el.className} on a top bar with content under it is still white`);
  for (const el of bars) {
    const s = cs(el);
    if (drawn(s.boxShadow).length) fail(`with the lighter fallback a pinned top bar has a shadow: ${s.boxShadow}`);
    if (s.backdropFilter !== 'none') fail(`with the lighter fallback a top bar still blurs: ${s.backdropFilter}`);
    if (s.backgroundColor !== BAR_SOLID) fail(`with the lighter fallback a pinned top bar is ${s.backgroundColor}, not ${BAR_SOLID}`);
  }
  root.removeAttribute('data-en-lighter');

  // Reduced motion.
  root.setAttribute('data-en-motion', 'reduced'); await settle();
  const b = document.querySelector('main .en-button[data-focused="true"]');
  if (cs(b).transform !== 'none' || cs(b).backgroundColor !== WHITE) fail('a focused button is wrong in reduced motion');
  root.setAttribute('data-en-motion', 'full');

  // On an element instead of <html>.
  root.removeAttribute('data-en-look');
  const main = document.querySelector('main');
  main.setAttribute('data-en-look', 'baseline'); await settle();
  const inside = look();
  all.forEach((el, i) => { if (inside[i] !== baseline[i]) fail(`inside an element with the look, ${el.className} differs: ${baseline[i]} and ${inside[i]}`); });
  main.removeAttribute('data-en-look'); await settle();
  if (look().join() !== enamel.join()) fail('turning the look off does not bring the Enamel look back');
  out.count = all.length;
  out.errors = [...new Set(out.errors)];
  return JSON.stringify(out);
}
"""

# Draws the page in the baseline look, with no shadow on anything pressed or focused when asked.
STILL = r"""
async (args) => {
  const root = document.documentElement;
  root.setAttribute('data-en-look', 'baseline'); root.setAttribute('data-en-motion', 'reduced');
  // The pairs' Enamel examples keep their shadows (issue #54), so they are left out of the picture.
  document.querySelectorAll('.site-looks').forEach(el => { el.style.display = 'none'; });
  if (args.bare) {
    const s = document.createElement('style');
    s.textContent = '.en-button, .en-picker__row, .en-row, .en-tile::after { box-shadow: none !important; }';
    document.head.append(s);
  }
  await new Promise(r => setTimeout(r, 800));
  document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} });
  await new Promise(r => setTimeout(r, 200));
  return 'true';
}
"""


class BaselineLook(unittest.TestCase):
    def test_the_look_on_the_components_page(self):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/docs/components.html"
        ff = None
        try:
            ff = browser_check.Firefox(False)
            ff.load(url)
            out = ff.run(MEASURE, {}, "the baseline look check")
            errors = out["errors"] + ([f"script errors: {ff.errors()}"] if ff.errors() else [])
            self.assertEqual(errors, [], "\n".join(errors))
            self.assertGreater(out["count"], 100)
            pictures = []
            with tempfile.TemporaryDirectory(prefix="enamel-look-") as tmp:
                for bare in (None, "yes"):
                    ff.load(url)
                    ff.run(STILL, {"bare": bare}, "drawing the baseline look")
                    path = os.path.join(tmp, f"{bare}.png")
                    ff.screenshot(path)
                    with open(path, "rb") as f:
                        pictures.append(f.read())
            self.assertTrue(pictures[0] == pictures[1], "an underside, shadow or glow shows in the baseline look")
            print(f"Baseline look: {out['count']} examples flat, at the same size, with focus, presses, accents, "
                  "reduced motion and the lighter fallback right")
        finally:
            if ff:
                ff.close()
                ff.s.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
