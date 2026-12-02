# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The app artwork kit: an app's Steam library artwork, in Enamel's look.

    python3 tools/build_artwork.py path/to/artwork.json

reads one app's inputs file and writes five PNGs into the folder the file
names: capsule.png (600 by 900), wide-capsule.png (920 by 430), hero.png
(3840 by 1240), logo.png (1280 by 720, transparent) and icon.png (256 by 256,
the plate alone on a transparent ground, also the app-menu icon). Steam sets
these sizes, so they are an exception to the rule that sizes are multiples
of 4.

The inputs file (JSON), every path relative to the file itself:
  name        the first line of the wordmark, for example "LANTERN" (needed)
  medium      the second line, for example "RADIO" (needed)
  motif       an SVG file: the symbol on the enamel plate (needed). Shapes
              without a fill of their own take the motif colour.
  font        the wordmark's font file (optional; without it, the system font)
  licence     the font's licence file (needed when there is a font)
  colours     optional overrides: ground, wordmark, medium, rim, plate, motif
  output      the folder to write into (optional; the inputs file's folder)
  seed        a number for the speckle (optional; worked out from the name)

Every default colour comes from tokens/enamel.css. The speckle is random but
seeded, so the same inputs give the same files. It uses only what is already
installed: rsvg-convert draws the images, and fc-scan reads a font's name. A
font file is used from a temporary folder through a temporary font
configuration, so nothing is installed. If a tool is missing it says so and
stops. Standard library only.
"""
import hashlib, json, os, random, re, shutil, struct, subprocess, sys, tempfile, zlib
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enamel_tokens as en  # noqa: E402

SIZES = {"capsule": (600, 900), "wide-capsule": (920, 430), "hero": (3840, 1240), "logo": (1280, 720),
         "icon": (256, 256)}
TRANSPARENT = {"logo", "icon"}

# Where Steam lays its own logo over the hero, kept clear of everything but the
# ground: the left half and the bottom quarter. And the logo's safe area, the
# middle four fifths, which its wordmark and medium stay inside. Fractions of
# the image: (left, top, right, bottom).
HERO_CLEAR = [("left half", (0, 0, 0.5, 1)), ("bottom quarter", (0, 0.75, 1, 1))]
LOGO_SAFE = (0.1, 0.1, 0.9, 0.9)

DEFAULTS = {"ground": "--en-surface-page", "wordmark": "--en-cream", "medium": "--en-text-soft",
            "rim": "--en-accent", "plate": "--en-surface-raised", "motif": "--en-cream"}

# The plate (centre x, centre y, radius) and the two text boxes (centre x,
# centre y, widest, tallest) in each image, in its own pixels.
LAYOUT = {
    "capsule": {"plate": (300, 340, 170), "name": (300, 640, 500, 110), "medium": (300, 740, 380, 40)},
    "wide-capsule": {"plate": (200, 215, 140), "name": (640, 190, 440, 100), "medium": (640, 275, 340, 36)},
    "hero": {"plate": (3480, 360, 480)},
    "logo": {"name": (640, 300, 940, 230), "medium": (640, 500, 720, 80)},
    "icon": {"plate": (128, 128, 110)},
}
NAME_SPACING = 0.04    # letter spacing of the wordmark, in em
MEDIUM_SPACING = 0.32  # the medium's wide letter spacing, in em
MEASURE_SIZE = 100     # the font size text is measured at, before it is fitted to its box
# Speckle flecks per million pixels: (width, how many, opacity), like the page speckle.
SPECKLE = [(1, 170, 0.06), (1.5, 110, 0.08), (2.5, 35, 0.1)]


class ArtworkError(Exception):
    pass


# ---- Reading PNGs (for measuring text and for the checks) -----------------

def read_png(path):
    """(width, height, rows): rows of RGBA bytes, from an 8-bit RGBA or RGB PNG."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ArtworkError(f"{path}: not a PNG")
    pos, idat, width = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6) or interlace:
                raise ArtworkError(f"{path}: only 8-bit RGB or RGBA PNGs are read")
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + length
    bpp = 4 if ctype == 6 else 3
    raw = zlib.decompress(b"".join(idat))
    stride = width * bpp
    rows, prev = [], bytearray(stride)
    for y in range(height):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif f == 3:
            for i in range(stride):
                line[i] = (line[i] + ((line[i - bpp] if i >= bpp else 0) + prev[i]) // 2) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line) if bpp == 4 else bytes(
            b for i in range(0, stride, 3) for b in (*line[i:i + 3], 255)))
        prev = line
    return width, height, rows


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(26)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ArtworkError(f"{path}: not a PNG")
    return struct.unpack(">II", head[16:24])


