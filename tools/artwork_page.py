# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The App artwork page, docs/artwork.html, written by build_styleguide.py.

It shows the five images tools/build_artwork.py renders for the invented
example app in docs/artwork/example/, draws the safe areas over the hero and
the logo from the same numbers the script keeps clear, and lists the steps
for an app. Standard library only.
"""
import json, os

import build_artwork as ba
import components_page as cp
from page_frame import e, frame

EXAMPLE = "artwork/example"  # relative to docs/
EXAMPLE_INPUTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", EXAMPLE,
                              "artwork.json")
COMMAND = "python3 tools/build_artwork.py path/to/artwork.json"
MENU_SECTIONS = [("images", "The five images"), ("inputs", "What an app provides"), ("steps", "Steps for an app")]

CAPTIONS = {
    "capsule": "Capsule, 600 by 900: the plate above, the wordmark and medium centred below.",
    "wide-capsule": "Wide capsule, 920 by 430: the plate on the left, the wordmark and medium on the right.",
    "hero": "Hero, 3840 by 1240: no text, a large plate cropped off the right edge. The outlined areas, the left half "
            "and the bottom quarter, stay clear, because Steam lays the app's logo over them.",
    "logo": "Logo, 1280 by 720, on a transparent ground: the wordmark and medium only, inside the outlined safe area.",
    "icon": "Icon, 256 by 256: the plate alone, on a transparent ground. Also the app-menu icon.",
}
ALT = {"capsule": "Capsule artwork", "wide-capsule": "Wide capsule artwork", "hero": "Hero artwork",
       "logo": "Logo artwork", "icon": "Icon artwork"}


def area(name, box):
    left, top, right, bottom = box
    style = (f"left: {left * 100:g}%; top: {top * 100:g}%; width: {(right - left) * 100:g}%; "
             f"height: {(bottom - top) * 100:g}%")
    return f'<span class="site-safe" style="{style}"><span class="site-safe__name">{e(name)}</span></span>'


def figure(kind):
    width, height = ba.SIZES[kind]
    areas = ""
    if kind == "hero":
        areas = "".join(area(f"Clear: {name}", box) for name, box in ba.HERO_CLEAR)
    elif kind == "logo":
        areas = area("Safe area", ba.LOGO_SAFE)
    look = " site-art--" + kind
    return (f'<figure class="site-art{look}"><div class="site-art__frame">'
            f'<img src="{EXAMPLE}/{kind}.png" width="{width}" height="{height}" alt="{e(ALT[kind])} for the example '
            f'app" loading="lazy">{areas}</div><figcaption>{e(CAPTIONS[kind])}</figcaption></figure>')


def page(menu_block):
    with open(EXAMPLE_INPUTS, encoding="utf-8") as f:
        example = f.read().strip()
    name = json.loads(example)
    full = json.dumps({"name": "LANTERN", "medium": "RADIO", "motif": "motif.svg", "font": "fonts/Wordmark.ttf",
                       "licence": "fonts/LICENCE.txt", "colours": {"rim": "#B7CC94"}, "output": "artwork"}, indent=2)
    figures = "\n".join(figure(k) for k in ba.SIZES)
    steps = cp.steps(
        "Draw the app's motif as one SVG, a plain symbol with no fill of its own, and keep it in the app's repo.",
        "Write the app's inputs file next to it, with its name, its medium and the motif, and its wordmark font "
        "and that font's licence if it has one.",
        f"From an Enamel folder, run {COMMAND}, naming the app's inputs file.",
        "Check the five images in the folder it names, then add them to the app's Steam library artwork.")
    main = f"""<h1>App artwork</h1>
<p>Every Enamelware app needs a set of library artwork for Steam. The app artwork kit renders the whole set from a
few inputs the app keeps, in Enamel's dark look: a faintly speckled ground with a faint light from the top, the
wordmark in cream with its medium in a lighter grey, and the app's motif on an enamel plate with a coral rim. Every
colour comes from Enamel's tokens unless the app overrides it.</p>
<p class="site-note">The images below belong to an invented example app, {e(name["name"].capitalize())}
{e(name["medium"].capitalize())}, with a plain diamond as its motif and the system font. An app's own name,
wordmark, font and motif are the app's: they stay in its repo and never ship in Enamel. Steam sets these image
sizes, so they are an exception to the rule that every size is a multiple of 4.</p>

<section id="images">
<h2>The five images</h2>
<div class="site-arts">
{figures}
</div>
</section>

<section id="inputs">
<h2>What an app provides</h2>
<p>One small inputs file, for example <code>artwork.json</code>, in the app's own repo. Paths in it are relative to
the file.</p>
<ul>
<li><code>name</code> and <code>medium</code>: the two lines of the wordmark.</li>
<li><code>motif</code>: an SVG with the symbol for the plate. Shapes without a fill of their own take the motif
colour, cream.</li>
<li><code>font</code> and <code>licence</code> (optional): the wordmark's font file and its licence. The font is used
from where the app keeps it and never installed. Without one, the system font is used.</li>
<li><code>colours</code> (optional): any of <code>ground</code>, <code>wordmark</code>, <code>medium</code>,
<code>rim</code>, <code>plate</code> and <code>motif</code>, written like <code>#EE8A72</code>. Anything left out
is Enamel's token.</li>
<li><code>output</code> (optional): the folder for the five images, next to the inputs file unless it says
otherwise.</li>
<li><code>seed</code> (optional): a number that picks a different speckle. The same inputs always give the same
images.</li>
</ul>
<p>The example app's inputs file:</p>
<pre class="site-code"><code>{e(example)}</code></pre>
<p>An inputs file with every field:</p>
<pre class="site-code"><code>{e(full)}</code></pre>
</section>

<section id="steps">
<h2>Steps for an app</h2>
{steps}
<p>The one command, run from an Enamel folder:</p>
<pre class="site-code"><code>{e(COMMAND)}</code></pre>
<p class="site-note">It uses only what is already installed: rsvg-convert draws the images and fc-scan reads a font's
name. If one is missing it says so and stops; it never installs anything.</p>
</section>"""
    return frame("Enamel app artwork", "tools/artwork_page.py", menu_block, main)
