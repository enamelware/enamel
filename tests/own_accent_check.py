# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #58, an accent set from outside, in the device's Firefox (headless,
its own temporary profile). tests/own_accent_page.html sets two accents in its
own styles, one for the whole page and one for a part of it, over Enamel's
real files. Each must show in a primary button and its ink, a toggle, the
focus ring, a focused button's underside and the glow, in the Enamel look and
in the baseline look (which has no underside or glow).

    scripts/test.sh check own_accent_check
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
import enamel_tokens as en  # noqa: E402
from serve import Handler  # noqa: E402

ACCENTS = {"page": ("#7FB7E6", "#10243A"), "part": ("#D9A0E8", "#2A1033")}

MEASURE = r"""
async (args) => {
  const root = document.documentElement, errors = [], cs = (el, p) => getComputedStyle(el, p);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const colour = v => { const p = document.createElement('div'); p.style.backgroundColor = v; document.body.append(p); const c = cs(p).backgroundColor; p.remove(); return c; };
  const ACCENT = colour(args.accent), INK = colour(args.ink), GLOW = colour(args.glow);
  if (new Set([ACCENT, INK, GLOW, 'rgba(0, 0, 0, 0)']).size !== 4) errors.push(`the check could not read its colours: ${ACCENT}, ${INK}, ${GLOW}`);
  for (const look of ['enamel', 'baseline']) {
    root.setAttribute('data-en-look', look); await frame();
    document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} }); await frame();
    const $ = sel => document.querySelector(`#${args.id} ${sel}`);
    const is = (what, got, want) => { if (got !== want) errors.push(`${args.id}, ${look} look: ${what} is ${got}, not ${want}`); };
    const primary = $('.en-button--primary'), button = $('.en-button[data-focused]'), toggle = $('.en-toggle'), ring = cs($('.en-tile'), '::after');
    is('a primary button', cs(primary).backgroundColor, ACCENT);
    is('a primary button\'s text', cs(primary).color, INK);
    is('a toggle', cs(toggle).backgroundColor, ACCENT);
    is('a toggle\'s knob', cs(toggle, '::before').backgroundColor, INK);
    is('a toggle\'s focus ring', cs(toggle).outlineStyle + ' ' + cs(toggle).outlineColor, 'solid ' + ACCENT);
    is('a tile\'s focus ring', ring.outlineStyle + ' ' + ring.outlineColor, 'solid ' + ACCENT);
    if (look === 'enamel') {
      if (!ring.boxShadow.includes(GLOW)) errors.push(`${args.id}: a tile's glow is ${ring.boxShadow}, not ${GLOW}`);
      if (!cs(button).boxShadow.includes(`${ACCENT} 0px 4px 0px`)) errors.push(`${args.id}: a focused button's underside is ${cs(button).boxShadow}, not ${ACCENT}`);
    }
  }
  root.removeAttribute('data-en-look');
  return JSON.stringify({ errors });
}
"""


class OwnAccent(unittest.TestCase):
    def test_an_accent_set_from_outside_shows_everywhere(self):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        glow = {t["name"]: t["value"] for t in en.all_tokens(en.load())}["--en-accent-glow"]
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        ff = None
        try:
            ff = browser_check.Firefox(False)
            ff.load(f"http://127.0.0.1:{server.server_port}/tests/own_accent_page.html")
            errors = []
            for part, (accent, ink) in ACCENTS.items():
                errors += ff.run(MEASURE, {"id": part, "accent": accent, "ink": ink,
                                           "glow": glow.replace("var(--en-accent)", accent)}, "the own accent check")["errors"]
            errors += [f"script error: {e}" for e in ff.errors()]
            self.assertEqual(errors, [], "\n".join(errors))
            print("Own accent: a page's own accents show in the ring, glow, underside, primary button and toggle, in both looks")
        finally:
            if ff:
                ff.close()
                ff.s.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
