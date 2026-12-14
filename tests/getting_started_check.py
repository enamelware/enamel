# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #60, the getting-started guide and the example page, in the device's
Firefox (headless, its own temporary profile) and on the internet. A slower
check, outside the quick check, run by scripts/test.sh full:

  - the example page works with the repo's own files in place of the CDN's:
    it loads with no errors and asks for nothing from anywhere else, the arrow
    keys move focus through it and mark it, the open picker keeps the keys,
    selecting and Escape return focus, and the toast and the toggle work, in
    both looks;
  - the example page works as published, loading Enamel from jsDelivr: the
    same, and it makes no request except to the CDN;
  - every style guide page and the example load in this Firefox with no
    errors, in both looks, and the guide's "Tested in" names this Firefox's
    version and says Chromium is untested when no Chromium browser is
    installed (or fails, naming the one that is, so it can be tried);
  - the guide page's two screenshots of the looks stand one above the other,
    drawn large enough to tell the looks apart at a usual reading width and
    never passing the page at the smallest supported width;
  - every link in the guide and the README's "Use Enamel in a project"
    section that leaves the repo opens, apart from the marked Penpot
    placeholder, which has no address yet.

The two parts that need the internet say plainly when they could not run
(no connection) and are skipped, never passed in silence.

    scripts/test.sh check getting_started_check
