# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The "How to read this guide" page, docs/how-to-read.html, and the Glossary
section of DESIGN.md, both made from one data file, docs/glossary.json (#56).

build_styleguide.py writes the page with page(); build_design_md.py writes the
DESIGN.md section with markdown(). The page has two parts: "Reading the
guide" (READING below), which says how the token tables, the component
sections, the motion demos and the switches work, and the glossary, its
groups in the file's order and the entries in each in alphabetical order.

The text of an entry, and of READING, is written with three small marks:
`code`, [[term]] (a link to another entry; [[term|other words]] shows other
words) and {placeholders} that read a value from Enamel instead of typing it
in, so an example can't go out of date (see the file's own "about"). Every
place an entry names is a page and one of its menu sections.

problems() lists everything wrong with the file, for tools/check_guide.py and
the unit tests: an entry with no meaning, example or place, a place or a
link that goes nowhere, a token or class that doesn't exist, a value typed
into an example, and a value format used in the token tables (a unit, a
colour format or a curve) that no entry explains. Standard library only.
"""
import html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enamel_tokens as en

ROOT = en.ROOT
DATA = os.path.join(ROOT, "docs", "glossary.json")
PAGE = "how-to-read.html"
TITLE = "How to read this guide"
VERSION = os.path.join(ROOT, "VERSION")
CHANGELOG = os.path.join(ROOT, "CHANGELOG.md")
COMPONENTS_CSS = os.path.join(ROOT, "components", "enamel-components.css")
# The browser's normal text size, at which 1rem is 16px.
NORMAL_PX = 16

MARK = re.compile(r"`([^`]+)`|\[\[([^\]|]+)(?:\|([^\]]+))?\]\]|\{([a-z]+)(?::([^}]+))?\}")
# A value typed into an example: a number with a unit, a hex colour or a version number.
TYPED = re.compile(r"(?<![\w-])\d*\.?\d+(?:px|rem|em|ms|s|vw|deg|%)(?!\w)|#[0-9A-Fa-f]{3,8}\b|\b\d+\.\d+\.\d+\b")

# How "Reading the guide" explains each part of the guide, with the same marks as an entry.
READING = [
    ("Token tables", [
        "The Token reference shows each of Enamel's {count:tokens} [[token|tokens]] as a card. At the top is a "
        "preview: a swatch of the colour, a bar as long as the size, a curve or a moving demo. Under it are the "
        "token's name, its value and a label saying where the value came from: [[steam baseline (a source "
        "label)|Steam baseline]] or [[enamel (a source label)|Enamel]].",
        "When a value points to another token, the card shows both, with an arrow to the value it ends up as. "
        "A size in [[rem]] also shows its pixels at the normal text size. Under Colour, a table gives the "
        "[[contrast ratio]] of each text colour on each surface. DESIGN.md lists the same tokens in tables with "
        "the same three columns: the name, the value and the source.",
    ]),
    ("Component sections", [
        "Each component on the Components page has its own section. It starts with what the component is for "
        "and how it moves. Then come its states side by side, each with a caption such as Default, Focused or "
        "Disabled, and for most components the same examples in both looks. Last is the HTML to copy: the same "
        "code the examples on the page are made of, with the [[attribute|attributes]] that set each state.",
        "The states are shown together to compare them, so several look focused at once. In an app, only one "
        "element has the [[focus]] at a time.",
    ]),
    ("Motion demos", [
        "The Motion page has a demo for each motion token. Press Replay under a demo to run it again. Other "
        "demos have buttons of their own, such as Move focus, or one that opens a [[picker]] or shows a "
        "[[toast]].",
        "The Motion switch at the bottom of the menu, Full or Reduced, shows the whole page in full motion or in "
        "[[reduced motion]]. Before a choice is made there, the guide follows the device's own setting. The "
        "Motion page's last section is always in reduced motion, to compare.",
    ]),
    ("The switches", [
        "Four switches at the bottom of the menu change the page being read; each new page starts again from "
        "the defaults. Each sets the same [[attribute]] an app would set on its own page.",
        "**Accent** chooses one of the named accents, {accents} ([[data-en-accent]]). **Look** shows Enamel's "
        "own look or the flat baseline look ([[data-en-look]]). **Motion** is Full or Reduced "
        "([[data-en-motion]]). **Lighter fallback** is Full or Lighter (the [[lighter fallback]]). Without "
        "scripts the switches are hidden, and the guide shows the default accent in the Enamel look and follows "
        "the device's motion setting.",
    ]),
]


def load(path=DATA):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def anchor(term):
    return "term-" + slug(term)


def sort_key(term):
    """Alphabetical, ignoring case and marks: "% (percent)" sorts as "percent"."""
    key = re.sub(r"[^a-z0-9]", "", term.lower().replace("%", "percent"))
    return key or term


def groups(data):
    """The groups in the file's order, each with its entries in alphabetical order."""
    return [{**g, "entries": sorted(g["entries"], key=lambda x: sort_key(x["term"]))} for g in data["groups"]]


