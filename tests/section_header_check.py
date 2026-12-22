# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #91, the section header in the device's Firefox (headless, its own
temporary profile), on the Components page and in the Resize page's frames, in
both looks, with and without the lighter fallback, at the normal and at a
larger browser font size (200%):

  - it is a heading and never takes focus; it has no background, outline,
    border or shadow;
  - its name is in capitals, semibold, letter-spaced, in --en-text-strong and
    the same size as a list row's title; the icon is 24px, in the name's
    colour, at the header's left edge and --en-space-icon before the name;
  - the detail is muted, small, regular and as typed, and ends --en-space-inset
    from the header's right edge, where a row's text ends; the name, the icon
    and the detail never overlap, and nothing is cut off or spills out;
  - above list rows it is as wide as the rows, its first row follows
    --en-space-gap under it, and after other content it has --en-space-inset
    above it;
  - the long-name example puts the detail on its own line; in a narrow box a
    long name wraps and the detail moves onto its own line;
  - the name and the detail have 4.5:1 or more on what is behind them, the
    icon 3:1.

    scripts/test.sh check section_header_check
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

MEASURE = r"""
async (args) => {
  const root = document.documentElement, errors = [], cs = el => getComputedStyle(el);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const settle = async () => { await frame(); document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame(); };
  const R = args.root || 'main';
  if (args.width) { document.querySelectorAll('.site-resize').forEach(el => { el.style.width = args.width; }); await settle(); }
  const px = value => { const p = document.createElement('div'); p.style.cssText = `position:absolute;width:${value}`; document.body.append(p);
    const w = p.getBoundingClientRect().width; p.remove(); return w; };
  const colour = value => { const p = document.createElement('div'); p.style.color = value; document.body.append(p);
    const c = cs(p).color; p.remove(); return c; };
  const parse = v => { const n = v.match(/-?[\d.]+(?:e-?\d+)?/g).map(Number); return [n[0], n[1], n[2], n[3] ?? 1]; };
  const lum = c => { const [r, g, b] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const behind = el => { for (let p = el; p; p = p.parentElement) { const c = parse(cs(p).backgroundColor); if (c[3] === 1) return c; }
    return parse(cs(document.body).backgroundColor); };
  const near = (a, b, by = 1) => Math.abs(a - b) <= by;
  const rect = el => el.getBoundingClientRect();
  const overlap = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;
  const text = el => el.textContent.replace(/\s+/g, ' ').trim();
  const textOf = name => { const w = document.createTreeWalker(name, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (n.textContent.trim()) return n; };
  const lines = node => { const r = document.createRange(); r.selectNodeContents(node); return [...r.getClientRects()].filter(x => x.width > 0); };
  const seen = { headers: 0, icons: 0, details: 0, own_line: 0, wrapped: 0, rows: 0, after: 0, lowest: 99, icon_lowest: 99 };
  const row = document.querySelector('.en-row');

  const check = (h, fail) => {
    const s = cs(h), name = h.querySelector(':scope > .en-sectionheader__name'), detail = h.querySelector(':scope > .en-sectionheader__detail');
    seen.headers++;
    if (!/^H[1-6]$/.test(h.tagName)) fail(`is a ${h.tagName}, not a heading`);
    if (h.tabIndex >= 0 || h.matches('a, button, input, select, textarea, [tabindex]') || h.querySelector('a, button, input, [tabindex]'))
      fail('can take focus');
    if (parse(s.backgroundColor)[3] !== 0 || s.backgroundImage !== 'none') fail(`has a background: ${s.backgroundColor} ${s.backgroundImage}`);
    if (s.boxShadow !== 'none') fail(`has a shadow: ${s.boxShadow}`);
    if (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) fail(`has an outline: ${s.outlineStyle}`);
    for (const side of ['Top', 'Right', 'Bottom', 'Left']) if (parseFloat(s[`border${side}Width`]) > 0) fail(`has a ${side.toLowerCase()} border`);
    if (!name) { fail('has no name'); return; }
    const n = cs(name), hr = rect(h), nr = rect(name);
    if (n.textTransform !== 'uppercase') fail('has a name not in capitals');
    if (n.fontWeight !== '600') fail(`has a name of weight ${n.fontWeight}`);
    if (!near(parseFloat(n.letterSpacing), 0.06 * parseFloat(n.fontSize), 0.05)) fail(`has a name spaced ${n.letterSpacing}`);
    if (n.color !== colour('var(--en-text-strong)')) fail(`has a name in ${n.color}`);
    if (n.fontSize !== cs(row).fontSize) fail(`has a name of ${n.fontSize}, a row's title is ${cs(row).fontSize}`);
    if (!near(nr.left, hr.left)) fail(`starts ${nr.left - hr.left}px in from its left edge`);
    if (h.scrollWidth > h.clientWidth + 0.5 || name.scrollWidth > name.clientWidth + 0.5) fail('is cut off');
    const words = lines(textOf(name));
    if (words.some(r => r.left < hr.left - 0.5 || r.right > hr.right + 0.5)) fail('has a name that spills out');
    if (new Set(words.map(r => Math.round(r.top))).size > 1) seen.wrapped++;
    const bg = behind(h), ratio = contrast(parse(n.color), bg);
    seen.lowest = Math.min(seen.lowest, Math.round(ratio * 100) / 100);
    if (ratio < 4.5) fail(`has a name at ${ratio.toFixed(2)}:1`);
    const icon = name.querySelector(':scope > .en-icon');
    if (icon) {
      seen.icons++;
      const ir = rect(icon);
      if (icon.getAttribute('aria-hidden') !== 'true') fail("has an icon that isn't hidden from screen readers");
      if (!near(ir.width, px('1.5rem')) || !near(ir.height, px('1.5rem'))) fail(`has an icon of ${ir.width} by ${ir.height}`);
      if (cs(icon).color !== n.color || cs(icon).stroke !== n.color) fail(`has an icon in ${cs(icon).stroke}, its name in ${n.color}`);
      if (!near(ir.left, hr.left)) fail(`has its icon ${ir.left - hr.left}px in`);
      if (!near(words[0].left - ir.right, px('var(--en-space-icon)'))) fail(`has its name ${words[0].left - ir.right}px from its icon`);
      const r = contrast(parse(cs(icon).color), bg);
      seen.icon_lowest = Math.min(seen.icon_lowest, Math.round(r * 100) / 100);
      if (r < 3) fail(`has an icon at ${r.toFixed(2)}:1`);
    }
    if (!detail) return;
    seen.details++;
    const d = cs(detail), dr = rect(detail);
    if (d.color !== colour('var(--en-text-muted)')) fail(`has a detail in ${d.color}`);
    if (!near(parseFloat(d.fontSize), px('var(--en-text-small)'), 0.1)) fail(`has a detail of ${d.fontSize}`);
    if (d.fontWeight !== '400' || d.textTransform !== 'none' || d.letterSpacing !== 'normal') fail("has a detail that isn't regular text as typed");
    if (!near(dr.right, hr.right - px('var(--en-space-inset)'))) fail(`has its detail end ${hr.right - dr.right}px from its right edge`);
    // Every line of the detail ends there, when it is too long for one line too.
    if (lines(textOf(detail)).some(r => !near(r.right, dr.right, 1.5))) fail("has a line of its detail that doesn't end at the right");
    if (overlap(nr, dr) || (icon && overlap(rect(icon), dr))) fail('has a name and a detail that overlap');
    if (dr.top >= nr.bottom - 0.5) seen.own_line++;
    const r = contrast(parse(d.color), behind(detail));
    seen.lowest = Math.min(seen.lowest, Math.round(r * 100) / 100);
    if (r < 4.5) fail(`has a detail at ${r.toFixed(2)}:1`);
  };

  // Above list rows: as wide as its rows, the first row a gap under it, more space above it after other content.
  // A flex or grid parent's own gap adds to the header's margins; the style guide's examples have none.
  const spacing = (h, fail) => {
    const next = h.nextElementSibling, prev = h.previousElementSibling, hr = rect(h), p = cs(h.parentElement);
    if ((next || prev) && /flex|grid/.test(p.display) && parseFloat(p.rowGap) > 0)
      fail(`sits among other content in a ${p.display} box with a ${p.rowGap} gap of its own`);
    if (next && next.matches('.en-rows')) {
      seen.rows++;
      const first = next.querySelector('.en-row'), fr = rect(first);
      if (!near(hr.width, rect(next).width)) fail(`is ${hr.width}px wide, its rows ${rect(next).width}px`);
      if (!near(fr.top - hr.bottom, px('var(--en-space-gap)'))) fail(`has its first row ${fr.top - hr.bottom}px under it`);
      const detail = h.querySelector('.en-sectionheader__detail');
      if (detail && !near(rect(detail).right, fr.right - parseFloat(cs(first).paddingRight))) fail("has a detail that doesn't end where a row's text ends");
    }
    if (prev) {
      seen.after++;
      if (!near(hr.top - rect(prev).bottom, px('var(--en-space-inset)'))) fail(`is ${hr.top - rect(prev).bottom}px under what comes before it`);
    }
  };

  const modes = async each => {
    for (const look of ['enamel', 'baseline']) for (const lighter of ['false', 'true']) {
      root.setAttribute('data-en-look', look); root.setAttribute('data-en-lighter', lighter); await settle();
      await each(`${look}${lighter === 'true' ? ', lighter' : ''}`);
    }
    root.removeAttribute('data-en-look'); root.removeAttribute('data-en-lighter'); await settle();
  };
  const headers = [...document.querySelectorAll(`${R} .en-sectionheader`)];
  const box = document.createElement('div'); document.querySelector('main').append(box);
  await modes(async mode => {
    for (const h of headers) {
      const fail = m => errors.push(`${mode}: the header "${text(h)}" ${m}`);
      check(h, fail); spacing(h, fail);
    }
    if (args.root) return;
    // The long-name example: its detail on its own line.
    const fig = [...document.querySelectorAll('#sectionheader figure')].find(f => f.querySelector('figcaption').textContent === 'Long name, detail on its own line');
    const long = fig && fig.querySelector('.en-sectionheader');
    if (!long) errors.push('the Components page has no long-name example');
    else if (!(rect(long.querySelector('.en-sectionheader__detail')).top >= rect(long.querySelector('.en-sectionheader__name')).bottom - 0.5))
      errors.push(`${mode}: the long-name example has its detail beside the name`);
    // In a narrow box: a long name wraps and the detail moves onto its own line.
    for (const width of ['15rem', '20rem']) {
      box.innerHTML = `<div style="width: ${width}">${args.long}</div>`; await settle();
      const h = box.querySelector('.en-sectionheader'), fail = m => errors.push(`${mode}, ${width} wide: the header ${m}`);
      check(h, fail);
      const name = h.querySelector('.en-sectionheader__name'), detail = h.querySelector('.en-sectionheader__detail');
      if (!(rect(detail).top >= rect(name).bottom - 0.5)) fail('keeps its detail beside the name');
      if (new Set(lines(textOf(name)).map(r => Math.round(r.top))).size < 2) fail("doesn't wrap its long name");
      if (box.firstElementChild.scrollWidth > box.firstElementChild.clientWidth) fail('makes its space scroll sideways');
    }
  });
  box.remove();
  seen.rem = parseFloat(cs(root).fontSize);
  return JSON.stringify({ errors, seen });
}
"""


