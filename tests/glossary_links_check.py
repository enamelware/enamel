# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #57, the links to the glossary in the device's Firefox (headless, its
own temporary profile). On every style guide page, in both looks and with
every named accent:

  - every link to the glossary is drawn with a dotted underline whose colour
    is never the accent's, in text that is not the accent's either, and never
    on a background of the accent colour, where the accent focus ring would
    disappear;
  - every link can be seen: it has a size and is not hidden.

Then, in a Firefox with JavaScript turned off, following a link from each page
opens the glossary page at that term's entry.

Focus can't be tested live in headless Firefox (it never gets window focus);
tests/test_glossary_links.py checks the focus ring's rule instead.

    scripts/test.sh check glossary_links_check
"""
import functools, http.server, os, sys, threading, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import check_guide as cg  # noqa: E402
import enamel_tokens as en  # noqa: E402
import glossary_links as gl  # noqa: E402
from serve import Handler  # noqa: E402

LOOK = r"""
async (args) => {
  const errors = [], fail = m => { if (errors.length < 20) errors.push(m); };
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const html = document.documentElement;
  html.setAttribute('data-en-look', args.look);
  html.setAttribute('data-en-accent', args.accent);
  await frame();
  const probe = document.createElement('span');
  probe.style.color = 'var(--en-accent)';
  document.body.append(probe);
  const accent = getComputedStyle(probe).color;
  probe.remove();
  const links = [...document.querySelectorAll('a.site-term')];
  for (const a of links) {
    const s = getComputedStyle(a), r = a.getBoundingClientRect();
    const what = `"${a.textContent.trim()}"`;
    if (!s.textDecorationLine.includes('underline')) fail(`${what} has no underline`);
    if (s.textDecorationStyle !== 'dotted') fail(`${what}'s underline is ${s.textDecorationStyle}, not dotted`);
    if (s.textDecorationColor === accent) fail(`${what}'s underline is the accent colour (${accent})`);
    if (s.color === accent) fail(`${what} is drawn in the accent colour (${accent})`);
    if (r.width === 0 || r.height === 0 || s.visibility !== 'visible') fail(`${what} can't be seen`);
    // The focus ring is the accent, so a link on an accent background would lose it.
    let behind = 'rgba(0, 0, 0, 0)';
    for (let e = a; e && behind === 'rgba(0, 0, 0, 0)'; e = e.parentElement) {
      const bg = getComputedStyle(e).backgroundColor;
      if (bg !== 'transparent') behind = bg;
    }
    if (behind === accent) fail(`${what} sits on the accent colour (${accent}), where its focus ring can't be seen`);
  }
  return JSON.stringify({ errors, links: links.length, accent });
}
"""

FIRST = r"""
async () => {
  const a = document.querySelector('a.site-term');
  return JSON.stringify(a ? a.href : null);
}
"""


class Links(unittest.TestCase):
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

    def test_the_underline_is_never_the_accent_in_either_look(self):
        accents = [a["name"] for a in en.accents(en.load())]
        ff = browser_check.Firefox(False)
        problems, counts = [], {}
        try:
            for page in cg.PAGES:
                for look in ("enamel", "baseline"):
                    for accent in accents:
                        ff.load(self.base + page)
                        r = ff.run(LOOK, {"look": look, "accent": accent}, f"the link check on {page}")
                        problems += [f"{page}, {look} look, {accent}: {m}" for m in r["errors"] + ff.errors()]
                        counts[page] = r["links"]
        finally:
            ff.close()
            ff.s.close()
        self.assertEqual(problems, [], "\n".join(problems))
        for page in cg.PAGES:
            self.assertGreater(counts[page], 0, page)
        print(f"Glossary links: dotted, never the accent, visible, on all {len(cg.PAGES)} pages in both looks with "
              f"{', '.join(accents)}; links per page: " + ", ".join(f"{p} {n}" for p, n in counts.items()))

    def test_a_link_opens_its_entry_with_javascript_off(self):
        old = browser_check.PREFS
        browser_check.PREFS = old + 'user_pref("javascript.enabled", false);\n'
        try:
            ff = browser_check.Firefox(False)
        finally:
            browser_check.PREFS = old
        followed = []
        try:
            for page in cg.PAGES:
                ff.load(self.base + page)
                found = ff.s.call("browsingContext.locateNodes", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                                  locator={"type": "css", "value": "a.site-term"}, maxNodeCount=1)["nodes"]
                self.assertTrue(found, f"{page}: no link to the glossary")
                href = found[0]["value"]["attributes"]["href"]
                url = self.base + (href if href.startswith(gl.PAGE) else page + href)
                ff.load(url)
                tree = ff.s.call("browsingContext.getTree", _limit=browser_check.LOAD_LIMIT, root=ff.ctx)
                self.assertEqual(tree["contexts"][0]["url"], url, page)
                anchor = href.split("#", 1)[1]
                entry = ff.s.call("browsingContext.locateNodes", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                                  locator={"type": "css", "value": f"#{anchor}.site-entry"})["nodes"]
                self.assertEqual(len(entry), 1, f"{page}: {href} lands on no entry")
                # Scripts really are off: the menu's switches stay hidden, as site.js never ran.
                hidden = ff.s.call("browsingContext.locateNodes", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                                   locator={"type": "css", "value": ".site-switch[hidden]"})["nodes"]
                self.assertEqual(len(hidden), 4, "the switches were shown, so scripts ran")
                followed.append(f"{page} -> {href}")
        finally:
            ff.close()
            ff.s.close()
        print("With JavaScript off, a link from each page opens its entry: " + "; ".join(followed))


if __name__ == "__main__":
    unittest.main(verbosity=2)
