# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #90, the Top bar in the device's Firefox (headless, its own temporary
profile), in both looks, with and without the lighter fallback:

  - without a title strip, its tab row has the layout, sizes and spacing of
    Kettle Video's Home bar (read through the peek tool, commit a5cfd2b),
    measured from tokens: at least a tab plus a gap above and below, a gap all
    round and between the tabs, the tabs centred, L1 and R1 at the gutters and
    centred on the row; the bar spans its whole box;
  - scrolled in a box, it goes through the three stages: at rest no background,
    no shadow and no glyphs; pinned see-through black with the light shadow and
    the glyphs; with content under it the blur and the heavier shadow; a bar
    with a title strip starts pinned; with the lighter fallback it is solid,
    with no blur and no shadow; a bar the app lets scroll stays at rest;
  - the title, tabs, counts, second lines, new dots and glyphs keep their
    contrast on the bar in every stage, over the page and, with content under
    it, over white content too; the bar is 60% black, and with content under
    it its own text and dots are white, except with the lighter fallback;
  - L1 and R1 are left out where the tabs leave them no room, and kept where
    every tab stays a gap clear of them;
  - "next tab" and "previous tab" move the selection by one, go round at both
    ends, and a held key's repeats change nothing;
  - a row scrolled into view never ends up under the bar, and a bar taken off
    the page leaves no scroll padding behind;
  - the Components page's examples are in the stage they show, with no script
    errors, and "Content under it" starts with its bright picture half under
    the bar;
  - the layout again with a larger browser font size.

    scripts/test.sh check top_bar_check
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
import components_page as cp  # noqa: E402
from serve import Handler  # noqa: E402

HELPERS = r"""
  const root = document.documentElement, errors = [], cs = el => getComputedStyle(el);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  // The script measures on the frame after a scroll: wait for it, then a frame more.
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); await frame(); };
  const modes = async each => {
    for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
      root.setAttribute('data-en-look', look); root.setAttribute('data-en-lighter', lighter); await settle();
      await each(`${look}${lighter === 'true' ? ', lighter' : ''}`, lighter === 'true');
    }
    root.removeAttribute('data-en-look'); root.removeAttribute('data-en-lighter'); await settle();
  };
  const px = value => { const p = document.createElement('div'); p.style.cssText = `position:absolute;width:${value}`; document.body.append(p);
    const w = p.getBoundingClientRect().width; p.remove(); return w; };
  const probe = (prop, value) => { const p = document.createElement('div'); p.style.setProperty(prop, value); document.body.append(p);
    const v = cs(p).getPropertyValue(prop); p.remove(); return v; };
  const parse = v => { const n = v.match(/-?[\d.]+(?:e-?\d+)?/g).map(Number);
    if (/^rgb/.test(v)) return [n[0], n[1], n[2], n[3] ?? 1];
    if (/^color\(srgb /.test(v)) return [n[0] * 255, n[1] * 255, n[2] * 255, n[3] ?? 1];
    throw new Error('a colour the check cannot read: ' + v); };
  const lum = c => { const [r, g, b] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const over = (top, base) => top.slice(0, 3).map((x, i) => top[3] * x + (1 - top[3]) * base[i]);
  const near = (a, b, by = 1) => Math.abs(a - b) <= by;
  const rect = el => el.getBoundingClientRect();
  const box = document.createElement('div'); document.querySelector('main').append(box);
"""