def entries(data):
    return [x for g in data["groups"] for x in g["entries"]]


def changelog_labels(path=CHANGELOG):
    """[(version, [labels])] for each change log entry, newest first."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return [(v, [w.strip() for w in (labels or "").split(",") if w.strip()])
            for v, labels in re.findall(r"^## (\d+\.\d+\.\d+), [\d-]+(?: \(([^)]*)\))?", text, flags=re.M)]


class Context:
    """What the placeholders read: the tokens, the looks, the version and the change log."""

    def __init__(self):
        self.groups = en.load()
        self.tokens = {t["name"]: t for t in en.all_tokens(self.groups)}
        self.looks = en.looks()
        with open(VERSION, encoding="utf-8") as f:
            self.version = f.read().strip()
        self.changelog = changelog_labels()
        with open(COMPONENTS_CSS, encoding="utf-8") as f:
            self.classes = set(re.findall(r"\.(en-[a-z0-9_-]+)", f.read()))

    def token(self, name):
        if name not in self.tokens:
            raise ValueError(f"{name} is not a token")
        return self.tokens[name]

    def fill(self, kind, arg):
        """(text, is it code) for one placeholder."""
        if kind == "value":
            return self.token(arg)["value"], True
        if kind == "final":
            return en.resolve(self.groups, self.token(arg)["value"]), True
        if kind == "px":
            m = re.fullmatch(r"([\d.]+)rem", en.resolve(self.groups, self.token(arg)["value"]))
            if not m:
                raise ValueError(f"{arg} is not a size in rem")
            return f"{float(m.group(1)) * NORMAL_PX:g}px", False
        if kind == "label":
            return self.token(arg)["label"], False
        if kind == "contrast":
            fg, _, bg = (arg or "").partition(":")
            colour = lambda n: en.resolve(self.groups, self.token(n)["value"])
            return f"{en.contrast(colour(fg), colour(bg)):.2f}:1", False
        if kind == "count" and arg == "tokens":
            return str(len(self.tokens)), False
        if kind == "count" and arg == "baseline":
            return str(len(self.looks["baseline"])), False
        if kind == "accents":
            names = [a["name"].capitalize() + (" (the default)" if a["default"] else "") for a in en.accents(self.groups)]
            return (", ".join(names[:-1]) + " and " + names[-1]) if len(names) > 1 else names[0], False
        if kind == "version":
            return self.version, False
        if kind == "changelog":
            found = next((v for v, labels in self.changelog if arg in labels), None)
            if not found:
                raise ValueError(f"no change log entry is marked {arg}")
            return found, False
        raise ValueError(f"unknown placeholder {{{kind}{':' + arg if arg else ''}}}")


def terms(data):
    """{term, lower case: entry} for every entry."""
    return {x["term"].lower(): x for x in entries(data)}


def render(text, ctx, data, md=False):
    """An entry's text as HTML, or as Markdown with md=True."""
    known = terms(data)
    out, pos = [], 0
    for m in MARK.finditer(text):
        plain = text[pos:m.start()]
        out.append(plain if md else bold(html.escape(plain, quote=False)))
        code, ref, label, kind, arg = m.groups()
        if code is not None:
            out.append(f"`{code}`" if md else f"<code>{html.escape(code, quote=False)}</code>")
        elif ref is not None:
            shown = label or ref
            if ref.lower() not in known:
                raise ValueError(f"[[{ref}]] links to no entry")
            out.append(shown if md else f'<a class="site-term" href="#{anchor(known[ref.lower()]["term"])}">{html.escape(shown)}</a>')
        else:
            value, is_code = ctx.fill(kind, arg)
            if md:
                out.append(f"`{value}`" if is_code else value)
            else:
                out.append(f"<code>{html.escape(value, quote=False)}</code>" if is_code else html.escape(value))
        pos = m.end()
    tail = text[pos:]
    out.append(tail if md else bold(html.escape(tail, quote=False)))
    return "".join(out)


