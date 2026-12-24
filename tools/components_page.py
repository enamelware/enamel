"""The Components page, docs/components.html, written by build_styleguide.py.

Each example's HTML is written once, in SECTIONS below. The page shows it
live, and the "HTML to copy" under each section is the same text, escaped,
taken from the examples marked copy=True. So the two cannot differ. The
examples named in BOTH_LOOKS are drawn again below the others, in the Enamel
look and in the baseline look side by side, whichever look the menu's Look
switch has put on the page.
Standard library only.
"""
import html, os, re, textwrap

import enamel_tokens as en
from page_frame import frame

# Stage looks (docs/site.css): "" = page colour, "raised" = row colour,
# "flush" = no padding, "center" / "start" = how the example is aligned.


def ex(caption, markup, stage="", wide=False, copy=False):
    return {"caption": caption, "html": textwrap.dedent(markup).strip(),
            "stage": stage, "wide": wide, "copy": copy}


def tile(title, value, large=False, focused=False):
    cls = "en-tile en-tile--large" if large else "en-tile"
    f = ' data-focused="true"' if focused else ""
    return (f'<a class="{cls}" href="#tile"{f}>\n'
            '  <div class="en-tile__frame">Paused frame</div>\n'
            f'  <div class="en-progress en-progress--thin" style="--value: {value}%"><span class="en-progress__fill"></span></div>\n'
            f'  <div class="en-tile__title">{title}</div>\n'
            '</a>')


def indent(s):
    return textwrap.indent(s, "  ")


TAB_MOVIES = '<button class="en-tab" role="tab" aria-selected="{sel}"{extra}>Movies <span class="en-tab__count">3</span></button>'
TAB_TV = ('<button class="en-tab" role="tab" aria-selected="false">TV shows <span class="en-tab__count">1</span>'
          '<span class="en-dot" role="img" aria-label="New"></span></button>')
# Draws the :focus-visible ring on a static example (docs/site.css).
FOCUS_RING = ' data-demo="focus-visible"'
TOGGLE = '''
<div class="en-row">
  Keep screen awake
  <button class="en-toggle" aria-pressed="{on}" aria-label="Keep screen awake"{f}></button>
</div>'''
PROGRESS = ('<div class="en-progress" role="progressbar" aria-label="{label}" aria-valuenow="{v}" '
            'style="--value: {v}%"><span class="en-progress__fill"></span></div>')

# Icons are drawn here, as inline SVG that takes its colour from the text.
SEARCH_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
               '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 20 20"/></svg>')
INFO_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
             '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><path d="M12 7.5v.5"/></svg>')
# Storage on the device itself: a drive with its light. Storage that can be taken
# out: a card with a cut corner and its contacts. The error mark: a disc,
# filled, with an exclamation mark drawn over it.
STORAGE_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
                '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 13h18"/><path d="M16.5 15.5h1"/></svg>')
CARD_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
             '<path d="M9 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7z"/><path d="M10 7v3M13 7v3M16 7v3"/></svg>')
ERROR_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
              '<circle cx="12" cy="12" r="10" fill="currentColor" stroke="none"/><path d="M12 7v6"/><path d="M12 16.5v.5"/></svg>')
# Leaving: a door with an arrow going out through it. Removing: a cross.
QUIT_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
             '<path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4"/><path d="M14 8l4 4-4 4"/><path d="M18 12H9"/></svg>')
REMOVE_ICON = ('<svg class="en-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">'
               '<path d="M6 6l12 12"/><path d="M18 6 6 18"/></svg>')


def steplabel(step, title):
    return f'<h1><span class="en-steplabel">{html.escape(step)}</span> {html.escape(title)}</h1>'


def section_header(name, detail=None, icon=""):
    """A section header: an optional icon inside the name, and an optional detail."""
    detail = f'<span class="en-sectionheader__detail">{html.escape(detail)}</span>' if detail else ""
    return (f'<h2 class="en-sectionheader"><span class="en-sectionheader__name">{icon}{html.escape(name)}</span>'
            f'{detail}</h2>')


def badged_row(title, badge, focused=False):
    f = ' data-focused="true"' if focused else ""
    return f'<button class="en-row"{f}>{html.escape(title)} <span class="en-badge">{html.escape(badge)}</span></button>'


def badged_tab(label, badge, selected=False, extra=""):
    return (f'<button class="en-tab" role="tab" aria-selected="{"true" if selected else "false"}"{extra}>'
            f'{html.escape(label)} <span class="en-badge">{html.escape(badge)}</span></button>')


def drive_tab(label, icon="", meta=None, selected=False, extra=""):
    """A tab with an optional icon and second line. The label and the second line
    share one plain element, so they sit one under the other."""
    text = html.escape(label)
    if meta:
        text = f'<span>{text} <span class="en-tab__meta">{html.escape(meta)}</span></span>'
    return f'<button class="en-tab" role="tab" aria-selected="{"true" if selected else "false"}"{extra}>{icon}{text}</button>'


def one_tab(tab):
    return f'<div class="en-tabs" role="tablist">{tab}</div>'


# The top bar's L1 and R1: signs only, never focused, so screen readers skip them.
SHOULDER = '<span class="en-glyph en-glyph--shoulder" aria-hidden="true">{}</span>'
PLAIN_TABS = [TAB_MOVIES.format(sel="true", extra=""), TAB_TV]
DRIVE_TABS = [drive_tab("Internal storage", STORAGE_ICON, "/home · 6 videos"),
              drive_tab("SD card", CARD_ICON, "SD512 · 24 videos", selected=True)]
TASK_TITLE = "Choose the folder with your movies"


def topbar(tabs, title=None, attrs="", ident=None):
    """A top bar: an optional title strip, then the tab row with L1 and R1 at
    its two ends. attrs is any state written in (data-stage, data-glyphs-fit),
    which the behaviour script then keeps up to date."""
    i = f' id="{ident}"' if ident else ""
    strip = f'\n  <h2 class="en-topbar__title">{html.escape(title)}</h2>' if title else ""
    return (f'<header class="en-topbar"{i}{attrs}>{strip}\n  <div class="en-topbar__tabs">\n    {SHOULDER.format("L1")}\n'
            '    <div class="en-tabs" role="tablist">\n' + "\n".join(f"      {t}" for t in tabs)
            + f'\n    </div>\n    {SHOULDER.format("R1")}\n  </div>\n</header>')


# Bright made-up artwork (docs/site.css), only for the guide: it scrolls under
# a bar so that the see-through black and the blur can be judged over bright
# content as well as over rows.
POSTER = '<li class="site-poster" aria-hidden="true"></li>'


def under_bar(bar, rows=("Orchard Weather", "Copper Tide Rising", "Driftwood", "Lantern Street"), above="",
              posters=()):
    """A bar, with what sits above it (if anything) and the list that scrolls
    under it. posters are the places in the list, counted in rows, where
    bright artwork comes first."""
    items = []
    for i, t in enumerate(rows):
        items += [f"  {POSTER}"] * posters.count(i) + [f'  <li><button class="en-row">{html.escape(t)}</button></li>']
    return f'{above}{bar}\n<ul class="en-rows">\n' + "\n".join(items) + "\n</ul>"


# Something above a bar at rest, as a shelf of tiles sits above Home's tabs.
SHELF_ABOVE = ('<div class="en-shelf">\n' + "\n".join(indent(tile(t, v)) for t, v in [
    ("Copper Tide Rising", 34), ("Driftwood · Episode 5", 18), ("Orchard Weather · Part 1", 11)]) + "\n</div>\n")


def message_row(title, meta, message=None, focused=False):
    f = ' data-focused="true"' if focused else ""
    inner = f"{ERROR_ICON}{html.escape(message)}" if message else ""
    return (f'<button class="en-row"{f}>{html.escape(title)} <span class="en-row__meta">{html.escape(meta)}</span>'
            f'<span class="en-row__message" role="status" aria-live="polite">{inner}</span></button>')


