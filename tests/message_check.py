# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #67: the message, measured in the device's Firefox (headless, its own
temporary profile; Steam is never touched), on the Components page, in every
named accent, in both looks, in full and reduced motion:

  - no message, or any part of one, can take focus (the browser refuses it),
    and nothing about it changes on focus, or under a real mouse pointer;
  - each is a polite live region (role="status", aria-live="polite");
  - its text is the strong text colour on the raised surface, with a row's
    corners, and passes 4.5:1 against what is really behind it;
  - no colour of any part of it is the active accent;
  - an error has the error mark first, hidden from screen readers: a red disc
    that passes 3:1 against the message and an exclamation mark whose every
    stroke passes 3:1 on the disc, in the middle of the first line of text;
    its text is not red; a neutral message has no mark;
  - photographed, each error mark on the screen is a disc mostly in the error
    red with the dark exclamation mark on it, in both looks and every accent
    (a grey disc, or a mark the colour of its disc, fails: how it looked when
    #67 was first tried, with the browser's kept copy of main's stylesheets);
  - an empty message takes no space, and shows once text is put in it;
  - nothing moves: no animation or transition, in full or reduced motion, and
    it looks the same in both;
  - alone in frames of every width the browser check uses, from the smallest
    box to very wide, nothing is cut off or spills out, even long text with no
    spaces, and at the normal text size its padding, gap and mark are
    multiples of 4.

    scripts/test.sh check message_check
"""
import base64
import functools
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import build_artwork  # noqa: E402
import components_page as cp  # noqa: E402
import enamel_tokens as en  # noqa: E402
from serve import Handler  # noqa: E402

ACCENTS = [a["name"] for a in en.accents(en.load())]

# Everything the browser works out for an element and all its parts, so any
# change at all shows.
LOOK = r"""
  const look = el => [el, ...el.querySelectorAll('*')].map(e => { const s = getComputedStyle(e);
    return [...s].map(p => `${p}: ${s.getPropertyValue(p)}`).join('; '); }).join(' | ');
"""

MEASURE = r"""
async (args) => {
""" + LOOK + r"""
  const html = document.documentElement;
  for (const [attr, value] of [['data-en-accent', args.accent], ['data-en-look', args.look], ['data-en-motion', args.motion]]) {
    if (value) html.setAttribute(attr, value); else html.removeAttribute(attr);
  }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const errors = [], seen = { messages: 0, errors: 0, neutral: 0, empty: 0 };
  const fail = m => errors.push(m);
  const cs = el => getComputedStyle(el);
  // A token's value where el is, so a pair drawn in the other look is read in its own look.
  const probe = (prop, value, el = document.body) => { const p = document.createElement('div'); p.style[prop] = value;
    (el.parentElement || el).append(p); const c = getComputedStyle(p)[prop]; p.remove(); return c; };
  const name = el => el.textContent.replace(/\s+/g, ' ').trim().slice(0, 40);
  const lum = c => { const [r, g, b] = c.match(/[\d.]+/g).slice(0, 3).map(Number).map(v => { v /= 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const takesFocus = el => [el, ...el.querySelectorAll('*')].some(e => { e.focus(); return document.activeElement === e; });
  const colourProps = ['color', 'backgroundColor', 'borderTopColor', 'outlineColor', 'stroke', 'fill', 'boxShadow',
                       'textDecorationColor', 'caretColor'];

  for (const m of document.querySelectorAll('main .en-message')) {
    seen.messages++;
    const text = name(m);
    const accent = probe('color', 'var(--en-accent)', m);
    const red = probe('color', 'var(--en-danger)', m);
    const raised = probe('backgroundColor', 'var(--en-surface-raised)', m);
    const strong = probe('color', 'var(--en-text-strong)', m);
    const rowRadius = probe('borderTopLeftRadius', 'var(--en-radius-face)', m);
    if (m.getAttribute('role') !== 'status' || m.getAttribute('aria-live') !== 'polite') fail(`"${text}" is not a polite live region`);
    if (m.closest('.en-row, .en-picker__row')) fail(`"${text}" is inside a row`);
    if (m.tabIndex >= 0 || m.hasAttribute('tabindex') || m.querySelector('a, button, input, [tabindex]')) fail(`"${text}" can take focus`);
    if (takesFocus(m)) fail(`the browser gives focus to "${text}"`);
    if (m.getAnimations({ subtree: true }).length) fail(`"${text}" moves`);
    for (const e of [m, ...m.querySelectorAll('*')])
      if (cs(e).transitionDuration.split(',').some(d => parseFloat(d) > 0)) fail(`"${text}" has a transition`);
    if (!m.firstChild) {
      seen.empty++;
      if (cs(m).display !== 'none' || m.getBoundingClientRect().height !== 0) fail('an empty message takes space');
      // Put text in, as an app would: the same element shows, still a live region.
      m.innerHTML = args.mark + 'Couldn\'t look in SD card › Films.';
      if (cs(m).display === 'none' || m.getBoundingClientRect().height < 1) fail('an empty message does not show once text is put in');
      m.innerHTML = '';
      continue;
    }
    const rest = look(m);
    m.tabIndex = -1; m.focus();
    const focused = look(m);
    m.blur(); m.removeAttribute('tabindex');
    if (focused !== rest) fail(`"${text}" changes on focus`);
    if (cs(m).position !== 'static' || cs(m).zIndex !== 'auto') fail(`"${text}" is lifted out of the page, so it could block something`);
    const bg = cs(m).backgroundColor;
    if (bg !== raised) fail(`"${text}" is on ${bg}, not the raised surface`);
    if (cs(m).color !== strong) fail(`"${text}" is ${cs(m).color}, not the strong text colour`);
    if (cs(m).borderTopLeftRadius !== rowRadius) fail(`"${text}" does not have a row's corners`);
    const r = ratio(cs(m).color, bg);
    if (r < 4.5) fail(`"${text}" is ${r.toFixed(2)}:1, below 4.5:1`);
    for (const e of [m, ...m.querySelectorAll('*')])
      for (const p of colourProps)
        if (cs(e)[p].includes(accent)) fail(`"${text}" uses the accent (${p} of ${e.tagName.toLowerCase()})`);
    if (m.scrollWidth > m.clientWidth + 0.5) fail(`"${text}" is cut off`);
    const icon = m.querySelector('.en-icon');
    if (m.classList.contains('en-message--error')) {
      seen.errors++;
      if (!icon) { fail(`the error "${text}" has no mark, so it is told by colour alone`); continue; }
      if (m.firstElementChild !== icon || m.firstChild !== icon) fail(`the error "${text}" does not start with its mark`);
      if (icon.getAttribute('aria-hidden') !== 'true') fail(`the mark of "${text}" is not hidden from screen readers`);
      const disc = icon.querySelector('circle');
      if (cs(disc).fill !== red) fail(`the mark of "${text}" is ${cs(disc).fill}, not the error red`);
      const dr = ratio(cs(disc).fill, bg);
      if (dr < 3) fail(`the red disc of "${text}" is ${dr.toFixed(2)}:1 on the message, below 3:1`);
      // The exclamation mark: each of its strokes, as drawn, against the disc.
      const strokes = [...icon.querySelectorAll('path')];
      if (strokes.length < 2) fail(`the mark of "${text}" has no exclamation mark`);
      for (const p of strokes) {
        const mr = ratio(cs(p).stroke, cs(disc).fill);
        if (mr < 3) fail(`the exclamation mark on the disc of "${text}" is ${mr.toFixed(2)}:1, below 3:1`);
        if (!(parseFloat(cs(p).strokeWidth) > 0)) fail(`the exclamation mark of "${text}" has no line width`);
      }
      const d = disc.getBoundingClientRect(), words = document.createRange();
      words.selectNodeContents(m.lastChild);
      const first = words.getClientRects()[0];
      const off = (d.top + d.height / 2) - (first.top + first.height / 2);
      if (Math.abs(off) > 1) fail(`the mark of "${text}" is ${off.toFixed(1)}px off the middle of the first line`);
      if (cs(m).color === red) fail(`the text of "${text}" is red`);
    } else {
      seen.neutral++;
      if (icon) fail(`the neutral message "${text}" has a mark`);
    }
  }
  const looks = [...document.querySelectorAll('main .en-message')].map(look);
  return JSON.stringify({ errors, seen, looks });
}
"""

# A plain frame holding only the real stylesheets and messages, as an app would use them.
LONG = "Averylongfoldernamewithnospacesatall" * 3
FRAME_DOC = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="../tokens/enamel.css"><link rel="stylesheet" href="../components/enamel-components.css">
</head><body style="margin:0;font-family:var(--en-font);line-height:var(--en-line-height);background:var(--en-surface-page);color:var(--en-text)">
<main style="padding:var(--en-space-gutter)">
{cp.MESSAGE_ABOVE_LIST}
{cp.message("Rescanning…")}
{cp.message("Couldn't read SD card › " + LONG, error=True)}
{cp.message(LONG)}
</main>
</body></html>"""

IN_FRAMES = r"""
async (args) => {
""" + browser_check.FRAME_HELPERS + r"""
  const out = { errors: [], frames: 0, rootPx };
  for (const [Wr, Hr] of JSON.parse(args.frames)) {
    const W = Math.round(Wr * rootPx), H = Math.round(Hr * rootPx);
    const f = await open(args.doc, W, H), w = f.contentWindow, d = f.contentDocument;
    const fail = m => out.errors.push(`${Wr}rem: ${m}`);
    const cs = el => w.getComputedStyle(el), rect = el => el.getBoundingClientRect();
    const name = el => el.textContent.replace(/\s+/g, ' ').trim().slice(0, 40);
    const px = v => { const p = d.createElement('div'); p.style.width = v; d.body.append(p);
      const got = p.getBoundingClientRect().width; p.remove(); return got; };
    const textBoxes = el => { const r = d.createRange(); r.selectNodeContents(el); return [...r.getClientRects()]; };
    const page = d.documentElement.clientWidth;
    if (d.scrollingElement.scrollWidth > page + 0.5) fail(`the page scrolls sideways (${d.scrollingElement.scrollWidth}px in ${page}px)`);
    const messages = [...d.querySelectorAll('.en-message')];
    if (messages.length !== 4) fail(`${messages.length} messages in the frame`);
    const iconSize = px('var(--en-c-icon-size)');
    for (const m of messages) {
      const r = rect(m);
      if (r.left < -0.5 || r.right > page + 0.5) fail(`"${name(m)}" reaches outside the frame`);
      if (Math.abs(r.width - m.parentElement.clientWidth + parseFloat(cs(m.parentElement).paddingLeft)
                   + parseFloat(cs(m.parentElement).paddingRight)) > 0.5) fail(`"${name(m)}" does not take the width of its space`);
      if (m.scrollWidth > m.clientWidth + 0.5) fail(`"${name(m)}" is cut off`);
      for (const t of textBoxes(m)) if (t.right > r.right + 0.5 || t.left < r.left - 0.5) fail(`the text of "${name(m)}" spills out of it`);
      const icon = m.querySelector('.en-icon');
      if (icon) {
        const ir = rect(icon), line = parseFloat(cs(m).lineHeight);
        if (Math.abs(ir.width - iconSize) > 0.5 || Math.abs(ir.height - line) > 0.5)
          fail(`a mark is ${ir.width}px by ${ir.height}px, not ${iconSize}px wide and one line (${line}px) tall`);
        const words = d.createRange(); words.selectNode(m.lastChild);
        if (words.getBoundingClientRect().left < ir.right - 0.5) fail(`the text of "${name(m)}" runs under its mark`);
        const disc = rect(icon.querySelector('circle')), first = words.getClientRects()[0];
        const off = (disc.top + disc.height / 2) - (first.top + first.height / 2);
        if (Math.abs(off) > 1) fail(`the mark of "${name(m)}" is ${off.toFixed(1)}px off the middle of the first line`);
      }
    }
    // Sizes that follow a wide page (the inset) only grow past 100rem, so they are measured below it.
    if (rootPx === 16 && Wr <= 100) {
      const m = d.querySelector('.en-message--error');
      const sizes = { 'padding, top': cs(m).paddingTop, 'padding, right': cs(m).paddingRight,
        'padding, bottom': cs(m).paddingBottom, 'padding, left': cs(m).paddingLeft,
        'gap after the mark': cs(m).columnGap, 'mark': `${rect(m.querySelector('.en-icon')).width}px` };
      for (const [what, v] of Object.entries(sizes)) {
        const n = parseFloat(v) / 4;
        if (!(Math.abs(n - Math.round(n)) < 0.01) || !(n > 0)) fail(`${what} is ${v}, not a multiple of 4`);
      }
    }
    out.frames++;
    f.remove();
  }
  return JSON.stringify(out);
}
"""

# Places the error mark number args.i in the middle of the screen, in the look and
# accent asked for, and says where its disc is drawn and what colours it should be.
PLACE_MARK = r"""
async (args) => {
  const html = document.documentElement;
  for (const [attr, value] of [['data-en-accent', args.accent], ['data-en-look', args.look]]) {
    if (value) html.setAttribute(attr, value); else html.removeAttribute(attr);
  }
  const marks = [...document.querySelectorAll('main .en-message--error > .en-icon')];
  const icon = marks[Number(args.i)];
  icon.scrollIntoView({ block: 'center', inline: 'center' });
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const probe = value => { const p = document.createElement('div'); p.style.color = value;
    icon.parentElement.append(p); const c = getComputedStyle(p).color; p.remove(); return c.match(/\d+/g).slice(0, 3).map(Number); };
  const r = icon.querySelector('circle').getBoundingClientRect();
  return JSON.stringify({ count: marks.length, box: [r.left, r.top, r.width, r.height],
    red: probe('var(--en-danger)'), ink: probe('var(--en-focus-fill-ink)'),
    text: icon.parentElement.textContent.trim().slice(0, 40) });
}
"""


def drawn_mark(rows, red, ink, near=48):
    """What a photographed disc shows, counting only pixels well inside it (within
    seven tenths of its radius), so what is around the disc never counts: the share
    that is the error red, and the dark pixels of the exclamation mark above and
    below the disc's middle (its line and its dot)."""
    h, w = len(rows), len(rows[0]) // 4
    cx, cy, radius = (w - 1) / 2, (h - 1) / 2, 0.7 * min(w, h) / 2
    close = lambda px, c: all(abs(a - b) <= near for a, b in zip(px, c))  # noqa: E731
    inside = reds = top = bottom = 0
    for y, row in enumerate(rows):
        for x in range(w):
            if (x - cx) ** 2 + (y - cy) ** 2 > radius ** 2:
                continue
            inside += 1
            px = row[4 * x:4 * x + 3]
            if close(px, red):
                reds += 1
            elif close(px, ink):
                if y < cy:
                    top += 1
                else:
                    bottom += 1
    return reds / max(inside, 1), top, bottom


# Hover needs a real pointer, moved by the browser, not a script.
HOVER_PLACE = r"""
async (args) => {
""" + LOOK + r"""
  const el = document.querySelector(args.sel);
  el.scrollIntoView({ block: 'center', inline: 'center' });
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const r = el.getBoundingClientRect();
  return JSON.stringify({ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), look: look(el) });
}
"""

HOVER_READ = r"""
async (args) => {
""" + LOOK + r"""
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const el = document.querySelector(args.sel);
  return JSON.stringify({ hovered: el.matches(':hover'), look: look(el), anims: el.getAnimations({ subtree: true }).length });
}
"""


class Message(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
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

    def test_on_the_components_page_in_every_accent_look_and_motion(self):
        self.assertGreaterEqual(len(ACCENTS), 2)
        self.ff.load(self.base + "components.html")
        for look in (None, "baseline"):
            looks = {}
            for accent in ACCENTS:
                for motion in ("full", "reduced"):
                    with self.subTest(look=look or "enamel", accent=accent, motion=motion):
                        out = self.ff.run(MEASURE, {"accent": accent, "look": look, "motion": motion,
                                                    "mark": cp.ERROR_ICON},
                                          f"the message check ({look or 'enamel'}, {accent}, {motion})")
                        errors, seen = out["errors"], out["seen"]
                        looks.setdefault(accent, {})[motion] = out["looks"]
                        if self.ff.errors():
                            errors.append(f"script errors: {self.ff.errors()}")
                        self.assertEqual(errors, [], "\n".join(errors))
                        self.assertGreaterEqual(seen["errors"], 4)
                        self.assertGreaterEqual(seen["neutral"], 2)
                        self.assertGreaterEqual(seen["empty"], 1)
            for accent in ACCENTS:
                self.assertEqual(looks[accent]["full"], looks[accent]["reduced"],
                                 f"a message looks different in reduced motion ({look or 'enamel'}, {accent})")

    def test_alone_in_frames_from_the_smallest_box_to_very_wide(self):
        self.ff.load(self.base + "components.html")
        out = self.ff.run(IN_FRAMES, {"frames": json.dumps(browser_check.FRAMES), "doc": FRAME_DOC},
                          "the message frame check")
        self.assertEqual(out["errors"], [], "\n".join(out["errors"]))
        self.assertEqual(out["rootPx"], 16, "the multiples of 4 are only measured at the normal text size")
        self.assertEqual(out["frames"], len(browser_check.FRAMES))

    def test_the_error_mark_is_drawn_red_with_its_exclamation_mark(self):
        """What the screen shows, photographed: a disc that is mostly the error red, with
        the dark exclamation mark in its middle, in both looks and every accent. A grey
        disc, or a mark the colour of its disc, fails, as when #67 was first tried."""
        self.ff.load(self.base + "components.html")
        shot = os.path.join(tempfile.mkdtemp(), "mark.png")
        try:
            for look in (None, "baseline"):
                for accent in ACCENTS:
                    i = count = 0
                    while i == 0 or i < count:
                        args = {"accent": accent, "look": look, "i": str(i)}
                        place = self.ff.run(PLACE_MARK, args, "placing an error mark")
                        count = place["count"]
                        w, h = place["box"][2:]
                        r = self.ff.s.call("browsingContext.captureScreenshot", _limit=browser_check.LOAD_LIMIT,
                                           context=self.ff.ctx, origin="viewport",
                                           clip={"type": "box", "x": place["box"][0], "y": place["box"][1],
                                                 "width": place["box"][2], "height": place["box"][3]})
                        with open(shot, "wb") as f:
                            f.write(base64.b64decode(r["data"]))
                        _, _, rows = build_artwork.read_png(shot)
                        red, top, bottom = drawn_mark(rows, place["red"], place["ink"])
                        with self.subTest(look=look or "enamel", accent=accent, mark=place["text"]):
                            self.assertGreater(w * h, 0, "the mark is not drawn at all")
                            self.assertGreaterEqual(red, 0.5, f"only {red:.0%} of the disc is the error red")
                            self.assertGreaterEqual(min(top, bottom), 2,
                                                    "no dark exclamation mark is drawn on the disc "
                                                    f"({top} dark pixels in its upper half, {bottom} in its lower half)")
                        i += 1
                    self.assertGreaterEqual(count, 4)
        finally:
            shutil.rmtree(os.path.dirname(shot))

    def test_a_real_pointer_changes_nothing(self):
        def point(x, y):
            self.ff.s.call("input.performActions", _limit=browser_check.LOAD_LIMIT, context=self.ff.ctx, actions=[
                {"type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"},
                 "actions": [{"type": "pointerMove", "x": x, "y": y, "origin": "viewport", "duration": 0}]}])

        self.ff.load(self.base + "components.html")
        for sel in ("#standalone .en-message--error", "#standalone .en-message:not(.en-message--error)"):
            with self.subTest(sel=sel):
                place = self.ff.run(HOVER_PLACE, {"sel": sel}, f"placing {sel} for the hover check")
                point(0, 0)
                rest = self.ff.run(HOVER_READ, {"sel": sel}, f"reading {sel} at rest")
                self.assertFalse(rest["hovered"], "the pointer did not leave the message")
                point(place["x"], place["y"])
                over = self.ff.run(HOVER_READ, {"sel": sel}, f"reading {sel} under the pointer")
                self.assertTrue(over["hovered"], "the pointer did not reach the message, so this proves nothing")
                self.assertEqual(over["look"], rest["look"], "it changes under the pointer")
                self.assertEqual(over["anims"], 0, "it moves under the pointer")
        point(0, 0)


if __name__ == "__main__":
    unittest.main()