LAYOUT = r"""
async (args) => {
""" + HELPERS + r"""
  const seen = { bars: 0 };
  // A bar alone in a wide box, so every glyph fits.
  for (const [what, markup] of [['plain tabs', args.plain], ['drive tabs', args.drives]]) {
    box.innerHTML = `<div style="width: 60rem">${markup}</div>`; await settle();
    await modes(async mode => {
      const say = m => errors.push(`${mode}, ${what}: ${m}`);
      const bar = box.querySelector('.en-topbar'), row = bar.querySelector('.en-topbar__tabs'), set = row.querySelector('.en-tabs');
      const [l1, r1] = row.querySelectorAll(':scope > .en-glyph'), tabs = [...set.querySelectorAll('.en-tab')];
      const b = rect(bar), r = rect(row), gap = px('var(--en-space-gap)'), gutter = px('var(--en-space-gutter)');
      seen.bars++;
      if (!near(b.width, rect(box.firstElementChild).width)) say(`the bar is ${b.width}px wide in a box of ${rect(box.firstElementChild).width}px`);
      const tallest = Math.max(...tabs.map(t => rect(t).height));
      if (r.height < px('var(--en-size-target)') + 2 * gap - 0.5) say(`the tab row is ${r.height}px tall`);
      if (!near(r.height, Math.max(tallest, px('var(--en-size-target)')) + 2 * gap)) say(`the tab row is ${r.height}px tall for tabs of ${tallest}px`);
      tabs.forEach(t => { const x = rect(t);
        if (!near((x.top + x.bottom) / 2, (r.top + r.bottom) / 2)) say(`"${t.textContent.trim().slice(0, 20)}" isn't in the middle of the row`); });
      tabs.slice(1).forEach((t, i) => { const d = rect(t).left - rect(tabs[i]).right; if (!near(d, gap)) say(`two tabs are ${d}px apart, not ${gap}px`); });
      const s = rect(set), left = rect(tabs[0]).left - r.left, right = r.right - rect(tabs[tabs.length - 1]).right;
      if (!near(left, right)) say(`the tabs aren't centred (${left}px and ${right}px from the ends)`);
      const g1 = rect(l1), g2 = rect(r1);
      if (!near(g1.left - r.left, gutter)) say(`L1 is ${g1.left - r.left}px from the left, not ${gutter}px`);
      if (!near(r.right - g2.right, gutter)) say(`R1 is ${r.right - g2.right}px from the right, not ${gutter}px`);
      for (const g of [g1, g2]) if (!near((g.top + g.bottom) / 2, (r.top + r.bottom) / 2)) say("a glyph isn't centred on the tab row");
      if (l1.textContent !== 'L1' || r1.textContent !== 'R1' || l1.getAttribute('aria-hidden') !== 'true') say('the glyphs are not L1 and R1, hidden from screen readers');
      // The glyphs are out of the layout: the tabs sit where they would without them.
      const before = tabs.map(t => rect(t).left); l1.style.display = r1.style.display = 'none'; await frame();
      if (tabs.some((t, i) => !near(rect(t).left, before[i], 0.5))) say('the glyphs move the tabs');
      l1.style.display = r1.style.display = '';
    });
  }
  // The title strip: its title at the gutter, a gap above and below, bold, the heading size, the strongest text.
  box.innerHTML = `<div style="width: 60rem">${args.titled}</div>`; await settle();
  const title = box.querySelector('.en-topbar__title'), t = rect(title), s = cs(title);
  const words = document.createRange(); words.selectNodeContents(title); const w = words.getBoundingClientRect();
  if (!near(w.left - t.left, px('var(--en-space-gutter)'))) errors.push(`the title starts ${w.left - t.left}px in`);
  if (!near(parseFloat(s.paddingTop), px('var(--en-space-gap)')) || !near(parseFloat(s.paddingBottom), px('var(--en-space-gap)'))) errors.push('the title has the wrong space above or below');
  if (s.fontSize !== probe('font-size', 'var(--en-text-heading)') || s.fontWeight !== '700' || s.color !== probe('color', 'var(--en-text-strong)'))
    errors.push(`the title is ${s.fontSize} ${s.fontWeight} ${s.color}`);
  if (!near(rect(title).top, rect(title.parentElement).top)) errors.push("the title strip isn't at the top of the bar");
  box.remove();
  seen.rem = parseFloat(cs(root).fontSize);
  return JSON.stringify({ errors, seen });
}
"""