def action_row(title, meta, buttons, focused=False, describe=None):
    """A list row with buttons at its end. The title and meta share one plain
    element, then the actions; on a focused row the first button is focused.
    With `describe` (an id unique on the page), a one-button row is described
    by its button, as DESIGN.md recommends."""
    f = ' data-focused="true"' if focused else ""
    d = f' aria-describedby="{describe}"' if describe else ""
    marks = [' data-focused="true"' if focused and i == 0 else "" for i in range(len(buttons))]
    if describe:
        marks[0] = f' id="{describe}"' + marks[0]
    actions = "".join(f'<button class="en-button"{m}>{html.escape(b)}</button>' for m, b in zip(marks, buttons))
    return (f'<li class="en-row" tabindex="-1"{d}{f}><span>{html.escape(title)} '
            f'<span class="en-row__meta">{html.escape(meta)}</span></span>'
            f'<span class="en-row__actions">{actions}</span></li>')


def trailing_row(title, meta, message, badge=None, focused=False):
    """A list row with a message at its end and no buttons. The title, badge and
    meta share one plain element, then the message, as with buttons."""
    f = ' data-focused="true"' if focused else ""
    badge = f' <span class="en-badge">{html.escape(badge)}</span>' if badge else ""
    return (f'<li class="en-row" tabindex="-1"{f}><span>{html.escape(title)}{badge} '
            f'<span class="en-row__meta">{html.escape(meta)}</span></span>'
            f'<span class="en-row__message en-row__message--trailing" role="status" aria-live="polite">'
            f'{ERROR_ICON}{html.escape(message)}</span></li>')


def rows(*items):
    return '<ul class="en-rows">\n' + "\n".join(f"  {r}" for r in items) + "\n</ul>"


ONE_BUTTON = ("Use this folder",)
TWO_BUTTONS = ("Open", "Use folder")
USED_FOLDER = ("Internal storage › Videos › Films", "7 videos in 5 folders · Copper Tide Rising, Driftwood",
               "Folders can only be used once", "Used for movies")


def destructive_row(title, meta=None, icon="", focused=False, pressed=False):
    attrs = (' data-focused="true"' if focused else "") + (' data-pressed="true"' if pressed else "")
    meta = f' <span class="en-row__meta">{html.escape(meta)}</span>' if meta else ""
    return f'<button class="en-row en-row--destructive"{attrs}>{icon}{html.escape(title)}{meta}</button>'


def destructive_picker(focus):
    """A Home-style menu: two ordinary actions, Quit in red, then Cancel."""
    rows = [picker_row("Rescan my folders", focused=(focus == 0)),
            picker_row("Settings", focused=(focus == 1)),
            picker_row("Quit", "Closes the app", focused=(focus == 2), destructive=True, icon=QUIT_ICON)]
    return ('<div class="en-picker">\n  <div class="en-picker__rows">\n'
            + "\n".join("    " + r for r in rows)
            + '\n  </div>\n  ' + picker_row("Cancel", cancel=True, focused=(focus == 3)) + '\n</div>')


def steps(*items):
    return '<ol class="en-steps">\n' + "\n".join(f"  <li>{html.escape(s)}</li>" for s in items) + "\n</ol>"


def stat_panel(counts, path):
    """counts is a list of (number, word), or None for "Not set". The whole panel
    is one item for screen readers, named by aria-label. A "Not set" panel's second
    line says which kind it is, so two of them can be told apart."""
    if counts is None:
        label, top = f"{path}, not set", '<span class="en-statpanel__notset">Not set</span>'
    else:
        label = ", ".join([f"{n} {w}" for n, w in counts] + [path])
        top = ('<span class="en-statpanel__counts">' + "".join(
            f'<span class="en-statpanel__count"><span class="en-statpanel__number">{n}</span> {html.escape(w)}</span>'
            for n, w in counts) + "</span>")
    return (f'<div class="en-statpanel" role="img" aria-label="{html.escape(label, quote=True)}">\n'
            f'  {top}\n  <span class="en-statpanel__path">{html.escape(path)}</span>\n</div>')


def stat_pair(*panels):
    return '<div class="en-statpair">\n' + "\n".join(indent(p) for p in panels) + "\n</div>"


def note(text, icon=False):
    return f'<p class="en-note">{INFO_ICON if icon else ""}{html.escape(text)}</p>'


def message(text, error=False):
    """A message that stands on its own. The error one has the error mark first;
    the neutral one has none. Empty text leaves it empty, waiting."""
    cls, mark = ("en-message en-message--error", ERROR_ICON) if error else ("en-message", "")
    inner = f"{mark}{html.escape(text)}" if text else ""
    return f'<p class="{cls}" role="status" aria-live="polite">{inner}</p>'


STATS_MOVIES = stat_panel([(124, "movies")], "SD card › Films")
STATS_SHOWS = stat_panel([(18, "TV shows"), (240, "episodes")], "Internal storage › Videos")
# In their own box: a parent with a gap of its own would add it to the notes' gap.
NOTES_TWO = ("<div>\n  " + note("4 files could not be read as a movie or an episode.")
             + "\n  " + note("12 files in Films look like episodes.") + "\n</div>")

def above_list(*messages):
    """Messages above a list. The space between them is the app's own layout,
    here the rows' own gap."""
    return ('<div style="display: flex; flex-direction: column; gap: var(--en-space-gap)">\n'
            + "".join(f"  {m}\n" for m in messages)
            + '  <ul class="en-rows">\n'
            '    <li><button class="en-row">Videos <span class="en-row__meta">8 videos</span></button></li>\n'
            '    <li><button class="en-row" data-focused="true">SD card › Films <span class="en-row__meta">62 videos</span>'
            '</button></li>\n  </ul>\n</div>')


MESSAGE_ABOVE_LIST = above_list(
    message("Couldn't search Internal storage for folders. Showing the folders found before.", error=True))

# A resting row's actions are hidden, so On row on a resting row is shown with
# the variant's class on a button at the row's end.
ON_RESTING_ROW = ('<div class="en-rows">\n  <div class="en-row">SD card › Films '
                  '<button class="en-button en-button--on-row">Use folder</button></div>\n</div>')
# A bright picture, the guide's own, with a button over it, as a menu button
# sits over a large picture at the top of a screen.
OVER_PICTURE = ('<div class="site-poster" style="display: flex; align-items: center; padding-inline: var(--en-space-inset)">'
                '<button class="en-button">Menu</button></div>')


def layout(rows, hints=True):
    """A screen laid out with the section band and the content column: the
    section band across the top, list rows in the column, and the hint bar,
    which runs the full width and never uses the column. rows is a list of (title, meta or None, focused)."""
    focus = ' data-focused="true"'
    items = "\n".join(f'    <li><button class="en-row"{focus if focused else ""}>{html.escape(title)}'
                      + (f' <span class="en-row__meta">{html.escape(meta)}</span>' if meta else "") + '</button></li>'
                      for title, meta, focused in rows)
    bar = ('\n<footer class="en-hintbar">\n  <span class="en-hint"><span class="en-glyph">A</span>Use this folder</span>\n'
           '  <span class="en-hint"><span class="en-glyph">B</span>Back</span>\n</footer>') if hints else ""
    return ('<header class="en-sectionband">\n'
            f'  {steplabel("Step 1 of 3", "Which folder has your movies?")}\n'
            '  <p>Kettle looks for movies in it and in every folder inside it.</p>\n'
            '</header>\n<div class="en-column">\n  <ul class="en-rows">\n' + items + '\n  </ul>\n</div>' + bar)


LAYOUT_ROWS = [("Internal storage › Videos › Films", "7 videos in 5 folders", True),
               ("SD card › Films", "62 videos", False),
               ("SD card › Series", "31 videos in 4 folders", False)]

STEPS_THREE = ("Make one folder for movies and one for TV shows, on this device or on a card.",
               "Copy your videos in. Give each TV show its own folder.",
               "If they are on a card, put it in. Then choose Look again.")