def bold(escaped):
    """**words** as <b>, in text already escaped."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)


def places(menu_pages):
    """{href: label} for every page and menu section the guide has."""
    out = {}
    for href, title, sections in menu_pages:
        if href == PAGE:
            continue
        out[href] = title
        for sid, name in sections:
            out[f"{href}#{sid}"] = f"{title}, {name}"
    return out


# ---- Value formats in the token tables --------------------------------------

COLOUR_FUNCTIONS = {"rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch", "oklab", "oklch", "color", "color-mix"}
CURVE_FUNCTIONS = {"cubic-bezier", "steps", "linear"}
SIZE_FUNCTIONS = {"clamp", "min", "max", "calc", "linear-gradient", "radial-gradient", "conic-gradient"}
CURVE_WORDS = re.compile(r"(?<![\w-])(ease-in-out|ease-in|ease-out|ease|linear|step-start|step-end)(?![\w(-])")
COLOUR_WORDS = re.compile(r"(?<![\w-])(transparent|currentcolor)(?![\w-])", re.I)


def formats_in(value):
    """The value formats one token value uses: its units, colour formats, curves and growing sizes."""
    v = re.sub(r'url\("[^"]*"\)', "", value)   # an image (the speckle): its insides are not a value format
    v = re.sub(r"var\(--[\w-]+\)", "", v)
    found = set(re.findall(r"(?<![\w#.-])-?\d*\.?\d+([a-z]+|%)", v, flags=re.I))
    for h in re.findall(r"#([0-9A-Fa-f]{3,8})\b", v):
        found.add({3: "#RGB", 4: "#RGBA", 6: "#RRGGBB", 8: "#RRGGBBAA"}.get(len(h), "#" + "X" * len(h)))
    for fn in re.findall(r"([a-z-]+)\(", v):
        if fn in COLOUR_FUNCTIONS | CURVE_FUNCTIONS | SIZE_FUNCTIONS:
            found.add(fn)
    found |= set(CURVE_WORDS.findall(v)) | {w.lower() for w in COLOUR_WORDS.findall(v)}
    return found


def used_formats(ctx):
    """{format: a token that uses it} over every value in the token tables, the baseline look's included."""
    values = [(t["name"], t["value"]) for t in ctx.tokens.values()] + list(ctx.looks["baseline"].items())
    out = {}
    for name, value in values:
        for f in formats_in(value):
            out.setdefault(f, name)
    return out


# ---- Checks --------------------------------------------------------------------

def problems(data, menu_pages, ctx=None):
    """Everything wrong with the glossary, as plain sentences."""
    ctx = ctx or Context()
    out, known = [], places(menu_pages)
    seen = {}
    texts = [(f"Reading the guide, {head}", p) for head, paras in READING for p in paras]
    for x in entries(data):
        term = x.get("term", "").strip()
        name = f"glossary entry {term!r}"
        if not term:
            out.append("a glossary entry has no term")
            continue
        if anchor(term) in seen:
            out.append(f"{name}: has the same link as {seen[anchor(term)]!r}")
        seen[anchor(term)] = term
        for field in ("meaning", "example"):
            if not str(x.get(field, "")).strip():
                out.append(f"{name}: has no {field}")
        if not x.get("where"):
            out.append(f"{name}: says nowhere where it appears in the guide")
        for place in x.get("where", []):
            if place not in known:
                out.append(f"{name}: names {place}, which is no page or menu section of the guide")
        texts += [(f"{name}, {field}", x.get(field, "")) for field in ("meaning", "example")]
        typed = TYPED.findall(MARK.sub(lambda m: "" if m.group(4) else m.group(0), x.get("example", "")))
        if typed:
            out.append(f"{name}: its example types in {typed[0]!r}; read it from the tokens with a placeholder")
    for where, text in texts:
        try:
            render(text, ctx, data)
        except ValueError as err:
            out.append(f"{where}: {err}")
        for code in re.findall(r"`([^`]+)`", text):
            for tok in re.findall(r"--en-[a-z0-9-]*[a-z0-9]", code):
                if tok not in ctx.tokens:
                    out.append(f"{where}: names {tok}, which is not a token")
            for cls in re.findall(r"(?<![\w-])\.(en-[a-z0-9_-]+)", code) + re.findall(r'class="([^"]+)"', code):
                for c in cls.split():
                    if c not in ctx.classes:
                        out.append(f"{where}: names the class {c}, which is not in the components")
    covered = {f for x in entries(data) for f in x.get("formats", [])}
    for f, token in sorted(used_formats(ctx).items()):
        if f not in covered:
            out.append(f"the token tables use the value format {f!r} (in {token}), which no glossary entry explains")
    return out


# ---- The page and the DESIGN.md section ------------------------------------------

MENU_SECTIONS = [("reading", "Reading the guide")] + [(g["id"], g["name"]) for g in load()["groups"]]