STAGES = r"""
async (args) => {
""" + HELPERS + r"""
  const seen = { stages: 0, lowest: 99, lowestGlyph: 99 };
  const shadow = n => probe('box-shadow', `var(--en-shadow-${n})`);
  const scroller = (bar, above = '') => {
    box.innerHTML = `<div class="scroller" style="height: 20rem; overflow-y: auto; width: 60rem">${above}${bar}<ul class="en-rows">${
      Array.from({ length: 12 }, (_, i) => `<li><button class="en-row">Row ${i + 1}</button></li>`).join('')}</ul></div>`;
    return box.firstElementChild;
  };
  const shelf = '<div style="height: 6rem">Shelf</div>';
  const at = async (sc, top) => { sc.scrollTop = top; await settle(); };
  // The colours the bar's text and glyphs are drawn on: its fill over the page,
  // and once content is under it, over white too.
  const strength = parseFloat(cs(root).getPropertyValue('--en-c-topbar-strength')) / 100;
  if (strength !== 0.6) errors.push(`the see-through black is ${strength * 100}%, not 60%`);
  const readable = (bar, mode, where) => {
    const fill = parse(cs(bar).backgroundColor), page = parse(probe('color', 'var(--en-surface-page)')), white = [255, 255, 255, 1];
    const unselected = [...bar.querySelectorAll('.en-tab[aria-selected="false"]')];
    const texts = [['the title', bar.querySelector('.en-topbar__title'), 4.5], ['a tab', unselected[0], 4.5],
                   ['a count', bar.querySelector('.en-tab[aria-selected="false"] .en-tab__count'), 4.5],
                   ['a second line', bar.querySelector('.en-tab[aria-selected="false"] .en-tab__meta'), 4.5]];
    const marks = [...bar.querySelectorAll('.en-tab[aria-selected="false"] .en-dot')];
    const bases = [['the page', page]];
    if (bar.getAttribute('data-stage') === 'under') bases.push(['white content', white]);
    for (const [name, base] of bases) {
      const under = over(fill, base);
      for (const [what, el, need] of texts) { if (!el) continue;
        const r = contrast(parse(cs(el).color), under); seen.lowest = Math.min(seen.lowest, Math.round(r * 100) / 100);
        if (r < need) errors.push(`${mode}, ${where}: ${what} has ${r.toFixed(2)}:1 over ${name}`); }
      for (const g of bar.querySelectorAll('.en-topbar__tabs > .en-glyph')) {
        const r = contrast(parse(cs(g).backgroundColor), under); seen.lowestGlyph = Math.min(seen.lowestGlyph, Math.round(r * 100) / 100);
        if (r < 3) errors.push(`${mode}, ${where}: a glyph has ${r.toFixed(2)}:1 over ${name}`); }
      for (const d of marks) {
        const r = contrast(parse(cs(d).backgroundColor), under);
        if (r < 3) errors.push(`${mode}, ${where}: a new dot has ${r.toFixed(2)}:1 over ${name}`); }
    }
  };
  // With content under it, the bar's own text is white, except on the solid
  // bar of the lighter fallback; the selected tab keeps its colours.
  const whiteText = (bar, mode, where, lighter) => {
    const strong = probe('color', 'var(--en-text-strong)'), under = bar.getAttribute('data-stage') === 'under';
    const own = [...bar.querySelectorAll('.en-tab[aria-selected="false"], .en-tab[aria-selected="false"] :is(.en-tab__count, .en-tab__meta)')];
    for (const el of own) if ((cs(el).color === strong) !== (under && !lighter))
      errors.push(`${mode}, ${where}: "${el.textContent.trim().slice(0, 20)}" is ${cs(el).color}`);
    for (const d of bar.querySelectorAll('.en-tab[aria-selected="false"] .en-dot'))
      if ((cs(d).backgroundColor === strong) !== (under && !lighter)) errors.push(`${mode}, ${where}: the new dot is ${cs(d).backgroundColor}`);
    const picked = bar.querySelector('.en-tab[aria-selected="true"]');
    if (picked && cs(picked).backgroundColor !== probe('background-color', 'var(--en-surface-control)')) errors.push(`${mode}, ${where}: the selected tab lost its pill`);
  };
  const expect = (bar, mode, where, stage, lighter) => {
    const s = cs(bar), say = m => errors.push(`${mode}, ${where}: ${m}`), glyphs = [...bar.querySelectorAll('.en-topbar__tabs > .en-glyph')];
    seen.stages++;
    if ((bar.getAttribute('data-stage') || 'rest') !== stage) return say(`the bar is ${bar.getAttribute('data-stage') || 'at rest'}, not ${stage}`);
    const fill = parse(s.backgroundColor), blur = s.backdropFilter, shade = s.boxShadow;
    if (stage === 'rest') {
      if (fill[3] !== 0 || shade !== 'none' || blur !== 'none') say(`at rest it has ${s.backgroundColor}, ${shade}, ${blur}`);
      if (glyphs.some(g => cs(g).visibility !== 'hidden')) say('at rest L1 and R1 show');
      return;
    }
    if (glyphs.some(g => cs(g).visibility !== 'visible')) say("L1 and R1 don't show");
    if (lighter) {
      if (fill[3] !== 1 || shade !== 'none' || blur !== 'none') say(`with the lighter fallback it has ${s.backgroundColor}, ${shade}, ${blur}`);
      const page = parse(probe('color', 'var(--en-surface-page)')), mixed = over([0, 0, 0, strength], page);
      if (fill.slice(0, 3).some((x, i) => !near(x, mixed[i], 1))) say(`it is ${s.backgroundColor}, not the near black of a pinned bar`);
      return;
    }
    if (fill.slice(0, 3).join() !== '0,0,0' || !near(fill[3], strength, 0.01)) say(`its fill is ${s.backgroundColor}`);
    if (stage === 'pinned' && (shade !== shadow(2) || blur !== 'none')) say(`pinned it has ${shade}, ${blur}`);
    if (stage === 'under' && (shade !== shadow(3) || blur !== 'blur(8px)')) say(`with content under it it has ${shade}, ${blur}`);
  };

  await modes(async (mode, lighter) => {
    // Without a title strip, below a shelf: at rest, then pinned, then with rows under it.
    let sc = scroller(args.plain, shelf), bar = sc.querySelector('.en-topbar');
    await at(sc, 0); expect(bar, mode, 'at the top of the box', 'rest', lighter);
    const pinAt = rect(bar).top - rect(sc).top;
    await at(sc, pinAt); expect(bar, mode, 'scrolled to the bar', 'pinned', lighter);
    readable(bar, mode, 'pinned'); whiteText(bar, mode, 'pinned', lighter);
    await at(sc, pinAt + sc.querySelector('.en-row').offsetHeight); expect(bar, mode, 'scrolled past it', 'under', lighter);
    readable(bar, mode, 'with content under it'); whiteText(bar, mode, 'with content under it', lighter);
    if (!near(rect(bar).top, rect(sc).top)) errors.push(`${mode}: the bar isn't pinned to the top of its box`);
    await at(sc, 0); expect(bar, mode, 'back at the top', 'rest', lighter);
    // With a title strip: pinned from the start, then under.
    sc = scroller(args.titled); bar = sc.querySelector('.en-topbar');
    await at(sc, 0); expect(bar, mode, 'a bar with a title strip, at the top', 'pinned', lighter);
    readable(bar, mode, 'a bar with a title strip, pinned'); whiteText(bar, mode, 'a bar with a title strip, pinned', lighter);
    await at(sc, sc.querySelector('.en-row').offsetHeight); expect(bar, mode, 'a bar with a title strip, scrolled', 'under', lighter);
    readable(bar, mode, 'a bar with a title strip, with content under it');
    whiteText(bar, mode, 'a bar with a title strip, with content under it', lighter);
  });

  // A bar the app lets scroll with the page stays at rest, and leaves no scroll padding.
  let sc = scroller(args.plain), bar = sc.querySelector('.en-topbar');
  await at(sc, 0);
  if (bar.getAttribute('data-stage') !== 'pinned') errors.push('a bar at the top of its box is not pinned');
  if (!near(parseFloat(sc.style.scrollPaddingTop), rect(bar).height, 0.5)) errors.push(`the box's scroll padding is ${sc.style.scrollPaddingTop} for a bar of ${rect(bar).height}px`);
  // A row scrolled into view stops below the bar.
  const last = sc.querySelectorAll('.en-row')[8]; await at(sc, sc.scrollHeight); last.scrollIntoView({ block: 'start' }); await settle();
  if (rect(last).top < rect(bar).bottom - 0.5) errors.push(`a row scrolled into view is under the bar (${rect(last).top} above ${rect(bar).bottom})`);
  bar.style.position = 'relative'; await at(sc, 40);
  if (bar.hasAttribute('data-stage')) errors.push('a bar that scrolls with the page is not at rest');
  if (sc.style.scrollPaddingTop) errors.push('a bar that scrolls with the page leaves its scroll padding');
  // A bar taken off the page leaves none either.
  sc = scroller(args.plain); bar = sc.querySelector('.en-topbar'); await settle();
  if (!sc.style.scrollPaddingTop) errors.push('a new bar sets no scroll padding');
  bar.remove(); await settle();
  if (sc.style.scrollPaddingTop) errors.push('a bar taken off the page leaves its scroll padding');
  box.remove();
  return JSON.stringify({ errors, seen });
}
"""