"""
import json, os, re, shutil, subprocess, sys, unittest, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import browser_check  # noqa: E402
import check_guide  # noqa: E402
import getting_started_page as gs  # noqa: E402
import getting_started_shots as shots  # noqa: E402

FILES = ["tokens/enamel.css", "components/enamel-components.css", "components/enamel-components.js"]
CDN_HOST = "cdn.jsdelivr.net"
# Chromium browsers this check would find, on the PATH or as Flatpaks.
CHROMIUM_COMMANDS = ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave", "brave-browser",
                     "microsoft-edge", "microsoft-edge-stable", "vivaldi", "opera"]
CHROMIUM_FLATPAKS = ["org.chromium.Chromium", "com.google.Chrome", "com.brave.Browser", "com.microsoft.Edge",
                     "com.vivaldi.Vivaldi", "com.opera.Opera", "io.github.ungoogled_software.ungoogled_chromium"]
NO_CONNECTION = (urllib.error.URLError, TimeoutError, ConnectionError, OSError)

BEHAVIOUR = r"""
async (args) => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const out = { errors: [] }, fail = m => out.errors.push(m);
  document.documentElement.setAttribute('data-en-look', args.look);
  const K = window.EnamelUI;
  if (!K) return JSON.stringify({ errors: ['window.EnamelUI is missing: the behaviour script did not load'] });
  if (!getComputedStyle(document.documentElement).getPropertyValue('--en-accent').trim()) fail('the tokens stylesheet did not load');
  const items = [...document.querySelectorAll('main button')];
  const toggle = document.querySelector('.en-toggle'), sort = document.getElementById('sort'), save = document.getElementById('save');
  if (getComputedStyle(toggle).borderRadius === '0px') fail('the components stylesheet did not load');
  const key = k => document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
  const at = () => items.indexOf(document.activeElement);
  const marked = () => items.filter(i => i.getAttribute('data-focused') === 'true');
  const shown = () => { const a = document.activeElement; return marked().length === 1 && marked()[0] === a; };
  const toastText = () => { const t = [...document.querySelectorAll('.en-toast')].find(t => !t.hidden); return t ? t.textContent.trim() : null; };

  if (at() !== 0 || !shown()) fail('focus does not start, marked, on the first item');
  // The look of the last item before and after focus reaches it.
  const face = el => { const s = getComputedStyle(el); return [s.backgroundColor, s.color, s.boxShadow, s.outlineStyle].join(' ; '); };
  const last = items[items.length - 1], plain = face(last);
  const path = [at()];
  for (const k of [...Array(items.length + 1).fill('ArrowDown'), ...Array(items.length + 1).fill('ArrowUp'), 'ArrowRight', 'ArrowRight', 'ArrowLeft']) {
    key(k);
    path.push(at());
    if (!shown()) fail(`after ${k}, the focused item is not the one marked`);
    if (at() === items.length - 1 && face(last) === plain) fail('focus changes nothing visible on the last item');
  }
  out.path = path.join(',');
  const want = [0, ...[...Array(items.length).keys()].slice(1), items.length - 1, items.length - 1,
                ...[...Array(items.length).keys()].reverse().slice(1), 0, 0, 1, 2, 1].join(',');
  if (out.path !== want) fail(`the arrow keys visit ${out.path}, not ${want}`);

  // The picker: opened from its button, keys go to it, Enter selects, focus comes back.
  sort.focus(); sort.click();
  if (!K.picker.isOpen()) fail('the Sort button did not open the picker');
  const dialog = document.getElementById('sort-picker');
  if (!dialog.contains(document.activeElement)) fail('focus did not go into the picker');
  // A headless window hears no focus events: give the one focus moving into the picker brings.
  document.activeElement.dispatchEvent(new FocusEvent('focusin', { bubbles: true }));
  key('ArrowDown');
  if (!dialog.contains(document.activeElement)) fail('the arrow keys moved focus out of the open picker');
  if (marked().length) fail('an item behind the open picker is still marked as focused');
  key('Enter');
  await wait(50);
  if (K.picker.isOpen()) fail('Enter did not close the picker');
  if (document.activeElement !== sort) fail('choosing did not return focus to the Sort button');
  if (toastText() !== 'Sorted by sowing month') fail(`after choosing, the toast says ${JSON.stringify(toastText())}`);
  if (dialog.querySelector('[aria-current="true"]').value !== 'month') fail('the choice is not marked as the current one');
  await wait(800);
  sort.click(); key('Escape'); await wait(50);
  if (K.picker.isOpen() || document.activeElement !== sort) fail('Escape did not close the picker and return focus');
  await wait(800);

  // The toast and the toggle, and marking focus after a tap.
  save.click();
  if (toastText() !== 'List saved') fail(`the Save button's toast says ${JSON.stringify(toastText())}`);
  toggle.click();
  if (toggle.getAttribute('aria-pressed') !== 'true') fail('the toggle did not turn on');
  toggle.click();
  if (toggle.getAttribute('aria-pressed') !== 'false') fail('the toggle did not turn off');
  // A headless window hears no focus events, so the one a tap would bring is given here.
  save.focus(); save.dispatchEvent(new FocusEvent('focusin', { bubbles: true }));
  if (!shown()) fail('focus after a tap is not marked');
  K.toast.hide();
  return JSON.stringify(out);
}
"""

LOAD_ONLY = r"""
async (args) => {
  document.documentElement.setAttribute('data-en-look', args.look);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  return JSON.stringify({ firefox: (navigator.userAgent.match(/Firefox\/(\d+)/) || [])[1] || null });
}
"""


# The two screenshots of the looks on the Getting started page, measured at
# each width: neither spills out of the page or passes the text column, they stand one
# above the other, and none is drawn larger than its own image. At the wide
# reading width each is drawn at no less than READ_SCALE of its own size.
SCREENSHOTS = r"""
async (args) => {
  const out = { errors: [], drawn: [] }, fail = m => out.errors.push(m);
  const imgs = [...document.querySelectorAll('#accent-motion-and-look img')];
  if (imgs.length !== 2) return JSON.stringify({ errors: [`${imgs.length} screenshots, not 2`], drawn: [] });
  for (const img of imgs) { img.loading = 'eager'; await img.decode(); }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const W = document.documentElement.clientWidth, main = document.querySelector('.site-main');
  const m = main.getBoundingClientRect(), pad = parseFloat(getComputedStyle(main).paddingRight);
  const boxes = imgs.map(img => img.getBoundingClientRect());
  imgs.forEach((img, i) => {
    const b = boxes[i], name = img.getAttribute('src'), fig = img.closest('figure').getBoundingClientRect();
    if (Math.max(b.right, fig.right) > W + 0.5) fail(`${name} spills out of the page (${Math.max(b.right, fig.right)}px in ${W}px)`);
    if (b.right > m.right - pad + 0.5) fail(`${name} passes the text column (${b.right}px, column ends at ${m.right - pad}px)`);
    if (b.width > img.naturalWidth + 0.5) fail(`${name} is drawn at ${b.width}px, larger than its own ${img.naturalWidth}px`);
    const scale = b.width / img.naturalWidth;
    if (args.wide && scale < parseFloat(args.scale)) fail(`${name} is drawn at ${Math.round(scale * 100)}% of its size, under ${parseFloat(args.scale) * 100}%`);
    out.drawn.push(Math.round(b.width));
  });
  if (boxes[1].top < boxes[0].bottom) fail('the two screenshots do not stand one above the other');
  return JSON.stringify(out);
}
"""
# Widths in CSS px: the smallest supported box (20rem), and 1280px, a common
# screen width the style guide is read at, with the menu beside the page.
SCREENSHOT_WIDTHS = [(320, False), (1280, True)]
READ_SCALE = 0.85


def guide_section(title):
    return gs.read_guide().split(f"## {title}\n", 1)[1].split("\n## ", 1)[0]


def cdn_problem():
    """None if the CDN serves the pinned commit's three files, at the addresses the guide and the example use;
    otherwise (no connection, what happened)."""
    commit = gs.pinned(gs.read_guide())[0]
    for rel in FILES:
        url = f"{gs.CDN}{commit}/{rel}"
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                if r.status != 200 or not r.read(64):
                    return False, f"{url}: status {r.status}, empty"
        except urllib.error.HTTPError as e:
            with e:
                return False, f"{url}: {e.code} {e.read(200).decode(errors='replace').strip()}"
        except NO_CONNECTION as e:
            return True, f"{url}: {e}"
    return None


def installed_chromium():
    found = [c for c in CHROMIUM_COMMANDS if shutil.which(c)]
    if shutil.which("flatpak"):
        apps = subprocess.run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True,
                              timeout=60).stdout.split()
        found += [a for a in CHROMIUM_FLATPAKS if a in apps]
    return found


class Example(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = shots.serve_local()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.ff = browser_check.Firefox(False)
        cls.ff.s.call("session.subscribe", _limit=browser_check.LOAD_LIMIT, events=["network.beforeRequestSent"])

    @classmethod
    def tearDownClass(cls):
        cls.ff.close()
        cls.ff.s.close()
        cls.server.shutdown()
        cls.server.server_close()

    def requests(self):
        """The addresses this page asked for, in this tab."""
        return [e["params"]["request"]["url"] for e in self.ff.s.events
                if e.get("method") == "network.beforeRequestSent" and e["params"].get("context") == self.ff.ctx]

    def run_example(self, url, allowed_hosts):
        problems = []
        for look in ("enamel", "baseline"):
            self.ff.load(url)
            out = self.ff.run(BEHAVIOUR, {"look": look}, f"the example check ({look} look)")
            problems += [f"{look} look: {m}" for m in out["errors"]]
            problems += [f"{look} look: script error: {e}" for e in self.ff.errors()]
            for address in self.requests():
                host = urllib.parse.urlsplit(address).netloc
                if host not in allowed_hosts:
                    problems.append(f"{look} look: asked for {address}")
        return problems

    def test_the_example_works_with_the_repos_own_files(self):
        problems = self.run_example(self.base + shots.LOCAL, {urllib.parse.urlsplit(self.base).netloc})
        self.assertEqual(problems, [], "\n".join(problems))
        print("Example, with the repo's own files: no errors, nothing asked for from elsewhere; the arrow keys move "
              "and mark focus, the open picker keeps the keys, choosing and Escape return focus, the toast and the "
              "toggle work, in both looks")

    def test_the_example_works_loaded_from_the_cdn(self):
        problem = cdn_problem()
        if problem and problem[0]:
            print(f"NOT RUN: the example from the CDN needs a connection to {CDN_HOST}, and there is none ({problem[1]})")
            self.skipTest(f"no connection to {CDN_HOST}")
        self.assertIsNone(problem, f"the CDN does not serve the pinned version: {problem and problem[1]}")
        problems = self.run_example(self.base + "/examples/minimal.html",
                                    {urllib.parse.urlsplit(self.base).netloc, CDN_HOST})
        self.assertEqual(problems, [], "\n".join(problems))
        print(f"Example, from {CDN_HOST}: no errors, no request except to the CDN, and it works as above, in both looks")


class Screenshots(unittest.TestCase):
    def test_the_screenshots_of_the_looks_are_large_and_stay_in_the_page(self):
        """#60 feedback: the two screenshots were too small to see the difference between the looks."""
        server = shots.serve_local()
        ff = browser_check.Firefox(False)
        problems, drawn = [], {}
        try:
            url = f"http://127.0.0.1:{server.server_port}/docs/getting-started.html"
            for width, wide in SCREENSHOT_WIDTHS:
                ff.s.call("browsingContext.setViewport", _limit=browser_check.LOAD_LIMIT, context=ff.ctx,
                          viewport={"width": width, "height": 800})
                ff.load(url)
                out = ff.run(SCREENSHOTS, {"wide": "yes" if wide else None, "scale": str(READ_SCALE)},
                             f"measuring the screenshots at {width}px")
                problems += [f"at {width}px: {m}" for m in out["errors"]]
                problems += [f"at {width}px: script error: {e}" for e in ff.errors()]
                drawn[width] = out["drawn"]
        finally:
            ff.close()
            ff.s.close()
            server.shutdown()
            server.server_close()
        self.assertEqual(problems, [], "\n".join(problems))
        print("Screenshots of the looks: one above the other, never larger than their own size, inside the page; drawn "
              + ", ".join(f"{'/'.join(map(str, d))}px wide at {w}px" for w, d in drawn.items()))