def ink_box(rows):
    """The smallest box (left, top, right, bottom) holding every pixel that isn't fully transparent."""
    top = left = None
    right = bottom = -1
    for y, row in enumerate(rows):
        alphas = row[3::4]
        if any(alphas):
            xs = [x for x, a in enumerate(alphas) if a]
            top = y if top is None else top
            bottom = y
            left = xs[0] if left is None else min(left, xs[0])
            right = max(right, xs[-1])
    if top is None:
        raise ArtworkError("the text drew nothing: is the font missing a letter?")
    return left, top, right + 1, bottom + 1


# ---- Inputs ----------------------------------------------------------------

def tool(name):
    path = shutil.which(name)
    if not path:
        raise ArtworkError(f"{name} is not installed, and the kit installs nothing. Ask for it in the issue.")
    return path


def token_colour(name):
    value = en.resolve(en.load(), f"var({name})")
    en.hex_rgb(value)  # a plain colour, or it stops here
    return value.upper()


def load_inputs(path):
    """The inputs file, checked, with paths made absolute and defaults filled in."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    base = os.path.dirname(os.path.abspath(path))
    unknown = set(raw) - {"name", "medium", "motif", "font", "licence", "colours", "output", "seed"}
    if unknown:
        raise ArtworkError(f"{path}: unknown fields {sorted(unknown)}")
    for field in ("name", "medium", "motif"):
        if not isinstance(raw.get(field), str) or not raw[field].strip():
            raise ArtworkError(f"{path}: '{field}' is needed")
    out = {"name": raw["name"].strip(), "medium": raw["medium"].strip(),
           "motif": os.path.join(base, raw["motif"]),
           "output": os.path.join(base, raw.get("output", ".")),
           "font": None, "family": None}
    if not os.path.isfile(out["motif"]):
        raise ArtworkError(f"{path}: the motif {raw['motif']} is not there")
    if raw.get("font"):
        out["font"] = os.path.join(base, raw["font"])
        if not os.path.isfile(out["font"]):
            raise ArtworkError(f"{path}: the font {raw['font']} is not there")
        if not raw.get("licence") or not os.path.isfile(os.path.join(base, raw["licence"])):
            raise ArtworkError(f"{path}: a font needs its licence file, named as 'licence'")
    colours = {k: token_colour(v) for k, v in DEFAULTS.items()}
    for key, value in (raw.get("colours") or {}).items():
        if key not in DEFAULTS:
            raise ArtworkError(f"{path}: unknown colour '{key}'; the colours are {sorted(DEFAULTS)}")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(value)):
            raise ArtworkError(f"{path}: the colour '{key}' must be written like #EE8A72")
        colours[key] = value.upper()
    out["colours"] = colours
    seed = raw.get("seed")
    out["seed"] = int(seed) if seed is not None else int(
        hashlib.sha1(f"{out['name']}\n{out['medium']}".encode()).hexdigest()[:8], 16)
    return out


def motif_markup(path):
    """(viewBox, inner markup) of the motif SVG."""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.parse(path).getroot()
    if not root.tag.endswith("svg"):
        raise ArtworkError(f"{path}: not an SVG")
    box = root.get("viewBox") or f"0 0 {root.get('width', '100').rstrip('px')} {root.get('height', '100').rstrip('px')}"
    inner = "".join(ET.tostring(child, encoding="unicode") for child in root)
    return box, inner


# ---- Drawing -----------------------------------------------------------------

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def satin_shadow():
    """(dy, blur, opacity) of --en-satin-shadow, the soft short shadow, at its own size."""
    v = en.resolve(en.load(), "var(--en-satin-shadow)")
    m = re.fullmatch(r"0 (\d+)px (\d+)px rgba\(0, 0, 0, ([\d.]+)\)", v)
    if not m:
        raise ArtworkError(f"--en-satin-shadow is {v}, which the kit can't read")
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def top_light():
    """The top light's (strongest opacity, how far down it fades, as a fraction), from --en-satin-light."""
    v = en.resolve(en.load(), "var(--en-satin-light)")
    m = re.fullmatch(r"linear-gradient\(180deg, rgba\(255, 255, 255, ([\d.]+)\) 0%, rgba\(255, 255, 255, 0\) (\d+)%\)", v)
    if not m:
        raise ArtworkError(f"--en-satin-light is {v}, which the kit can't read")
    return float(m.group(1)), int(m.group(2)) / 100


