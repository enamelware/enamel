# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #93, a list row's actions and its message at the end, in the device's
Firefox (headless, its own temporary profile), in both looks, with and without
the lighter fallback:

  - every row without them, on the Components, Motion and Resize pages, has the
    size, place and style it has with the components stylesheet of 0.24.0
    (until 0.25.0, which adds them, is released);
  - on a focused row the buttons and the message show; on an unfocused row they
    are hidden, can't be tapped, and the title and meta have the same place and
    size as when the row is focused;
  - the buttons sit at the row's right end, --en-space-gap apart and in the
    middle of its height, and no text runs under them; a long title wraps
    before them;
  - on a focused row with one button it is drawn focused; with two, only the
    first is;
  - the message has the error mark, then its text, in the error style, with
    its contrast on the focused row, and the row has no buttons; beside the
    text it is at the row's right end and in the middle of its height, and
    under the text (in a narrow row) it starts where the text starts;
  - a row with actions is at least --en-size-row-control tall;
  - in a narrow list the buttons and the message go under the text on every row
    alike, and in a wide one they stay beside it on every row;
  - the buttons and the message fade over --en-motion-fast, and at once in
    reduced motion, whether the device or the page asks for it;
  - on the Motion page, "Move focus" takes a row's focus and its first button's
    to the next row, the buttons follow, and no text moves;
  - all of it again with a larger browser font size.

    scripts/test.sh check row_actions_check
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

BEFORE = "v0.24.0"  # the last release before a row could have actions or a message at its end
RELEASE = "v0.25.0"  # the release that adds them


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
  const TRAILING = '.en-row__actions, .en-row__message--trailing';
