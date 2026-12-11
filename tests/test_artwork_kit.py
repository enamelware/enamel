# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Issue #44: the app artwork kit. Renders the invented example app with
tools/build_artwork.py (skipped, and saying so, if rsvg-convert isn't
installed) and checks:

  - each of the five PNGs has exactly Steam's size;
  - the logo and the icon have a transparent ground, and the other three are
    opaque everywhere;
  - the logo's wordmark and medium stay inside its safe area;
  - the hero's left half and bottom quarter hold only the ground (its colour,
    the faint speckle and the faint top light), and it has no text;
  - rendering twice gives identical files, and the committed example images
    are exactly what the script renders now;
  - every default colour is a token; a colour override and an app's own font
    file change the images; a font without its licence, an unknown field and
    a missing tool stop with a plain message, and nothing is installed;
  - the example is invented: no Kettle name or mark; the style guide page
    shows the five images, the safe areas, the inputs and the one command, and
    the Components page and the menu link to it;
  - VERSION is at least 0.15.0, with a "feature" changelog entry.

    scripts/test.sh unit tests.test_artwork_kit
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_artwork as ba  # noqa: E402
import enamel_tokens as en  # noqa: E402

EXAMPLE = os.path.join(ROOT, "docs", "artwork", "example")
INPUTS = os.path.join(EXAMPLE, "artwork.json")
HAS_RSVG = shutil.which("rsvg-convert") is not None


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def rgb(hex_colour):
    return en.hex_rgb(hex_colour)


