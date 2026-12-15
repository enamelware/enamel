# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Links from every style guide page to the glossary (#57).

The first time a glossary term appears in a page's ordinary text, it links to
its entry on the "How to read this guide" page, and each page's intro has the
line INTRO. build_styleguide.py runs link_page() on every page it writes; the
hand-written Overview page has its links and the line added by hand.

Which words count as a use of a term is the entry's "wordings" in
docs/glossary.json, so an everyday use of a word such as "gap" is left alone.
A wording matches whole words only, its first letter in either case, and at
one place in the text the longest wording wins: "destructive row" is a use of
"Destructive row", not of "Row".

Ordinary text is everything in the page's body except headings, the menu,
code, the HTML to copy, the glossary's own entry titles, working examples
(anything with a component class, en-..., the style guide's example frames
and samples, and the Overview page's drawn examples) and text that is already
a link. Text already linked to an entry counts as that term's use.

On the glossary page itself (#76), a term is never linked inside its own
entry: that link would lead to the entry already being read, so a use there
doesn't count as the term's first use. Links between different entries stay
wherever an entry leans on another term. Outside the entries, in the page's
intro and "Reading the guide", each term is linked once, like ordinary text
everywhere else: a hand-written link (from glossary_page.py) to a term already
linked counts as a later use, so link_page() keeps its words and drops the link.

problems() lists everything wrong with one page, for tools/check_guide.py
and the unit tests: a term whose first use isn't linked, a term linked twice
(only the first use is; on the glossary page, outside its entries), a link in
a heading, an example or code, a glossary entry that links to itself, a link
to an entry that doesn't exist, and a missing intro line. Standard library
only.
"""
import html, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossary_page as gp

PAGE = gp.PAGE
CLASS = "site-term"
# The class of one entry on the glossary page (glossary_page.py), whose id is the entry's anchor.
ENTRY = "site-entry"
INTRO = f'<p>New to these terms? See <a href="{PAGE}">How to read this guide</a>.</p>'

# Elements whose text is never ordinary text.
SKIP_TAGS = {"head", "title", "h1", "h2", "h3", "h4", "h5", "h6", "nav", "code", "pre", "a", "button", "script",
             "style", "svg", "dt", "template", "textarea", "select", "label"}
# Working examples: the style guide's example frames and samples, and the
# Overview page's drawn examples (its screen, focus stages, type specimens, the
# small drawings beside the accent's uses and the accent's own coral block, whose
# background is the accent, so the focus ring would vanish on it). Any en- class
# is an example too.
EXAMPLE_CLASSES = {"site-stage", "site-resize", "site-fixed", "site-art__frame", "sample", "demo",
                   "screen", "stage", "spec", "eg", "coral-block"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

TOKEN = re.compile(r"<!--.*?-->|<(/?)([a-zA-Z][\w-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>|[^<]+|<", re.S)
ATTR = re.compile(r"([\w:-]+)(?:\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+))?")
ENTITY = re.compile(r"&(#[xX][0-9a-fA-F]+|#\d+|[A-Za-z]+\d*);")


def attrs(text):
    return {k.lower(): html.unescape((v or "").strip("\"'")) for k, v in ATTR.findall(text)}


def skipped(tag, a):
    """Is this element's text left out of ordinary text?"""
    classes = set((a.get("class") or "").split())
    return (tag in SKIP_TAGS or bool(classes & EXAMPLE_CLASSES) or any(c.startswith("en-") for c in classes)
            or a.get("role") == "img" or a.get("aria-hidden") == "true" or "hidden" in a)


def entry_of(a):
    """The anchor of the glossary entry this element is, or None."""
    anchor = a.get("id") or ""
    return anchor if ENTRY in (a.get("class") or "").split() and anchor.startswith("term-") else None


def entry_anchors(data):
    return {gp.anchor(x["term"]): x["term"] for x in gp.entries(data)}


def target(href, page):
    """The entry anchor a link points at, or None if it isn't a link to the glossary's entries."""
    m = re.fullmatch(r"(?:" + re.escape(PAGE) + r")?#(term-[\w-]*)", href or "")
    if not m or (page != PAGE and not href.startswith(PAGE)):
        return None
    return m.group(1)


def href_for(term, page):
    return ("" if page == PAGE else PAGE) + "#" + gp.anchor(term)


def matcher(data):
    """One pattern for every wording of every term, longest first, and {wording, lower case: term}."""
    owner = {}
    for x in gp.entries(data):
        for w in x.get("wordings", []):
            owner[w.lower()] = x["term"]
    words = sorted(owner, key=len, reverse=True)
    if not words:
        return None, owner
    alts = "|".join(f"[{re.escape(w[0].lower())}{re.escape(w[0].upper())}]{re.escape(w[1:])}"
                    if w[0].isalpha() else re.escape(w) for w in words)
    return re.compile(r"(?<![\w-])(?:" + alts + r")(?![\w-])"), owner


def unescape_with_offsets(raw):
    """(text, offsets): the text of a run of HTML, and where each of its characters starts in the HTML."""
    out, offsets, pos = [], [], 0
    for m in ENTITY.finditer(raw):
        for i in range(pos, m.start()):
            out.append(raw[i])
            offsets.append(i)
        out.append(html.unescape(m.group(0)))
        offsets.append(m.start())
        pos = m.end()
    for i in range(pos, len(raw)):
        out.append(raw[i])
        offsets.append(i)
    offsets.append(len(raw))
    return "".join(out), offsets


def walk(text, page):
    """Yield (kind, raw, info) for each piece of a page: ("tag", raw, None), or
    ("text", raw, entry) for ordinary text, ("other", raw, None) for any other
    text, ("linked", raw, anchor) for the text inside a link to an entry, and
    ("link", raw, info) for the opening tag of a link to an entry, with
    info["inside"] saying what it sits in. entry, and info["entry"], is the
    anchor of the glossary entry the piece is part of, or None."""
    stack = []      # (tag, skipped, the anchor it links to or None, the anchor of the entry it is or None)
    body = False
    for m in TOKEN.finditer(text):
        raw = m.group(0)
        if m.group(2):
            closing, tag, rest = m.group(1) == "/", m.group(2).lower(), m.group(3)
            if tag == "body":
                body = not closing
            if closing:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        del stack[i:]
                        break
            elif tag not in VOID and not rest.rstrip().endswith("/"):
                a = attrs(rest)
                anchor = target(a.get("href"), page) if tag == "a" else None
                where = next((s[0] for s in stack if s[1]), None)
                entry = next((s[3] for s in reversed(stack) if s[3]), None)
                stack.append((tag, skipped(tag, a), anchor, entry_of(a)))
                if anchor is not None or CLASS in (a.get("class") or "").split():
                    close = text.find("</a>", m.end())
                    words = html.unescape(re.sub(r"<[^>]+>", "", text[m.end():close if close >= 0 else len(text)]))
                    yield "link", raw, {"anchor": anchor, "inside": where, "href": a.get("href"), "words": words,
                                        "entry": entry}
                    continue
            yield "tag", raw, None
            continue
        if raw.startswith("<!--") or not body:
            yield "other", raw, None
            continue
        link = next((s[2] for s in reversed(stack) if s[0] == "a"), None)
        if link is not None:
            yield "linked", raw, link
        elif any(s[1] for s in stack):
            yield "other", raw, None
        else:
            yield "text", raw, next((s[3] for s in reversed(stack) if s[3]), None)


def link_page(text, page, data=None):
    """The page with the first use of each term linked to its entry."""
    data = data or gp.load()
    pattern, owner = matcher(data)
    anchors = entry_anchors(data)
    seen, out, unwrapping = set(), [], False
    for kind, raw, info in walk(text, page):
        if kind == "link" and info["anchor"] in anchors:
            term = anchors[info["anchor"]]
            if page == PAGE and info["entry"] is None and term in seen:
                # A later use outside the glossary's entries: its words stay, its link goes.
                unwrapping = True
                continue
            seen.add(term)
        if unwrapping and kind == "tag" and raw.lower().startswith("</a"):
            unwrapping = False
            continue
        if kind != "text" or pattern is None:
            out.append(raw)
            continue
        plain, offsets = unescape_with_offsets(raw)
        pos, pieces = 0, []
        for m in pattern.finditer(plain):
            term = owner[m.group(0).lower()]
            if term in seen or gp.anchor(term) == info:
                # Already linked, or inside its own entry, where a link would lead nowhere new.
                continue
            seen.add(term)
            start, end = offsets[m.start()], offsets[m.end()]
            pieces += [raw[pos:start], f'<a class="{CLASS}" href="{href_for(term, page)}">{raw[start:end]}</a>']
            pos = end
        out.append("".join(pieces) + raw[pos:])
    return "".join(out)


def add_intro(text):
    """The page with INTRO after the first paragraph that follows its title."""
    h1 = text.index("</h1>")
    end = text.index("</p>", h1) + len("</p>")
    return text[:end] + "\n" + INTRO + text[end:]


def unlinked(text):
    """The page without its links to the glossary and its intro line: what it
    was before them, for the before and after comparison of the Overview page."""
    text = text.replace("\n" + INTRO, "")
    return re.sub(r'<a class="' + CLASS + r'" href="[^"]*">(.*?)</a>', r"\1", text, flags=re.S)


def uses(text, page, data=None):
    """[(term, linked, words, entry)] for each use of a term on a page, in
    order, entry being the anchor of the glossary entry it is in or None, and
    [problem] for the links to entries that are out of place or go nowhere. A
    use of a term inside its own entry is no use of it."""
    data = data or gp.load()
    pattern, owner = matcher(data)
    anchors = entry_anchors(data)
    found, wrong = [], []
    for kind, raw, info in walk(text, page):
        if kind == "link":
            words = info["words"]
            if info["anchor"] not in anchors:
                wrong.append(f"links {words!r} to {info['href']}, which is no glossary entry")
            elif info["inside"]:
                wrong.append(f"links {words!r} inside {info['inside']}, which is not ordinary text")
            elif info["anchor"] == info["entry"]:
                wrong.append(f"links {words!r} inside its own entry, {anchors[info['anchor']]!r}, "
                             "which leads to the entry already being read")
            else:
                found.append((anchors[info["anchor"]], True, words, info["entry"]))
        elif kind == "text" and pattern is not None:
            plain, _ = unescape_with_offsets(raw)
            found += [(owner[m.group(0).lower()], False, plain[max(0, m.start() - 30):m.end() + 30].strip(), info)
                      for m in pattern.finditer(plain) if gp.anchor(owner[m.group(0).lower()]) != info]
    return found, wrong


def problems(text, page, data=None):
    """Everything wrong with one page's links to the glossary, as plain sentences."""
    data = data or gp.load()
    found, out = uses(text, page, data)
    out = [f"docs/{page}: {p}" for p in out]
    first, links = {}, {}
    for term, linked, words, entry in found:
        first.setdefault(term, (linked, words))
        # On the glossary page, links between entries stay; outside them, as on every other page, one link per term.
        if linked and entry is None:
            links[term] = links.get(term, 0) + 1
    for term, (linked, words) in first.items():
        if not linked:
            out.append(f"docs/{page}: uses the glossary term {term!r} without linking its first use (...{words}...)")
    where = " in its intro and \"Reading the guide\"" if page == PAGE else ""
    out += [f"docs/{page}: links {term!r} {n} times{where}; only its first use is linked"
            for term, n in links.items() if n > 1]
    has_intro = text.count(INTRO)
    if page == PAGE and has_intro:
        out.append(f"docs/{page}: has the intro line, which leads to the page itself")
    if page != PAGE and (has_intro != 1 or text.index(INTRO) > text.find("<h2")):
        out.append(f"docs/{page}: its intro does not have the line {INTRO!r} once, before its first section")
    return out


def wording_problems(data):
    """Every entry has wordings, and no wording belongs to two terms."""
    out, owner = [], {}
    for x in gp.entries(data):
        if not x.get("wordings"):
            out.append(f"glossary entry {x['term']!r}: has no wordings, the words that count as a use of it")
        for w in x.get("wordings", []):
            if w.lower() in owner and owner[w.lower()] != x["term"]:
                out.append(f"glossary entry {x['term']!r}: the wording {w!r} also belongs to {owner[w.lower()]!r}")
            owner[w.lower()] = x["term"]
    return out


def linked_terms(text, page, data=None):
    """The terms a page links to the glossary, in order, each once."""
    found, _ = uses(text, page, data)
    return list(dict.fromkeys(term for term, linked, _, _ in found if linked))