GLYPHS_AND_TABS = r"""
async (args) => {
""" + HELPERS + r"""
  const seen = { widths: 0, fit: 0, left: 0 };
  // Narrow to wide: the glyphs are kept exactly when every tab stays a gap clear of them.
  for (let rem = 13.75; rem <= 60; rem += 2.75) {
    // The first thing in a box that scrolls, so it is pinned.
    box.innerHTML = `<div style="width: ${rem}rem; height: 12rem; overflow-y: auto">${args.drives}</div>`;
    await settle();
    const bar = box.querySelector('.en-topbar'), [l1, r1] = bar.querySelectorAll('.en-topbar__tabs > .en-glyph');
    const gap = px('var(--en-space-gap)'), tabs = [...bar.querySelectorAll('.en-tab')];
    const clear = tabs.every(t => rect(t).left - gap >= rect(l1).right - 0.5 && rect(t).right + gap <= rect(r1).left + 0.5);
    const fit = bar.getAttribute('data-glyphs-fit');
    if (bar.getAttribute('data-stage') !== 'pinned') errors.push(`${rem}rem wide: the bar at the top of its box is not pinned`);
    seen.widths++; if (fit === 'true') seen.fit++; else seen.left++;
    if (fit !== String(clear)) errors.push(`${rem}rem wide: data-glyphs-fit is ${fit}, the tabs ${clear ? '' : "don't "}leave room`);
    const shown = cs(l1).visibility === 'visible' && cs(r1).visibility === 'visible';
    if (shown !== clear) errors.push(`${rem}rem wide: L1 and R1 ${shown ? 'show' : "don't show"}`);
    if (box.firstElementChild.scrollWidth > box.firstElementChild.clientWidth) errors.push(`${rem}rem wide: the bar makes its box scroll sideways`);
  }

  // Next and previous: by one, round both ends, held repeats ignored.
  box.innerHTML = args.three; await settle();
  const bar = box.querySelector('.en-topbar'), tabs = [...bar.querySelectorAll('.en-tab')];
  const selected = () => tabs.findIndex(t => t.getAttribute('aria-selected') === 'true');
  const only = () => tabs.filter(t => t.getAttribute('aria-selected') === 'true').length === 1 && tabs.every(t => ['true', 'false'].includes(t.getAttribute('aria-selected')));
  const steps = [['next', 1], ['next', 2], ['next', 0], ['previous', 2], ['previous', 1], ['previous', 0], ['previous', 2]];
  for (const [fn, want] of steps) {
    const got = EnamelUI.tabs[fn](bar);
    if (selected() !== want || got !== tabs[want] || !only()) errors.push(`${fn} gave tab ${selected()}, not ${want}`);
  }
  const held = new KeyboardEvent('keydown', { key: 'l', repeat: true }), pressed = new KeyboardEvent('keydown', { key: 'l' });
  const was = selected();
  if (EnamelUI.tabs.next(bar, held) !== null || selected() !== was) errors.push("a held key's repeat switched the tab");
  if (EnamelUI.tabs.next(bar, pressed) !== tabs[(was + 1) % 3]) errors.push('a new press did not switch the tab');
  // Without a scope, the page's first top bar; a set of tabs works as a scope too.
  const first = document.querySelector('.en-topbar'), firstTabs = [...first.querySelectorAll('.en-tab')];
  const firstAt = firstTabs.findIndex(t => t.getAttribute('aria-selected') === 'true');
  EnamelUI.tabs.next();
  if (firstTabs[(firstAt + 1) % firstTabs.length].getAttribute('aria-selected') !== 'true') errors.push("without a scope it didn't switch the page's first top bar");
  EnamelUI.tabs.previous();
  EnamelUI.tabs.previous(bar.querySelector('.en-tabs'));
  if (selected() !== was) errors.push('a set of tabs as the scope did not work');
  if (EnamelUI.tabs.next(document.createElement('div')) !== null) errors.push('with no tabs it did not return null');
  box.remove();
  return JSON.stringify({ errors, seen });
}
"""