def actionbar(focus=None):
    f = lambda which: ' data-focused="true"' if focus == which else ""
    return ('<header class="en-actionbar">\n'
            f'  <button class="en-button"{f("text")}>Menu</button>\n'
            f'  <button class="en-button en-button--icon" aria-label="Search"{f("icon")}>{SEARCH_ICON}</button>\n'
            '</header>')


def picker_row(label, desc=None, focused=False, current=False, cancel=False, first=False, value=None,
               destructive=False, icon="", pressed=False):
    cls = "en-picker__row en-picker__cancel" if cancel else "en-picker__row"
    if destructive:
        cls += " en-picker__row--destructive"
    attrs = (f' value="{value}"' if value else "") + (' aria-current="true"' if current else "") \
        + (" autofocus" if first else "") + (' data-focused="true"' if focused else "") \
        + (' data-pressed="true"' if pressed else "")
    inner = icon + f'<span>{html.escape(label)}</span>'
    if desc:
        inner += f'<span class="en-picker__desc">{html.escape(desc)}</span>'
    return f'<button class="{cls}"{attrs}>{inner}</button>'


# The three uses of the picker. focus is the index of the focused row in a
# static example (None for none); live=True marks the row to focus first.
PICKERS = {
    "actions": (None, [("Play from the start", "Starts again from 0:00", "restart"),
                       ("Mark as watched", None, "watched"),
                       ("Remove from Continue watching", "The film stays in your library", "forget")]),
    "choices": (None, [("Title", None, "title"), ("Date added", "Newest first", "added"), ("Year", None, "year")]),
    "confirm": ("Remove 2 missing items?", [("Yes, remove", "Only Kettle's list changes. Your files are never touched.", "remove")]),
}


def picker(kind, focus=None, live=False):
    title, rows = PICKERS[kind]
    lines = ['<div class="en-picker">']
    if title:
        lines.append(f'  <h2 class="en-picker__title">{html.escape(title)}</h2>')
    lines.append('  <div class="en-picker__rows">')
    for i, (label, desc, value) in enumerate(rows):
        lines.append('    ' + picker_row(label, desc, focused=(focus == i), current=(kind == "choices" and i == 0),
                                         value=value))
    lines.append('  </div>')
    lines.append('  ' + picker_row("Cancel", cancel=True, focused=(focus == len(rows)),
                                   first=(live and kind == "confirm")))
    lines.append('</div>')
    return "\n".join(lines)


def dialog(inner, did=None, opened=False):
    ident = f' id="{did}"' if did else ""
    label = ' aria-label="Choose"' if "en-picker__title" not in inner else ""
    return (f'<dialog class="en-dialog"{ident}{label}{" open" if opened else ""}>\n'
            + textwrap.indent(inner, "  ") + "\n</dialog>")


def toast(text, icon=True, progress=None):
    i = f'<span class="en-toast__icon" aria-hidden="true">{INFO_ICON}</span>' if icon else ""
    bar = "" if progress is None else PROGRESS.format(label=html.escape(text), v=progress)
    return f'<div class="en-toast" role="status" aria-live="polite">{i}<span class="en-toast__text">{html.escape(text)}</span>{bar}</div>'


HINTS = ('<div class="en-hintbar">\n  <span class="en-hint"><span class="en-glyph">A</span>Select</span>\n'
         '  <span class="en-hint"><span class="en-glyph">B</span>Cancel</span>\n</div>')


def live_pickers(prefix):
    """Closed picker dialogs for the demos, opened by enamel-components.js."""
    return "\n".join(dialog(picker(kind, live=True), f"{prefix}-{kind}") for kind in PICKERS)


def open_buttons(prefix):
    return ('<div class="site-actions">'
            f'<button class="en-button" data-open-picker="{prefix}-actions">Open the action list</button>'
            f'<button class="en-button" data-open-picker="{prefix}-choices">Open the choice list</button>'
            f'<button class="en-button" data-open-picker="{prefix}-confirm">Open the confirm</button></div>')


TOAST_BUTTONS = (f'<template id="site-info-icon">{INFO_ICON}</template>'
                 '<div class="site-actions">'
                 '<button class="en-button" data-toast="show">Show a toast</button>'
                 '<button class="en-button" data-toast="update">Update it</button>'
                 '<button class="en-button" data-toast="hide">Hide it</button></div>')


# The Base section's examples: a list taller than its box, and a shelf wider.
SCROLL_ROWS = ["Orchard Weather", "Copper Tide Rising", "Driftwood", "Lighthouse Keepers of the Long Winter",
               "Lantern Street", "Quiet Harbour", "The Glasshouse Year", "North of the Orchard"]
BASE_LIST = ('<div class="site-scroller">\n  <ul class="en-rows">\n'
             + "\n".join(f'    <li><button class="en-row">{t}</button></li>' for t in SCROLL_ROWS)
             + '\n  </ul>\n</div>')
BASE_SHELF = ('<div class="en-shelf">\n'
              + "\n".join(indent(tile(t, v)) for t, v in [
                  ("Copper Tide Rising", 34), ("Driftwood · Episode 5", 18), ("Orchard Weather · Part 1", 11),
                  ("Lantern Street", 62), ("Quiet Harbour", 5), ("The Glasshouse Year", 80)])
              + "\n</div>")
POINTER_SWITCH = ('<p class="site-note">Try it: the switch below sets <code>data-en-pointer="hidden"</code> on this '
                  'page. The pointer disappears over the whole guide while clicks still work; click the same switch, '
                  'or press it with the keyboard, to bring it back.</p>\n'
                  '<div class="en-rows"><div class="en-row">Hide the pointer'
                  ' <button class="en-toggle" aria-pressed="false" aria-label="Hide the pointer"'
                  ' data-pointer-switch></button></div></div>')

# What moves in each component, one line each, shown under its purpose.
MOTION = {
    'base': 'Motion: none. A focused element is scrolled into view by the browser, as usual.',
    'hintbar': 'Motion: none. The hint bar never moves.',
    'tabs': "Motion: the selected pill's background and text colour fade over --en-motion-medium; a new dot fades in over --en-motion-medium.",
    'row': 'Motion: on focus the background and text colours fade over --en-motion-fast, and back again when focus leaves.',
    'tile': 'Motion: on focus the tile grows to --en-focus-scale over --en-motion-slow, without moving its neighbours, and the ring appears thick and narrows over --en-motion-ring; the ring then breathes --en-pulse-count times and rests. Losing focus reverses over --en-motion-fast.',
    'button': "Motion: when focus arrives the face rises --en-lift over --en-motion-medium with --en-ease-standard as its underside appears, and settles back over --en-motion-fast when focus leaves. Pressed, it drops onto its underside over --en-motion-fast and darkens; release springs it back over --en-motion-medium. In reduced motion focus switches at once and a press only darkens.",
    'toggle': 'Motion: the thumb slides and the track colour fades over --en-motion-medium when it is switched. As in Gaming Mode, focus appears at once, without breathing.',
    'progress': 'Motion: the fill glides to each new value over --en-motion-slow.',
    'actionbar': 'Motion: none of its own. Its buttons behave like every other button.',
    'topbar': "Motion: none of its own. It changes stage at once as the content scrolls; its selected tab fades as tabs do.",
    'picker': "Motion: when it opens, the darkened, blurred page appears at once and the panel fades in over --en-motion-dialog; it leaves the same way. The focused row rises and presses as a button does.",
    'toast': 'Motion: it slides in from the right edge over --en-motion-slow with --en-ease-enter, and fades out where it is over the same time with the same curve. In reduced motion it simply appears and disappears.',
    'menu': "Motion: on focus the focus bar grows from the centre and the colours fade over --en-motion-medium; the current item's glow fades in and out over --en-motion-medium.",
    'steplabel': 'Motion: none.',
    'sectionheader': 'Motion: none. A section header never takes focus.',
    'badge': 'Motion: none of its own. On a row it changes colour with the row, over --en-motion-fast.',
    'message': 'Motion: it fades in over --en-motion-fast when it appears. In reduced motion it simply appears.',
    'destructive': "Motion: when focus arrives the face turns red at once and rises --en-lift over --en-motion-medium as its accent underside appears, and settles back over --en-motion-fast when focus leaves, plain again at once. Pressed, it drops onto its underside over --en-motion-fast. In reduced motion focus and presses show at once, without the movement.",
    'steps': 'Motion: none.',
    'stat': 'Motion: none. A stat panel never takes focus.',
    'note': 'Motion: none. A note never takes focus.',
    'standalone': 'Motion: none. A message never takes focus.',
    'speckle': 'Motion: none. Nothing animates.',
    'layout': 'Motion: none. Neither the column nor the section band ever moves or takes focus.',
    'lighter': 'Motion: faces no longer rise or drop. Everything else moves as usual.',
}

