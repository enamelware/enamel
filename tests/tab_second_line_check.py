# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #87, a tab's icon and second line in the device's Firefox (headless, its
own temporary profile), in both looks, with and without the lighter fallback:

  - every tab with neither, on the Components, Motion and Resize pages, has the
    size, place and style it has with the components stylesheet of 0.20.0 (until
    0.22.0, which adds the two, is released);
  - the icon is 24px, in the label's colour, in the middle of the tab's height
    and --en-space-gap before the text, in every state;
  - the second line is right under the label, starts where the label does, is
    drawn in the small size, regular and as typed, and has at least 4.5:1 on the
    page, on a raised bar and on a selected tab, the satin light counted;
  - a tab is as wide as its longest line, as tall as the design draws it, and
    the same size selected or not;
  - a long second line stays on one line and is cut short, with its whole text
    in the page, and the tab never leaves its space, whatever it sits in;
  - with a count, dot or badge, in the smallest supported box, one with a short
    side and a wide one, nothing overlaps, spills out or breaks inside a word;
  - all of it again with a larger browser font size.

    scripts/test.sh check tab_second_line_check
"""
import functools
import http.server
import os
import shutil
import subprocess
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import components_page as cp  # noqa: E402
from serve import Handler  # noqa: E402

BEFORE = "v0.20.0"  # the last release before a tab could have an icon or a second line
RELEASE = "v0.22.0"  # the release that adds them


def at_tag(tag):
    """The components stylesheet as it was at a release tag; None if it can't be read here."""
    if shutil.which("git") is None:
        return None
    out = subprocess.run(["git", "show", f"{tag}:components/enamel-components.css"], cwd=ROOT,
                         capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


HELPERS = r"""
  const root = document.documentElement, errors = [], cs = el => getComputedStyle(el);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); };
  const modes = async each => {
    for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
      root.setAttribute('data-en-look', look); root.setAttribute('data-en-lighter', lighter); await settle();
      await each(`${look}${lighter === 'true' ? ', lighter' : ''}`);
    }
    root.removeAttribute('data-en-look'); root.removeAttribute('data-en-lighter'); await settle();
  };
"""

# Tabs with neither an icon nor a second line, with today's stylesheet and with
# the one before (args.before).
UNCHANGED = r"""
async (args) => {
""" + HELPERS + r"""
  const plain = [...document.querySelectorAll('.en-tab')].filter(t => !t.querySelector('.en-icon, .en-tab__meta'));
  const look = () => plain.map(tab => [tab, ...tab.querySelectorAll('*')].map(el => {
    const r = el.getBoundingClientRect(), p = tab.parentElement.getBoundingClientRect(), s = cs(el), all = {};
    for (const name of s) if (!name.startsWith('--')) all[name] = s.getPropertyValue(name);
    return { box: [r.left - p.left, r.top - p.top, r.width, r.height].map(v => Math.round(v * 100) / 100), all };
  }));
  const now = {}, link = [...document.querySelectorAll('link[rel="stylesheet"]')].find(l => l.href.includes('enamel-components.css'));
  await modes(async mode => { now[mode] = look(); });
  const old = document.createElement('style'); old.textContent = args.before; link.after(old); link.disabled = true;
  await settle();
  if (document.querySelector('.en-tab__meta') && cs(document.querySelector('.en-tab__meta')).textOverflow === 'ellipsis')
    errors.push('the stylesheet before is not the one in use');
  await modes(async mode => look().forEach((tab, i) => tab.forEach((el, j) => {
    const was = now[mode][i][j], name = `"${plain[i].textContent.trim()}" (part ${j})`;
    if (JSON.stringify(was.box) !== JSON.stringify(el.box)) errors.push(`${mode}: ${name} was ${el.box}, is ${was.box}`);
    for (const [k, v] of Object.entries(el.all)) if (was.all[k] !== v) errors.push(`${mode}: ${name}: ${k} was ${v}, is ${was.all[k]}`);
  })));
  return JSON.stringify({ errors: errors.slice(0, 20), count: plain.length });
}
"""

MEASURE = r"""
async (args) => {
""" + HELPERS + r"""
  const parse = v => {
    const n = v.match(/-?[\d.]+(?:e-?\d+)?/g).map(Number);
    if (/^rgb/.test(v)) return [n[0], n[1], n[2], n[3] ?? 1];
    throw new Error('a colour the check cannot read: ' + v);
  };
  const lum = c => { const [r, g, b] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const behind = el => { for (let p = el; p; p = p.parentElement) { const c = parse(cs(p).backgroundColor); if (c[3] === 1) return [p, c]; }
    throw new Error('nothing solid behind a tab'); };
  const px = value => { const p = document.createElement('div'); p.style.cssText = `position:absolute;width:${value}`; document.body.append(p);
    const w = p.getBoundingClientRect().width; p.remove(); return w; };
  const colour = value => { const p = document.createElement('div'); p.style.color = value; document.body.append(p);
    const c = cs(p).color; p.remove(); return c; };
  const near = (a, b, by = 1) => Math.abs(a - b) <= by;
  const rect = el => el.getBoundingClientRect();
  // The label's own text, without the second line, and the lines it is drawn on.
  const labelText = tab => { const w = document.createTreeWalker(tab, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (n.textContent.trim()) return n; };
  const lines = node => { const r = document.createRange(); r.selectNodeContents(node); return [...r.getClientRects()].filter(x => x.width > 0); };
  const seen = { tabs: 0, second: 0, lowest: 99, cut: 0, combinations: 0 };

  // One tab with an icon, a second line or both: its icon, its text and its size.
  const checkTab = (tab, fail) => {
    const icon = tab.querySelector(':scope > .en-icon'), meta = tab.querySelector('.en-tab__meta'), t = rect(tab), s = cs(tab);
    const text = lines(labelText(tab)), left = Math.min(...text.map(r => r.left));
    seen.tabs++;
    if (t.height < px('var(--en-size-target)') - 0.5) fail('is below the touch target');
    if (icon) {
      const i = rect(icon);
      if (icon.getAttribute('aria-hidden') !== 'true') fail("its icon isn't hidden from screen readers");
      if (!near(i.width, px('1.5rem')) || !near(i.height, px('1.5rem'))) fail(`its icon is ${i.width} by ${i.height}`);
      if (cs(icon).stroke !== s.color) fail(`its icon is ${cs(icon).stroke}, its label ${s.color}`);
      if (!near((i.top + i.bottom) / 2, (t.top + t.bottom) / 2)) fail("its icon isn't in the middle of its height");
      if (!near(i.left - t.left, px('var(--en-c-tab-padding)'))) fail(`its icon starts ${i.left - t.left}px in`);
      if (left < i.right) fail('its label runs under its icon');
      if (meta && !near(left - i.right, px('var(--en-space-gap)'))) fail(`its text is ${left - i.right}px from its icon`);
    }
    if (!meta) return;
    seen.second++;
    const m = rect(meta), ms = cs(meta), label = Math.max(...text.map(r => r.bottom)), selected = tab.getAttribute('aria-selected') === 'true';
    if (!text.every(r => near(r.left, m.left))) fail("its label and second line don't start at the same place");
    // A label's drawn box is a little shorter than its line, by a share of the text size.
    if (!near(m.top, label, 0.2 * parseFloat(ms.fontSize))) fail(`its second line is ${m.top - label}px from its label`);
    if (!near(m.height, parseFloat(ms.lineHeight))) fail('its second line is on more than one line');
    if (ms.fontSize !== s.fontSize || !near(parseFloat(ms.fontSize), px('var(--en-text-small)'), 0.1)) fail(`its second line is ${ms.fontSize}`);
    if (ms.fontWeight !== '400' || ms.textTransform !== 'none' || ms.letterSpacing !== 'normal') fail("its second line isn't regular text as typed");
    if (ms.color !== colour(selected ? 'var(--en-text-soft)' : 'var(--en-text-muted)')) fail(`its second line is ${ms.color}`);
    if (m.right > t.right - px('var(--en-c-tab-padding)') + 0.5) fail('its second line spills into its side padding');
    // Contrast on what is really behind it, the satin light at the line's top (its lightest) counted.
    const [host, base] = behind(meta);
    const at = (m.top - t.top) / t.height, satin = host === tab && cs(tab).backgroundImage !== 'none' ? 0.04 * Math.max(0, 1 - at / 0.6) : 0;
    const r = contrast(parse(ms.color), base.slice(0, 3).map(x => x + (255 - x) * satin));
    seen.lowest = Math.min(seen.lowest, Math.round(r * 100) / 100);
    if (r < 4.5) fail(`its second line has ${r.toFixed(2)}:1`);
  };

  const added = [...document.querySelectorAll('#tabs .en-tab')].filter(t => t.querySelector('.en-icon, .en-tab__meta'));
  const box = document.createElement('div'); document.querySelector('main').append(box);
  await modes(async mode => {
    const say = (tab, where = '') => m => errors.push(`${mode}: "${tab.textContent.trim().slice(0, 40)}"${where} ${m}`);
    added.forEach(tab => checkTab(tab, say(tab, ' on the Components page')));

    // The design's tab: its height, its width, and the same size in every state and on a raised bar.
    box.innerHTML = `<div class="en-tabs" style="background: var(--en-surface-raised)">${args.drive}</div>`;
    const tab = box.querySelector('.en-tab'), meta = tab.querySelector('.en-tab__meta'), sizes = [];
    for (const [selected, focus] of [['false', false], ['true', false], ['true', true]]) {
      tab.setAttribute('aria-selected', selected);
      if (focus) tab.setAttribute('data-demo', 'focus-visible');
      await settle();
      checkTab(tab, say(tab, ` on a raised bar${selected === 'true' ? ', selected' : ''}${focus ? ', focused' : ''}`));
      sizes.push([rect(tab).width, rect(tab).height].join(' by '));
    }
    if (new Set(sizes).size !== 1) errors.push(`${mode}: a tab changes size with its state: ${sizes}`);
    if (!near(rect(tab).height, px('4.5rem'))) errors.push(`${mode}: a tab with two lines is ${rect(tab).height}px tall, not ${px('4.5rem')}px`);
    const parts = 2 * px('var(--en-c-tab-padding)') + px('1.5rem') + px('var(--en-space-gap)') + Math.max(...[meta, labelText(tab)].map(n => {
      const r = document.createRange(); r.selectNodeContents(n); return r.getBoundingClientRect().width; }));
    if (!near(rect(tab).width, parts, 2)) errors.push(`${mode}: a tab is ${rect(tab).width}px wide, not as wide as its longest line (${parts}px)`);
  });

  // The example whose second line is cut short.
  const LONG = 'Holiday films from the family, 2009 to 2024 · 1,204 videos in 38 folders';
  const cut = (tab, space, fail) => {
    const meta = tab.querySelector('.en-tab__meta'), s = cs(meta), t = rect(tab), b = rect(space);
    if (!(meta.scrollWidth > meta.clientWidth + 1)) fail("its long second line isn't cut short");
    if (s.textOverflow !== 'ellipsis' || s.whiteSpace !== 'nowrap' || s.overflowX !== 'hidden') fail('has no ellipsis');
    if (meta.textContent !== LONG || meta.hasAttribute('aria-hidden')) fail('has lost some of its second line');
    if (t.left < b.left - 0.5 || t.right > b.right + 0.5) fail(`reaches outside its space (${t.left} to ${t.right} in ${b.left} to ${b.right})`);
    seen.cut++;
  };
  const example = added.filter(t => t.textContent.includes(LONG));
  if (example.length !== 1) errors.push(`the Components page shows ${example.length} second lines cut short`);
  else cut(example[0], example[0].closest('.site-stage'), m => errors.push(`the example ${m}`));

  // In a narrow box, in tabs or on its own, and between two glyphs in a bar that gives it no width of its own.
  const long = args.drive.replace('SD512 · 24 videos', LONG).replace('SD card', 'Internal storage of this device');
  const fits = [['a set of tabs', `<div class="en-tabs">${long}</div>`], ['a plain box', long],
                ['a bar', `<div style="display:flex"><span class="en-glyph">A</span><div class="en-tabs">${long}</div><span class="en-glyph">B</span></div>`]];
  for (const [where, markup] of fits) {
    box.innerHTML = `<div style="width: 15rem">${markup}</div>`; await settle();
    const tab = box.querySelector('.en-tab'), fail = m => errors.push(`in ${where}, a tab ${m}`);
    checkTab(tab, fail); cut(tab, box.firstElementChild, fail);
    if (box.firstElementChild.scrollWidth > box.firstElementChild.clientWidth) fail('makes its space scroll sideways');
    if (new Set(lines(labelText(tab)).map(r => Math.round(r.top))).size < 2) fail("doesn't wrap its long label");
  }

  // With a count, a dot and a badge, on a tab with an icon, a second line, both, or neither.
  const extras = { count: ' <span class="en-tab__count">3</span>', dot: '<span class="en-dot" role="img" aria-label="New"></span>',
                   badge: ' <span class="en-badge">Beta</span>', 'count, dot and badge': ' <span class="en-tab__count">3</span><span class="en-dot" role="img" aria-label="New"></span> <span class="en-badge">Beta</span>' };
  const icon = args.drive.match(/<svg.*?<\/svg>/)[0], second = '<span>Internal storage <span class="en-tab__meta">/home · 6 videos</span></span>';
  const bodies = { 'an icon': icon + 'Internal storage', 'a second line': second, 'both': icon + second };
  for (const width of ['13.75rem', '18rem', '60rem']) for (const [has, body] of Object.entries(bodies)) for (const [what, extra] of Object.entries(extras)) {
    box.innerHTML = `<div class="en-tabs" style="width: ${width}"><button class="en-tab" role="tab" aria-selected="true">${body}${extra}</button></div>`;
    await settle();
    const tab = box.querySelector('.en-tab'), t = rect(tab), b = rect(box.firstElementChild);
    const fail = m => errors.push(`${width} wide, a tab with ${has} and a ${what} ${m}`);
    checkTab(tab, fail); seen.combinations++;
    const label = labelText(tab), text = lines(label);
    if (t.left < b.left - 0.5 || t.right > b.right + 0.5) fail('reaches outside its space');
    if (what === 'badge' || width === '60rem')
      if (text.length > label.textContent.trim().split(/\s+/).length) fail('breaks its label inside a word');
    if (width === '60rem' && text.length !== 1) fail('wraps its label although there is room');
    const boxes = [...text, ...[...tab.querySelectorAll('.en-icon, .en-tab__meta, .en-tab__count, .en-dot, .en-badge')].map(rect)];
    boxes.forEach((x, i) => {
      if (x.left < t.left || x.right > t.right + 0.5 || x.top < t.top - 0.5 || x.bottom > t.bottom + 0.5) fail('has a part outside it');
      boxes.slice(i + 1).forEach(y => { if (Math.min(x.right, y.right) - Math.max(x.left, y.left) > 0.5 && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > 0.2 * parseFloat(cs(tab).fontSize)) fail('has parts that overlap'); });
    });
  }
  box.remove();
  seen.rem = parseFloat(cs(root).fontSize);
  return JSON.stringify({ errors, seen });
}
"""


class TabSecondLine(unittest.TestCase):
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

    def test_a_tab_with_neither_is_as_before(self):
        before = at_tag(BEFORE)
        if before is None:
            self.skipTest(f"the {BEFORE} tag can't be read here")
        if at_tag(RELEASE) is not None:
            self.skipTest(f"{RELEASE} is released; later versions may change every tab on purpose")
        ff = self.browser()
        for page in ("components.html", "motion.html", "resize.html"):
            with self.subTest(page=page):
                ff.load(self.base + page)
                out = ff.run(UNCHANGED, {"before": before}, f"the comparison with {BEFORE} on {page}")
                self.assertEqual(out["errors"], [], "\n".join(out["errors"]))
                self.assertGreater(out["count"], 8)
                print(f"Tabs with neither an icon nor a second line, {page}: {out['count']} the same as in {BEFORE}")

    def test_the_icon_and_the_second_line(self):
        drive = cp.drive_tab("SD card", cp.CARD_ICON, "SD512 · 24 videos")
        for font_px in (None, browser_check.LARGE_FONT_PX):
            with self.subTest(font=font_px or "normal"):
                ff = self.browser(font_px)
                ff.load(self.base + "components.html")
                out = ff.run(MEASURE, {"drive": drive}, "the tab check")
                errors, seen = out["errors"] + [f"script error: {e}" for e in ff.errors()], out["seen"]
                self.assertEqual(errors, [], "\n".join(errors[:40]))
                self.assertEqual(seen["rem"], font_px or 16)
                self.assertEqual((seen["cut"], seen["combinations"]), (4, 36))
                print(f"Tabs with an icon or a second line, {seen['rem']:g}px per rem: {seen['tabs']} measured; the "
                      f"second line's lowest contrast {seen['lowest']}:1")


if __name__ == "__main__":
    unittest.main()