PAGE = r"""
async (args) => {
""" + HELPERS + r"""
  box.remove();
  const seen = {};
  const section = document.getElementById('topbar');
  const bars = [...section.querySelectorAll('.en-topbar')];
  seen.bars = bars.length;
  const stage = caption => {
    const fig = [...section.querySelectorAll('figure')].find(f => f.querySelector('figcaption').textContent.trim() === caption);
    return fig ? fig.querySelector('.en-topbar').getAttribute('data-stage') || 'rest' : 'missing';
  };
  for (const [caption, want] of [['With a title strip', 'pinned'], ['Without a title strip', 'pinned'], ['At rest', 'rest'],
                                 ['Pinned', 'pinned'], ['Content under it', 'under'], ['No room for L1 and R1', 'pinned']])
    if (stage(caption) !== want) errors.push(`"${caption}" is ${stage(caption)}, not ${want}`);
  // The bright picture of "Content under it" starts partly under its bar, partly below it.
  const underFig = [...section.querySelectorAll('figure')].find(f => f.querySelector('figcaption').textContent.trim() === 'Content under it');
  const poster = underFig.querySelector('.site-poster'), underBar = underFig.querySelector('.en-topbar');
  if (!poster || !(rect(poster).top < rect(underBar).bottom - 1 && rect(poster).bottom > rect(underBar).bottom + 1))
    errors.push('"Content under it" has no bright picture half under its bar');
  if (poster && cs(poster).backgroundImage === 'none') errors.push('the bright picture is not drawn');
  seen.posters = section.querySelectorAll('.site-poster').length;
  const narrow = [...section.querySelectorAll('figure')].find(f => f.querySelector('figcaption').textContent.trim() === 'No room for L1 and R1');
  if (narrow.querySelector('.en-topbar').getAttribute('data-glyphs-fit') !== 'false') errors.push('"No room for L1 and R1" has room');
  // The live bar: scrolling its box goes through the stages, and its buttons switch its tabs.
  const live = document.getElementById('try-topbar'), sc = live.closest('.site-stage');
  const order = [];
  for (const top of [0, live.offsetTop - sc.offsetTop, sc.scrollHeight]) {
    sc.scrollTop = top; await settle(); order.push(live.getAttribute('data-stage') || 'rest'); }
  if (order.join() !== 'rest,pinned,under') errors.push(`scrolling the live bar gives ${order}`);
  const tabs = [...live.querySelectorAll('.en-tab')], at = () => tabs.findIndex(t => t.getAttribute('aria-selected') === 'true');
  const start = at();
  document.querySelector('[data-turn-tab="next"][data-tabs="try-topbar"]').click();
  if (at() !== (start + 1) % tabs.length) errors.push('the Next tab button did not switch the live bar');
  document.querySelector('[data-turn-tab="previous"][data-tabs="try-topbar"]').click();
  document.querySelector('[data-turn-tab="previous"][data-tabs="try-topbar"]').click();
  if (at() !== (start - 1 + tabs.length) % tabs.length) errors.push("the Previous tab button did not go round to the last tab");
  return JSON.stringify({ errors, seen });
}
"""