class Renderer:
    """Draws SVGs to PNGs with rsvg-convert, using the app's font if it has one."""

    def __init__(self, inputs):
        self.rsvg = tool("rsvg-convert")
        self.dir = tempfile.mkdtemp(prefix="enamel-artwork-")
        self.env = dict(os.environ)
        if inputs["font"]:
            fonts = os.path.join(self.dir, "fonts")
            os.mkdir(fonts)
            shutil.copy(inputs["font"], fonts)
            conf = os.path.join(self.dir, "fonts.conf")
            with open(conf, "w", encoding="utf-8") as f:
                f.write(f'<?xml version="1.0"?><fontconfig><dir>{esc(fonts)}</dir>'
                        f'<cachedir>{esc(os.path.join(self.dir, "cache"))}</cachedir></fontconfig>')
            self.env["FONTCONFIG_FILE"] = conf
            scan = subprocess.run([tool("fc-scan"), "--format", "%{family[0]}", inputs["font"]],
                                  capture_output=True, text=True)
            family = scan.stdout.strip()
            if scan.returncode or not family:
                raise ArtworkError(f"{inputs['font']}: fc-scan found no font in it")
            self.family, self.weight = family, "normal"
        else:
            self.family, self.weight = en.resolve(en.load(), "var(--en-font)"), "bold"
        self.count = 0

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def png(self, svg, out):
        src = os.path.join(self.dir, f"{self.count}.svg")
        self.count += 1
        with open(src, "w", encoding="utf-8") as f:
            f.write(svg)
        r = subprocess.run([self.rsvg, "--format", "png", "-o", out, src], env=self.env, capture_output=True, text=True)
        if r.returncode:
            raise ArtworkError(f"rsvg-convert failed: {r.stderr.strip()}")

    def text(self, words, size, spacing, colour, x, y):
        return (f'<text x="{x:.2f}" y="{y:.2f}" font-family="{esc(self.family)}" font-weight="{self.weight}" '
                f'font-size="{size:.2f}" letter-spacing="{spacing * size:.2f}" fill="{colour}">{esc(words)}</text>')

    def measure(self, words, spacing):
        """The ink box of the words at MEASURE_SIZE, with the pen at (0, 0)."""
        pad = MEASURE_SIZE
        w, h = int(len(words) * MEASURE_SIZE * (1 + spacing) * 1.2 + 2 * pad), 3 * MEASURE_SIZE
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
               + self.text(words, MEASURE_SIZE, spacing, "#000000", pad, 2 * MEASURE_SIZE) + "</svg>")
        out = os.path.join(self.dir, "measure.png")
        self.png(svg, out)
        left, top, right, bottom = ink_box(read_png(out)[2])
        return left - pad, top - 2 * MEASURE_SIZE, right - pad, bottom - 2 * MEASURE_SIZE

    def fitted(self, words, spacing, colour, box, measured):
        """The words as large as they fit in box (centre x, centre y, widest, tallest), centred on their ink."""
        cx, cy, wide, tall = box
        left, top, right, bottom = measured
        scale = min(wide / (right - left), tall / (bottom - top))
        size = MEASURE_SIZE * scale
        x = cx - (left + right) / 2 * scale
        y = cy - (top + bottom) / 2 * scale
        ink = (cx - (right - left) * scale / 2, cy - (bottom - top) * scale / 2,
               cx + (right - left) * scale / 2, cy + (bottom - top) * scale / 2)
        return self.text(words, size, spacing, colour, x, y), ink


def speckle(rng, width, height, colour):
    """Very faint random flecks over the whole image: never a grid."""
    million = width * height / 1e6
    groups = []
    for size, per_million, opacity in SPECKLE:
        dots = "".join(f"M{rng.uniform(0, width):.1f} {rng.uniform(0, height):.1f}h0"
                       for _ in range(round(per_million * million)))
        groups.append(f'<path stroke-width="{size:g}" stroke-opacity="{opacity:g}" d="{dots}"/>')
    return f'<g fill="none" stroke="{colour}" stroke-linecap="round">{"".join(groups)}</g>'