# (id, menu title, purpose, note, examples)
SECTIONS = [
    ("base", "Base",
     "How every page that uses Enamel behaves under a finger: nothing gets selected by a long press, a drag or a "
     "double tap, and there is no tap flash or long-press menu; scrollable areas show no scrollbar; lists and "
     "shelves scroll when dragged; and one switch hides the mouse pointer.",
     "It comes with the components stylesheet; nothing needs adding. Text fields stay selectable, and so does "
     "anything marked data-en-selectable, such as a path a person may want to copy. The list and the shelf below "
     "scroll by finger, with the wheel or trackpad, and when the focus moves through them, with no scrollbar. To "
     "hide the pointer, an app sets data-en-pointer=\"hidden\" on <html>, for example while the controller is in "
     "use, and removes it when the mouse moves; clicks and taps still work.", [
        ex("A list that scrolls", BASE_LIST, wide=True),
        ex("A shelf that scrolls sideways", BASE_SHELF, wide=True),
        ex("Text that can't be selected", '<p>Copper Tide Rising, 1995. Watched to 1 h 12 min.</p>', "start"),
        ex("Text marked selectable", '<p data-en-selectable>SD card › Films › Copper Tide Rising.mkv</p>',
           "start", copy=True),
     ]),
    ("hintbar", "Hint bar",
     "The black bar along the bottom of the screen that shows which controller button does what.", "", [
        ex("Default", '''
            <div class="en-hintbar">
              <span class="en-hint"><span class="en-glyph">A</span>Resume</span>
              <span class="en-hint"><span class="en-glyph">X</span>Remove</span>
              <span class="en-hint"><span class="en-glyph">B</span>Quit</span>
            </div>''', "flush", wide=True, copy=True),
        ex("Shoulder glyphs", '''
            <div class="en-hintbar">
              <span class="en-hint"><span class="en-glyph en-glyph--shoulder">L1</span>Movies</span>
              <span class="en-hint"><span class="en-glyph en-glyph--shoulder">R1</span>TV shows</span>
            </div>''', "flush", wide=True, copy=True),
     ]),
    ("tabs", "Tabs",
     "Pill tabs that switch between the main lists of a screen, such as Movies and TV shows.",
     "On a controller, tabs are switched with L1 and R1 and never show focus. "
     "For keyboard use only, a tab shows the accent ring. A tab can start with an icon, in the label's colour, and "
     "have a second line under its label, such as which card is in and how many videos it holds. The second line stays "
     "on one line and ends in an ellipsis (…) when it is too long, so put nothing there that a person can't do "
     "without; screen readers still read all of it. Put the label and the second line together in one plain <span>, "
     "and a count, dot or badge after it.", [
        ex("Selected", f'<div class="en-tabs" role="tablist">{TAB_MOVIES.format(sel="true", extra="")}</div>', "center"),
        ex("Not selected", f'<div class="en-tabs" role="tablist">{TAB_MOVIES.format(sel="false", extra="")}</div>', "center"),
        ex("Not selected, something new", f'<div class="en-tabs" role="tablist">{TAB_TV}</div>', "center"),
        ex("Keyboard focus", one_tab(TAB_MOVIES.format(sel="true", extra=FOCUS_RING)), "center"),
        ex("Row of tabs", f'''
            <div class="en-tabs" role="tablist">
              {TAB_MOVIES.format(sel="true", extra="")}
              {TAB_TV}
            </div>''', "center", wide=True, copy=True),
        ex("Icon, not selected", one_tab(drive_tab("SD card", CARD_ICON)), "center"),
        ex("Icon, selected", one_tab(drive_tab("SD card", CARD_ICON, selected=True)), "center"),
        ex("Icon, keyboard focus", one_tab(drive_tab("SD card", CARD_ICON, selected=True, extra=FOCUS_RING)), "center"),
        ex("Second line cut short", one_tab(drive_tab(
            "SD card", CARD_ICON, "Holiday films from the family, 2009 to 2024 · 1,204 videos in 38 folders")), "center"),
        # Wide, so that the second line is shown whole.
        ex("Icon and second line, not selected", one_tab(drive_tab("SD card", CARD_ICON, "SD512 · 24 videos")),
           "center", wide=True),
        ex("Icon and second line, selected",
           one_tab(drive_tab("SD card", CARD_ICON, "SD512 · 24 videos", selected=True)), "center", wide=True),
        ex("Icon and second line, keyboard focus",
           one_tab(drive_tab("SD card", CARD_ICON, "SD512 · 24 videos", selected=True, extra=FOCUS_RING)),
           "center", wide=True),
        ex("Row of drives", f'''
            <div class="en-tabs" role="tablist">
              {drive_tab("Internal storage", STORAGE_ICON, "/home · 6 videos")}
              {drive_tab("SD card", CARD_ICON, "SD512 · 24 videos", selected=True)}
            </div>''', "center", wide=True, copy=True),
     ]),
    ("row", "List row",
     "One item in a vertical list, such as a film or a setting, with optional details after the title.",
     "A row can have buttons at its end, such as Open and Use folder, or in their place a short message that says "
     "why it can't be chosen. They show only on the focused row, and their space is kept on every row, so nothing "
     "moves when they appear. Put the row's title, badge and meta in one plain <span>, then the buttons or the "
     "message. With one "
     "button the row is one stop for the focus, and the button is drawn focused with it; with several, the first "
     "is focused when the row gets the focus, Left and Right move between them, and Up and Down go to the next "
     "row's first button. The app moves the focus; Enamel draws it.", [
        ex("Default", '<div class="en-rows"><button class="en-row">Copper Tide Rising <span class="en-row__meta">1995</span></button></div>'),
        ex("Focused", '<div class="en-rows"><button class="en-row" data-focused="true">Copper Tide Rising <span class="en-row__meta">1995</span></button></div>'),
        ex("Stacked rows", '''
            <ul class="en-rows">
              <li><button class="en-row">Orchard Weather <span class="en-row__meta">2 parts</span></button></li>
              <li><button class="en-row" data-focused="true">Copper Tide Rising <span class="en-row__meta">1995</span></button></li>
              <li><button class="en-row">Driftwood <span class="en-row__meta">Episode 5</span></button></li>
            </ul>''', wide=True, copy=True),
        ex("One button, focused", rows(action_row("SD card › Films", "62 videos", ONE_BUTTON, focused=True,
                                                  describe="row-one-button-focused")), wide=True),
        ex("One button, not focused", rows(action_row("SD card › Films", "62 videos", ONE_BUTTON,
                                                      describe="row-one-button")), wide=True),
        ex("Two buttons, focused", rows(action_row("Orchard Weather", "2 videos in 2 folders", TWO_BUTTONS, focused=True)),
           wide=True),
        ex("Two buttons, not focused", rows(action_row("Orchard Weather", "2 videos in 2 folders", TWO_BUTTONS)), wide=True),
        ex("Message at the end, focused", rows(trailing_row(*USED_FOLDER, focused=True)), wide=True, copy=True),
        ex("Message at the end, not focused", rows(trailing_row(*USED_FOLDER)), wide=True),
        ex("Narrow box, message under the text", rows(trailing_row(*USED_FOLDER[:3], focused=True))),
        ex("Long title next to the buttons", rows(action_row(
            "Lighthouse Keepers of the Long Winter, with the extra scenes from the festival screening",
            "2 videos in 2 folders", TWO_BUTTONS, focused=True)), wide=True),
        ex("Narrow box, buttons under the text", rows(
            action_row("Copper Tide Rising", "1 video", TWO_BUTTONS),
            action_row("Orchard Weather", "2 videos in 2 folders", TWO_BUTTONS, focused=True))),
        ex("Rows with buttons", rows(
            action_row("Copper Tide Rising", "1 video", TWO_BUTTONS),
            action_row("Orchard Weather", "2 videos in 2 folders", TWO_BUTTONS, focused=True),
            action_row("Driftwood", "5 videos in 1 folder", TWO_BUTTONS)), wide=True, copy=True),
     ]),
    ("tile", "Tile",
     "A video on a shelf: a paused frame, how much has been watched, and its title.", "", [
        ex("Default", tile("Copper Tide Rising", 3), "center", wide=True),
        ex("Focused", tile("Copper Tide Rising", 3, focused=True), "center", wide=True),
        ex("Shelf, large tile focused", '<div class="en-shelf">\n'
           + indent(tile("Lighthouse Keepers of the Long Winter", 34, large=True, focused=True)) + "\n"
           + indent(tile("Driftwood · Episode 5", 18)) + "\n"
           + indent(tile("Orchard Weather · Part 1", 11)) + "\n</div>", wide=True, copy=True),
     ]),
    ("button", "Button",
     "Something to press for an action. The primary button is the main action on a screen.",
     "At rest a button is the solid control grey, on the page, in the action bar, in dialogs and pickers and over a "
     "picture, and a disabled one is a step darker than what is behind it. The buttons in a row's actions take the On "
     "row variant by themselves: see-through white, so they stay a step lighter than the row, focused or not; "
     "focused, they look like any other button. The primary button is the accent colour until it is focused; focused, "
     "every button is cream on its accent underside. On a controller, set data-pressed=\"true\" while A is held, since a stylesheet "
     "can't see a controller's press; without it, only that movement is missing.", [
        ex("Default", '<button class="en-button">Rescan library</button>', "start", copy=True),
        ex("Focused", '<button class="en-button" data-focused="true">Rescan library</button>', "raised start"),
        ex("Primary", '<button class="en-button en-button--primary">Scan my folders</button>', "raised start", copy=True),
        ex("Primary, focused", '<button class="en-button en-button--primary" data-focused="true">Scan my folders</button>', "raised start"),
        ex("Icon", '<button class="en-button en-button--icon" aria-label="More">&#8943;</button>', "raised start", copy=True),
        ex("Icon, focused", '<button class="en-button en-button--icon" aria-label="More" data-focused="true">&#8943;</button>', "raised start"),
        ex("Pressed", '<button class="en-button" data-focused="true" data-pressed="true">Rescan library</button>', "raised start"),
        ex("Disabled", '<button class="en-button" disabled>Remove</button>', "raised start", copy=True),
        ex("Default, in the action bar", actionbar(), "flush", wide=True),
        ex("Default, over a picture", OVER_PICTURE, "flush", wide=True),
        ex("On row, on a focused row, the first button focused",
           rows(action_row("SD card › Films", "62 videos", TWO_BUTTONS, focused=True)), wide=True, copy=True),
        ex("On row, on a resting row", ON_RESTING_ROW, wide=True),
     ]),
    ("toggle", "Toggle",
     "An on or off switch for a setting. It is a button that says whether it is pressed.", "", [
        ex("Off", TOGGLE.format(on="false", f=""), "raised flush"),
        ex("Off, focused", TOGGLE.format(on="false", f=' data-focused="true"'), "raised flush"),
        ex("On", TOGGLE.format(on="true", f=""), "raised flush", copy=True),
        ex("On, focused", TOGGLE.format(on="true", f=' data-focused="true"'), "raised flush"),
     ]),
    ("progress", "Progress",
     "How far something has got, such as a library scan. Set --value to a percentage.", "", [
        ex("Default", PROGRESS.format(label="Scan my folders", v=40)),
        ex("With head line", '<div>\n  <div class="en-progress__head"><span>40%</span><span>Scanning</span></div>\n  '
           + PROGRESS.format(label="Scan my folders", v=40) + "\n</div>", copy=True),
        ex("Thin, under tiles", PROGRESS.format(label="Watched", v=34).replace('en-progress"', 'en-progress en-progress--thin"')),
     ]),
    ("menu", "Side menu",
     "The list of places down the left of a screen. The current place is marked.",
     "This style guide's own left menu is built from this component.", [
        ex("Default", '<div class="en-menu"><a class="en-menu__item" href="#menu">TV shows</a></div>', "raised flush"),
        ex("Current", '<div class="en-menu"><a class="en-menu__item" href="#menu" aria-current="page">Movies</a></div>', "raised flush"),
        ex("Focused", '<div class="en-menu"><a class="en-menu__item" href="#menu" data-focused="true">TV shows</a></div>', "raised flush"),
        ex("Whole menu", '''
            <ul class="en-menu">
              <li><a class="en-menu__item" href="#menu" aria-current="page">Movies</a></li>
              <li><a class="en-menu__item" href="#menu" data-focused="true">TV shows</a></li>
              <li><a class="en-menu__item" href="#menu">Scan my folders</a></li>
            </ul>''', "raised flush", copy=True),
     ]),
    ("actionbar", "Action bar",
     "A bar across the top of a screen with its buttons on the right. It stays docked and opaque while the content "
     "scrolls underneath. When its buttons don't fit on one line, they wrap onto another and the bar gets taller.",
     "It uses the system's buttons. An icon button always has an accessible name (aria-label). Icons are drawn "
     "as inline SVG with stroke=\"currentColor\", so they turn dark on the cream focus fill.", [
        ex("Default", actionbar(), "flush", wide=True, copy=True),
        ex("Text button focused", actionbar("text"), "flush", wide=True),
        ex("Icon button focused", actionbar("icon"), "flush", wide=True),
     ]),
    ("topbar", "Top bar",
     "A full-width bar pinned to the top of a screen, with its tabs in the middle and L1 and R1 at its two ends, "
     "and an optional title strip above them that says what the person is doing. The content scrolls under it.",
     "It is made of the tabs and the hint bar's shoulder glyphs. It goes through three stages, as in Gaming Mode's "
     "Home: at rest, sitting in the page below something such as a shelf, it has no background and no L1 and R1; "
     "pinned to the top, it is near black with a light shadow and shows L1 and R1; with content under it, the "
     "content shows through it, dimmed and blurred, its shadow is heavier, and the text on the bar itself turns "
     "white. A bar with a title strip is pinned "
     "from the start. enamel-components.js follows the stages, leaves L1 and R1 out where the tabs leave them no "
     "room, and keeps a focused row from being left under the bar. When the app reads L1 or R1, it calls "
     "EnamelUI.tabs.previous() or EnamelUI.tabs.next(), which go round at the ends. With the lighter fallback the "
     "bar is solid near black, with no blur and no shadow. The bright pictures in the examples below are the "
     "guide's own, there to show what the bar does to bright content scrolled under it.", [
        ex("With a title strip", under_bar(topbar(DRIVE_TABS, TASK_TITLE)), "scroll flush", wide=True, copy=True),
        ex("Without a title strip", under_bar(topbar(PLAIN_TABS)), "scroll flush", wide=True, copy=True),
        ex("Without a title strip, drives", under_bar(topbar(DRIVE_TABS), posters=(0,)), "scroll flush", wide=True),
        ex("At rest", under_bar(topbar(PLAIN_TABS), above=SHELF_ABOVE, posters=(0,)), "scroll flush", wide=True),
        ex("Pinned", under_bar(topbar(PLAIN_TABS, attrs=' data-stage="pinned"'), posters=(0,)), "scroll flush",
           wide=True),
        # docs/site.js scrolls this one, so that its bright picture is half under the bar.
        ex("Content under it", under_bar(topbar(DRIVE_TABS, TASK_TITLE, attrs=' data-stage="under"'), posters=(0,)),
           "scroll flush under", wide=True),
        ex("No room for L1 and R1", under_bar(topbar(DRIVE_TABS, attrs=' data-stage="pinned" data-glyphs-fit="false"'),
                                              posters=(0,)),
           "scroll flush narrow"),
     ]),
    ("picker", "Picker dialog",
     "A list of choices over a darkened, blurred screen: actions to take, a setting to choose, or a question to "
     "confirm. It is as wide as its longest row, between a quarter and two thirds of the space it is given; longer "
     "text wraps.",
     "Inside a picker the focused row behaves like a button: cream with dark text, on its accent underside; rows on "
     "a page lift to the control grey instead. enamel-components.js opens it, keeps focus inside, moves with Up and Down (stopping at "
     "the ends), selects with Enter or a tap, and cancels with Escape or the Cancel row.", [
        ex("Row", '<div class="en-picker__rows">' + picker_row("Date added", "Newest first") + '</div>', "start"),
        ex("Row, focused", '<div class="en-picker__rows">' + picker_row("Date added", "Newest first", focused=True)
           + '</div>', "start"),
        ex("Row, pressed", '<div class="en-picker__rows">'
           + picker_row("Date added", "Newest first", focused=True).replace("<button ", '<button data-pressed="true" ')
           + '</div>', "start"),
        ex("Row, current choice", '<div class="en-picker__rows">' + picker_row("Date added", "Newest first", current=True)
           + '</div>', "start"),
        ex("Action list", picker("actions", focus=0), "center", wide=True),
        ex("Choice list, current choice marked", picker("choices", focus=1), "center", wide=True),
        ex("Confirm, Cancel focused first", picker("confirm", focus=1), "center", wide=True),
        ex("Over a screen", dialog(picker("confirm", focus=1), opened=True) + "\n" + HINTS, "screen flush",
           wide=True, copy=True),
     ]),
    ("toast", "Toast",
     "A short message at the bottom right, just above the hint bar. It is as wide as its text, up to a limit. It "
     "stays three seconds after its last update, then leaves. A new one replaces the old.",
     "It never takes focus and never blocks what is under it. role=\"status\" makes screen readers read it "
     "politely. enamel-components.js shows, updates and hides it.", [
        ex("With an icon", toast("Library updated: 3 new films") + "\n" + HINTS, "screen flush", wide=True, copy=True),
        ex("Text only", toast("Rescanning your folders", icon=False) + "\n" + HINTS, "screen flush", wide=True),
        ex("With a progress bar", toast("Rescanning your folders", icon=False, progress=40) + "\n" + HINTS,
           "screen flush", wide=True, copy=True),
     ]),
    ("steplabel", "Step label",
     "A small, muted line above a page title that says how far along a short flow is, such as Step 1 of 3.",
     "Put it inside the title's heading element, so screen readers read the step and the title together as one "
     "heading.", [
        ex("Above a title", steplabel("Step 1 of 3", "Which folder has your movies?"), "start", wide=True, copy=True),
        ex("Long title, narrow box", steplabel("Step 2 of 3", "Which folder has your TV shows and your home videos?"),
           "start"),
     ]),
    ("sectionheader", "Section header",
     "The heading above a group of list rows: the group's name in plain capitals, as large as a row's title, with an "
     "optional icon before it and an optional detail on the right, such as how many it holds.",
     "It never takes focus and has no fill, outline or shadow. Use a heading element. When storage on the device "
     "itself and storage that can be taken out are listed together, the icon and the name tell them apart, never "
     "colour alone: the drive and the card below are Enamel's own. The detail is written as typed and ends where a "
     "row's text ends; when the name and the detail don't fit side by side, the detail moves onto its own line. Its "
     "spacing above and below is its own margin, so put the headers and their lists in a plain box, as below: a box "
     "with a gap of its own adds to it.", [
        ex("Name only", section_header("Other places"), wide=True),
        ex("With an icon", section_header("Internal storage", icon=STORAGE_ICON), wide=True),
        ex("With a detail", section_header("Other places", "2 folders"), wide=True),
        ex("With an icon and a detail", section_header("SD card", "1 suggested folder", CARD_ICON), wide=True,
           copy=True),
        ex("Above list rows", '<div>\n' + section_header("Internal storage", "2 suggested folders", STORAGE_ICON)
           + '\n<ul class="en-rows">\n'
           '  <li><button class="en-row" data-focused="true">Internal storage › Videos › Series <span class="en-row__meta">31 videos in 4 folders</span></button></li>\n'
           '  <li><button class="en-row">Internal storage › Videos › Films <span class="en-row__meta">62 videos</span></button></li>\n'
           '</ul>\n' + section_header("SD card", "1 suggested folder", CARD_ICON) + '\n<ul class="en-rows">\n'
           '  <li><button class="en-row">SD card › Films <span class="en-row__meta">8 videos</span></button></li>\n'
           '</ul>\n</div>', wide=True, copy=True),
        ex("Long name, detail on its own line",
           section_header("SD card in the second slot", "12 suggested folders", CARD_ICON)),
     ]),
    ("badge", "Badge",
     "A small, muted tag: a label on a row, such as the folder already chosen, or after a tab's label.",
     "Only its colours change when its row is focused or its tab is selected, so nothing changes size. Its text "
     "is part of the row's or tab's accessible name.", [
        ex("On a row", '<div class="en-rows">' + badged_row("SD card › Films", "Movies") + '</div>', copy=True),
        ex("On a focused row", '<div class="en-rows">' + badged_row("SD card › Films", "Movies", focused=True) + '</div>'),
        ex("On a focused picker row", '<div class="en-picker__rows">' + picker_row("SD card › Films", focused=True)
           .replace("</button>", ' <span class="en-badge">Movies</span></button>') + '</div>', "start"),
        ex("After a tab", f'<div class="en-tabs" role="tablist">{badged_tab("Library", "Beta")}</div>', "center",
           copy=True),
        ex("After a selected tab", f'<div class="en-tabs" role="tablist">{badged_tab("Library", "Beta", True)}</div>',
           "center"),
        ex("After a tab, keyboard focus", '<div class="en-tabs" role="tablist">'
           + badged_tab("Library", "Beta", True, ' data-demo="focus-visible"') + '</div>', "center"),
        ex("Long text, narrow box", '<div class="en-rows">'
           + badged_row("Internal storage › Videos › Films from the family", "Movies and home videos", focused=True)
           + '</div>'),
     ]),
    ("message", "Message in a row",
     "A line inside a list row, in the error style, that says why this row can't be chosen.",
     "Keep the message element in the row, empty, and put the icon and text in it when it should show: "
     "role=\"status\" makes screen readers read it politely when it appears. While it is empty it takes no space. "
     "It may make its row taller, never wider. The text is white and the icon a red disc with a dark mark, since "
     "red text is too faint on the greys.", [
        ex("Empty, waiting", '<div class="en-rows">' + message_row("SD card › Films", "62 videos") + '</div>'),
        ex("Showing", '<div class="en-rows">' + message_row(
            "SD card › Films", "62 videos", "Already your movies folder. Pick a different one.") + '</div>', copy=True),
        ex("Showing, row focused", '<div class="en-rows">' + message_row(
            "SD card › Films", "62 videos", "Already your movies folder. Pick a different one.", focused=True)
           + '</div>'),
        ex("Long text, narrow box", '<div class="en-rows">' + message_row(
            "SD card › Films › Old", "4 videos",
            "This folder is inside your movies folder, so pick a different one.", focused=True) + '</div>'),
     ]),
    ("destructive", "Destructive row",
     "A list row or picker row for an action that closes, removes or deletes, such as Quit or Remove: a plain row "
     "until it has the focus, then a red face with white text, and an optional icon in front.",
     "Add the destructive class to the row; nothing else about the row changes. Use it for those actions only: red "
     "is a status colour like error, never a second accent. Unfocused it looks exactly like the rows around it. "
     "Focused, its face turns red and rises onto its accent underside, in a list as in a picker, and a press drops "
     "it, still red. Its meta or description is then drawn bold, since white on red is just under 4.5:1 and reads "
     "well only large or bold.", [
        ex("List row", '<div class="en-rows">' + destructive_row("Remove from Continue watching") + '</div>',
           copy=True),
        ex("List row, focused", '<div class="en-rows">'
           + destructive_row("Remove from Continue watching", focused=True) + '</div>'),
        ex("List row, icon and meta", '<div class="en-rows">'
           + destructive_row("Remove this folder", "62 videos", icon=REMOVE_ICON) + '</div>', wide=True, copy=True),
        ex("List row, icon and meta, focused", '<div class="en-rows">'
           + destructive_row("Remove this folder", "62 videos", icon=REMOVE_ICON, focused=True) + '</div>', wide=True),
        ex("List row, pressed", '<div class="en-rows">'
           + destructive_row("Remove this folder", "62 videos", icon=REMOVE_ICON, focused=True, pressed=True)
           + '</div>', wide=True),
        ex("List row, with a message", '<div class="en-rows">'
           + destructive_row("Remove this folder", "62 videos", icon=REMOVE_ICON)
           .replace("</button>", '<span class="en-row__message" role="status" aria-live="polite">'
                    + ERROR_ICON + "It is in use. Close it first.</span></button>") + '</div>', wide=True),
        ex("List row, with a message, focused", '<div class="en-rows">'
           + destructive_row("Remove this folder", "62 videos", icon=REMOVE_ICON, focused=True)
           .replace("</button>", '<span class="en-row__message" role="status" aria-live="polite">'
                    + ERROR_ICON + "It is in use. Close it first.</span></button>") + '</div>', wide=True),
        ex("Picker row", '<div class="en-picker__rows">'
           + picker_row("Quit", "Closes the app", destructive=True, icon=QUIT_ICON) + '</div>', "start"),
        ex("Picker row, focused", '<div class="en-picker__rows">'
           + picker_row("Quit", "Closes the app", destructive=True, icon=QUIT_ICON, focused=True) + '</div>', "start"),
        ex("Picker row, pressed", '<div class="en-picker__rows">'
           + picker_row("Quit", "Closes the app", destructive=True, icon=QUIT_ICON, focused=True, pressed=True)
           + '</div>', "start"),
        ex("Picker row, text only", '<div class="en-picker__rows">'
           + picker_row("Yes, remove", destructive=True) + '</div>', "start"),
        ex("In a menu, not focused", destructive_picker(focus=0), "center", wide=True),
        ex("In a menu, focused", destructive_picker(focus=2), "center", wide=True, copy=True),
        ex("Long text, narrow box", '<div class="en-rows">'
           + destructive_row("Remove this folder and everything Kettle remembers about it", "1,204 videos",
                             icon=REMOVE_ICON, focused=True) + '</div>'),
        ex("Picker row, long text, narrow box", '<div class="en-picker__rows">'
           + picker_row("Remove 2 missing items from the library", "Only the list changes. Your files are never "
                        "touched.", destructive=True, icon=REMOVE_ICON, focused=True) + '</div>', "start"),
     ]),
    ("steps", "Numbered steps",
     "A short list of two to five steps, each with its number in a round mark.",
     "Use an ordered list. When a step wraps, its text lines up after its number.", [
        ex("Three steps", steps(*STEPS_THREE), "start", wide=True, copy=True),
        ex("Two steps", steps("Put the card in.", "Choose Look again."), "start"),
        ex("Long steps, narrow box", steps(*STEPS_THREE), "start"),
     ]),
    ("stat", "Stat panel",
     "A raised panel with one or two counts, each a large number with its word, and under them the folder they "
     "refer to. A stat pair puts two panels side by side.",
     "It never takes focus and has no hover or focus state. role=\"img\" and an aria-label make it one item for "
     "screen readers, so write its whole text in the label. A pair stacks when its panels cannot both fit at their "
     "minimum width. A \"Not set\" panel's second line says which kind it is, so two of them can be told apart.", [
        ex("One count", STATS_MOVIES, copy=True),
        ex("Two counts", STATS_SHOWS, copy=True),
        ex("Zero", stat_panel([(0, "movies")], "SD card › Films")),
        ex("Not set", stat_panel(None, "Movies"), copy=True),
        ex("A pair", stat_pair(STATS_MOVIES, STATS_SHOWS), wide=True, copy=True),
        ex("A pair, one not set", stat_pair(stat_panel(None, "Movies"), STATS_SHOWS), wide=True),
        ex("A pair, narrow box, stacked", stat_pair(STATS_MOVIES, STATS_SHOWS)),
     ]),
    ("note", "Note",
     "One plain line of neutral information under other content. Several can stack.",
     "It never blocks anything, never takes focus and never goes inside a row; a message in a row is for that, in "
     "the error style. The icon is optional and Enamel's own.", [
        ex("Plain", note("12 files in Films look like episodes."), copy=True),
        ex("With an icon", note("12 files in Films look like episodes.", icon=True), copy=True),
        ex("Stacked", NOTES_TWO, wide=True, copy=True),
        ex("Long text, narrow box", note("3 loose files in the TV Shows folder look like films, so they were "
                                         "left out of your shows.", icon=True)),
     ]),
    ("standalone", "Message",
     "A message that stands on its own, outside any row: above a list, or filling an otherwise empty screen. The "
     "error message says something went wrong; the neutral one says something is in progress.",
     "It never takes focus and never blocks anything. Keep it on the page, empty, and put the text in it when it "
     "should show: role=\"status\" makes screen readers read it politely when it appears, and while it is empty it "
     "takes no space. The error is never shown by colour alone: it has the error mark of a message in a row, and its "
     "text stays white, since red text is too faint on the greys. It stays until the problem is gone.", [
        ex("Error", message("Couldn't look in SD card › Films. Put the card back in, then choose Look again.",
                            error=True), copy=True),
        ex("Neutral", message("Rescanning…"), copy=True),
        ex("Empty, waiting", message("", error=True)),
        ex("Above a list", MESSAGE_ABOVE_LIST, wide=True, copy=True),
        ex("Long text, narrow box", message("Couldn't read the folder SD card › Films › Holidays from the summer, "
                                            "because the card was taken out while it was being read.", error=True)),
     ]),
    ("speckle", "Page speckle",
     "Very faint flecks on the page ground, with the occasional one in the accent colour. Put it on an empty area "
     "of the page.",
     "Never put it behind list text, and nothing that can be selected is ever patterned. Text next to it still passes its "
     "contrast check.", [
        ex("An empty area", '<div class="en-speckle" style="min-height: 15rem"></div>', "flush", wide=True, copy=True),
     ]),
    ("layout", "Layout",
     "Two parts a screen is laid out with. The content column centres the content in two thirds of the space, with "
     "room on both sides; where two thirds would be too narrow for a list row, it fills the space less a gutter at "
     "each side. The section band sets the top part of a screen, which says what it is for, on a surface a step "
     "darker than the page, across the full width, with its content in the column.",
     "Bars, such as the hint bar and the action bar, run the full width and never use the column. Put the "
     "section band and the column straight in the screen, outside any padding; the section band needs no column "
     "inside it. Both follow their own space, never the screen, and neither takes focus. The section band is a "
     "plain surface, with no edge or shadow, so it never groups content on its own: its text keeps the contrast "
     "it has on the page.", [
        ex("Section band above list rows, in the column", layout(LAYOUT_ROWS), "flush", wide=True, copy=True),
        ex("Narrow space", layout([("SD card › Films", None, True), ("Videos", None, False)], hints=False), "flush"),
        ex("Section band on its own", '<header class="en-sectionband">\n'
           f'  {steplabel("Step 3 of 3", "No videos found yet")}\n</header>', "flush", wide=True, copy=True),
     ]),
    ("lighter", "Lighter fallback",
     "One switch for devices that stutter: data-en-lighter=\"true\" on the page's root drops the soft shadows and the "
     "lift and press movement, and a top bar's blur and shadow (the bar is solid near black there, and its text keeps the colours it has when pinned instead of turning white while content is under it). Colours, cream focus, the accent underside and the speckle all stay.",
     "Compare the two below, or use the Lighter fallback switch at the bottom of the menu to see the whole guide this way.", [
        ex("Full", '<button class="en-button" data-focused="true">Rescan library</button>', "raised start"),
        ex("Lighter", '<div data-en-lighter="true"><button class="en-button" data-focused="true">Rescan library</button></div>', "raised start"),
     ]),
]

