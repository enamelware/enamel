#!/usr/bin/env python3
# Copyright (c) 2026 Mario Carabotta
# SPDX-License-Identifier: MIT
"""Say whether an accent colour and its ink are readable in Enamel.

    python3 tools/check_accent.py EE8A72 0E141B

The first colour is the accent, the second its ink (the colour of text on top
of it). It runs the checks Enamel's own accents must pass, which live with
their limits in enamel_tokens.py, and says in plain words how each one went.
Exits 0 when all passed, 1 when any failed, 2 when a value isn't a colour.
Needs only Python's standard library, enamel_tokens.py and tokens/enamel.css.
"""
import math, re, sys
import enamel_tokens as en

ACCENT, INK = "--en-accent-own", "--en-accent-own-ink"  # stand-ins; not real tokens

# What each check in enamel_tokens.accent_checks is called here, and what helps when it fails.
LIGHTER = "A lighter accent is easier to read there."
DISTINCT = "It could be mistaken for {}; a clearly different colour avoids that."
WORDS = {
    "on --en-surface-page": ("The accent on the page", LIGHTER),
    "on --en-surface-raised": ("The accent on raised surfaces, such as rows and panels", LIGHTER),
    "on --en-surface-control": ("The accent on controls, such as a selected tab", LIGHTER),
    f"{INK} on the accent": ("The ink on the accent", "An ink that stands out more, usually a very dark one, is easier to read."),
    "distance from --en-green": ("The accent next to the success green", DISTINCT.format("success")),
    "distance from --en-yellow": ("The accent next to the warning yellow", DISTINCT.format("a warning")),
    "distance from --en-red": ("The accent next to the error red", DISTINCT.format("an error")),
}

USAGE = """Give two colours: the accent, then its ink (the colour of text on top of it). For example:
  python3 tools/check_accent.py EE8A72 0E141B
Leave out the # or put each colour in quotes: without quotes, # hides the rest of the line."""


def parse(value):
    """A colour as #RRGGBB, or None if it isn't one."""
    m = re.fullmatch(r"#?([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})", value.strip())
    if not m:
        return None
    digits = m.group(1)
    return "#" + (digits if len(digits) == 6 else "".join(c * 2 for c in digits)).upper()


def check(accent, ink):
    """[(line, passed)], one per check, for two #RRGGBB colours."""
    own = {"key": "", "title": "", "tokens": [{"name": ACCENT, "value": accent}, {"name": INK, "value": ink}]}
    out = []
    for what, value, need, ok in en.accent_checks(en.load() + [own], {"token": ACCENT, "ink": INK}):
        name, advice = WORDS[what]
        shown = math.floor(value * 100) / 100  # rounded down, so a near miss never reads as a pass
        if what.startswith("distance"):
            line = f"{name}: colour difference {shown:.2f}, needs at least {need:g}"
            miss = f"too close by {need - shown:.2f}"
        else:
            line = f"{name}: contrast {shown:.2f} to 1, needs at least {need:g} to 1"
            miss = f"too low by {need - shown:.2f}"
        out.append((f"  passed  {line}." if ok else f"  FAILED  {line}: {miss}. {advice}", ok))
    return out


def main(args):
    if len(args) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    colours = [parse(a) for a in args]
    for given, colour in zip(args, colours):
        if colour is None:
            print(f"{given!r} isn't a colour this checker can read. Write it as six digits from 0 to 9 and A to F, "
                  "for example EE8A72.", file=sys.stderr)
    if None in colours:
        return 2
    print(f"Checking the accent {colours[0]} with the ink {colours[1]} (the colour of text on top of it).\n")
    results = check(*colours)
    for line, _ in results:
        print(line)
    failed = sum(not ok for _, ok in results)
    if failed:
        print(f"\n{failed} of {len(results)} checks failed: this accent isn't ready to use.")
        return 1
    print(f"\nAll {len(results)} checks passed: this accent is ready to use.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
