"""Galmuri7 made one row taller for the book spines and pots (v11).

Each glyph gets one extra row inside its x-height band: the row that is a
repeat of its neighbour (a run of vertical stems) nearest the band's middle
is doubled, so curves and crossbars stay one pixel. x-height 6, caps 8,
descenders unchanged. Widths are the same as Galmuri7."""
from pixfont import FONT


def _stretch(g):
    rows = g["rows"]
    if not rows:
        return rows
    top_off = g["yo"] + g["h"] - 1            # row 0's height above the baseline
    # rows in the x band: height above baseline 0..4
    band = [i for i in range(len(rows)) if 0 <= top_off - i <= 4]
    if len(band) < 3:
        return rows
    mid = top_off - 2                          # row index at x-band middle
    cands = [i for i in band if i + 1 < len(rows) and rows[i] == rows[i + 1] and (top_off - i - 1) >= 0]
    cands += [i for i in band if i - 1 >= 0 and rows[i] == rows[i - 1]]
    if not cands:
        cands = [i for i in band if 1 <= top_off - i <= 3 and sum(rows[i]) <= 2 and
                 (rows[i][0] or rows[i][-1])]
    if not cands:
        cands = [mid]
    i = min(cands, key=lambda k: (abs(k - mid), k))
    return rows[:i + 1] + [rows[i]] + rows[i + 1:]


TALL = {}
for ch, g in FONT.items():
    rows = _stretch(g)
    grew = len(rows) - len(g["rows"])
    TALL[ch] = dict(g, rows=rows, h=g["h"] + grew)   # extra row added above the baseline


def text_width(s):
    return sum(TALL[ch]["dw"] for ch in s) - 1


def text_pixels(s, x=0, base=0):
    """(x, y) pixels; base = baseline row (bottom row of capitals)."""
    out, pen = [], x
    for ch in s:
        g = TALL[ch]
        top = base - (g["yo"] + g["h"] - 1)
        for r, row in enumerate(g["rows"]):
            for c, on in enumerate(row):
                if on:
                    out.append((pen + g["xo"] + c, top + r))
        pen += g["dw"]
    return out