# A top bar to try: a shelf above it, a long list with bright pictures in it
# under it, and three tabs that L1 and R1 (docs/site.js reads them from the
# controller) or two buttons switch.
TOPBAR_TRY = (
    '<p class="site-note">Try it: scroll the list to see the three stages, and the rows and the bright pictures '
    'show through the bar once they pass under it. L1 and R1 on a controller, or the two '
    'buttons under the list, select the previous and the next tab, going round at the ends; holding one switches '
    'once.</p>\n<div class="site-stage site-stage--scroll site-stage--flush">\n'
    + under_bar(topbar(PLAIN_TABS + ['<button class="en-tab" role="tab" aria-selected="false">Home videos '
                                     '<span class="en-tab__count">12</span></button>'], ident="try-topbar"),
                rows=SCROLL_ROWS, above=SHELF_ABOVE, posters=(0, 4))
    + '\n</div>\n<div class="site-actions">'
    '<button class="en-button" data-turn-tab="previous" data-tabs="try-topbar">Previous tab (L1)</button>'
    '<button class="en-button" data-turn-tab="next" data-tabs="try-topbar">Next tab (R1)</button></div>')

# Live demos after a section's examples, run by components/enamel-components.js.
EXTRA = {
    "base": POINTER_SWITCH,
    "picker": '<p class="site-note">Try it:</p>' + open_buttons("try") + "\n" + live_pickers("try"),
    "toast": '<p class="site-note">Try it:</p>' + TOAST_BUTTONS,
    "topbar": TOPBAR_TRY,
}