def write_inputs(folder, **fields):
    """An inputs file in folder, using the example's motif, with fields added."""
    shutil.copy(os.path.join(EXAMPLE, "motif.svg"), folder)
    data = {"name": "LANTERN", "medium": "RADIO", "motif": "motif.svg"}
    data.update(fields)
    path = os.path.join(folder, "artwork.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


@unittest.skipUnless(HAS_RSVG, "rsvg-convert is not installed, so the kit can't render here")
class Rendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="enamel-artwork-test-")
        cls.done = ba.render(INPUTS, os.path.join(cls.tmp, "one"))
        cls.pixels = {}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def image(self, kind):
        if kind not in self.pixels:
            self.pixels[kind] = ba.read_png(self.done[kind][0])
        return self.pixels[kind]

    def test_sizes(self):
        self.assertEqual(set(self.done), {"capsule", "wide-capsule", "hero", "logo", "icon"})
        for kind, (path, _) in self.done.items():
            with self.subTest(kind=kind):
                self.assertEqual(ba.png_size(path), ba.SIZES[kind])
        self.assertEqual(ba.SIZES, {"capsule": (600, 900), "wide-capsule": (920, 430), "hero": (3840, 1240),
                                    "logo": (1280, 720), "icon": (256, 256)})

    def test_transparent_and_opaque_grounds(self):
        for kind in ("logo", "icon"):
            w, h, rows = self.image(kind)
            with self.subTest(kind=kind):
                for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 2)):
                    self.assertEqual(rows[y][4 * x + 3], 0, f"{kind} is not transparent at {x},{y}")
        w, h, rows = self.image("logo")
        self.assertGreater(sum(1 for row in rows for a in row[3::4] if a == 0), w * h // 2,
                           "the logo's ground is not transparent")
        for kind in ("capsule", "wide-capsule"):
            w, h, rows = self.image(kind)
            with self.subTest(kind=kind):
                self.assertTrue(all(a == 255 for row in rows for a in row[3::4]), f"{kind} has see-through pixels")

    def test_logo_inside_its_safe_area(self):
        w, h, rows = self.image("logo")
        left, top, right, bottom = ba.ink_box(rows)
        sl, st, sr, sb = ba.LOGO_SAFE
        self.assertGreaterEqual(left, sl * w)
        self.assertGreaterEqual(top, st * h)
        self.assertLessEqual(right, sr * w)
        self.assertLessEqual(bottom, sb * h)

    def test_hero_keeps_its_clear_areas_for_steam(self):
        w, h, rows = self.image("hero")
        ground = rgb(ba.token_colour(ba.DEFAULTS["ground"]))
        light, _ = ba.top_light()
        # The faintest marks allowed: the speckle at its strongest over the ground, plus the top light.
        cream = rgb(ba.token_colour(ba.DEFAULTS["wordmark"]))
        most = max(abs(c - g) for c, g in zip(cream, ground)) * max(o for _, _, o in ba.SPECKLE) + 255 * light + 2
        for name, (l, t, r, b) in ba.HERO_CLEAR:
            worst = 0
            for y in range(int(t * h), int(b * h)):
                row = rows[y]
                for x in range(int(l * w), int(r * w)):
                    worst = max(worst, max(abs(row[4 * x + i] - ground[i]) for i in range(3)))
            with self.subTest(area=name):
                self.assertLessEqual(worst, most, f"something stronger than the ground's speckle is in the {name}")
        self.assertEqual(set(self.done["hero"][1]), {"size", "plate"}, "the hero has text")

    def test_plate_and_text_dont_overlap(self):
        for kind in ("capsule", "wide-capsule"):
            g = self.done[kind][1]
            cx, cy, r = g["plate"]
            for key in ("name", "medium"):
                l, t, rr, b = g[key]
                nearest_x, nearest_y = min(max(cx, l), rr), min(max(cy, t), b)
                with self.subTest(kind=kind, text=key):
                    self.assertGreater((nearest_x - cx) ** 2 + (nearest_y - cy) ** 2, r ** 2)
                    self.assertGreaterEqual(l, 0)
                    self.assertLessEqual(rr, ba.SIZES[kind][0])

    def test_reruns_match_and_the_committed_images_are_current(self):
        again = ba.render(INPUTS, os.path.join(self.tmp, "two"))
        for kind in ba.SIZES:
            with open(self.done[kind][0], "rb") as a, open(again[kind][0], "rb") as b, \
                    open(os.path.join(EXAMPLE, f"{kind}.png"), "rb") as c:
                first, second, committed = a.read(), b.read(), c.read()
            with self.subTest(kind=kind):
                self.assertEqual(first, second, "two renders differ")
                self.assertEqual(first, committed, "docs/artwork/example is out of date: run build_styleguide.py")

    def test_colour_override(self):
        folder = tempfile.mkdtemp(dir=self.tmp)
        sage = "#B7CC94"
        done = ba.render(write_inputs(folder, colours={"rim": sage}), os.path.join(folder, "out"))
        w, h, rows = ba.read_png(done["icon"][0])
        cx, cy, r = ba.LAYOUT["icon"]["plate"]
        y = cy
        x = int(cx - r + r * 0.035)  # the middle of the rim, on the left
        self.assertEqual(tuple(rows[y][4 * x:4 * x + 3]), rgb(sage))

    def test_an_apps_own_font_is_used_without_installing_it(self):
        found = subprocess.run(["fc-match", "--format", "%{file}", "serif"], capture_output=True, text=True).stdout
        if not found or not os.path.isfile(found):
            self.skipTest("no font file to try")
        folder = tempfile.mkdtemp(dir=self.tmp)
        os.mkdir(os.path.join(folder, "fonts"))
        shutil.copy(found, os.path.join(folder, "fonts"))
        with open(os.path.join(folder, "fonts", "LICENCE.txt"), "w") as f:
            f.write("The font's licence.\n")
        path = write_inputs(folder, font="fonts/" + os.path.basename(found), licence="fonts/LICENCE.txt")
        before = os.environ.get("FONTCONFIG_FILE")
        done = ba.render(path, os.path.join(folder, "out"))
        self.assertEqual(os.environ.get("FONTCONFIG_FILE"), before, "the kit changed the font settings it runs in")
        with open(done["logo"][0], "rb") as a, open(self.done["logo"][0], "rb") as b:
            self.assertNotEqual(a.read(), b.read(), "the app's font made no difference")
        leftovers = [d for d in os.listdir(tempfile.gettempdir()) if d.startswith("enamel-artwork-")
                     and os.path.join(tempfile.gettempdir(), d) != self.tmp]
        self.assertEqual(leftovers, [], "the temporary font folder was left behind")