STYLE = """
html { background: var(--en-surface-page); }
body { margin: 0; background: var(--en-surface-page); color: var(--en-text);
  font-family: var(--en-font); font-size: var(--en-text-body); line-height: var(--en-line-height); }
.site-main code { overflow-wrap: anywhere; }
.site-main h3 { margin: var(--en-space-inset) 0 var(--en-space-tight); color: var(--en-text-strong);
  font-size: var(--en-text-body); }
.site-main section > h3:first-child { margin-top: var(--en-space-gutter); font-size: var(--en-text-caps);
  letter-spacing: var(--en-caps-tracking); text-transform: uppercase; color: var(--en-text-muted); }
.site-glossary { display: grid; gap: var(--en-space-gap); margin: 0; }
.site-entry { min-width: 0; padding: var(--en-space-inset); border-radius: var(--en-radius);
  background: var(--en-surface-raised); }
.site-entry dt { color: var(--en-text-strong); font-weight: 700; overflow-wrap: anywhere; }
.site-entry dd { margin: var(--en-space-tight) 0 0; color: var(--en-text-soft); }
.site-entry .site-entry__more { font-size: var(--en-text-small); }
.site-entry__name { color: var(--en-text-muted); }
"""


def where_html(x, menu_pages):
    known = places(menu_pages)
    return ", ".join(f'<a href="{html.escape(p)}">{html.escape(known[p])}</a>' for p in x["where"])


def where_md(x, menu_pages):
    known = places(menu_pages)
    return ", ".join(f"[{known[p]}](docs/{p})" for p in x["where"])


def body(data, menu_pages, ctx):
    out = [f"<h1>{html.escape(TITLE)}</h1>",
           "<p>The style guide uses some words and ways of writing values that need explaining. The first part says "
           "how its pages work. The glossary says what each term means, with an example from Enamel and where it "
           "appears in the guide. The values in the examples are read from the tokens, so they are always "
           "Enamel's current ones.</p>",
           '<section id="reading">', "<h2>Reading the guide</h2>"]
    for head, paras in READING:
        out.append(f"<h3>{html.escape(head)}</h3>")
        out += [f"<p>{render(p, ctx, data)}</p>" for p in paras]
    out.append("</section>")
    count = len(entries(data))
    out += ['<h2 id="glossary">Glossary</h2>',
            f"<p>{count} terms in {len(data['groups'])} groups, each in alphabetical order. The same glossary is in "
            "DESIGN.md.</p>"]
    for g in groups(data):
        out += [f'<section id="{html.escape(g["id"])}">', f"<h3>{html.escape(g['name'])}</h3>", '<dl class="site-glossary">']
        for x in g["entries"]:
            out.append(f'<div class="site-entry" id="{anchor(x["term"])}"><dt>{html.escape(x["term"])}</dt>'
                       f'<dd>{render(x["meaning"], ctx, data)}</dd>'
                       f'<dd class="site-entry__more"><span class="site-entry__name">Example:</span> '
                       f'{render(x["example"], ctx, data)}</dd>'
                       f'<dd class="site-entry__more"><span class="site-entry__name">In the guide:</span> '
                       f'{where_html(x, menu_pages)}</dd></div>')
        out += ["</dl>", "</section>"]
    return "\n".join(out)


def page(menu_block, menu_pages, data=None, ctx=None):
    data, ctx = data or load(), ctx or Context()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Enamel: how to read this guide</title>
<link rel="stylesheet" href="../tokens/enamel.css">
<link rel="stylesheet" href="../components/enamel-components.css">
<link rel="stylesheet" href="site.css">
<style>{STYLE}</style>
</head>
<body>
<!-- Generated by tools/build_styleguide.py from docs/glossary.json and tools/glossary_page.py. Do not edit by hand. -->
{menu_block}
<main class="site-main">
{body(data, menu_pages, ctx)}
</main>
<footer class="site-footer">Enamel is not affiliated with Valve. Steam and Steam Deck are trademarks of Valve Corporation.</footer>
</body>
</html>
"""


def markdown(menu_pages, data=None, ctx=None):
    """The Glossary section of DESIGN.md, between its markers."""
    data, ctx = data or load(), ctx or Context()
    out = ["_Generated, do not edit by hand. Change `docs/glossary.json`, then run `python3 tools/build_design_md.py`._",
           "",
           f"The same glossary is the style guide's \"{TITLE}\" page. {len(entries(data))} terms in "
           f"{len(data['groups'])} groups, each in alphabetical order; the values in the examples are read from the "
           "tokens."]
    for g in groups(data):
        out += ["", f"### {g['name']}", ""]
        for x in g["entries"]:
            out.append(f"- **{x['term']}**: {render(x['meaning'], ctx, data, md=True)} "
                       f"_Example:_ {render(x['example'], ctx, data, md=True)} "
                       f"_In the guide:_ {where_md(x, menu_pages)}.")
    return "\n".join(out)