# The examples drawn in both looks, by caption: each component at rest and
# focused, where it can be. Base and the lighter fallback are not components.
BOTH_LOOKS = {
    "hintbar": ["Default"],
    "tabs": ["Row of tabs", "Row of drives"],
    "row": ["Stacked rows", "Rows with buttons", "Message at the end, focused"],
    "tile": ["Focused", "Shelf, large tile focused"],
    "button": ["Default", "Focused", "Primary", "Pressed"],
    "toggle": ["Off", "On, focused"],
    "progress": ["With head line"],
    "menu": ["Whole menu"],
    "actionbar": ["Text button focused"],
    "topbar": ["With a title strip", "Content under it"],
    "picker": ["Action list"],
    "toast": ["With a progress bar"],
    "steplabel": ["Above a title"],
    "sectionheader": ["Above list rows"],
    "badge": ["On a row", "On a focused row"],
    "message": ["Showing", "Showing, row focused"],
    "destructive": ["List row", "List row, focused"],
    "steps": ["Two steps"],
    "stat": ["Two counts"],
    "note": ["With an icon"],
    "standalone": ["Error", "Neutral"],
    "speckle": ["An empty area"],
    "layout": ["Section band above list rows, in the column"],
}
LOOKS = [("enamel", "Enamel"), ("baseline", "Baseline")]