class TopBar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/docs/"
        three = cp.PLAIN_TABS + ['<button class="en-tab" role="tab" aria-selected="false">Home videos</button>']
        cls.args = {"plain": cp.topbar(cp.PLAIN_TABS), "drives": cp.topbar(cp.DRIVE_TABS),
                    "titled": cp.topbar(cp.DRIVE_TABS, cp.TASK_TITLE), "three": cp.topbar(three)}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def browser(self, font_px=None):
        ff = browser_check.Firefox(False, font_px)
        self.addCleanup(ff.s.close)
        self.addCleanup(ff.close)
        ff.load(self.base + "components.html")
        return ff

    def result(self, ff, script, what):
        out = ff.run(script, self.args, what)
        errors = out["errors"] + [f"script error: {e}" for e in ff.errors()]
        self.assertEqual(errors, [], "\n".join(errors[:40]))
        return out["seen"]

    def test_the_layout_is_kettle_videos_home_bar(self):
        for font_px in (None, browser_check.LARGE_FONT_PX):
            with self.subTest(font=font_px or "normal"):
                seen = self.result(self.browser(font_px), LAYOUT, "the layout check")
                self.assertEqual((seen["rem"], seen["bars"]), (font_px or 16, 8))
                print(f"Top bar layout, {seen['rem']:g}px per rem: {seen['bars']} bars measured")

    def test_the_three_stages_and_contrast(self):
        seen = self.result(self.browser(), STAGES, "the stage check")
        self.assertEqual(seen["stages"], 4 * 6)
        print(f"Top bar stages: {seen['stages']} checked; lowest contrast {seen['lowest']}:1 for text, "
              f"{seen['lowestGlyph']}:1 for a glyph")

    def test_glyphs_and_tab_switching(self):
        seen = self.result(self.browser(), GLYPHS_AND_TABS, "the glyph and tab check")
        self.assertGreater(seen["fit"], 0)
        self.assertGreater(seen["left"], 0)
        print(f"Top bar glyphs: kept at {seen['fit']} widths, left out at {seen['left']}")

    def test_the_components_page(self):
        seen = self.result(self.browser(), PAGE, "the Components page check")
        self.assertGreaterEqual(seen["bars"], 8)
        self.assertGreaterEqual(seen["posters"], 7)


if __name__ == "__main__":
    unittest.main()