def plate(plate_box, colours, motif, uid):
    """The enamel plate: a coral rim, the plate colour, a soft short shadow and
    the motif. Satin, never gloss: only the faint top light of the ground."""
    cx, cy, r = plate_box
    dy, blur, opacity = satin_shadow()
    k = r / 100  # the shadow is the token's at a plate 200px across, scaled with the plate
    light, reach = top_light()
    rim = r * 0.07
    box, inner = motif
    side = r * 1.05
    return (f'<defs><filter id="shadow{uid}" x="-30%" y="-30%" width="160%" height="160%">'
            f'<feDropShadow dx="0" dy="{dy * k:.2f}" stdDeviation="{blur * k / 2:.2f}" flood-color="#000000" '
            f'flood-opacity="{opacity:g}"/></filter>'
            f'<linearGradient id="satin{uid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="{light:g}"/>'
            f'<stop offset="{reach:g}" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - rim / 2:.2f}" fill="{colours["plate"]}" stroke="{colours["rim"]}" '
            f'stroke-width="{rim:.2f}" filter="url(#shadow{uid})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - rim:.2f}" fill="url(#satin{uid})"/>'
            f'<svg x="{cx - side / 2:.2f}" y="{cy - side / 2:.2f}" width="{side:.2f}" height="{side:.2f}" '
            f'viewBox="{esc(box)}" fill="{colours["motif"]}" color="{colours["motif"]}" overflow="visible">{inner}</svg>')


def ground(width, height, colours, seed):
    light, reach = top_light()
    rng = random.Random(seed * 7919 + width * 31 + height)
    return (f'<defs><linearGradient id="top" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="{light:g}"/>'
            f'<stop offset="{reach:g}" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>'
            f'<rect width="{width}" height="{height}" fill="{colours["ground"]}"/>'
            + speckle(rng, width, height, colours["wordmark"])
            + f'<rect width="{width}" height="{height}" fill="url(#top)"/>')


def compose(kind, inputs, renderer, measured, motif):
    """(svg, geometry) for one image. geometry names the plate circle and the
    ink boxes of the text, for the checks."""
    width, height = SIZES[kind]
    lay, colours = LAYOUT[kind], inputs["colours"]
    parts, geometry = [], {"size": (width, height)}
    if kind not in TRANSPARENT:
        parts.append(ground(width, height, colours, inputs["seed"]))
    if "plate" in lay:
        parts.append(plate(lay["plate"], colours, motif, kind))
        geometry["plate"] = lay["plate"]
    for key, spacing, colour in (("name", NAME_SPACING, colours["wordmark"]),
                                 ("medium", MEDIUM_SPACING, colours["medium"])):
        if key in lay:
            markup, ink = renderer.fitted(inputs[key], spacing, colour, lay[key], measured[key])
            parts.append(markup)
            geometry[key] = ink
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}">' + "".join(parts) + "</svg>")
    return svg, geometry


def render(inputs_path, out_dir=None):
    """Write the five PNGs for one app. Returns {kind: (path, geometry)}."""
    inputs = load_inputs(inputs_path)
    out_dir = out_dir or inputs["output"]
    os.makedirs(out_dir, exist_ok=True)
    renderer = Renderer(inputs)
    try:
        measured = {"name": renderer.measure(inputs["name"], NAME_SPACING),
                    "medium": renderer.measure(inputs["medium"], MEDIUM_SPACING)}
        motif = motif_markup(inputs["motif"])
        done = {}
        for kind in SIZES:
            svg, geometry = compose(kind, inputs, renderer, measured, motif)
            path = os.path.join(out_dir, f"{kind}.png")
            renderer.png(svg, path)
            if png_size(path) != SIZES[kind]:
                raise ArtworkError(f"{kind}.png came out {png_size(path)}, not {SIZES[kind]}")
            done[kind] = (path, geometry)
        return done
    finally:
        renderer.close()


def main(argv):
    if len(argv) != 1 or argv[0].startswith("-"):
        print("usage: python3 tools/build_artwork.py path/to/artwork.json", file=sys.stderr)
        return 2
    try:
        done = render(argv[0])
    except (ArtworkError, OSError, ValueError, ET.ParseError, en.TokenError) as err:
        print(f"build_artwork: {err}", file=sys.stderr)
        return 1
    for kind, (path, _) in done.items():
        w, h = SIZES[kind]
        print(f"{os.path.relpath(path)}  {w} by {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