MENU_SECTIONS = [(sid, name) for sid, name, *_ in SECTIONS]


def enamel_again():
    """The styles that keep an Enamel example in the Enamel look while the menu's
    Look switch has put the whole page in the baseline look. In an app nothing
    inside the baseline look can switch back; only this comparison needs to. The
    tokens' values come from tokens/enamel.css, and the component variables
    from the baseline rule in the components file, so neither can drift. The
    variables the lighter fallback empties are left to it while it is on."""
    tokens = {t["name"]: t["value"] for t in en.all_tokens(en.load())}
    with open(os.path.join(en.ROOT, "components", "enamel-components.css"), encoding="utf-8") as f:
        css = f.read()

    def block(selector):
        body = re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", css, flags=re.M).group(1)
        return dict(re.findall(r"(--en-c-[a-z-]+):\s*([^;]+);", body))
    variables, lighter = block('[data-en-look="baseline"]'), block('[data-en-lighter="true"]')
    rules = [("", {n: tokens[n] for n in en.looks()["baseline"]} | {n: v for n, v in variables.items() if n not in lighter}),
             (':not([data-en-lighter="true"])', {n: v for n, v in variables.items() if n in lighter})]
    return "\n".join(f':root[data-en-look="baseline"]{extra} .site-looks [data-en-look="enamel"] {{\n'
                     + "\n".join(f"  {n}: {v};" for n, v in values.items()) + "\n}" for extra, values in rules)