class TestedIn(unittest.TestCase):
    def test_every_page_loads_here_and_the_guide_says_so(self):
        server = shots.serve_local()
        ff = browser_check.Firefox(False)
        problems, firefox = [], None
        try:
            base = f"http://127.0.0.1:{server.server_port}/"
            for page in [f"docs/{p}" for p in check_guide.PAGES] + [shots.LOCAL.lstrip("/")]:
                for look in ("enamel", "baseline"):
                    ff.load(base + page)
                    firefox = ff.run(LOAD_ONLY, {"look": look}, f"loading {page}")["firefox"]
                    problems += [f"{page} ({look} look): script error: {e}" for e in ff.errors()]
        finally:
            ff.close()
            ff.s.close()
            server.shutdown()
            server.server_close()
        self.assertEqual(problems, [], "\n".join(problems))
        part = guide_section("Tested in")
        self.assertIsNotNone(firefox, "could not read this Firefox's version")
        self.assertIn(f"**Firefox {firefox} ", part, f"this is Firefox {firefox}; the guide's Tested in says otherwise")
        chromium = installed_chromium()
        if chromium:
            self.fail(f"a Chromium browser is installed ({', '.join(chromium)}): try every page and the example in it "
                      "and say what was found in the guide's Tested in")
        self.assertRegex(part, r"\*\*Chromium browsers[^*]*\*\* untested")
        print(f"Tested in: all {len(check_guide.PAGES)} style guide pages and the example load in Firefox {firefox} with "
              "no errors, in both looks; no Chromium browser is installed, and the guide says both")


