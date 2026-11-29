"""Fit any language name on its pot. The name is shortened only when it has
to be: hanging pots (slots 6-9) have a width limit, and the five sill pots
share one row."""
import artdata
import icons
from pixfont import FONT, text_width

SHORT = {"JavaScript": "JS", "TypeScript": "TS", "PowerShell": "PS", "Objective-C": "ObjC",
         "Objective-C++": "ObjC++", "Assembly": "ASM", "PLpgSQL": "SQL", "CoffeeScript": "Coffee",
         "Common Lisp": "Lisp", "Emacs Lisp": "Elisp", "Visual Basic .NET": "VB",
         "Vim Script": "Vim", "Starlark": "Bzl"}
HANG_MAX = 36            # text px on a hanging pot
SILL_X0, SILL_X1, GAP, FIRST_MIN = 200, 411, 3, 38


def _clip(name, room):
    s = "".join(ch for ch in SHORT.get(name, name) if ch in FONT) or "?"
    while len(s) > 1 and text_width(s) > room:
        s = s[:-1].rstrip()
    return s


def _plan(langs):
    out = {n: "".join(ch for ch in n if ch in FONT) or "?" for n in langs}
    for n in langs[5:9]:
        if text_width(out[n]) > HANG_MAX:
            out[n] = _clip(n, HANG_MAX)

    def row():
        w = [text_width(out[n]) + 8 if len(out[n]) > 1 else 14 for n in langs[:5]]
        if w:
            w[0] = max(w[0], FIRST_MIN)
        return SILL_X0 + sum(w) + GAP * (len(w) - 1)

    room = 48
    while row() > SILL_X1:
        longest = max(langs[:5], key=lambda n: text_width(out[n]))
        if longest in SHORT and out[longest] == longest:
            out[longest] = SHORT[longest]
        else:
            room = text_width(out[longest]) - 1
            out[longest] = _clip(longest, room)
    return out


LABELS = _plan(artdata.load()["languages"][:9])


def label(name):
    return LABELS.get(name, name)


def height(name, wd, slot_height):
    """The slot's pot height, taller only if this icon + name need more rows."""
    ih = len(icons.POT.get(name, icons.OTHER))
    return max(slot_height, ih + 15 + (1 if wd >= 26 else 0))