class Inputs(unittest.TestCase):
    def test_defaults_are_tokens(self):
        inputs = ba.load_inputs(INPUTS)
        groups = en.load()
        for key, token in ba.DEFAULTS.items():
            with self.subTest(colour=key):
                self.assertEqual(inputs["colours"][key], en.resolve(groups, f"var({token})").upper())
        self.assertEqual(ba.DEFAULTS, {"ground": "--en-surface-page", "wordmark": "--en-cream",
                                       "medium": "--en-text-soft", "rim": "--en-accent",
                                       "plate": "--en-surface-raised", "motif": "--en-cream"})

    def test_plain_messages(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "Font.ttf"), "wb") as f:
                f.write(b"not really a font")
            cases = [({"font": "Font.ttf"}, "licence"), ({"size": 3}, "unknown fields"),
                     ({"colours": {"rim": "coral"}}, "#EE8A72"), ({"colours": {"glow": "#FFFFFF"}}, "unknown colour"),
                     ({"motif": "nothing.svg"}, "not there"), ({"name": ""}, "'name' is needed")]
            for fields, words in cases:
                with self.subTest(fields=fields):
                    with self.assertRaises(ba.ArtworkError) as caught:
                        ba.load_inputs(write_inputs(folder, **fields))
                    self.assertIn(words, str(caught.exception))

    def test_a_missing_tool_stops_and_installs_nothing(self):
        with mock.patch.object(ba.shutil, "which", return_value=None):
            with self.assertRaises(ba.ArtworkError) as caught:
                ba.render(INPUTS, tempfile.mkdtemp())
        self.assertIn("rsvg-convert is not installed", str(caught.exception))
        self.assertIn("installs nothing", str(caught.exception))
        source = read("tools", "build_artwork.py")
        for pattern in (r"\bpip3? install\b", r"\bapt(?:-get)? install\b", r"\bpacman -S", r"\bflatpak install\b",
                        r"\bfc-cache\b", r"\.local/share/fonts"):
            self.assertNotRegex(source, pattern)


class Page(unittest.TestCase):
    def test_the_example_is_invented(self):
        inputs = json.loads(read("docs", "artwork", "example", "artwork.json"))
        self.assertEqual((inputs["name"], inputs["medium"]), ("LANTERN", "RADIO"))
        for rel in ("docs/artwork/example/artwork.json", "docs/artwork/example/motif.svg", "docs/artwork.html"):
            with self.subTest(rel=rel):
                self.assertNotRegex(read(rel).upper(), r"KETTLE|\bVIDEO\b|VALVE LOGO")

    def test_the_page(self):
        page = read("docs", "artwork.html")
        for kind in ba.SIZES:
            self.assertIn(f'<img src="artwork/example/{kind}.png" width="{ba.SIZES[kind][0]}" '
                          f'height="{ba.SIZES[kind][1]}"', page)
        self.assertEqual(page.count('class="site-safe"'), len(ba.HERO_CLEAR) + 1)
        self.assertIn("python3 tools/build_artwork.py path/to/artwork.json", page)
        self.assertIn('class="en-steps"', page)
        self.assertIn('<a href="artwork.html">App artwork page</a>', read("docs", "components.html"))
        for name in ("overview.html", "index.html", "components.html", "motion.html", "resize.html"):
            with self.subTest(page=name):
                self.assertIn('<a class="en-menu__item" href="artwork.html">App artwork</a>', read("docs", name))

    def test_design_md_and_release(self):
        design = read("DESIGN.md")
        self.assertIn("## App artwork", design)
        self.assertIn("the sizes of Steam's library artwork (600 by 900, 920 by 430, 3840 by 1240, 1280 by 720 "
                      "and 256 by 256)", design)
        # VERSION said 0.15.0 when this shipped; later versions keep the entry.
        self.assertGreaterEqual(tuple(map(int, read("VERSION").strip().split("."))), (0, 15, 0))
        log = read("CHANGELOG.md")
        entry = log.split("## 0.15.0, ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("(feature)", entry.splitlines()[0])
        self.assertIn("python3 tools/build_artwork.py path/to/artwork.json", entry)
        self.assertIn("**Renamed or removed: none.**", entry)


if __name__ == "__main__":
    unittest.main()