def both_looks(sid, examples):
    """The section's examples named in BOTH_LOOKS, each in the two looks."""
    by_caption = {x["caption"]: x for x in examples}
    pairs = [state({**by_caption[c], "caption": f"{c}, {name}", "wide": False}, look)
             for c in BOTH_LOOKS[sid] for look, name in LOOKS]
    return ['<p class="site-note">In both looks:</p>', '<div class="site-looks">\n' + "\n".join(pairs) + "\n</div>"]


def state(x, look=None):
    cls = "site-state site-state--wide" if x["wide"] else "site-state"
    attr = f' data-en-look="{look}"' if look else ""
    st = "site-stage" + "".join(f" site-stage--{s}" for s in x["stage"].split())
    return (f'<figure class="{cls}"{attr}><div class="{st}">\n{x["html"]}\n</div>'
            f'<figcaption>{html.escape(x["caption"])}</figcaption></figure>')


def section(sid, name, purpose, note, examples):
    out = [f'<section id="{sid}">', f"<h2>{html.escape(name)}</h2>", f"<p>{html.escape(purpose)}</p>",
           f'<p class="site-note site-motion-note">{html.escape(MOTION[sid])}</p>']
    if note:
        out.append(f'<p class="site-note">{html.escape(note)}</p>')
    out.append('<div class="site-states">\n' + "\n".join(state(x) for x in examples) + "\n</div>")
    if sid in BOTH_LOOKS:
        out += both_looks(sid, examples)
    copy = "\n\n".join(x["html"] for x in examples if x["copy"])
    out.append(f'<pre class="site-code"><code>{html.escape(copy)}</code></pre>')
    if sid in EXTRA:
        out.append(EXTRA[sid])
    out.append("</section>")
    return "\n".join(out)


def page(menu_block):
    body = "\n".join(section(*s) for s in SECTIONS)
    main = f"""<h1>Components</h1>
<p>The Enamel components, in <code>components/enamel-components.css</code>. Link it after
<code>tokens/enamel.css</code>. The picker dialog and the toast also use <code>components/enamel-components.js</code>
for their behaviour; they look right without it. State comes from standard attributes (<code>aria-selected</code>,
<code>aria-pressed</code>, <code>aria-current</code>, <code>disabled</code>), and focus shows on keyboard focus
or on <code>data-focused="true"</code>. A press from a controller is <code>data-pressed="true"</code>.</p>
<p class="site-note">The examples are shown side by side to compare states, so several look focused at once.
In an app, only one element shows focus at a time. The examples move as they would in an app; the
<a href="motion.html">Motion page</a> has working demos.</p>
<p class="site-note">Enamel has two looks, the Enamel look and the plainer baseline look. Under each component's examples
it is shown in both, side by side; the Look switch at the bottom of the menu changes everything else on the page.</p>
<p class="site-note">An app's Steam library artwork, in the same look, comes from the app artwork kit: see the
<a href="artwork.html">App artwork page</a>.</p>
{body}"""
    return frame("Enamel components", "tools/components_page.py", menu_block, main, style=enamel_again())
