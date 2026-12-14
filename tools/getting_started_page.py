# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""The Getting started page, docs/getting-started.html, written by
build_styleguide.py from the guide docs/getting-started.md (#60).

The guide is written in a small part of Markdown, and this turns it into the
page: a # title, ## sections (each one in the menu, its id made from its
heading), ### headings, paragraphs, lists ("- " and "1. ", with indented
lines and code blocks belonging to the item above), fenced code blocks,
`code`, **bold**, [links](address) and paragraphs made only of images, which
become figures captioned by their alt text. Anything else is plain text.
Links to other files in the repo, written relative to docs/ so they work on
GitHub, point at GitHub on the page (see href).

It also reads what the guide and the example page (examples/minimal.html)
load from the CDN, and the version they name, for the checks in
tests/test_getting_started.py. Standard library only.
"""
import html, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDE = os.path.join(ROOT, "docs", "getting-started.md")
EXAMPLE = os.path.join(ROOT, "examples", "minimal.html")
# Enamel on jsDelivr, at a released version: CDN + the full id of the commit its
# tag points at + "/" + the file. jsDelivr doesn't serve Enamel's version
# addresses (@v0.16.0) at the time of writing, and a full commit id never changes.
CDN = "https://cdn.jsdelivr.net/gh/enamelware/enamel@"
PINNED = re.compile(re.escape(CDN) + r"([0-9a-f]{40})/")
# The version the guide and the example say they load, as in "Enamel 0.16.0".
NAMED = re.compile(r"\bEnamel (\d+\.\d+\.\d+)\b")
# The marked placeholder for the Penpot file's public link, until it is given.
PENPOT_PLACEHOLDER = "(Penpot link to come.)"
# Repo files other than pages, as GitHub shows them.
REPO_FILES = "https://github.com/enamelware/enamel/blob/main/"


def e(s):
    return html.escape(s, quote=True)


def read_guide():
    with open(GUIDE, encoding="utf-8") as f:
        return f.read()


def pinned(text):
    """The commits a text loads Enamel from on the CDN, in the order they appear, each once."""
    return list(dict.fromkeys(PINNED.findall(text)))


def named(text):
    """The versions a text says it loads, each once."""
    return list(dict.fromkeys(NAMED.findall(text)))


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def sections(text):
    """[(id, title)] for each ## heading of the guide."""
    return [(slug(t), t) for t in re.findall(r"^## (.+)$", text, flags=re.M)]


MENU_SECTIONS = sections(read_guide())


def href(address):
    """Where a guide link goes on the page. A style guide page, the example or an
    address elsewhere stays as it is; another file in the repo (a Markdown file
    or the licence) is opened on GitHub, where it is shown as a document, since
    the published site would show its raw text."""
    if re.match(r"[a-z]+:|#", address) or address.split("#", 1)[0].endswith(".html"):
        return address
    path = os.path.relpath(os.path.normpath(os.path.join(ROOT, "docs", address)), ROOT).replace(os.sep, "/")
    return REPO_FILES + path


def inline(text):
    """Escape a line and turn `code`, **bold** and [links](address) into HTML."""
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)", text):
        out.append(e(text[pos:m.start()]))
        if m.group(1) is not None:
            out.append(f"<code>{e(m.group(1))}</code>")
        elif m.group(2) is not None:
            out.append(f"<strong>{inline(m.group(2))}</strong>")
        else:
            out.append(f'<a href="{e(href(m.group(4)))}">{inline(m.group(3))}</a>')
        pos = m.end()
    out.append(e(text[pos:]))
    return "".join(out)


IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")


def figures(text):
    """A paragraph made only of images, as captioned figures one above the other,
    each as wide as the text column allows (site.css, .site-arts--stacked)."""
    figs = [f'<figure class="site-art"><div class="site-art__frame"><img src="{e(src)}" alt="{e(alt)}" '
            f'loading="lazy"></div><figcaption>{e(alt)}</figcaption></figure>' for alt, src in IMAGE.findall(text)]
    return '<div class="site-arts site-arts--stacked">\n' + "\n".join(figs) + "\n</div>"


def blocks(lines):
    """The HTML for a run of Markdown lines."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f'<pre class="site-code"><code>{e(chr(10).join(lines[i + 1:j]))}</code></pre>')
            i = j + 1
            continue
        m = re.match(r"(#{1,3}) (.+)", line)
        if m:
            level, title = len(m.group(1)), m.group(2)
            ident = f' id="{slug(title)}"' if level == 2 else ""
            out.append(f"<h{level}{ident}>{inline(title)}</h{level}>")
            i += 1
            continue
        m = re.match(r"(- |\d+\. )", line)
        if m:
            tag, marker = ("ul", r"- ") if m.group(1) == "- " else ("ol", r"\d+\. ")
            items = []
            while i < len(lines) and re.match(marker, lines[i]):
                item = [re.sub("^" + marker, "", lines[i])]
                i += 1
                # The item's own lines: indented, or blank lines followed by indented ones.
                while i < len(lines) and (lines[i].startswith("  ") or (not lines[i].strip() and i + 1 < len(lines)
                                                                         and lines[i + 1].startswith("  "))):
                    item.append(lines[i][2:] if lines[i].startswith("  ") else "")
                    i += 1
                items.append(item)
            out.append(f"<{tag}>\n" + "\n".join(f"<li>{item_html(it)}</li>" for it in items) + f"\n</{tag}>")
            continue
        j = i
        while j < len(lines) and lines[j].strip() and not re.match(r"```|#{1,3} |- |\d+\. ", lines[j]):
            j += 1
        para = " ".join(x.strip() for x in lines[i:j])
        if IMAGE.sub("", para).strip() == "":
            out.append(figures(para))
        else:
            out.append(f"<p>{inline(para)}</p>")
        i = j
    return "\n".join(out)


def item_html(item):
    """A list item: its first paragraph inline, and anything after it as blocks."""
    first = []
    while item and item[0].strip() and not item[0].startswith("```"):
        first.append(item.pop(0).strip())
    text = inline(" ".join(first))
    rest = blocks(item)
    return text + ("\n" + rest if rest else "")


def body(text):
    """The guide's HTML: the title, then each ## section in its own <section>."""
    head, *parts = re.split(r"^(?=## )", text, flags=re.M)
    out = [blocks(head.splitlines())]
    for part in parts:
        lines = part.splitlines()
        sid = slug(lines[0][3:])
        out.append(f'<section id="{sid}">\n<h2>{inline(lines[0][3:])}</h2>\n{blocks(lines[1:])}\n</section>')
    return "\n".join(out)


def page(menu_block):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Enamel: getting started</title>
<link rel="stylesheet" href="../tokens/enamel.css">
<link rel="stylesheet" href="../components/enamel-components.css">
<link rel="stylesheet" href="site.css">
<style>
html {{ background: var(--en-surface-page); }}
body {{ margin: 0; background: var(--en-surface-page); color: var(--en-text);
  font-family: var(--en-font); font-size: var(--en-text-body); line-height: var(--en-line-height); }}
.site-main li {{ margin-bottom: var(--en-space-tight); color: var(--en-text-soft); }}
.site-main h3 {{ color: var(--en-text-strong); }}
</style>
</head>
<body>
<!-- Generated by tools/build_styleguide.py from docs/getting-started.md. Do not edit by hand. -->
{menu_block}
<main class="site-main">
{body(read_guide())}
</main>
<footer class="site-footer">Enamel is not affiliated with Valve. Steam and Steam Deck are trademarks of Valve Corporation.</footer>
</body>
</html>
"""