"""

# Rows with neither, with today's stylesheet and with the one before (args.before).
UNCHANGED = r"""
async (args) => {
""" + HELPERS + r"""
  const plain = [...document.querySelectorAll('.en-row')].filter(r => !r.querySelector(TRAILING));
  const look = () => plain.map(row => [row, ...row.querySelectorAll('*')].map(el => {
    const r = el.getBoundingClientRect(), p = row.parentElement.getBoundingClientRect(), s = cs(el), all = {};
    for (const name of s) if (!name.startsWith('--')) all[name] = s.getPropertyValue(name);
    return { box: [r.left - p.left, r.top - p.top, r.width, r.height].map(v => Math.round(v * 100) / 100), all };
  }));
  const now = {}, link = [...document.querySelectorAll('link[rel="stylesheet"]')].find(l => l.href.includes('enamel-components.css'));
  await modes(async mode => { now[mode] = look(); });
  const old = document.createElement('style'); old.textContent = args.before; link.after(old); link.disabled = true;
  await settle();
  if (args.before.includes('en-row__actions')) errors.push('the stylesheet before is not the one before the change');
  // A part that isn't drawn (0 by 0) has no place of its own; the rest may differ by rounding only.
  const moved = (a, b) => !(a[2] === 0 && a[3] === 0 && b[2] === 0 && b[3] === 0) && a.some((v, k) => Math.abs(v - b[k]) > 0.05);
  await modes(async mode => look().forEach((row, i) => row.forEach((el, j) => {
    const was = now[mode][i][j], name = `"${plain[i].textContent.trim().slice(0, 40)}" (part ${j})`;
    if (moved(was.box, el.box)) errors.push(`${mode}: ${name} was ${el.box}, is ${was.box}`);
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
  // Token values where an element is, so that an example drawn in the other look gets its own.
  const px = (value, where = document.body) => { const p = document.createElement('div'); p.style.cssText = `position:absolute;width:${value}`;
    where.append(p); const w = p.getBoundingClientRect().width; p.remove(); return w; };
  const colour = (value, where = document.body) => { const p = document.createElement('div'); p.style.cssText = `position:absolute;color:${value}`;
    where.append(p); const c = cs(p).color; p.remove(); return c; };
  const near = (a, b, by = 1) => Math.abs(a - b) <= by;
  const rect = el => el.getBoundingClientRect();
  const boxes = node => { const r = document.createRange(); r.selectNodeContents(node); return [...r.getClientRects()].filter(x => x.width > 0 && x.height > 0); };
  const overlap = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;
  const focused = row => row.getAttribute('data-focused') === 'true';
  const seen = { rows: 0, toggled: 0, buttons: 0, messages: 0, lowest: 99, narrow: 0, wide: 0, taps: 0 };

  const weight = value => { const p = document.createElement('div'); p.style.fontWeight = value; document.body.append(p);
    const w = cs(p).fontWeight; p.remove(); return w; };

  // The parts of a row whose place must not change with its focus: its text, and the place kept
  // for its end, measured on the page, so that scrolling doesn't count.
  const parts = row => {
    const actions = row.querySelector(':scope > .en-row__actions'), message = row.querySelector(':scope > .en-row__message--trailing');
    const out = [['row', rect(row)], ['meta', rect(row.querySelector('.en-row__meta'))], ['end', rect(actions || message)]];
    boxes(row.firstElementChild).forEach(b => out.push(['text', b]));
    return out.map(([k, r]) => [k, [r.left + scrollX, r.top + scrollY, r.width, r.height].map(v => Math.round(v * 10) / 10).join(',')]);
  };

  // One row with actions or a message at its end, as it is now.
  const checkRow = (row, fail) => {
    const actions = row.querySelector(':scope > .en-row__actions'), message = row.querySelector(':scope > .en-row__message--trailing');
    const end = actions || message, r = rect(row), s = cs(row), on = focused(row);
    const inner = { left: r.left + parseFloat(s.paddingLeft), right: r.right - parseFloat(s.paddingRight) };
    seen.rows++;
    if (!end) return fail('has neither actions nor a message at its end');
    if (actions && message) fail('has both buttons and a message at its end');
    const shown = cs(end).visibility === 'visible' && cs(end).opacity === '1';
    if (on !== shown) fail(on ? "doesn't show its end while focused" : 'shows its end while not focused');
    const text = row.firstElementChild, gap = px('var(--en-space-gap)', row);
    if (text.tagName !== 'SPAN' || text.className || text === end) fail("its text isn't one plain <span> first");
    if (actions) {
      const buttons = [...actions.children], a = rect(actions);
      seen.buttons += buttons.length;
      if (!near(a.right, inner.right)) fail(`its buttons stop ${inner.right - a.right}px from where its text ends`);
      if (!buttons.length || buttons.some(b => !b.classList.contains('en-button'))) fail('has something other than buttons in its actions');
      if (r.height < px('var(--en-size-row-control)', row) - 0.5) fail(`is ${r.height}px tall, below --en-size-row-control`);
      // Side by side, or one under the other when even a line of their own is too narrow: --en-space-gap
      // apart either way, measured without the focused button's rise.
      buttons.slice(1).forEach((b, i) => {
        const p = buttons[i], same = b.offsetTop === p.offsetTop;
        const apart = same ? b.offsetLeft - (p.offsetLeft + p.offsetWidth) : b.offsetTop - (p.offsetTop + p.offsetHeight);
        if (!near(apart, gap)) fail(`its buttons are ${apart}px apart${same ? '' : ', one under the other'}`);
        if (!same && !near(b.offsetLeft + b.offsetWidth, p.offsetLeft + p.offsetWidth)) fail("has buttons one under the other that don't end at the right");
      });
      const marked = buttons.filter(b => b.getAttribute('data-focused') === 'true');
      if (on && (marked.length !== 1 || marked[0] !== buttons[0])) fail('is focused but its first button is not the one focused button');
      if (!on && marked.length) fail('is not focused but a button in it is');
      if (on) {
        const fill = colour('var(--en-focus-fill)', row);
        if (cs(buttons[0]).backgroundColor !== fill) fail(`its focused button is ${cs(buttons[0]).backgroundColor}, not ${fill}`);
        buttons.slice(1).forEach(b => { if (cs(b).backgroundColor === fill) fail('draws a second button focused'); });
      }
      const beside = a.top < rect(text).bottom - 0.5;
      if (beside) {
        if (!near((a.top + a.bottom) / 2, (r.top + r.bottom) / 2)) fail("its buttons aren't in the middle of its height");
        if (rect(text).right > a.left - gap + 0.5) fail('has text that runs under its buttons');
        if (rect(text).width < (inner.right - inner.left) / 2 - 1) fail('gives its text less than half its width');
      }
      boxes(text).forEach(b => buttons.forEach(btn => { if (overlap(b, rect(btn))) fail('has text under a button'); }));
      for (const btn of buttons) {
        const b = rect(btn); if (b.left < inner.left - 0.5 || b.right > inner.right + 0.5) fail('has a button outside it');
      }
      return beside;
    }
    // A message at the end: the mark, then the text, in the error style. Beside the text, at the
    // row's right end and in the middle of the row's whole height; under it, where the text starts.
    seen.messages++;
    if (row.querySelector('.en-button')) fail('has a button as well as its message');
    const icon = message.firstElementChild, ms = cs(message), m = rect(message), t = rect(text);
    if (!icon || !icon.classList.contains('en-icon') || !near(rect(icon).width, px('1.5rem'))) fail('has no 24px mark first in its message');
    if (message.getAttribute('role') !== 'status') fail('has a message that is not announced');
    if (ms.color !== colour('var(--en-text-strong)', row) || ms.fontWeight !== weight('var(--en-weight-bold)')
        || !near(parseFloat(ms.fontSize), px('var(--en-text-small)', row), 0.1))
      fail(`has its message in ${ms.color}, weight ${ms.fontWeight}, ${ms.fontSize}`);
    if (cs(icon).color !== colour('var(--en-danger)', row) || cs(icon).stroke !== colour('var(--en-focus-fill-ink)', row)) fail("has a mark that isn't the error mark");
    const beside = m.top < t.bottom - 0.5;
    if (beside) {
      if (!near(m.right, inner.right)) fail(`has its message ${inner.right - m.right}px from where its text ends`);
      if (!near((m.top + m.bottom) / 2, (r.top + r.bottom) / 2)) fail(`has its message ${(m.top + m.bottom - r.top - r.bottom) / 2}px off the middle of its height`);
      if (t.right > m.left - gap + 0.5) fail('has text that runs under its message');
      if (t.width < (inner.right - inner.left) / 2 - 1) fail('gives its text less than half its width beside its message');
    } else {
      if (!near(m.left, t.left) || !near(m.left, inner.left)) fail(`has its message under the text ${m.left - t.left}px from where the text starts`);
      if (m.top < t.bottom + gap - 0.5) fail('has its message under the text closer than --en-space-gap');
    }
    boxes(text).forEach(b => { if (overlap(b, m)) fail('has text under its message'); });
    if (m.left < inner.left - 0.5 || m.right > inner.right + 0.5) fail('has its message outside it');
    if (on) {
      const behind = parse(s.backgroundColor), at = (m.top - r.top) / r.height, satin = s.backgroundImage !== 'none' ? 0.04 * Math.max(0, 1 - at / 0.6) : 0;
      const ground = behind.slice(0, 3).map(x => x + (255 - x) * satin);
      const words = contrast(parse(ms.color), ground), mark = contrast(parse(cs(icon).stroke), parse(cs(icon).color));
      seen.lowest = Math.min(seen.lowest, Math.round(words * 100) / 100);
      if (behind[3] !== 1 || words < 4.5) fail(`has its message at ${words.toFixed(2)}:1 on the focused row`);
      if (mark < 3) fail(`has its mark at ${mark.toFixed(2)}:1 on its disc`);
    }
    return beside;
  };

  // Turns a row's focus on or off, as an app would: the row, and its first button.
  const setFocus = (row, on) => {
    for (const el of [row, ...row.querySelectorAll('.en-button')]) el.removeAttribute('data-focused');
    if (on) { row.setAttribute('data-focused', 'true'); const b = row.querySelector('.en-row__actions > .en-button'); if (b) b.setAttribute('data-focused', 'true'); }
  };

  // A tap where a button is drawn reaches it only when it is shown.
  const taps = (row, fail) => {
    for (const btn of row.querySelectorAll('.en-row__actions > .en-button')) {
      btn.scrollIntoView({ block: 'center' });
      const b = rect(btn), hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
      const shown = cs(btn).visibility === 'visible';
      if (shown && hit !== btn && !btn.contains(hit)) fail('has a shown button a tap misses');
      if (!shown && hit && hit.closest('.en-button')) fail('has a hidden button a tap reaches');
      if (!shown && !row.contains(hit)) fail("doesn't take a tap where its hidden button is");
      seen.taps++;
    }
  };

  const added = [...document.querySelectorAll('#row .en-row')].filter(r => r.querySelector(TRAILING));
  const box = document.createElement('div'); document.querySelector('main').append(box);
  await modes(async mode => {
    const say = (row, where = '') => m => errors.push(`${mode}: "${row.textContent.trim().slice(0, 40)}"${where} ${m}`);
    for (const row of added) {
      const fail = say(row, ' on the Components page'), was = focused(row);
      checkRow(row, fail); taps(row, fail);
      const before = parts(row);
      setFocus(row, !was); await settle();
      checkRow(row, say(row, was ? ', unfocused' : ', focused')); taps(row, fail);
      const after = parts(row);
      before.forEach(([k, v], i) => { if (!after[i] || after[i][0] !== k || after[i][1] !== v) fail(`moves its ${k} when its focus changes (${v}, then ${after[i] && after[i][1]})`); });
      if (after.length !== before.length) fail('changes its lines when its focus changes');
      setFocus(row, was); await settle(); seen.toggled++;
    }
    // The examples the issue asks for.
    const example = caption => [...document.querySelectorAll('#row figcaption')].find(c => c.textContent.trim() === caption);
    for (const caption of args.captions.split('|')) if (!example(caption)) errors.push(`${mode}: the Components page has no example "${caption}"`);
    const long = added.find(r => r.textContent.includes('Lighthouse Keepers'));
    if (!long) errors.push('the Components page has no long title next to buttons');
    else {
      const tops = new Set(boxes(long.firstElementChild.firstChild).map(b => Math.round(b.top)));
      if (tops.size < 2) errors.push(`${mode}: the long title doesn't wrap`);
      // At the normal text size there is room for them beside it; with larger text they may go under it.
      if (parseFloat(cs(root).fontSize) === 16 && !(rect(long.querySelector('.en-row__actions')).top < rect(long.firstElementChild).bottom))
        errors.push(`${mode}: the long title's buttons aren't beside it`);
    }

    // The message at the end on the Components page: beside the text in the wide example (at the
    // normal text size; larger text may send it under), under it in the narrow one.
    for (const [caption, under] of [['Message at the end, focused', false], ['Narrow box, message under the text', true]]) {
      const row = example(caption) && example(caption).closest('figure').querySelector('.en-row');
      if (!row) continue;
      const beside = rect(row.querySelector('.en-row__message--trailing')).top < rect(row.firstElementChild).bottom - 0.5;
      if (under ? beside : (!beside && parseFloat(cs(root).fontSize) === 16))
        errors.push(`${mode}: in "${caption}" the message is ${beside ? 'beside' : 'under'} the text`);
    }

    // A list in a narrow box and in a wide one: the buttons, or the message, go under the text on
    // every row alike, or stay beside it.
    for (const [list, what] of [[args.list, 'buttons'], [args.messages, 'messages']]) {
      for (const [width, under] of [['20rem', true], ['24rem', true], ['60rem', false]]) {
        box.innerHTML = `<div style="width: ${width}">${list}</div>`; await settle();
        const rows = [...box.querySelectorAll('.en-row')];
        for (const on of [true, false]) {
          rows.forEach(row => setFocus(row, on)); await settle();
          const places = rows.map(row => checkRow(row, say(row, ` in a ${width} box${on ? ', focused' : ''}`)));
          if (places.some(p => p !== !under)) errors.push(`${mode}: in a ${width} box the ${what} ${under ? "don't all go under the text" : "don't all stay beside it"}: ${places}`);
        }
        if (box.firstElementChild.scrollWidth > box.firstElementChild.clientWidth) errors.push(`${mode}: a ${width} box scrolls sideways`);
        rows.forEach(row => { const a = rect(row.querySelector(TRAILING));
          if (under && a.top < rect(row.firstElementChild).bottom - 0.5) errors.push(`${mode}: in a ${width} box a row's ${what} are over its text`); });
        seen[under ? 'narrow' : 'wide']++;
      }
    }
    // One button, two buttons and the message, focused and not, in the smallest supported box.
    box.innerHTML = `<div style="width: 20rem">${args.mixed}</div>`; await settle();
    for (const row of box.querySelectorAll('.en-row')) {
      for (const on of [true, false]) { setFocus(row, on); await settle(); checkRow(row, say(row, ` in the smallest box${on ? ', focused' : ''}`)); }
      if (box.firstElementChild.scrollWidth > box.firstElementChild.clientWidth) errors.push(`${mode}: the smallest box scrolls sideways`);
    }
  });
  box.remove();
  seen.rem = parseFloat(cs(root).fontSize);
  return JSON.stringify({ errors: errors.slice(0, 60), seen });
}
"""

# The Motion page's lists of rows with buttons: "Move focus" takes the row's focus and its
# first button's to the next row, the buttons follow it, and no text moves.
MOVE = r"""
async (args) => {
""" + HELPERS + r"""
  const place = el => { const r = el.getBoundingClientRect(); return [r.left + scrollX, r.top + scrollY, r.width, r.height].map(v => Math.round(v * 10) / 10).join(','); };
  const lists = [...document.querySelectorAll('[id$="-buttonrows"]')];
  let moves = 0;
  for (const list of lists) {
    const rows = [...list.querySelectorAll('.en-row')], mover = document.querySelector(`[data-move-focus="${list.id}"]`);
    if (!mover) { errors.push(`${list.id} has no Move focus button`); continue; }
    const texts = () => rows.map(r => place(r.firstElementChild) + ' ' + place(r.querySelector('.en-row__actions')) + ' ' + place(r));
    const before = texts();
    for (let step = 1; step <= rows.length; step++) {
      mover.click(); await settle(); moves++;
      const at = step % rows.length;
      rows.forEach((row, i) => {
        const on = row.getAttribute('data-focused') === 'true', buttons = [...row.querySelectorAll('.en-button')];
        const marked = buttons.map(b => b.getAttribute('data-focused') === 'true');
        if (on !== (i === at)) errors.push(`${list.id}, move ${step}: row ${i} is ${on ? '' : 'not '}focused`);
        if (JSON.stringify(marked) !== JSON.stringify(buttons.map((b, j) => i === at && j === 0))) errors.push(`${list.id}, move ${step}: row ${i}'s buttons are marked ${marked}`);
        if ((cs(row.querySelector('.en-row__actions')).visibility === 'visible') !== on) errors.push(`${list.id}, move ${step}: row ${i}'s buttons don't follow its focus`);
      });
      const now = texts();
      now.forEach((t, i) => { if (t !== before[i]) errors.push(`${list.id}, move ${step}: row ${i} moved (${before[i]}, then ${t})`); });
    }
  }
  return JSON.stringify({ errors, lists: lists.length, moves });
}
"""

# How the buttons and the message come and go: their transition, in this motion mode.
MOTION = r"""
async (args) => {
""" + HELPERS + r"""
  if (args.motion) root.setAttribute('data-en-motion', args.motion);
  await settle();
  const ms = v => v.split(',').map(t => t.trim()).map(t => t.endsWith('ms') ? parseFloat(t) : parseFloat(t) * 1000);
  const probe = document.createElement('div'); probe.style.transitionDuration = 'var(--en-motion-fast)'; document.body.append(probe);
  const fast = ms(cs(probe).transitionDuration)[0]; probe.remove();
  const out = [];
  for (const end of document.querySelectorAll('#row .en-row__actions, #row .en-row__message--trailing')) {
    const s = cs(end);
    out.push({ property: s.transitionProperty, durations: ms(s.transitionDuration), animation: s.animationName });
  }
  root.removeAttribute('data-en-motion');
  return JSON.stringify({ fast, out });
}
"""


class RowActions(unittest.TestCase):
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

    def browser(self, font_px=None, reduced=False):
        ff = browser_check.Firefox(reduced, font_px)
        self.addCleanup(ff.s.close)
        self.addCleanup(ff.close)
        return ff

    def test_a_row_without_them_is_as_before(self):
        before = at_tag(BEFORE)
        if before is None:
            self.skipTest(f"the {BEFORE} tag can't be read here")
        if at_tag(RELEASE) is not None:
            self.skipTest(f"{RELEASE} is released; later versions may change every row on purpose")
        ff = self.browser()
        for page in ("components.html", "motion.html", "resize.html"):
            with self.subTest(page=page):
                ff.load(self.base + page)
                out = ff.run(UNCHANGED, {"before": before}, f"the comparison with {BEFORE} on {page}")
                self.assertEqual(out["errors"], [], "\n".join(out["errors"]))
                self.assertGreater(out["count"], 3 if page != "components.html" else 20)
                print(f"Rows without actions or a message at the end, {page}: {out['count']} the same as in {BEFORE}")

    def test_the_actions_and_the_message(self):
        two = cp.TWO_BUTTONS
        lists = {
            "list": cp.rows(cp.action_row("Copper Tide Rising", "1 video", two),
                            cp.action_row("Orchard Weather", "2 videos in 2 folders", two, focused=True),
                            cp.action_row("Driftwood", "5 videos in 1 folder", two)),
            "mixed": cp.rows(cp.action_row("SD card › Films", "62 videos", cp.ONE_BUTTON, focused=True),
                             cp.action_row("Orchard Weather", "2 videos in 2 folders", two),
                             cp.trailing_row(*cp.USED_FOLDER)),
            "messages": cp.rows(cp.trailing_row(*cp.USED_FOLDER),
                                cp.trailing_row("SD card › Films", "62 videos", "Folders can only be used once")),
            "captions": "|".join(["One button, focused", "One button, not focused", "Two buttons, focused",
                                  "Two buttons, not focused", "Message at the end, focused",
                                  "Message at the end, not focused", "Narrow box, message under the text",
                                  "Long title next to the buttons"]),
        }
        for font_px in (None, browser_check.LARGE_FONT_PX):
            with self.subTest(font=font_px or "normal"):
                ff = self.browser(font_px)
                ff.load(self.base + "components.html")
                out = ff.run(MEASURE, lists, "the row check")
                errors, seen = out["errors"] + [f"script error: {e}" for e in ff.errors()], out["seen"]
                self.assertEqual(errors, [], "\n".join(errors[:60]))
                self.assertEqual(seen["rem"], font_px or 16)
                self.assertGreaterEqual(seen["toggled"], 4 * 12)
                self.assertEqual((seen["narrow"], seen["wide"]), (16, 8))
                self.assertGreater(seen["messages"], 0)
                self.assertGreater(seen["taps"], 0)
                print(f"Rows with actions or a message at the end, {seen['rem']:g}px per rem: {seen['rows']} measured, "
                      f"{seen['toggled']} focused and unfocused in turn, {seen['taps']} taps tried; the message's lowest "
                      f"contrast on a focused row {seen['lowest']}:1")

    def test_moving_the_focus_on_the_motion_page(self):
        ff = self.browser()
        ff.load(self.base + "motion.html")
        out = ff.run(MOVE, {}, "the Move focus check")
        errors = out["errors"] + [f"script error: {e}" for e in ff.errors()]
        self.assertEqual(errors, [], "\n".join(errors[:40]))
        self.assertEqual((out["lists"], out["moves"]), (2, 6))
        print(f"Motion page: {out['lists']} lists of rows with buttons, {out['moves']} moves of the focus, no text moved")

    def test_they_fade_with_the_focus_and_appear_at_once_in_reduced_motion(self):
        for device, motion, moves in ((False, None, True), (False, "reduced", False), (True, None, False), (True, "full", True)):
            with self.subTest(device_reduced=device, motion=motion):
                ff = self.browser(reduced=device)
                ff.load(self.base + "components.html")
                out = ff.run(MOTION, {"motion": motion}, "the motion check")
                self.assertGreater(len(out["out"]), 8)
                for end in out["out"]:
                    self.assertEqual(end["animation"], "none")
                    if moves:
                        self.assertEqual(end["property"], "opacity, visibility")
                        self.assertEqual(end["durations"], [out["fast"], out["fast"]])
                    else:
                        self.assertEqual(max(end["durations"]), 0, end)


if __name__ == "__main__":
    unittest.main()