class SectionHeader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}/docs/"
        cls.long = cp.section_header("Internal storage of this device", "12 suggested folders", cp.STORAGE_ICON)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def browser(self, font_px=None):
        ff = browser_check.Firefox(False, font_px)
        self.addCleanup(ff.s.close)
        self.addCleanup(ff.close)
        return ff

    def test_on_the_components_page(self):
        for font_px in (None, browser_check.LARGE_FONT_PX):
            with self.subTest(font=font_px or "normal"):
                ff = self.browser(font_px)
                ff.load(self.base + "components.html")
                out = ff.run(MEASURE, {"long": self.long}, "the section header check")
                errors, seen = out["errors"] + [f"script error: {e}" for e in ff.errors()], out["seen"]
                self.assertEqual(errors, [], "\n".join(errors[:40]))
                self.assertEqual(seen["rem"], font_px or 16)
                # Every header on the page (seven, and two in each look below them), in four modes,
                # and the narrow box's twice in each.
                self.assertGreaterEqual(seen["headers"], 4 * 11 + 8)
                for what in ("icons", "details", "own_line", "wrapped", "rows", "after"):
                    self.assertGreater(seen[what], 0, f"no header measured for {what}")
                print(f"Section headers, {seen['rem']:g}px per rem: {seen['headers']} measured; lowest text contrast "
                      f"{seen['lowest']}:1, lowest icon contrast {seen['icon_lowest']}:1")

    def test_in_the_resize_frames(self):
        smallest = f"{browser_check.SMALLEST[0]:g}rem"
        widest = f"{browser_check.FRAMES[-1][0]:g}rem"
        ff = self.browser()
        for width in (smallest, "100%", widest):
            with self.subTest(width=width):
                ff.load(self.base + "resize.html")
                out = ff.run(MEASURE, {"root": ".site-resize", "width": width, "long": self.long},
                             f"the section header check on the Resize page at {width}")
                errors = out["errors"] + [f"script error: {e}" for e in ff.errors()]
                self.assertEqual(errors, [], "\n".join(errors[:40]))
                self.assertGreaterEqual(out["seen"]["headers"], 4 * 2)
                self.assertGreater(out["seen"]["rows"], 0)


if __name__ == "__main__":
    unittest.main()