class Links(unittest.TestCase):
    def test_every_link_that_leaves_the_repo_opens(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        section = readme.split("## Use Enamel in a project", 1)[1].split("\n## ", 1)[0]
        text = gs.read_guide() + "\n" + section
        addresses = sorted(set(re.findall(r"\]\((https?://[^)\s]+)\)", text)) | set(re.findall(r"(?<![(\"])(https://[^\s)`\"<]+[\w/])", text)))
        addresses = [a for a in addresses if not a.startswith(gs.CDN)]   # the CDN lines: the example check loads them
        with open(os.path.join(ROOT, "docs", "getting-started.html"), encoding="utf-8") as f:
            page = f.read()
        repo_files = sorted(set(re.findall(r'href="' + re.escape(gs.REPO_FILES) + r'([^"#]+)', page)))
        for rel in repo_files:   # on GitHub once this branch is merged; here, in the repo
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)
        bad = []
        for address in addresses:
            try:
                with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "enamel-link-check"}),
                                            timeout=30) as r:
                    if r.status != 200:
                        bad.append(f"{address}: status {r.status}")
            except urllib.error.HTTPError as e:
                with e:
                    bad.append(f"{address}: {e.code}")
            except NO_CONNECTION as e:
                print(f"NOT RUN: the links that leave the repo need a connection, and there is none ({e})")
                self.skipTest("no connection")
        self.assertEqual(bad, [], "\n".join(bad))
        print(f"Links: {len(addresses)} addresses outside the repo open ({', '.join(addresses)}); the page's "
              f"{len(repo_files)} links to repo files on GitHub name files that exist; the Penpot link is the marked "
              "placeholder")


if __name__ == "__main__":
    unittest.main(verbosity=2)
