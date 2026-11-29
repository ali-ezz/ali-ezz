"""Furniture and props: bookshelf (skills), desk, monitor (stats), lamp,
windowsill plants (languages), framed print (quote), chair, cat, tea."""
import math
from pathlib import Path
import numpy as np
import core
from core import *
from pixfont import FONT, text_width, text_pixels
import room
import plants
import potfit
import statfit

import artdata

DATA = artdata.load()
LANGS = DATA["languages"][:9]          # the 9 pots: slots 0-4 sill, 5-8 hanging
SKILLS = DATA["skills"]                # approved skills only (see ../skills.json)

w_, wl_, k_ = R["wood"], R["wall"], R["sky"]
if DAY:
    wl_ = R["dwall"]          # the wall surface is cream plaster by day


def hash01(x, y, s=0):
    return float(room.hash01(x, y, s))


def lit(base, x, y, amount=1.0):
    return base + amount * float(lamp_light(x, y))


# ======================================================================
# text helpers
def vtext_pixels(s, x_right, y_top):
    """Text running top->bottom (rotated 90 deg clockwise, letter tops face
    right). x_right is the column of the cap tops; returns pixel list."""
    out = []
    for (u, v) in text_pixels(s, 0, 6):        # v: 0 = cap top row, 6 = baseline
        out.append((x_right - v, y_top + u))
    return out


def paint_text(pixels, c, shadow=None, sdx=-1, sdy=1, protect=None):
    pset = set(pixels)
    if shadow is not None:
        for (x, y) in pixels:
            sx, sy = x + sdx, y + sdy
            if (sx, sy) not in pset:
                px(sx, sy, shadow)
    for (x, y) in pixels:
        px(x, y, c)


# ======================================================================
# BOOKSHELF
SH_X0, SH_X1 = 4, 134
SH_Y0, SH_Y1 = 22, 476
BOARD = 5
INNER_X0, INNER_X1 = SH_X0 + 7, SH_X1 - 7


def shelf_rows():
    top = SH_Y0 + 10
    bottom = SH_Y1 - 14
    n = 6
    avail = bottom - top - (n - 1) * BOARD
    hgt = avail // n
    rows = []
    y = top
    for i in range(n):
        rows.append((y, y + hgt - 1))
        y += hgt + BOARD
    return rows


BOOK_RAMPS = [
    ("red", 1, 3, "brass"), ("blue", 1, 3, "brass"), ("green", 1, 3, "brass"),
    ("wood", 2, 4, "brass"), ("brass", 1, 3, "ink"), ("metal", 2, 4, "paper"),
    ("paper", 0, 2, "wood"), ("red", 2, 4, "paper"), ("blue", 2, 4, "paper"),
    ("green", 2, 4, "paper"), ("wood", 3, 5, "paper"), ("scr", 1, 3, "brass"),
]


def book_colors(i):
    name, lo, hi, txt = BOOK_RAMPS[i % len(BOOK_RAMPS)]
    ramp = R[name]
    return ramp, lo, hi, txt


def draw_upright_book(x0, ybot, wd, ht, label, ci, tilt_light=0.0):
    ramp, lo, hi, txtname = book_colors(ci)
    y0 = ybot - ht + 1
    L = float(lamp_light(x0 + wd, (y0 + ybot) / 2))
    boost = 1 if L > 0.30 else 0
    base = min(len(ramp) - 1, lo + 1 + boost)
    dark = ramp[max(0, lo + boost - 1)] if lo + boost - 1 >= 0 else INK
    mid = ramp[min(len(ramp) - 1, lo + boost)]
    main = ramp[base]
    hil = ramp[min(len(ramp) - 1, hi + boost)]
    for x in range(x0, x0 + wd):
        u = (x - x0) / max(1, wd - 1)
        for y in range(y0, ybot + 1):
            if u < 0.12:
                c = dark
            elif u < 0.3:
                c = mid
            elif u > 0.86:
                c = hil if L > 0.12 else main
            else:
                c = main
            px(x, y, c)
    # rounded top corners + top edge (cloth worn lighter)
    px(x0, y0, get(x0, y0 - 1)); px(x0 + wd - 1, y0, get(x0 + wd - 1, y0 - 1))
    hline(x0 + 1, x0 + wd - 2, y0, mid)
    # head / tail bands (gilt or dark), 2 rows
    band = R["brass"][3] if txtname != "brass" else ramp[lo]
    if txtname == "ink":
        band = R["brass"][1]
    room_for_bands = (ht - text_width(label)) >= 16 if label else True
    for yb in ((y0 + 3, ybot - 4) if room_for_bands else ()):
        for x in range(x0 + 2, x0 + wd - 2):
            px(x, yb, band if (x - x0) % 5 else ramp[lo])
    # wear specks
    for j in range(3):
        sx = x0 + 2 + int(hash01(x0, j, 5) * (wd - 4))
        sy = y0 + 5 + int(hash01(j, x0, 6) * (ht - 10))
        px(sx, sy, mid)
    # title, centred along the spine
    if label:
        tw = text_width(label)
        ytop = y0 + (ht - tw) // 2
        xr = x0 + (wd + 7) // 2                  # caps centred, descenders toward the shadow side
        pix = vtext_pixels(label, xr, ytop)
        if txtname == "brass":
            tc, sc = R["brass"][4] if L > 0.2 else R["brass"][3], ramp[max(0, lo - 1)] if lo > 0 else INK
        elif txtname == "ink":
            tc, sc = R["brass"][0], None
        elif txtname == "paper":
            tc, sc = R["paper"][3] if L > 0.15 else R["paper"][2], ramp[max(0, lo - 1)] if lo > 0 else INK
        else:  # wood on paper books
            tc, sc = R["wood"][2], None
        paint_text(pix, tc, sc, sdx=-1, sdy=0)
    # contact shadow on the shelf
    px(x0 + wd, ybot, INK)


def draw_lying_book(x0, ybot, ln, th, label, ci):
    ramp, lo, hi, txtname = book_colors(ci)
    y0 = ybot - th + 1
    L = float(lamp_light(x0 + ln, y0))
    boost = 1 if L > 0.30 else 0
    main = ramp[min(len(ramp) - 1, lo + 1 + boost)]
    mid = ramp[lo + boost]
    dark = ramp[lo - 1] if lo > 0 else INK
    hil = ramp[min(len(ramp) - 1, hi + boost)]
    for y in range(y0, ybot + 1):
        v = (y - y0) / max(1, th - 1)
        for x in range(x0, x0 + ln):
            c = main
            if v < 0.12:
                c = hil
            elif v > 0.85:
                c = dark
            elif v > 0.7:
                c = mid
            px(x, y, c)
    # rounded spine ends
    px(x0, y0, get(x0 - 1, y0)); px(x0, ybot, get(x0 - 1, ybot))
    px(x0 + ln - 1, y0, get(x0 + ln, y0)); px(x0 + ln - 1, ybot, get(x0 + ln, ybot))
    # bands near both ends
    band = R["brass"][3] if txtname != "brass" else ramp[lo]
    for xb in (x0 + 3, x0 + ln - 4):
        for y in range(y0 + 2, ybot - 1):
            px(xb, y, band)
    if label:
        tw = text_width(label)
        tx = x0 + (ln - tw) // 2
        base = y0 + 1 + 6
        pix = text_pixels(label, tx, base)
        if txtname in ("brass",):
            tc, sc = R["brass"][4], dark
        elif txtname == "paper":
            tc, sc = R["paper"][3], dark
        elif txtname == "ink":
            tc, sc = R["brass"][0], None
        else:
            tc, sc = R["wood"][2], None
        paint_text(pix, tc, sc, sdx=0, sdy=1)


def bookshelf():
    w = w_
    rows = shelf_rows()
    # back panel of each compartment: dark wood planks with AO under each board
    for (ya, yb) in rows:
        for y in range(ya, yb + 1):
            for x in range(INNER_X0, INNER_X1 + 1):
                v = 0.18 + 0.35 * float(lamp_light(x + 30, y)) - 0.25 * max(0, 1 - (y - ya) / 10.0)
                v += 0.04 * ((x - INNER_X0) % 24 == 0) * -1
                c = ramp_q(v, w[0:4], x, y, 0.5)
                if (x - INNER_X0) % 24 == 0:
                    c = w[0]
                px(x, y, c)
    # carcass sides
    for x in range(SH_X0, SH_X1 + 1):
        if INNER_X0 <= x <= INNER_X1:
            continue
        for y in range(SH_Y0, SH_Y1 + 1):
            right = x > INNER_X1
            u = (x - SH_X0) if not right else (SH_X1 - x)
            v = 0.32 + 0.6 * float(lamp_light(x, y)) * (1.3 if right else 0.4)
            v += 0.05 * math.sin(y * 0.13 + x * 1.7) + 0.03 * math.sin(y * 0.41 + x)
            if u == 0:
                v -= 0.25
            if (right and u == 1) or (not right and u == 6):
                v += 0.18 if right else -0.12
            px(x, y, ramp_q(v, w[1:8], x, y, 0.5))
    # cornice on top (projecting moulding)
    for y in range(SH_Y0 - 4, SH_Y0 + 10):
        for x in range(SH_X0 - 3, SH_X1 + 4):
            if y < SH_Y0 and (x < SH_X0 - 1 + (y - SH_Y0 + 4) // 2 or x > SH_X1 + 1 - (y - SH_Y0 + 4) // 2 + 2):
                continue
            v = 0.42 + 0.4 * float(lamp_light(x, y + 40))
            if y in (SH_Y0 - 4, SH_Y0 + 3):
                v += 0.25
            if y in (SH_Y0 + 1, SH_Y0 + 9):
                v -= 0.3
            px(x, y, ramp_q(v, w[1:8], x, y, 0.5))
    # boards (front edge lit, top surface thin highlight, shadow underneath)
    for i, (ya, yb) in enumerate(rows[1:]):
        y0 = ya - BOARD
        for y in range(y0, ya):
            for x in range(INNER_X0, INNER_X1 + 1):
                v = 0.45 + 0.5 * float(lamp_light(x + 20, y))
                if y == y0:
                    v += 0.22
                if y == ya - 1:
                    v -= 0.35
                v += 0.04 * math.sin(x * 0.3 + i)
                px(x, y, ramp_q(v, w[1:8], x, y, 0.5))
    # plinth
    for y in range(SH_Y1 - 13, SH_Y1 + 1):
        for x in range(SH_X0, SH_X1 + 1):
            v = 0.34 + 0.45 * float(lamp_light(x, y))
            if y == SH_Y1 - 13:
                v += 0.2
            if y == SH_Y1 - 12:
                v -= 0.2
            if y == SH_Y1 - 6:
                v -= 0.15
            px(x, y, ramp_q(v, w[1:8], x, y, 0.5))
    # floor contact shadow
    hline(SH_X0 - 2, SH_X1 + 4, SH_Y1 + 1, INK)
    for x in range(SH_X0 - 3, SH_X1 + 8, 2):
        px(x, SH_Y1 + 2, w[0])

    # ------------------------------------------------ books (all lying flat)
    import books13
    books13.shelf_books()




# covers: (ramp, darkest index used, "cloth" | "leather", stamping: "gold" | "ink")
FLAT_CLOTH = [
    ("red", 1, "leather", "gold"), ("blue", 1, "cloth", "gold"), ("green", 1, "leather", "gold"),
    ("paper", 1, "cloth", "ink"), ("wood", 2, "leather", "gold"), ("purple", 0, "cloth", "gold"),
    ("brass", 2, "cloth", "ink"), ("slate", 0, "cloth", "gold"), ("scr", 1, "leather", "gold"),
    ("metal", 1, "cloth", "gold"), ("pink", 0, "cloth", "gold"), ("blue", 2, "leather", "gold"),
    ("red", 2, "cloth", "gold"), ("green", 2, "cloth", "gold"), ("wood", 3, "cloth", "gold"),
]


def shelf_warm(x, y):
    """Light on the shelf: the lamp from the right, warmer toward the right."""
    return min(0.22, 1.0 * float(lamp_light(x, y))) + 0.10 * (x - INNER_X0) / float(INNER_X1 - INNER_X0)






def upright_plain(x0, ybot, wd, ht, ci, lean=0):
    """Plain upright book, no title: spine with head and tail bands, rounded
    top; lean > 0 tips the top to the left by that many px over its height."""
    rn, lo, kind, stamp = FLAT_CLOTH[(ci * 5 + 3) % len(FLAT_CLOTH)]
    ramp = R[rn]
    sub = ([INK] + ramp) if lo == 0 else ramp[lo - 1:]
    y0 = ybot - ht + 1
    pts = []
    for y in range(y0, ybot + 1):
        sh = int(round(lean * (ybot - y) / max(1, ht - 1)))
        for x in range(x0 - sh, x0 - sh + wd):
            u = (x - (x0 - sh)) / max(1, wd - 1)
            v = 0.32 + 0.45 * math.sin(min(1.0, u * 1.15) * math.pi) * 0.9 + shelf_warm(x, y)
            if u > 0.8:
                v += 0.1
            c = int(ramp_q(v, sub, x, y, 0.3))
            if y in (y0 + 3, ybot - 4) or (kind == "leather" and y in (y0 + 5, ybot - 6)):
                c = R["brass"][3] if stamp == "gold" else sub[1]
            px(x, y, c)
        pts.append((x0 - sh, x0 - sh + wd - 1, y))
    a, b_, _ = pts[0]
    px(a, y0, get(a - 1, y0)); px(b_, y0, get(b_ + 1, y0))
    hline(a + 1, b_ - 1, y0, sub[min(len(sub) - 1, 3)])
    return pts


def candle(cx, ybot):
    """Short cream candle in a brass dish, unlit."""
    p, b = R["paper"], R["brass"]
    hline(cx - 4, cx + 4, ybot, b[1]); hline(cx - 3, cx + 3, ybot - 1, b[3]); px(cx - 3, ybot - 1, b[4])
    for y in range(ybot - 10, ybot - 1):
        for x in range(cx - 2, cx + 2):
            c = p[3] if x == cx + 1 else p[2] if x >= cx - 1 else p[1]
            px(x, y, c)
    px(cx - 1, ybot - 10, p[3]); px(cx + 1, ybot - 9, p[3])          # melted rim
    px(cx, ybot - 11, R["ink"][0]); px(cx, ybot - 12, R["wood"][1])  # wick


def succulent(cx, ybot):
    """Tiny terracotta pot with a succulent rosette."""
    cl = [w_[2], w_[3], R["cat"][1], R["cat"][2]]
    for i, y in enumerate(range(ybot - 6, ybot + 1)):
        half = 4 if i < 2 else 3
        for x in range(cx - half, cx + half + 1):
            u = (x - cx) / float(half)
            c = cl[3] if u > 0.4 else cl[2] if u > -0.4 else cl[1]
            if i == 1:
                c = cl[0]
            px(x, y, c)
    g = R["green"]
    for (dx, dy, c) in ((-4, -8, 4), (-3, -9, 5), (-2, -10, 5), (-1, -11, 6), (0, -12, 6), (1, -11, 7),
                        (2, -10, 6), (3, -9, 6), (4, -8, 5), (-2, -8, 3), (-1, -9, 4), (0, -9, 5),
                        (1, -9, 5), (2, -8, 4), (0, -10, 6), (-1, -10, 5), (1, -10, 6), (-3, -8, 3), (3, -8, 4),
                        (0, -11, 7), (-1, -12, 5), (1, -12, 6), (0, -13, 7)):
        px(cx + dx, ybot + dy + 1, g[c])


def shade_behind(xa, xb, ya, yb, n=1):
    for y in range(ya, yb + 1):
        for x in range(max(xa, INNER_X0), min(xb, INNER_X1) + 1):
            px(x, y, darken(get(x, y), n))





def hourglass(cx, ybot):
    b, p = R["brass"], R["paper"]
    rows = ["abbbbbbba",
            " c.....c ",
            " c.sss.c ",
            " c .s. c ",
            " c  s  c ",
            " c .s. c ",
            " c .ss.c ",
            " c.ssss c",
            "abbbbbbba"]
    rows = [r.ljust(9) for r in rows]
    sprite(rows, cx - 4, ybot - 9 + 1, {"a": b[1], "b": b[3], "c": b[2], ".": R["metal"][4], "s": p[2]})
    hline(cx - 4, cx + 5, ybot + 1, INK)


def jar(cx, ybot):
    """Glazed ceramic jar, teal glaze with a lit rim."""
    s = R["scr"]
    for y in range(ybot - 16, ybot + 1):
        t = (y - (ybot - 16)) / 16.0
        half = 3 + 3.2 * math.sin(min(1, t * 1.3) * math.pi * 0.9) if t > 0.15 else 3
        for x in range(int(cx - half), int(cx + half) + 1):
            u = (x - cx) / max(1.0, half)
            v = 0.55 + 0.45 * u * -1 * 0.0 + 0.35 * u - 0.15 * t
            c = ramp_q(v, [s[1], s[2], s[3], s[4]], x, y, 0.3)
            px(x, y, int(c))
    hline(cx - 3, cx + 3, ybot - 16, s[4])
    px(cx + 2, ybot - 10, s[5]); px(cx + 2, ybot - 9, s[5])
    hline(cx - 4, cx + 6, ybot + 0, INK)


def bookend(x, ybot):
    b = R["brass"]
    rect(x, ybot - 14, x + 2, ybot, b[2])
    vline(x + 2, ybot - 14, ybot, b[3])
    px(x, ybot - 14, b[4]); hline(x, x + 6, ybot, b[1])


def box_stack(x, ybot):
    """Two small wooden boxes with brass clasps."""
    r = R["red"]
    rect(x, ybot - 7, x + 10, ybot, w_[4]); hline(x, x + 10, ybot - 7, w_[6]); vline(x, ybot - 7, ybot, w_[3])
    px(x + 5, ybot - 4, R["brass"][4])
    rect(x + 1, ybot - 13, x + 9, ybot - 8, r[2]); hline(x + 1, x + 9, ybot - 13, r[4]); vline(x + 1, ybot - 13, ybot - 8, r[1])
    px(x + 5, ybot - 10, R["brass"][3])


# ======================================================================
# FRAMED PRINT
PR_X0, PR_X1 = 142, 198
PR_Y0, PR_Y1 = 60, 152


def framed_print():
    """Larger print with the quote in hand-drawn display letters."""
    import bigfont
    w = w_
    X0, X1, Y0, Y1 = 139, 204, 36, 150
    # shadow cast upward (lamp is below) and a little to the right
    if DAY:
        # day: soft daylight from the window (right) -> a thin shadow on the left
        for y in range(Y0 + 2, Y1 + 2):
            px(X0 - 1, y, darken(get(X0 - 1, y), 2))
            if y % 2:
                px(X0 - 2, y, darken(get(X0 - 2, y), 1))
    else:
        for x in range(X0 + 1, X1 + 1):
            px(x, Y0 - 1, wl_[1])
            if x % 2:
                px(x, Y0 - 2, wl_[1])
    # nail + wire
    px(171, Y0 - 11, R["brass"][3]); px(171, Y0 - 10, R["brass"][1])
    for i in range(1, 10):
        for sgn in (-1, 1):
            px(171 + sgn * round(i * 2.6), Y0 - 11 + i, R["metal"][4] if i % 2 else R["metal"][3])
    # frame moulding, 5 px, lit from below
    for y in range(Y0, Y1 + 1):
        for x in range(X0, X1 + 1):
            dd = min(x - X0, X1 - x, y - Y0, Y1 - y)
            if dd >= 5:
                continue
            side = "b" if Y1 - y == dd else "t" if y - Y0 == dd else "l" if x - X0 == dd else "r"
            prof = [0.22, 0.62, 0.45, 0.30, 0.52][dd]
            prof += {"b": 0.22, "t": -0.15, "l": 0.0, "r": 0.06}[side]
            v = prof + 0.3 * float(lamp_light(x, y))
            px(x, y, ramp_q(v, w[1:8], x, y, 0.25))
    # mitred corners: one darker pixel on the diagonal
    for dd in range(5):
        for (x, y) in ((X0 + dd, Y0 + dd), (X1 - dd, Y0 + dd), (X0 + dd, Y1 - dd), (X1 - dd, Y1 - dd)):
            px(x, y, w[2])
    # gilt slip
    for y in range(Y0 + 5, Y1 - 4):
        for x in range(X0 + 5, X1 - 4):
            if x in (X0 + 5, X1 - 5) or y in (Y0 + 5, Y1 - 5):
                px(x, y, R["brass"][3] if (y == Y1 - 5 or x == X0 + 5) else R["brass"][2])
    # paper
    p = R["paper"]
    for y in range(Y0 + 6, Y1 - 5):
        for x in range(X0 + 6, X1 - 5):
            v = 0.50 + 0.55 * float(lamp_light(x, y)) - 0.10 * (y < Y0 + 8)
            px(x, y, ramp_q(v, p[1:], x, y, 0.25))
    cx = (X0 + X1) // 2 + 1
    # small printer's ornament
    for (dx, dy) in ((-3, 0), (-2, 1), (-1, 1), (0, 0), (1, 1), (2, 1), (3, 0)):
        px(cx + dx, Y0 + 11 + dy, R["red"][3])
    import quotefit
    q = quotefit.layout(DATA["quote"]["text"], DATA["quote"]["author"], Y0)
    for (qx, qy) in q["text"]:
        px(qx + cx, qy, w[1])
    y = q["rule_y"]
    for x in range(cx - 9, cx + 10):
        px(x, y, R["red"][3] if abs(x - cx) < 7 else p[1])
    px(cx, y - 1, R["red"][3]); px(cx, y + 1, R["red"][3])
    paint_text([(qx + cx, qy) for (qx, qy) in q["author"]], R["red"][2])


# ======================================================================
# DESK
DESK_Y = 298          # back edge of the top
DESK_F = 330          # front edge of the top
DESK_X0 = 140         # front-left corner
DESK_X1 = 392         # front-right corner (end panel's outer edge)
PED_X1 = 214          # right edge of the drawer pedestal
END_X0 = 380          # left edge of the right end panel
DEPTH_R = (DESK_Y - room.VP[1]) / (DESK_F - room.VP[1])   # back/front scale of the desk


def to_back(x, y, r=None):
    """Project a point on the desk's front plane to its back plane (one
    vanishing point, the window horizon)."""
    r = DEPTH_R if r is None else r
    return room.VP[0] + (x - room.VP[0]) * r, room.VP[1] + (y - room.VP[1]) * r


def desk_top_x(y):
    """Left and right x of the desk top at row y (ends converge to the VP)."""
    t = (y - room.VP[1]) / (DESK_F - room.VP[1])
    return room.VP[0] + (DESK_X0 - room.VP[0]) * t, room.VP[0] + (DESK_X1 - room.VP[0]) * t


_RAMPS_DL = (w_, wl_, R["red"], R["blue"], R["paper"], R["brass"], R["green"], R["metal"], R["cat"]) + \
    ((R["doak"],) if DAY else ())


def darken(c, n=1):
    for ramp in _RAMPS_DL:
        if c in ramp:
            return ramp[max(0, ramp.index(c) - n)]
    return c


def desk():
    w = w_
    top = DESK_F + 7                      # first row under the front lip
    BOT = room.FLOOR_Y + 2
    # --- knee space: back (modesty) panel, deep shadow, floor running under the desk
    bx0, _ = to_back(PED_X1, top)
    bx1, _ = to_back(END_X0, top)
    _, by_floor = to_back(PED_X1, BOT)    # where the floor meets the back of the desk
    by_panel = int(by_floor) - 22
    knee = quad_mask([(PED_X1, top), (END_X0, top), (END_X0, BOT), (PED_X1, BOT)])
    ys, xs = np.nonzero(knee)
    for x, y in zip(xs, ys):
        fl_l = PED_X1 + (bx0 - PED_X1) * (BOT - y) / (BOT - by_floor)   # floor edge lines
        fl_r = END_X0 + (bx1 - END_X0) * (BOT - y) / (BOT - by_floor)
        # ambient occlusion: darker up under the top and into the back corners
        corner = min(x - bx0, bx1 - x) / 40.0
        if y >= by_floor and fl_l <= x <= fl_r:
            # floor under the desk: same planks, darkening smoothly with depth
            d = (y - by_floor) / float(BOT - by_floor)          # 0 at the back .. 1 at the front
            v = 0.04 + 0.30 * d + 0.06 * min(1.0, corner)
            c = room.floor_color(x, y)
            steps = 5 - int(np.clip(v * 7 + BAYER[y % 4, x % 4] * 0.9, 0, 3))
            px(x, y, darken(c, steps))
        elif y < by_floor:
            # inner back panel: framed (stiles, rails, two recessed fields)
            t = (y - top) / float(by_floor - top)               # 0 under the top .. 1 at the floor
            v = 0.08 + 0.16 * t + 0.06 * min(1.0, corner)
            fx = (x - bx0) / float(bx1 - bx0)
            groove = (abs(y - (top + 6)) < 1) or (abs(y - (by_floor - 6)) < 1) or abs(fx - 0.5) < 0.008
            raised = (abs(y - (top + 7)) < 1) or (abs(y - (by_floor - 5)) < 1)
            if groove:
                v -= 0.10
            elif raised:
                v += 0.06
            px(x, y, ramp_q(v, w[0:5], x, y, 0.45))
        else:
            px(x, y, w[0])
    # inner faces of the pedestal (side of the drawer unit, facing right) and
    # the end panel (facing left): lighter at the front edge, darker inside
    for (xf, sign, base) in ((PED_X1, 1, 0.26), (END_X0, -1, 0.30)):
        xb, _ = to_back(xf, top)
        for y in range(top, BOT + 1):
            for x in range(min(xf, int(xb)), max(xf, int(xb)) + 1):
                t = abs(x - xf) / max(1.0, abs(xb - xf))
                ybot = BOT + (by_floor - BOT) * t     # bottom edge slants up to the back
                if y > ybot:
                    continue
                v = base - 0.16 * t - 0.08 * max(0.0, 1 - (y - top) / 30.0) + 0.05 * (y - top) / 140.0
                if t < 0.12:
                    v += 0.06                          # front arris
                if sign > 0 and (y - top) % 40 == 36:
                    v -= 0.08                          # drawer runner lines on the cabinet side
                px(x, y, ramp_q(v, w[0:5], x, y, 0.4))
    # --- top surface (trapezoid, grain, lamp pool + cool screen spill)
    for y in range(DESK_Y, DESK_F + 1):
        xa, xb = desk_top_x(y)
        for x in range(int(math.ceil(xa)), int(math.floor(xb)) + 1):
            v = 0.32 + 0.75 * float(lamp_light(x, y)) + 0.10 * float(screen_light(x, y))
            g = math.sin(x * 0.045 + 3 * math.sin(y * 0.9 + x * 0.01)) * 0.06
            v += g + (hash01(x // 3, y, 2) - 0.5) * 0.05
            v -= 0.08 * (y == DESK_Y)
            c = ramp_q(v, w[1:8], x, y, 0.5)
            if y == DESK_Y:
                c = w[3] if x % 2 else w[2]           # back edge meets the wall: dark seam
            px(x, y, c)
        # end edges of the top catch light (left end from the lamp, right end moon rim)
        px(int(math.ceil(xa)), y, w[6] if lamp_light(xa, y) > 0.3 else w[5])
        px(int(math.floor(xb)), y, w[4] if (y % 2) else (w[6] if DAY else k_[5]))
    # thin contact shadow where the top meets the wall behind
    xa, xb = desk_top_x(DESK_Y)
    for x in range(int(xa) + 1, int(xb)):
        if x % 2 == 0:
            px(x, DESK_Y - 1, darken(get(x, DESK_Y - 1), 1))
    # front edge (thick lip, catches the lamp strongly)
    for x in range(DESK_X0, DESK_X1 + 1):
        l = float(lamp_light(x, DESK_F))
        px(x, DESK_F + 1, w[7] if l > 0.45 else w[6] if l > 0.2 else w[5])
        for y in range(DESK_F + 2, DESK_F + 6):
            v = 0.35 + 0.5 * l - (y - DESK_F) * 0.05
            px(x, y, ramp_q(v, w[1:7], x, y, 0.5))
        px(x, DESK_F + 6, w[0])
    px(DESK_X0, DESK_F + 1, w[5]); px(DESK_X1, DESK_F + 1, w[4])
    vline(DESK_X1, DESK_F + 2, DESK_F + 5, w[2])
    # --- front faces: apron, drawer pedestal, right end panel
    for y in range(top, BOT + 1):
        for x in range(DESK_X0, DESK_X1 + 1):
            ped = x <= PED_X1
            endp = x >= END_X0
            apron = y <= top + 12
            if not (ped or endp or apron):
                continue
            v = 0.26 + 0.42 * float(lamp_light(x, y - 25))
            v += 0.03 * math.sin(x * 0.11 + y * 0.02)
            if apron and not ped and not endp and y == top + 12:
                v -= 0.2
            if endp:
                v = 0.24 + 0.34 * float(lamp_light(x, y - 25)) + 0.02 * math.sin(y * 0.3)
                if x == END_X0:
                    v += 0.18                     # rounded front-left arris catches the lamp
                if x == DESK_X1:
                    v -= 0.14
            if ped and x in (DESK_X0, PED_X1):
                v -= 0.15
            px(x, y, ramp_q(v, w[1:7], x, y, 0.5))
    # end panel: a raised field and a plinth so it reads as a solid side
    for y in range(top + 16, BOT - 10):
        px(END_X0 + 3, y, w[1]); px(DESK_X1 - 3, y, w[4] if lamp_light(DESK_X1, y) > 0.2 else w[3])
    hline(END_X0 + 3, DESK_X1 - 3, top + 16, w[1]); hline(END_X0 + 3, DESK_X1 - 3, BOT - 10, w[4])
    for x0_, x1_ in ((DESK_X0, PED_X1), (END_X0, DESK_X1)):
        hline(x0_, x1_, BOT - 6, w[2]); hline(x0_, x1_, BOT - 5, w[4])
    # drawers (3), recessed panels with brass pulls
    drawer_y = [top + 2, top + 40, top + 82]
    for i, dy in enumerate(drawer_y):
        y0, y1 = dy, dy + (34 if i < 2 else 38)
        x0, x1 = DESK_X0 + 4, 210
        hline(x0, x1, y0, w[1]); vline(x0, y0, y1, w[1])
        hline(x0 + 1, x1, y1, w[5] if lamp_light(x0, y1) > 0.2 else w[4])
        vline(x1, y0 + 1, y1, w[4])
        hline(x0 + 1, x1 - 1, y0 + 1, w[2])
        cx, cy = (x0 + x1) // 2, y0 + 10
        hline(cx - 6, cx + 6, cy, R["brass"][2]); hline(cx - 5, cx + 5, cy + 1, R["brass"][1])
        hline(cx - 4, cx + 3, cy - 1, R["brass"][4] if lamp_light(cx, cy) > 0.25 else R["brass"][3])
        px(cx - 6, cy - 1, R["brass"][2]); px(cx + 6, cy - 1, R["brass"][2])
        hline(cx - 5, cx + 5, cy + 2, w[1])
        px(cx, cy + 6, w[0]); px(cx, cy + 7, w[0])
    # soft shadow of the apron on the knee opening's top
    for x in range(PED_X1 + 1, END_X0):
        px(x, top + 13, w[0])
        if x % 2:
            px(x, top + 14, darken(get(x, top + 14), 1))
    # floor shadow in front of the pedestal and end panel
    for y in range(BOT, BOT + 6):
        for x in list(range(DESK_X0 - 1, PED_X1 + 3)) + list(range(END_X0 - 1, DESK_X1 + 3)):
            if (x + y) % 2 == 0 or y < BOT + 3:
                c = get(x, y)
                if c in w:
                    px(x, y, w[max(0, w.index(c) - 1)])


# ======================================================================
# MONITOR
MX0, MX1, MY0, MY1 = 210, 360, 210, 302
SX0, SX1, SY0, SY1 = MX0 + 6, MX1 - 6, MY0 + 6, MY1 - 9


# ======================================================================
# DESK PROPS
def notebook():
    """Closed hardcover notebook (A5) lying at the front left of the desk,
    just in front of the lamp base, in the brightest part of the lamp pool:
    cover in perspective, elastic band, page block edge on the front, a pen
    lying across it."""
    r, p = R["red"], R["paper"]
    BY, FY = DESK_Y + 17, DESK_Y + 27          # back / front edge of the cover
    XL, XR = 171, 197                           # front-left / front-right x (under the lamp, left of the laptop)

    def ends(y):
        t = (y - room.VP[1]) / float(FY - room.VP[1])
        return room.VP[0] + (XL - room.VP[0]) * t, room.VP[0] + (XR - room.VP[0]) * t

    # contact shadow (lamp is behind-left: shadow falls forward-right)
    for y in range(BY + 2, FY + 5):
        xa, xb = ends(min(y, FY))
        for x in range(int(xb) + 1, int(xb) + 4):
            px(x, y, darken(get(x, y), 2))
    hline(int(ends(FY)[0]) + 1, int(ends(FY)[1]) + 3, FY + 4, darken(get(int(ends(FY)[0]) + 2, FY + 4), 2))
    # cover top
    for y in range(BY, FY + 1):
        xa, xb = ends(y)
        for x in range(int(math.ceil(xa)), int(math.floor(xb)) + 1):
            u = (x - xa) / (xb - xa)
            v = 0.35 + 0.55 * float(lamp_light(x, y)) - 0.15 * u
            c = ramp_q(v, r[1:6], x, y, 0.2)
            if x == int(math.ceil(xa)):
                c = r[4]
            px(x, y, c)
        px(int(math.floor(xb)), y, r[1])
    hline(int(ends(BY)[0]) + 1, int(ends(BY)[1]) - 1, BY, r[4])
    # front edge: cover board, page block, cover board
    xa, xb = ends(FY)
    for x in range(int(xa), int(xb) + 1):
        px(x, FY + 1, p[3] if x % 3 else p[2])
        px(x, FY + 2, p[2] if x % 3 else p[1])
        px(x, FY + 3, r[1])
    px(int(xa), FY + 1, r[2]); px(int(xa), FY + 2, r[2])
    # elastic band near the right
    for y in range(BY, FY + 4):
        xa, xb = ends(min(y, FY))
        px(int(xb) - 6, y, INK)
    # ribbon marker peeking out at the front
    px(int(ends(FY)[0]) + 12, FY + 4, r[4]); px(int(ends(FY)[0]) + 12, FY + 5, r[3])
    # pen across the cover
    for i in range(22):
        x = XL + i; y = FY - 2 - i // 5
        px(x, y, R["blue"][3] if i > 4 else R["brass"][4])     # lamp-lit: a step lighter
        px(x, y + 1, r[0])
    px(XL, FY - 2, R["brass"][5]); px(XL + 21, FY - 6, R["blue"][4])


def pencil_cup(cx, by):
    """Ceramic cup with pencils and a ruler, right of the laptop."""
    b, p = R["brass"], R["paper"]
    hw, ht = 9, 22
    # shadow to the right
    for y in range(by - 3, by + 2):
        for x in range(cx + hw + 1, cx + hw + 7 - (by - y) // 2):
            px(x, y, darken(get(x, y), 2))
    # pencils first (behind the front wall of the cup)
    for (dx, top, c) in ((-5, by - ht - 17, R["red"][3]), (-1, by - ht - 22, R["green"][4]),
                         (3, by - ht - 15, R["blue"][4]), (6, by - ht - 11, b[4])):
        lean = 1 if dx > 0 else -1 if dx < -2 else 0
        for y in range(top, by - ht + 2):
            xx = cx + dx + lean * (by - ht - y) // 7
            px(xx, y, c); px(xx + 1, y, darken(c, 1))
        xx = cx + dx + lean * (by - ht - top) // 7
        px(xx, top - 1, p[2]); px(xx + 1, top - 1, p[1]); px(xx, top - 2, w_[1])
    # cup: cylinder, lit from the upper left
    for y in range(by - ht, by + 1):
        half = hw if y < by - 1 else hw - 1
        for x in range(cx - half, cx + half + 1):
            u = (x - cx) / float(hw)
            v = 0.62 - 0.40 * u + 0.18 * float(lamp_light(x, y)) - (0.15 if y >= by - 1 else 0)
            if -0.55 < u < -0.35:
                v += 0.18
            px(x, y, ramp_q(v, [w_[2], w_[3], w_[4], w_[5], w_[6]], x, y, 0.2))
        px(cx + half, y, w_[1])
    # rim ellipse with the dark inside
    hline(cx - hw, cx + hw, by - ht - 1, w_[6]); hline(cx - hw + 1, cx + hw - 1, by - ht, w_[1])
    px(cx - hw, by - ht, w_[5]); px(cx + hw, by - ht, w_[3])
    # a painted band
    for x in range(cx - hw + 1, cx + hw):
        px(x, by - 8, R["blue"][3] if x < cx + 3 else R["blue"][2])
    hline(cx - hw + 1, cx + hw - 1, by + 1, w_[1])


def tea(cx=368, by=DESK_Y + 24):
    """Cup of tea on a saucer at the right of the desk, next to the pencil
    cup, away from the lamp: glaze, tea surface, rim highlight, handle. The
    lamp is far to the left, so the cup is dimmer than the props under it;
    its lit side and highlight face left, its shadow falls to the right."""
    p, b = R["paper"], R["blue"]
    dim = 0.08                                            # farther from the lamp than the notebook
    # shadow to the right on the desk
    for x in range(cx + 12, cx + 18):
        px(x, by + 1, darken(get(x, by + 1), 2)); px(x, by, darken(get(x, by), 1))
    # saucer
    for y in range(by - 3, by + 2):
        half = 14 if y >= by - 1 else 12 if y == by - 2 else 10
        for x in range(cx - half, cx + half + 1):
            c = p[2] if y == by - 3 else p[2] if y < by else p[1] if y == by else p[0]
            if y == by - 3 and x < cx - 3:
                c = p[3]                                  # lit rim on the lamp side
            if y == by - 2 and abs(x - cx) < 9:
                c = p[1]                                  # the well of the saucer
            px(x, y, c)
    # cup body (tapered)
    top = by - 17
    for y in range(top, by - 2):
        t = (y - top) / float(by - 2 - top)
        half = 8 - int(2.5 * t * t)
        for x in range(cx - half, cx + half + 1):
            u = (x - cx) / float(half)
            v = 0.56 - 0.45 * u + 0.2 * float(lamp_light(x, y)) - 0.1 * t - dim
            if -0.6 < u < -0.4 and t < 0.7:
                v += 0.2
            px(x, y, int(ramp_q(v, p, x, y, 0.2)))
        if y in (top + 5, top + 6):
            for x in range(cx - half + 1, cx + half):
                px(x, y, b[3] if x < cx + 2 else b[2])
    # rim + tea surface
    hline(cx - 8, cx + 8, top - 1, p[3])
    hline(cx - 7, cx + 7, top, w_[3]); hline(cx - 6, cx + 5, top + 1, w_[4])
    px(cx - 4, top, R["light"][1]); px(cx - 3, top, R["light"][2])
    px(cx - 8, top - 1, p[2]); px(cx + 8, top - 1, p[1])
    px(cx + 8, top, p[1]); px(cx - 8, top, p[2])
    # handle on the right (shadow side)
    for (dx, dy) in ((9, 3), (10, 3), (11, 4), (12, 5), (12, 6), (11, 7), (10, 8), (9, 8)):
        px(cx + dx, top + dy, p[1] if dy < 6 else p[0])
    for (dx, dy) in ((10, 4), (11, 5), (11, 6), (10, 7)):
        px(cx + dx, top + dy, get(cx + 15, top + dy))
    if "steam" in ANIM:
        steam(cx, top - 2, ANIM["steam"])


def steam(cx, y0, phase):
    """Two thin wisps rising from the cup. Each is a short run of single
    pixels on a gently wavering path: it rises, thins out and fades. Vapour
    is one pale dusty tone (wall ramp), dropped to every other pixel as it
    fades; no new colours, no blur."""
    for k, (xo, off, amp) in enumerate(((-3, 0.0, 1.2), (2, 0.5, 1.0))):
        t = (phase + off) % 1.0                     # 0..1 over one wisp's life
        rise = 2 + t * 20                            # head of the wisp, px above the rim
        for j in range(5):                           # wisp length 5 px
            h = rise - j
            if h < 1:
                continue
            if t > 0.6 and j < 1 + int((t - 0.6) * 10):   # the top thins out first
                continue
            yy = y0 - int(h)
            xx = cx + xo + int(round(amp * math.sin(h / 4.5 + k * 2.0)))
            if ANIM.get("steam_plus"):                   # full loop: one step paler, a little longer lived
                px(xx, yy, wl_[7] if h < 7 else wl_[6] if h < 15 else wl_[5])
            else:
                px(xx, yy, wl_[6] if h < 8 else wl_[5])


# ======================================================================
# BANKER'S LAMP
def lamp():
    g, b, L = R["green"], R["brass"], R["light"]
    br = ANIM.get("lamp", 0)              # breathing: -1 a touch dimmer, +1 a touch brighter
    cx = LAMP[0]
    by = DESK_Y + 14
    # base: stepped brass oval
    for y in range(by - 6, by + 1):
        half = 22 if y > by - 3 else 16
        for x in range(cx - half, cx + half + 1):
            u = (x - cx) / float(half)
            v = 0.55 - 0.35 * u + (0.3 if y in (by - 6, by - 2) else 0) - (0.3 if y == by else 0)
            px(x, y, ramp_q(v, b[1:6], x, y, 0.3))
    # bloom: warm halo on the wall under and around the shade (night only)
    for y in range(LAMP[1] - 4, LAMP[1] + 30) if not DAY else ():
        for x in range(cx - 56, cx + 57):
            c = get(x, y)
            if c not in wl_:
                continue
            d = math.hypot((x - cx) / 1.5, (y - LAMP[1]) * 1.1)
            prob = 1 - d / (34.0 + 3.0 * br)
            if prob > 0 and BAYER[y % 4, x % 4] + 0.47 < prob * 1.4:
                px(x, y, wl_[min(7, wl_.index(c) + 1)])
    # stem
    for y in range(LAMP[1] + 2, by - 6):
        px(cx - 1, y, b[4]); px(cx, y, b[3]); px(cx + 1, y, b[1]); px(cx + 2, y, b[1] if y % 2 else b[0])
    for (yy, hw) in ((by - 9, 3), (by - 8, 4), (by - 7, 3)):           # collar where the stem meets the base
        hline(cx - hw + 1, cx + hw, yy, b[3]); px(cx - hw + 1, yy, b[4]); px(cx + hw, yy, b[1])
    # pull chain with a bead
    for y in range(LAMP[1] + 1, LAMP[1] + 18):
        if y % 2:
            px(cx + 18, y, b[3])
    px(cx + 18, LAMP[1] + 18, b[4]); px(cx + 18, LAMP[1] + 19, b[2])
    # glass shade: half cylinder lying sideways, cased green glass. Dark
    # bottle green outside (the lamp is behind/under it, so we see the unlit
    # outer face), a little lighter where the glass curves toward the room's
    # faint ambient light, darkest at the ends. No glow: green glass with an
    # opal lining lets almost no light through the top.
    x0, x1 = cx - 30, cx + 30
    yt, yb = LAMP[1] - 21, LAMP[1] - 1
    for y in range(yt, yb + 1):
        t = (y - yt) / float(yb - yt)
        inset = int(round(8 * (1 - math.sin(min(1, t * 1.25) * math.pi / 2))))
        for x in range(x0 + inset, x1 - inset + 1):
            u = (x - cx) / 30.0
            # curved face: the band facing up-left (lamp-side ambient) is a step
            # lighter, the lower half turns away and darkens, the ends fall off
            v = 0.42 - 0.30 * abs(t - 0.32) - 0.22 * u * u - 0.06 * u
            c = ramp_q(v, g[1:6], x, y, 0.12)
            if x in (x0 + inset, x1 - inset) or y == yt:
                c = g[0]
            px(x, y, c)
    # glass lip just above the brass rim: thin lighter line (the edge of the
    # glass catches the bulb's light from inside)
    for x in range(x0 + 1, x1):
        px(x, yb - 1, g[4] if abs(x - cx) < 24 else g[3])
    # brass rim and the bulb light under it
    for x in range(x0, x1 + 1):
        px(x, yb, b[3] if abs(x - cx) < 20 else b[2])
        px(x, yb + 1, b[1])
    hline(cx - 5, cx + 5, yt - 1, b[2]); hline(cx - 3, cx + 3, yt - 2, b[3])
    px(cx, yt - 3, b[4])
    # specular highlight: a short window of reflected light on the curve,
    # top left, two values only (no glowing band)
    for (dx, dy, c) in ((-17, 4, g[6]), (-16, 4, g[6]), (-15, 4, g[5]), (-14, 4, g[5]), (-12, 4, g[5]),
                        (-19, 5, g[5]), (-18, 5, g[5])):
        px(cx + dx, yt + dy, c)
    px(cx - 16, yt + 4, L[2] if False else g[6])
    if DAY:
        # lamp off: a dull frosted bulb under the shade, no glow
        hline(cx - 9, cx + 9, yb + 2, R["paper"][0])
        hline(cx - 6, cx + 6, yb + 2, R["paper"][1])
        hline(cx - 2, cx + 2, yb + 2, R["paper"][2])
        hline(cx - 4, cx + 4, yb + 3, R["paper"][0])
        return
    # warm hot spot on the desk beneath the bulb
    for y in range(DESK_Y, DESK_F + 1):
        for x in range(cx - 34, cx + 35):
            e = ((x - cx) / (34.0 + 3.0 * br)) ** 2 + ((y - (DESK_Y + 8)) / (9.0 + 0.8 * br)) ** 2
            c = get(x, y)
            if e < 1 and c in w_ and BAYER[y % 4, x % 4] + 0.47 < (1 - e) * 1.3:
                px(x, y, w_[min(7, w_.index(c) + 1)])
    # glowing bulb seen from below the shade
    hline(cx - 9, cx + 9, yb + 2, L[0])
    hline(cx - 6 - br, cx + 6 + br, yb + 2, L[1])
    hline(cx - 3 - br, cx + 3 + br, yb + 2, L[2])
    hline(cx - 4, cx + 4, yb + 3, L[0])
    hline(cx - 2, cx + 2, yb + 3, L[1])


# ======================================================================
# WINDOWSILL PLANTS
POT_RAMPS = {
    "Python":     ("blue", [0, 1, 2, 3, 4], R["paper"][3]),
    "JavaScript": ("brass", [1, 2, 3, 4, 5], R["brass"][0]),
    "TypeScript": ("blue", [1, 2, 3, 4, 5], R["paper"][3]),
    "Shell":      ("green", [3, 4, 5, 6, 7], R["green"][1]),
    "Java":       ("wood", [3, 4, 5, 6, 7], R["paper"][3]),
    "C":          ("metal", [1, 2, 3, 4, 5], R["paper"][3]),
}


POT_PAINT = {   # glaze colour each name is painted in: (shadow, mid, lit)
    "Python":     ("blue", 3, "blue", 5, "paper", 3),
    "HTML":       ("cat", 3, "light", 1, "light", 2),
    "JavaScript": ("wood", 0, "wood", 1, "wood", 2),
    "TypeScript": ("blue", 5, "paper", 3, "light", 2),
    "CSS":        ("purple", 3, "paper", 2, "paper", 3),
    "Shell":      ("scr", 1, "green", 2, "green", 2),
    "Java":       ("paper", 2, "paper", 3, "light", 2),
    "C":          ("metal", 5, "paper", 2, "paper", 3),
    "SCSS":       ("pink", 3, "paper", 3, "light", 2),
}


POT_PAINT_OTHER = ("paper", 2, "paper", 3, "light", 2)     # languages without their own glaze


def pot(x0, wd, ht, name, by, from_below=False):
    """Glazed ceramic pot: rolled lip, body that tapers and rounds into an
    unglazed clay foot with a few glaze drips, cylinder shading lit from the
    left (lamp) with a specular streak and a cool reflected rim on the right.
    The name is painted on in a glaze colour of its own: each letter sits on
    the pot's curve (a horizontal band on a cylinder seen from above sags in
    the middle, seen from below it arches), and takes the pot's light and
    shade. No outline, no label box."""
    ramp = pot_ramp(name)
    n = len(ramp)
    pc = POT_PAINT.get(name, POT_PAINT_OTHER)
    label = potfit.label(name)
    pr = [R[pc[0]][pc[1]], R[pc[2]][pc[3]], R[pc[4]][pc[5]]]
    clay = [w_[2], w_[3], R["cat"][1], R["cat"][2]]
    y0 = by - ht + 1
    rim = 3
    taper = 2 if wd > 20 else 1
    cxm = x0 + (wd - 1) / 2.0
    body_top = y0 + rim

    def span(y):
        if y < body_top:
            return x0 - 1, x0 + wd
        t = (y - body_top) / float(max(1, by - body_top))
        inset = int(round(taper * t))
        if y == by:
            inset += 2
        elif y == by - 1:
            inset += 1
        return x0 + inset, x0 + wd - 1 - inset

    def glaze_end(x):
        h = hash01(x, len(name), 9)
        return by - 3 + (2 if h > 0.86 else 1 if h > 0.62 else 0)

    def shade(x, y):
        xa, xb = span(y)
        hw = max(1.0, (xb - xa) / 2.0)
        u = max(-1.0, min(1.0, (x - (xa + xb) / 2.0) / hw))
        lam = max(0.0, -0.55 * u + 0.83 * math.sqrt(max(0.0, 1 - u * u)))
        v = 0.12 + 0.70 * lam + 0.12 * float(lamp_light(x, y))
        if u > 0.8:
            v += 0.10                              # cool reflected light on the far edge
        v -= 0.08 * (y - y0) / float(ht)
        return v, u

    shade_at = {}
    for y in range(y0, by + 1):
        xa, xb = span(y)
        for x in range(xa, xb + 1):
            v, u = shade(x, y)
            if y < body_top:
                v += [0.22, 0.02, -0.25][y - y0]      # lip: lit roll, front, shadow under it
                if from_below:
                    v += [-0.15, 0.05, -0.05][y - y0]
            elif y == body_top:
                v -= 0.18                               # the lip shades the top of the body
            shade_at[(x, y)] = v
            if y >= body_top and y >= glaze_end(x):
                c = ramp_q(v, clay, x, y, 0.2)          # unglazed clay foot
            else:
                c = ramp_q(v, ramp, x, y, 0.2)
                if -0.62 < u < -0.42 and body_top + 1 < y < by - 5:
                    c = ramp[-1]                        # specular streak
            px(x, y, int(c))
        if y >= body_top:
            px(xb, y, clay[0] if y >= glaze_end(xb) else ramp[0])
    if from_below:
        # the underside of the foot shows as a dark arc
        xa, xb = span(by)
        hline(xa + 1, xb - 1, by + 1, clay[0])
    else:
        hline(x0 + 1, x0 + wd + 1, by + 1, w_[1])     # contact shadow on the sill
        px(x0 + wd + 2, by + 1, darken(get(x0 + wd + 2, by + 1), 1))
    # v11: painted icon with the name under it, both on the pot's curve
    # (a band on a cylinder seen from above sags in the middle, seen from
    # below it arches) and in the pot's light and shade.
    import icons
    ic = icons.POT.get(name, icons.OTHER)
    ih, iw = len(ic), len(ic[0])
    tw = text_width(label)
    desc = any(FONT[ch]["yo"] < 0 for ch in label)
    arc = (1 if wd >= 26 else 0) * (-1 if from_below else 1)

    def dy(x):
        uc = (x - cxm) / (wd / 2.0)
        return int(round(arc * (1 - uc * uc))) if arc >= 0 else -int(round(-arc * (1 - uc * uc)))

    tx = x0 + (wd - tw) // 2
    ixo = x0 + (wd - iw + 1) // 2
    cols = list(range(min(tx, ixo), max(tx + tw, ixo + iw)))
    dmin, dmax = min(dy(x) for x in cols), max(dy(x) for x in cols)
    t_min = body_top - dmin
    t_max = min(by - 4 - (ih + 1 + 6), by - 3 - (ih + 1 + 7) if desc else 10 ** 6) - dmax   # caps on the glaze
    assert t_max >= t_min, f"{name}: icon + name need {t_min - t_max} more rows"
    T = t_min + (t_max - t_min + 1) // 2
    base = T + ih + 1 + 6

    def paint(x, y, alt=False):
        a_, b_ = span(y)
        assert a_ + 1 <= x <= b_ - 1 and y <= by - 2, f"{name} paint does not fit the pot"
        v = shade_at.get((x, y), 0.5)
        _, u = shade(x, y)
        if alt and name == "Python":
            c = R["brass"][4] if v > 0.62 else R["brass"][3] if v > 0.30 else R["brass"][2]
        elif alt:
            c = pr[1] if v > 0.62 else pr[0]
        else:
            c = pr[2] if v > 0.62 else pr[1] if v > 0.30 else pr[0]
        if -0.62 < u < -0.42 and not alt:
            c = pr[2]                               # the streak glints over the paint too
        px(x, y, c)

    for r, row in enumerate(ic):
        for c_, ch in enumerate(row):
            if ch in "#+":
                x = ixo + c_
                paint(x, T + r + dy(x), ch == "+")
    pen = tx
    for ch in label:
        gwid = FONT[ch]["dw"]
        d = dy(pen + gwid // 2)
        for (x, y) in text_pixels(ch, pen, base + d):
            paint(x, y)
        pen += gwid


def leaf(cx, cy, ang, ln, wd, ramp, rim=None, seed=0, ol=None):
    """Pointed leaf: tip at angle `ang` from base (cx,cy). Lit side = left."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(int(ln * 3) + 1):
        t = i / (ln * 3.0)
        half = wd * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)
        for j in range(-int(half * 2) - 1, int(half * 2) + 2):
            s = j / 2.0
            if abs(s) > half:
                continue
            x = cx + ca * t * ln - sa * s
            y = cy + sa * t * ln + ca * s
            pts.append((round(x), round(y), t, s / max(half, 0.5)))
    seen = {}
    for (x, y, t, s) in pts:
        seen[(x, y)] = (t, s)
    if ol is not None:
        for (x, y), (t, s) in seen.items():
            for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
                if (x + dx, y + dy) not in seen and t > 0.05:
                    px(x + dx, y + dy, ol)
    for (x, y), (t, s) in seen.items():
        # side facing up-left lighter; midrib darker
        normal_side = s * (1 if ca >= 0 else -1)
        v = 0.55 + 0.3 * (-normal_side) - 0.2 * t * 0.5
        if abs(s) < 0.18 and 0.1 < t < 0.85:
            v -= 0.25
        v += 0.25 * float(lamp_light(x, y)) * 1.5
        c = ramp_q(v, ramp, x, y, 0.3)
        px(x, y, int(c))
    # outline on the shadow side only
    for (x, y) in seen:
        for dx, dy in ((1, 0), (0, 1)):
            if (x + dx, y + dy) not in seen:
                px(x + dx, y + dy, R["green"][0]) if False else None
    if rim is not None:
        for (x, y), (t, s) in seen.items():
            if (x - 1, y) not in seen and t > 0.15 and (x + y) % 1 == 0:
                px(x, y, rim)


def stem(points, c):
    for (a, b) in zip(points, points[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(int(n) + 1):
            t = i / n
            px(round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t), c)


def _path(points):
    """Pixel path through the points (1 px, 8-connected, no gaps)."""
    out = []
    for (a, b) in zip(points, points[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(int(n) + (1 if (a, b) == (points[-2], points[-1]) else 0)):
            t = i / float(n)
            p = (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t))
            if not out or out[-1] != p:
                out.append(p)
    return out


def vine(points, dark, lit):
    """Green vine, 1 px, lit on the lamp side: drawn so it is visible against
    the night wall and between the leaves."""
    pts = _path(points)
    for j, (x, y) in enumerate(pts):
        px(x, y, lit if (j % 3 == 1 or float(lamp_light(x, y)) > 0.45) else dark)
    return pts


def _leaf_on(node, side, ang, ln, wdt, ramp, rim, ol, pet=2):
    """A leaf joined to the vine at `node` by a short petiole (stalk). The
    petiole is drawn last so the join always shows."""
    x, y = node
    bx = x + round(math.cos(ang) * pet)
    by_ = y + round(math.sin(ang) * pet)
    leaf(bx, by_, ang, ln, wdt, ramp, rim, ol=ol)
    for (qx, qy) in _path([(x, y), (bx, by_)]):
        px(qx, qy, R["green"][3])


# ---------------------------------------------------------------- golden pothos
def _smooth(ctrl, step=0.5):
    """Catmull-Rom curve through control points (for vines that sag and hang)."""
    pts = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for k in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[k - 1], pts[k], pts[k + 1], pts[k + 2]
        n = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step))
        for i in range(n):
            t = i / float(n)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(ctrl[-1])
    path = []
    for (x, y) in out:
        p = (round(x), round(y))
        if not path or path[-1] != p:
            if path and max(abs(p[0] - path[-1][0]), abs(p[1] - path[-1][1])) > 1:
                path.extend(_path([path[-1], p])[1:-1])
            path.append(p)
    return path


def heart_leaf(bx, by, ang, L, var=0, under=False, depth=0.0, seed=0, dry=False):
    """Heart-shaped (cordate) pothos leaf. (bx, by) is where the petiole
    meets the blade (the sinus between the two basal lobes); `ang` points
    from there to the tip. Supersampled mask, so it keeps its shape at any
    angle. Shading: the blade is folded a little along the midrib, so the
    half facing the room's light (up-left) is a step lighter; a sunken
    midrib on bigger leaves, a light rim on the lit edge, a dark outline.
    `var` = 0 plain, 1/2 = gold streaks (golden pothos marbling);
    `under` = turned over, showing the duller, darker underside."""
    g, b = R["green"], R["brass"]
    ca, sa = math.cos(ang), math.sin(ang)
    W = 0.47 * L                                     # half-width at the widest point
    rng = np.random.default_rng(seed)

    def inside(px_, py_):
        dx, dy = px_ - bx, py_ - by
        u = (dx * ca + dy * sa) / L
        v = (-dx * sa + dy * ca) / W
        av = abs(v)
        if u < -0.16 or u > 1.0:
            return False, u, v
        if u < 0.32:
            # two round basal lobes, a small notch (sinus) at the petiole
            r = 0.36
            lob = (u - 0.2) ** 2 / (r * r) + (av - 0.5) ** 2 / (0.62 ** 2) <= 1.0
            core_ = u >= 0.02 and av <= 0.55 + 1.2 * u
            notch = u < 0.06 and av < 0.18
            return (lob or core_) and not notch, u, v
        return av <= ((1.0 - u) / 0.68) ** 0.82, u, v

    R_ = int(L + 3)
    cells = {}
    for y in range(int(by) - R_, int(by) + R_ + 1):
        for x in range(int(bx) - R_, int(bx) + R_ + 1):
            hit = 0
            for sx in (-0.25, 0.25):
                for sy in (-0.25, 0.25):
                    if inside(x + sx, y + sy)[0]:
                        hit += 1
            if hit >= 2:
                _, u, v = inside(x, y)
                cells[(x, y)] = (u, v)
    if not cells or dry:
        return cells
    # outline: dark on the background, one step softer where it lies on
    # another leaf (so overlapping leaves stay separate, not merged)
    leafy = set(g[1:7]) | {b[3], b[4]}
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in cells:
                px(q[0], q[1], g[1] if get(*q) in leafy else g[0])
    side = (-sa, ca)                                  # +v direction on screen
    lit_v = 1 if (side[0] * -0.7 + side[1] * -0.7) > 0 else -1
    vtone = 0.06 * rng.normal()
    for (x, y), (u, v) in cells.items():
        val = 0.44 + depth + vtone
        val += 0.16 if v * lit_v > 0 else -0.10             # fold along the midrib
        val += 0.10 * (1 - min(1, abs(u - 0.35) * 1.6))    # the broad middle catches most light
        val += 0.35 * float(lamp_light(x, y))
        if L >= 7 and abs(v) < 0.16 and 0.08 < u < 0.82:
            val -= 0.22                                     # sunken midrib
        ramp = g[1:6] if under else g[2:7]
        c = ramp_q(val - (0.08 if under else 0), ramp, x, y, 0.12)
        if under and abs(v) < 0.16 and 0.08 < u < 0.85:
            c = g[4]                                        # pale raised midrib on the underside
        if var and not under:
            # golden marbling: streaks running from the midrib out toward the margin
            # feathered streaks running out from the midrib toward the margin
            # one half of the blade marbled cream-gold in streaks that run
            # from the midrib out to the margin (var 1: lit half, 2: shade half)
            half_ok = (v * lit_v > 0) == (var == 1)
            f = (u * 3.2 - abs(v) * 1.5 + 0.3 * seed) % 1.0
            if half_ok and 0.18 < u < 0.9 and 0.15 < abs(v) < 0.92 and f < 0.62:
                lit_half = v * lit_v > 0
                c = (b[4] if lit_half else b[3]) if f < 0.3 else (g[6] if lit_half else g[5])
        px(x, y, int(c))
    # lit rim along the edge that faces the light
    for (x, y), (u, v) in cells.items():
        if v * lit_v > 0.35 and ((x - 1, y) not in cells or (x, y - 1) not in cells) and 0.12 < u < 0.9:
            if get(x, y) in g:
                px(x, y, g[6] if not under else g[5])
    return cells


def _petiole(node, tip, c):
    for (qx, qy) in _path([node, tip]):
        px(qx, qy, c)


def _leaf_at(node, ang, L, pet, **kw):
    """Leaf on a petiole from `node` (a pixel of a stem or vine)."""
    x, y = node
    bx = x + math.cos(ang) * pet
    by_ = y + math.sin(ang) * pet
    cells = heart_leaf(bx, by_, ang, L, **kw)
    _petiole(node, (round(bx), round(by_)), R["green"][4])
    return cells


def pothos(x0, wd, top):
    """Python: the biggest, fullest plant, a golden pothos. This part is the
    mound: many short stems rise out of the soil and fan out, each carrying
    alternate heart-shaped leaves of different sizes and angles. Drawn
    before the pot, so the pot's front lip covers the stem bases. Back
    leaves first (darker), front leaves last (brighter)."""
    g = R["green"]
    soil = top - 1
    cx = x0 + wd // 2
    # (base dx, stem angle (deg, screen: -90 = up), stem length, depth)
    stems = [(-6, -140, 16, -0.12), (8, -45, 17, -0.12), (0, -98, 27, -0.14), (4, -78, 25, -0.10),
             (-3, -118, 22, -0.08), (10, -22, 14, -0.06), (-9, -160, 12, -0.04), (2, -62, 19, -0.02),
             (-4, -92, 17, 0.0), (6, -108, 12, 0.02), (13, -4, 9, 0.04), (-12, -178, 9, 0.05),
             (0, -84, 10, 0.06)]
    rng = np.random.default_rng(31)
    leaves = []
    for k, (dx, adeg, ln, dep) in enumerate(stems):
        a = math.radians(adeg)
        base = (cx + dx, soil + 1)
        # stems arch: leave the soil steeply, then lean outward and droop a little
        up = (base[0] + math.cos(a) * ln * 0.45, base[1] - ln * 0.45 + math.sin(a) * ln * 0.15)
        tip = (base[0] + math.cos(a) * ln, base[1] + math.sin(a) * ln * 0.85 + abs(math.cos(a)) * 2.5)
        tip = (max(tip[0], 207 if tip[1] < 156 else 190), tip[1])     # never over the framed print
        path = _smooth([base, up, tip])
        for (x, y) in path:
            px(x, y, g[3])
        n = len(path)
        # alternate leaves along the stem, the biggest near the tip end of the mound
        nodes = [int(n * f) for f in (0.45, 0.72, 0.98)][: 2 + (ln > 12)]
        for i, j in enumerate(nodes):
            node = path[min(j, n - 1)]
            sgn = 1 if (i + k) % 2 else -1
            last = j >= n - 2
            la = a + (0.15 * sgn if last else 0.75 * sgn) + rng.normal(0, 0.12)
            la += 0.25 * abs(math.cos(la))              # leaves facing sideways droop a little
            L = (10.5 if last else 8.5) + rng.uniform(-1.5, 1.5) - (0.5 if dep < -0.05 else 0)
            var = 1 if (k, i) in ((2, 1), (7, 1), (8, 0), (4, 2)) else 2 if (k, i) in ((9, 0), (1, 1)) else 0
            leaves.append((dep + 0.02 * i, node, la, L, var, 100 * k + i))
    def over_print(node, la, L):
        bx, by_ = node[0] + math.cos(la) * 1.5, node[1] + math.sin(la) * 1.5
        cells = heart_leaf(bx, by_, la, L, dry=True)
        return any(x <= PR_X1 + 9 and y <= PR_Y1 + 2 for (x, y) in cells)
    for dep, node, la, L, var, sd in sorted(leaves, key=lambda t: t[0]):
        for _ in range(8):                      # turn it down and away until it clears the framed print
            if not over_print(node, la, L):
                break
            la += 0.25 if math.cos(la) < 0 else -0.25
            L -= 0.3
        _leaf_at(node, la, L, 1.5, var=var, depth=dep, seed=sd)


def pothos_vines(x0, wd, top):
    """The trailing part of the pothos, drawn after the pot: four vines leave
    the soil, cross the rim and hang down with gravity over the left side,
    down the wall past the sill (nothing hangs on the right, where it would
    cover the HTML pot's name). Leaves alternate along each vine, every leaf on its own
    petiole, and get smaller toward the growing tip. Leaves beside the pot
    turn outward, so the name stays clear."""
    g = R["green"]
    rng = np.random.default_rng(5)
    T = top
    # control points relative to (x0, top); drawn back to front
    vines_ = [
        [(8, -1), (2, -5), (-8, -3), (-19, 3), (-27, 11), (-31, 20), (-32, 30), (-30, 39)],  # far, wide arc
        [(6, -1), (1, -4), (-5, -1), (-12, 8), (-17, 20), (-19, 33), (-18, 43), (-19, 50)],  # longest (tip clear of the lamp finial)
        [(4, -1), (0, -3), (-3, 2), (-6, 12), (-8, 26), (-7, 38), (-8, 47)],
        [(10, -1), (5, -3), (1, 1), (-1, 8), (-1, 16)],                                      # short, hugs the pot
    ]
    for vi, ctrl in enumerate(vines_):
        path = _smooth([(x0 + a, T + b) for a, b in ctrl])
        for j, (x, y) in enumerate(path):
            px(x, y, g[4] if (j % 3 == 1 or float(lamp_light(x, y)) > 0.45) else g[3])
        n = len(path)
        # the part past the rim carries the leaves, every ~5-6 px, alternating
        first = next((j for j, (x, y) in enumerate(path) if y >= T - 1 and j > 3), 4)
        js = list(range(first + 3, n - 3, 7))
        leaf_cells, pets = [], []
        for k, j in enumerate(js):
            x, y = path[j]
            frac = (j - first) / max(1.0, n - first)
            L = 9.5 - 4.0 * frac + rng.uniform(-0.6, 0.6)       # smaller toward the tip
            sgn = 1 if (k + vi) % 2 else -1
            beside = x0 - 4 <= x <= x0 + wd and y < T + 28
            if beside:
                sgn = -1                                        # beside the pot: turn out, off the name
            ang = math.pi / 2 - sgn * (0.75 + rng.normal(0, 0.15))   # tips hang down and out
            under = (vi == 1 and k == 4) or (vi == 2 and k == 2)
            var = 1 if (vi, k) in ((1, 1), (0, 2), (2, 3)) else 0
            leaf_cells.append(_leaf_at((x, y), ang, L, 1.5, var=var, under=under, depth=0.02 * vi - 0.04, seed=37 * vi + k))
            pets += _path([(x, y), (round(x + math.cos(ang) * 1.5), round(y + math.sin(ang) * 1.5))])
        # growing tip: a tiny new leaf, lighter (new growth)
        x, y = path[-1]
        leaf_cells.append(_leaf_at((x, y), math.pi / 2 + 0.25, 5.0, 1, depth=0.08, seed=vi))
        # the vine over the rim stays visible between the leaves
        drawn = set()
        for c_ in leaf_cells:
            drawn |= set(c_.keys())
        for (x, y) in path + pets:
            if (x, y) not in drawn:
                px(x, y, g[4] if (x + y) % 3 else g[3])


def snake_plant(x0, wd, top):
    """JavaScript: sword leaves with yellow margins, kept to the left of
    the pyramids."""
    g, b = R["green"], R["brass"]
    blades = [(-17, 34, -0.18), (-10, 46, -0.10), (-3, 50, -0.04), (4, 42, -0.02), (11, 34, 0.0), (17, 24, 0.05)]
    cx = x0 + wd // 2
    for (dx, h, lean) in blades:
        bx = cx + dx
        for i in range(h):
            t = i / float(h)
            half = 3.0 * math.sin(math.pi * min(1, (1 - t) * 1.15) / 2) + 0.4
            xc = bx + lean * i + 1.5 * math.sin(t * 2.2)
            y = top - i
            for x in range(int(math.floor(xc - half)), int(math.ceil(xc + half)) + 1):
                sx = (x - xc) / max(half, 0.6)
                if abs(sx) > 1.05:
                    continue
                band = (math.sin(i * 0.55 + sx * 1.5 + dx) > 0.35)
                v = 0.5 - 0.35 * sx + (0.15 if band else -0.05) + 0.25 * float(lamp_light(x, y))
                c = ramp_q(v, g[1:6], x, y, 0.2)
                if abs(sx) > 0.72:
                    c = b[3] if sx < 0 else b[2]
                px(x, y, int(c))


def fern(x0, wd, top):
    """TypeScript: low arching fronds (kept under the pyramids)."""
    g = R["green"]
    cx = x0 + wd // 2
    fronds = [(-1.25, 22), (-0.8, 22), (-0.35, 21), (0.1, 21), (0.55, 22), (1.0, 22), (1.4, 18), (-1.5, 18)]
    for (a, ln) in fronds:
        for i in range(ln):
            t = i / float(ln)
            x = cx + math.sin(a) * i * 1.05
            y = top - math.cos(a) * i * 0.75 + (t ** 2) * 10 * abs(math.sin(a))
            px(round(x), round(y), g[2])
            if i % 2 == 0 and i > 1:
                L = int(4 * (1 - t) + 2)
                for side in (-1, 1):
                    for j in range(1, L):
                        lx = x + side * j * math.cos(a) * 0.9
                        ly = y + side * j * math.sin(a) * 0.9 - j * 0.3
                        v = 0.45 + (0.22 if side < 0 else -0.05) + 0.25 * float(lamp_light(lx, ly)) - 0.15 * (j / L)
                        px(round(lx), round(ly), int(ramp_q(v, g[2:8], round(lx), round(ly), 0.2)))


def echeveria(x0, wd, top):
    """Shell: pale blue-green rosette with blushing tips."""
    g, b = R["green"], R["blue"]
    cx = x0 + wd // 2
    cy = top - 1
    ramp = [b[2], g[4], g[5], g[6], g[7]]
    tiers = [(9, 7, 195, 345, 2.4), (6, 5, 215, 325, 2.2), (4, 3, 240, 300, 1.8)]
    for ti, (ln, n, a0, a1, wdt) in enumerate(tiers):
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * k / max(1, n - 1))
            tip = (cx + math.cos(a) * ln, cy - ti * 2 + math.sin(a) * ln * 0.55)
            ang = math.atan2(tip[1] - (cy - ti * 2), tip[0] - cx)
            leaf(cx, cy - ti * 2, ang, ln, wdt, ramp, None, ol=g[1])
            px(round(tip[0]), round(tip[1]), R["red"][4])


def cactus(x0, wd, top, h=20):
    """Java: ribbed columnar cactus with areoles and a red bloom."""
    g = R["green"]
    cx = x0 + wd // 2
    for i in range(h):
        y = top - i
        half = 4 if i < h - 3 else 4 - (i - (h - 4))
        for x in range(cx - half, cx + half + 1):
            u = (x - cx) / max(half, 1)
            rib = (x - cx) % 3 == 0
            v = 0.62 - 0.42 * u + (-0.18 if rib else 0) + 0.15 * float(lamp_light(x, y))
            px(x, y, int(ramp_q(v, g[1:7], x, y, 0.2)))
        px(cx + half, y, g[1])
        if i % 4 == 2:
            px(cx - half - 1, y, R["paper"][2])
    for (dx, dy, c) in ((0, -1, 4), (-1, 0, 3), (1, 0, 3), (0, 0, 2)):
        px(cx + dx, top - h + dy, R["red"][c])


def sprout(x0, wd, top):
    """C: a tiny seedling."""
    g = R["green"]
    cx = x0 + wd // 2
    vline(cx, top - 6, top, g[3])
    for (dx, dy, c) in ((-1, -7, 5), (-2, -7, 6), (-3, -8, 6), (-2, -8, 5), (1, -7, 4), (2, -7, 5), (3, -8, 5), (2, -8, 4)):
        px(cx + dx, top + dy, g[c])


def windowsill():
    names = LANGS[:5]
    gap = 3
    x = 200
    specs = []
    for i, name in enumerate(names):
        wd = pot_width(name)
        if i == 0:
            wd = max(wd, 38)
        specs.append((name, x, wd, potfit.height(name, wd, POT_H[i])))
        x += wd + gap
    assert x - gap <= 411, f"sill pots overflow: {x}"
    by = room.SILL_Y + 1
    for (name, x0, wd, ht) in specs:
        soil_top(x0, wd, by - ht + 1, name)
    for i, (name, x0, wd, ht) in enumerate(specs):
        getattr(plants, SILL_PLANTS[i])(x0, wd, by - ht + 1)
    for (name, x0, wd, ht) in specs:
        pot(x0, wd, ht, name, by)
    for i, (name, x0, wd, ht) in enumerate(specs):          # what hangs over the rim, in front of the pot
        front = getattr(plants, SILL_PLANTS[i] + "_front", None)
        if front:
            front(x0, wd, by - ht + 1)
    return specs


def soil_top(x0, wd, y0, name):
    """The open top of a sill pot seen slightly from above: the inner back
    wall of the pot (glaze in shadow) and the soil surface, an ellipse inside
    the rolled lip, darker at the back, with crumbs and a lit lump or two."""
    ramp = pot_ramp(name)
    cxm = x0 + (wd - 1) / 2.0
    hw = wd / 2.0
    for y in range(y0 - 3, y0):
        for x in range(x0 - 1, x0 + wd + 1):
            u = (x - cxm) / (hw + 0.5)
            e = u * u + ((y - (y0 - 0.5)) / 3.0) ** 2
            if e > 1.0:
                continue
            if y == y0 - 3 or e > 0.78:
                c = ramp[1]                      # lip back edge / inner wall
            else:
                c = w_[1] if (hash01(x, y, 3) > 0.25) else w_[2]
                if y == y0 - 1 and hash01(x, y, 4) > 0.8:
                    c = w_[3]
            px(x, y, c)





# ======================================================================
# CHAIR + CAT
# chair geometry (front view, facing the room; one vanishing point)
CH_CX = 258           # centre of the front edge
CH_FF, CH_FB = 548, 520   # floor rows of the front and back feet
CH_HALF = 43          # half width of the seat at the front
CH_SEAT = 88          # seat height in px at the front feet


def ch_back(x):
    """x of a front-plane point moved to the chair's back plane."""
    r = (CH_FB - room.VP[1]) / (CH_FF - room.VP[1])
    return room.VP[0] + (x - room.VP[0]) * r


def chair():
    """Wooden desk chair seen from the front (pulled out from the desk and
    turned to the room), in the same one-point perspective as the desk and
    floor: front feet lower than back feet, seat sides converging to the
    vanishing point. Slat back with crest rail, square tapered legs,
    H-stretcher, tie-on cushion. Light: lamp behind/above left (warm rims,
    lit top surfaces, front faces in half shadow), screen glow from behind,
    cool moon rim on right edges."""
    w, n = w_, R["blue"]
    r = (CH_FB - room.VP[1]) / (CH_FF - room.VP[1])
    k = CH_SEAT / (CH_FF - room.VP[1])               # px per unit height at the front
    FLx, FRx = CH_CX - CH_HALF, CH_CX + CH_HALF       # seat front corners (outer)
    BLx, BRx = round(ch_back(FLx)), round(ch_back(FRx))
    SF = CH_FF - CH_SEAT                              # seat top, front edge row
    SB = CH_FB - round(k * (CH_FB - room.VP[1]))      # seat top, back edge row
    POST_TOP = SB - 77

    def wood_px(x, y, v):
        px(x, y, ramp_q(v, w[1:7], x, y, 0.2))

    # --- shadow on the floor/rug under the chair (soft, thrown forward-right)
    under = quad_mask([(FLx + 2, CH_FF), (FRx + 6, CH_FF + 2), (BRx + 3, CH_FB), (BLx + 2, CH_FB)])
    ys, xs = np.nonzero(under)
    for x, y in zip(xs, ys):
        inner = CH_FB + 8 < y < CH_FF - 3 and FLx + 10 < x < FRx - 6
        if inner and (x + y) % 2 == 0:
            px(x, y, darken(get(x, y), 1))
    for (fx, fy, wd) in ((FLx, CH_FF, 5), (FRx - 4, CH_FF, 5), (BLx + 1, CH_FB, 4), (BRx - 4, CH_FB, 4)):
        for i in range(wd + 5):
            px(fx + 1 + i, fy + 1, darken(get(fx + 1 + i, fy + 1), 2 if i < wd + 2 else 1))
        px(fx + wd + 1, fy, darken(get(fx + wd + 1, fy), 2))

    # --- back legs (below the seat), 4 px, tapering
    def leg(x0, y0, y1, wd, base):
        for y in range(y0, y1 + 1):
            t = (y - y0) / float(max(1, y1 - y0))
            ww = wd - (1 if t > 0.6 else 0)
            for j in range(ww):
                v = base + (0.22 if j == 0 else -0.2 if j == ww - 1 else 0)
                v += 0.10 * float(lamp_light(x0 + j, y - 150))
                wood_px(x0 + j + (1 if t > 0.6 and j == ww - 1 and False else 0), y, v)
            if ww < wd:
                pass
    leg(BLx + 1, SB + 6, CH_FB, 4, 0.16)
    leg(BRx - 4, SB + 6, CH_FB, 4, 0.12)
    # side stretchers (front leg -> back leg, 12 units above the floor) and the cross stretcher
    hF = round(k * 12 * (CH_FF - room.VP[1]) / (CH_FF - room.VP[1]) * 2.2)
    yF, yB = CH_FF - 24, CH_FB - 22
    for (xf, xb) in ((FLx + 3, BLx + 2), (FRx - 3, BRx - 3)):
        for i in range(yF - yB + 1):
            t = i / float(max(1, yF - yB))
            x = round(xf + (xb - xf) * t)
            px(x, yF - i, w[3]); px(x + 1, yF - i, w[1])
    ym = (yF + yB) // 2
    for x in range(FLx + 5, FRx - 3):
        px(x, ym, w[4] if x % 7 else w[3]); px(x, ym + 1, w[2]); px(x, ym + 2, w[1])
    # --- front legs, 5 px, square and tapered; lit left arris
    leg(FLx, SF + 10, CH_FF, 5, 0.30)
    leg(FRx - 4, SF + 10, CH_FF, 5, 0.22)
    # front stretcher (higher than the sides, as on real chairs)
    for x in range(FLx + 5, FRx - 4):
        px(x, yF - 6, w[4]); px(x, yF - 5, w[3]); px(x, yF - 4, w[1])

    # --- backrest: two posts rising from the back legs, crest rail,
    # three vertical slats, lower rail
    def post(x0, bright):
        for y in range(POST_TOP, SB + 1):
            lean = (SB - y) // 40                     # a slight backward rake
            xs_ = x0 + (lean if x0 < room.VP[0] else -lean // 2)
            for j in range(4):
                v = bright + (0.30 if j == 0 else -0.18 if j == 3 else 0) + 0.10 * float(screen_light(xs_ + j, y))
                wood_px(xs_ + j, y, v)
        # finial
        xs_ = x0 + ((SB - POST_TOP) // 40 if x0 < room.VP[0] else -((SB - POST_TOP) // 40) // 2)
        for (dx, dy, c) in ((0, -1, 4), (1, -1, 5), (2, -1, 4), (3, -1, 2), (1, -2, 5), (2, -2, 3), (1, -3, 4)):
            px(xs_ + dx, POST_TOP + dy, w[c])
    LP, RP = BLx + 1, BRx - 4
    # slats first (they sit between the rails, behind the posts' faces)
    rail_lo = SB - 14
    for sx in (LP + 16, (LP + RP) // 2, RP - 15):
        for y in range(POST_TOP + 11, rail_lo):
            for j in range(4):
                v = 0.20 + (0.22 if j == 0 else -0.15 if j == 3 else 0.02) + 0.08 * float(screen_light(sx + j, y))
                wood_px(sx + j - 1, y, v)
    post(LP, 0.30)
    post(RP, 0.22)
    # crest rail: arched top, 9 px, lit top edge (lamp + moon from behind/above)
    for x in range(LP + 4, RP):
        u = (x - LP) / float(RP - LP)
        arch = round(3 * math.sin(math.pi * u))
        y0 = POST_TOP + 2 - arch
        for y in range(y0, POST_TOP + 11):
            j = y - y0
            v = 0.30 + (0.32 if j == 0 else 0.12 if j == 1 else -0.22 if y == POST_TOP + 10 else 0)
            v += 0.12 * float(screen_light(x, y)) - 0.10 * u
            wood_px(x, y, v)
    # lower rail
    for x in range(LP + 4, RP):
        u = (x - LP) / float(RP - LP)
        for j in range(4):
            v = 0.26 + (0.25 if j == 0 else -0.2 if j == 3 else 0) - 0.08 * u
            wood_px(x, rail_lo + j, v)

    # --- seat board: top border (visible around the cushion) and front edge
    seat = quad_mask([(FLx, SF), (FRx, SF), (BRx, SB), (BLx, SB)])
    ys, xs = np.nonzero(seat)
    for x, y in zip(xs, ys):
        v = 0.55 + 0.15 * float(lamp_light(x, y - 150)) - 0.1 * (x - FLx) / (FRx - FLx)
        wood_px(x, y, v)
    for x in range(FLx, FRx + 1):
        wood_px(x, SF + 1, 0.62)                        # rounded front arris
        for y in range(SF + 2, SF + 5):
            wood_px(x, y, 0.32 - 0.03 * (y - SF))
        px(x, SF + 5, w[1])
        # apron under the seat front
        if FLx + 5 <= x <= FRx - 5:
            for y in range(SF + 6, SF + 11):
                wood_px(x, y, 0.20 - (0.12 if y == SF + 10 else 0))
    px(FLx, SF + 1, w[6]); px(FRx, SF + 1, w[4])

    # --- tie-on cushion: soft block, lit from behind-left (lamp) and above (screen)
    cu = quad_mask([(FLx + 3, SF - 4), (FRx - 3, SF - 4), (BRx - 3, SB + 1), (BLx + 3, SB + 1)])
    for (cx_, cy_) in ((FLx + 3, SF - 4), (FRx - 3, SF - 4), (BRx - 3, SB + 1), (BLx + 3, SB + 1)):
        cu[cy_, cx_] = False
    ys, xs = np.nonzero(cu)
    for x, y in zip(xs, ys):
        u = (x - FLx) / float(FRx - FLx)
        t = (y - SB) / float(SF - SB)                 # 0 back .. 1 front
        dome = 1 - ((u - 0.42) / 0.62) ** 2 - ((t - 0.40) / 0.75) ** 2
        v = 0.40 + 0.22 * dome + 0.16 * (1 - t) - 0.22 * u + 0.12 * float(screen_light(x, y))
        px(x, y, ramp_q(v, n[1:6], x, y, 0.1))
    # front face of the cushion: piping on the top edge, slight bulge at the middle
    for x in range(FLx + 3, FRx - 2):
        u = (x - FLx) / float(FRx - FLx)
        bulge = 1 if 0.18 < u < 0.82 else 0
        px(x, SF - 4, n[4] if u < 0.7 else n[3])              # piping catches the light
        px(x, SF - 3, n[2]); px(x, SF - 2, n[2] if u < 0.5 else n[1])
        px(x, SF - 1, n[1])
        if bulge:
            px(x, SF, n[1] if (x % 2) else n[0])
    px(FLx + 3, SF - 3, n[3]); px(FRx - 3, SF - 3, n[1])
    # side seam line of the cushion top (left side, catching lamp)
    for y in range(SB + 2, SF - 4):
        t = (y - SB) / float(SF - SB)
        xl = round(BLx + 3 + (FLx + 3 - BLx - 3) * t)
        px(xl, y, n[4] if y % 2 else n[3])
    # ties round the back posts
    for (tx, d) in ((LP + 4, 1), (RP - 1, -1)):
        for (dx, dy) in ((0, 0), (d, 1), (d, 2), (2 * d, 3), (2 * d, 4)):
            px(tx + dx, SB - 1 + dy, n[3] if dy < 2 else n[2])


def cat(cx=258, cy=430, S=1.0):
    """Ginger tabby curled asleep: loaf body, head resting on its paws on the
    left, tail wrapped along the front. Lit from the upper left (lamp) with a
    cool rim from the laptop screen on its back."""
    c = R["cat"]
    ramp = [R["wood"][2]] + c
    rx, ry = 28 * S, 12 * S
    body = ellipse_mask(cx - rx, cy - ry, cx + rx, cy + ry) & (YY <= cy + 8 * S)
    hcx, hcy, hr = cx - 28 * S, cy + 1, 10.5 * S
    head = ellipse_mask(hcx - hr, hcy - hr + 1, hcx + hr, hcy + hr - 1)
    m = body | head
    ys, xs = np.nonzero(m)
    for x, y in zip(xs, ys):
        if head[y, x]:
            nx, ny = (x - hcx) / hr, (y - hcy) / hr
            v = 0.84 - 0.30 * nx - 0.42 * ny
            if ny < -0.35 and abs(nx) < 0.5 and (x - int(hcx)) % 3 == 0:
                v -= 0.25
        else:
            nx, ny = (x - cx) / rx, (y - cy) / ry
            v = 0.66 - 0.30 * nx - 0.48 * ny - 0.18 * max(0, ny - 0.4)
        px(x, y, int(ramp_q(v, ramp, x, y, 0.25)))
    outline_mask(m, R["wood"][1], only_where=(YY > cy - 2) | (XX > cx + 12))
    # tabby stripes from the line of the back
    for sx in range(cx - int(21 * S), cx + int(26 * S), int(round(5 * S))):
        e = 1 - ((sx - cx) / rx) ** 2
        if e <= 0.05:
            continue
        ytop = cy - ry * math.sqrt(e)
        dx, dy = cx - sx, (cy + 4) - ytop
        L = math.hypot(dx, dy)
        dx, dy = dx / L, dy / L
        length = round((8 if abs(sx - cx) < 18 * S else 5) * S)
        for i in range(length):
            x = sx + dx * i + 0.6 * math.sin(i * 0.5)
            y = ytop + 1 + dy * i
            for wd in ((0, 1) if i < length * 0.55 else (0,)):
                X, Y = round(x + wd), round(y)
                cc = get(X, Y)
                if cc in ramp and not head[Y, X]:
                    px(X, Y, ramp[max(0, ramp.index(cc) - 2)])
    edge = inner_edge(head, 1, 0) | inner_edge(head, 1, 1) | inner_edge(head, 0, 1)
    ys2, xs2 = np.nonzero(edge & body)
    for x, y in zip(xs2, ys2):
        px(x + 1, y, ramp[1])
    hcx_i, hcy_i = int(round(hcx)), int(round(hcy))
    q = lambda dx, dy: (hcx_i + round(dx * S), hcy_i + round(dy * S))
    ears = [(q(-9, -5), q(-7, -15), q(-1, -9)),
            (q(2, -9), q(7, -14), q(9, -4))]
    for ei, (p0, p1, p2) in enumerate(ears):
        em = poly_mask([p0, p1, p2])
        ys3, xs3 = np.nonzero(em)
        for x, y in zip(xs3, ys3):
            u = (x - min(p0[0], p1[0])) / max(1, (max(p2[0], p1[0]) - min(p0[0], p1[0])))
            px(x, y, ramp[5] if u < 0.25 else ramp[4] if u < 0.6 else ramp[3] if ei == 0 else ramp[2])
        inner = poly_mask([(p0[0] + 2, p0[1] - 1), (p1[0], p1[1] + 4), (p2[0] - 2, p2[1] - 1)])
        ys3, xs3 = np.nonzero(inner)
        for x, y in zip(xs3, ys3):
            px(x, y, R["red"][4] if (x + y) % 2 else R["red"][3])
        outline_mask(em & ~head, R["wood"][1], only_where=~head)
    for (ex, ey) in ((hcx_i - round(5 * S), hcy_i), (hcx_i + round(4 * S), hcy_i)):
        px(ex - 1, ey - 1, R["wood"][1]); px(ex, ey, R["wood"][1]); px(ex + 1, ey, R["wood"][1]); px(ex + 2, ey - 1, R["wood"][1])
    for (dx, dy, col) in ((-2, 3, 3), (-1, 3, 3), (0, 3, 3), (1, 3, 3), (2, 3, 3),
                          (-2, 4, 3), (-1, 4, 2), (1, 4, 2), (2, 4, 3), (-1, 5, 2), (0, 5, 2), (1, 5, 2)):
        px(hcx_i + dx, hcy_i + dy, R["paper"][col])
    px(hcx_i, hcy_i + 3, R["red"][4]); px(hcx_i, hcy_i + 4, R["red"][2])
    for (dx, dy) in ((-7, 4), (-9, 3), (7, 4), (9, 3)):
        px(hcx_i + round(dx * S), hcy_i + dy, R["paper"][2])
    pl = round(6 * S)
    for (x0, y0) in ((hcx_i - round(8 * S), hcy_i + round(8 * S)), (hcx_i + 1, hcy_i + round(8 * S))):
        for dx in range(pl):
            px(x0 + dx, y0, R["paper"][3] if dx < pl - 2 else R["paper"][2])
            px(x0 + dx, y0 + 1, R["paper"][2] if dx < pl - 1 else R["paper"][1])
        px(x0 + 2, y0 + 1, R["paper"][1]); px(x0 + 4, y0 + 1, R["paper"][1])
    # tail
    pts = []
    nt = round(58 * S)
    for i in range(nt):
        t = i / float(nt - 1)
        pts.append((cx + 25 * S - t * 44 * S, cy + 7 * S + 2.5 * S * math.sin(t * math.pi) - 1.5 * t, t))
    for (x, y, t) in pts:
        for dd in (-2, -1, 0, 1, 2):
            if t > 0.9 and abs(dd) == 2:
                continue
            col = {-2: 4, -1: 3, 0: 3, 1: 2, 2: 1}[dd]
            if int(t * (nt - 1)) % 9 == 0 and t < 0.88 and dd < 1:
                col -= 1
            if t > 0.88:
                col = {-1: 1, 0: 1, 1: 0}.get(dd, 1)
            px(round(x), round(y + dd), ramp[max(0, col)])
    for (x, y, t) in pts:
        if t < 0.92:
            px(round(x), round(y + 3), R["wood"][1])
    # cool rim light on the back from the screen
    for x in range(cx - int(16 * S), cx + int(20 * S)):
        e = 1 - ((x - cx) / rx) ** 2
        if e <= 0:
            continue
        y = int(math.floor(cy - ry * math.sqrt(e) + 0.5))
        while get(x, y) not in ramp and y < cy:
            y += 1
        if (x % 4) != 3:
            px(x, y, R["scr"][5] if (x % 4) == 0 else c[4])


def basket():
    """Round wicker basket with volume: stakes that follow the curve, woven
    rows that go over/under, a rolled rim, dark inside, and a striped throw
    bunched in it with one end draped over the front."""
    w, r = w_, R["red"]
    cx, rim_y, rx, ry = 58, 496, 44, 8
    bot_y, brx = 552, 38
    # floor shadow (lamp from the upper right of the basket -> shadow left/front)
    for y in range(bot_y - 3, bot_y + 5):
        for x in range(cx - brx - 8, cx + brx + 2):
            if ((x - cx + 4) / (brx + 6)) ** 2 + ((y - bot_y) / 5.0) ** 2 <= 1:
                px(x, y, INK if (x + y) % 2 or y > bot_y else get(x, y))
    # inside (back half of the opening), dark
    for y in range(rim_y - ry, rim_y + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - rim_y) / ry) ** 2 <= 1:
                px(x, y, w[0] if y < rim_y - 3 else w[1])
    # body
    for y in range(rim_y, bot_y + 1):
        t = (y - rim_y) / float(bot_y - rim_y)
        hw = rx + (brx - rx) * t
        yb = y
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x - cx) / hw
            if abs(u) > 1:
                continue
            phi = math.asin(max(-1, min(1, u)))
            stake = math.floor((phi + 1.6) * 7.5)
            row = (y - rim_y) // 3
            over = (stake + row) % 2 == 0
            ry_in = (y - rim_y) % 3
            # cylinder shading, light from the right/up
            v = 0.42 + 0.30 * u - 0.18 * t + 0.06 * math.cos(phi)
            if over:
                v += [0.12, 0.04, -0.12][ry_in]           # weaver: round top, shadowed bottom
            else:
                v += -0.05 if ry_in == 1 else -0.18
            # stake edge
            if abs(((phi + 1.6) * 7.5) % 1 - 0.0) < 0.12 * (1 + abs(u)):
                v -= 0.12
            c = ramp_q(v, [w[1], w[2], w[3], w[4], w[5], w[6]], x, y, 0.15)
            px(x, y, int(c))
        # silhouette edges
        px(int(cx - hw), y, w[1]); px(int(cx + hw), y, w[2])
    # bottom edge curve
    for x in range(cx - brx, cx + brx + 1):
        yy = bot_y + round(3 * math.sqrt(max(0, 1 - ((x - cx) / brx) ** 2)))
        for y in range(bot_y, yy + 1):
            px(x, y, w[1])
    # the throw: bunched mound filling the opening, striped
    for y in range(rim_y - 18, rim_y + 2):
        for x in range(cx - rx + 4, cx + rx - 3):
            nx = (x - cx) / (rx - 4.0)
            mound = rim_y - 4 - 13 * math.sqrt(max(0, 1 - nx * nx)) * (0.8 + 0.2 * math.cos(nx * 6))
            if y < mound:
                continue
            ny = (y - mound) / 14.0
            fold = math.sin(nx * 9 + 0.5)
            v = 0.62 + 0.18 * nx + 0.18 * fold - 0.35 * ny
            c = int(ramp_q(v, r[1:6], x, y, 0.2))
            if int(x - cx + 60 + 3 * fold) % 11 in (0, 1):
                c = R["brass"][2] if v > 0.5 else R["red"][1]
            px(x, y, c)
    # rolled rim: front half of the ellipse, 3 px thick, wrapped diagonally
    for x in range(cx - rx - 1, cx + rx + 2):
        u = (x - cx) / (rx + 1.0)
        if abs(u) > 1:
            continue
        yc = rim_y + ry * math.sqrt(1 - u * u)
        for j in range(-1, 3):
            y = round(yc) + j
            wrap = (x + y) % 4 < 2
            v = 0.55 + 0.25 * u + (0.2 if j == -1 else -0.25 if j == 2 else 0) + (0.08 if wrap else -0.06)
            px(x, y, ramp_q(v, [w[2], w[3], w[4], w[5], w[6], w[7]], x, y, 0.15))
    # back rim (thin, above the throw where visible)
    for x in range(cx - rx, cx + rx + 1):
        u = (x - cx) / float(rx)
        y = round(rim_y - ry * math.sqrt(max(0, 1 - u * u)))
        if get(x, y) in (w[0], w[1]):
            px(x, y, w[4] if u > 0 else w[3])
            px(x, y - 1, w[3])
    # draped end over the front right rim, hanging folds and fringe
    x0d, x1d = cx + 6, cx + 30
    for x in range(x0d, x1d + 1):
        u = (x - cx) / (rx + 1.0)
        ytop = round(rim_y + ry * math.sqrt(max(0, 1 - u * u))) - 2
        k = (x - x0d) / float(x1d - x0d)
        ybot = ytop + 22 + round(3 * math.sin(k * 7))
        fold = math.sin(k * 11)
        for y in range(ytop, ybot + 1):
            t = (y - ytop) / float(ybot - ytop)
            v = 0.55 + 0.25 * fold - 0.15 * t + 0.1 * (1 - k)
            c = int(ramp_q(v, r[1:6], x, y, 0.2))
            if 8 <= y - ytop <= 9:
                c = R["brass"][3] if fold > 0 else R["brass"][2]
            if x in (x0d, x1d):
                c = r[1]
            px(x, y, c)
        if x % 2 == 0:
            px(x, ybot + 1, R["paper"][1]); px(x, ybot + 2, R["paper"][0])


STAT_ROWS = [("contributions", "contributions"), ("commits", "commits"), ("lines of code", "loc")]


def laptop():
    """Open laptop: lid with bezel and webcam, hinge, keyboard deck in
    perspective, trackpad; the stats glow on its screen."""
    import bigfont
    m, s = R["metal"], R["scr"]
    BY, FY = 304, 322                 # deck back / front edge rows
    LC = SCREEN[0]                    # laptop sits centred on the desk, under the lamp light
    BX0, BX1, FX0, FX1 = LC - 56, LC + 56, LC - 60, LC + 60

    def deck_x(y):
        t = (y - BY) / float(FY - BY)
        return BX0 + (FX0 - BX0) * t, BX1 + (FX1 - BX1) * t

    # shadow of the laptop on the desk, thrown right by the lamp
    for y in range(BY + 1, FY + 4):
        xa, xb = deck_x(min(y, FY))
        for x in range(int(xb) + 1, int(xb) + 10 - (y - BY) // 4):
            if get(x, y) in w_:
                px(x, y, w_[max(1, w_.index(get(x, y)) - 2)])
    # deck top surface
    for y in range(BY, FY + 1):
        xa, xb = deck_x(y)
        for x in range(int(round(xa)), int(round(xb)) + 1):
            u = (x - xa) / (xb - xa)
            v = 0.50 - 0.20 * u + 0.25 * float(lamp_light(x, y)) + 0.1 * (y - BY) / 20.0
            c = ramp_q(v, m[2:7], x, y, 0.25)
            if x == int(round(xa)):
                c = m[5]                                  # lit left edge
            if x == int(round(xb)):
                c = m[2]
            px(x, y, int(c))
    # front face of the deck
    xa, xb = deck_x(FY)
    for x in range(int(xa), int(xb) + 1):
        px(x, FY + 1, m[3]); px(x, FY + 2, m[2]); px(x, FY + 3, INK)
    px(int(xa), FY + 1, m[4])
    # keyboard well and keys (4 rows), perspective-spaced
    rows = [(307, 0.0), (310, 0.0), (313, 0.0), (316, 0.0)]
    for ri, (ky, _) in enumerate(rows):
        xa, xb = deck_x(ky)
        xa += 9 - ri * 0.5
        xb -= 9 - ri * 0.5
        hline(int(xa) - 1, int(xb) + 1, ky - 1, m[1])
        hline(int(xa) - 1, int(xb) + 1, ky + 1, m[1])
        n = 15 if ri < 3 else 0
        if ri == 3:
            # modifier, space bar, modifiers
            segs = [(0.0, 0.14), (0.16, 0.28), (0.30, 0.70), (0.72, 0.84), (0.86, 1.0)]
        else:
            segs = [(k / n + 0.008, (k + 1) / n - 0.03) for k in range(n)]
        for (a, b) in segs:
            x0k, x1k = xa + (xb - xa) * a, xa + (xb - xa) * b
            for x in range(int(round(x0k)), int(round(x1k)) + 1):
                L = float(screen_light(x, ky))
                c = m[4] if L < 0.75 else s[3] if (x + ri) % 3 == 0 else m[4]
                if lamp_light(x, ky) > 0.42:
                    c = m[5]
                px(x, ky, c)
            px(int(round(x1k)), ky, m[2])
    # trackpad
    for y in range(318, 321):
        xa, xb = deck_x(y)
        cxp = (xa + xb) / 2
        for x in range(int(cxp - 14 - (y - 318) * 0.5), int(cxp + 14 + (y - 318) * 0.5) + 1):
            px(x, y, m[4] if y == 318 else m[3])
    # hinge
    for x in range(BX0 + 4, BX1 - 3):
        px(x, BY - 1, m[1]); px(x, BY - 2, m[2])
    for hx in (BX0 + 10, BX1 - 12):
        hline(hx, hx + 6, BY - 2, m[3])
    # lid: dark bezel, lit rims, rounded top corners
    LX0, LX1, LY0, LY1 = LC - 55, LC + 55, 236, BY - 3
    for y in range(LY0, LY1 + 1):
        for x in range(LX0, LX1 + 1):
            cx_ = min(x - LX0, LX1 - x)
            cy_ = y - LY0
            if cx_ + cy_ < 2:
                continue
            c = m[1] if (y < LY0 + 2 or x < LX0 + 2 or x > LX1 - 2 or y > LY1 - 5) else m[0]
            px(x, y, c)
    for y in range(LY0 + 2, LY1 + 1):
        px(LX0, y, R["wood"][5] if lamp_light(LX0, y) > 0.3 else m[4])   # warm rim from the lamp
        px(LX1, y, m[2])
    hline(LX0 + 2, LX1 - 2, LY0, m[4])
    px(LC, LY0 + 2, m[3]); px(LC, LY0 + 1, m[2])                       # webcam
    hline(LX0 + 2, LX1 - 2, LY1 - 2, m[2])                                # chin line
    # screen (v10): a terminal window. Dark blue-black with a soft centre glow
    # and a dithered vignette towards the bezel.
    SX0, SX1, SY0, SY1 = LX0 + 5, LX1 - 5, LY0 + 5, LY1 - 7
    for y in range(SY0, SY1 + 1):
        for x in range(SX0, SX1 + 1):
            d = math.hypot((x - (SX0 + SX1) / 2) / 58.0, (y - (SY0 + SY1 + 8) / 2) / 34.0)
            c = ramp_q(0.30 - 0.28 * d, [m[0], s[0], s[1]], x, y, 0.35)
            edge = min(x - SX0, SX1 - x, y - SY0, SY1 - y)
            if edge == 0 or (edge == 1 and (x + y) % 2 == 0):
                c = m[0]                                   # vignette at the glass edge
            px(x, y, c)
    # cool glow on the wall around the lid (night only: by day it is lost in the daylight)
    for y in range(LY0 - 14, LY1 + 1) if not DAY else ():
        for x in range(LX0 - 14, LX1 + 15):
            c = get(x, y)
            if c not in wl_:
                continue
            dd = math.hypot(max(LX0 - x, x - LX1, 0), max(LY0 - y, 0))
            prob = (1 - dd / 13.0) * 0.8
            if BAYER[y % 4, x % 4] + 0.47 < prob:
                px(x, y, k_[min(4, wl_.index(c) + 1)])
    # title bar: thin, three small window dots (muted), 1 px rule below
    TB = SY0 + 3
    for y in range(SY0, TB + 1):
        for x in range(SX0, SX1 + 1):
            px(x, y, m[1] if y < TB else m[2])
    hline(SX0, SX1, SY0, m[2])                             # bar top catches a little light
    for i, col in enumerate((R["red"][2], R["brass"][2], R["green"][3])):
        dx = SX0 + 3 + i * 4
        for (ex, ey) in ((0, 1), (1, 1), (0, 2), (1, 2)):
            px(dx + ex, SY0 + ey, col)
    # prompt line: "$ stats"
    PB = TB + 8                                            # prompt baseline
    lx = SX0 + 3
    paint_text(text_pixels("$", lx, PB), s[4])
    paint_text(text_pixels("stats", lx + text_width("$ "), PB), m[5])
    # output: small muted labels left, big digits right-aligned on one baseline
    tops = [PB + 3, PB + 16, PB + 29]
    assert tops[-1] + 10 <= SY1 - 2, "stats overflow the screen"
    for (label, key), top in zip(STAT_ROWS, tops):
        base = top + 10
        val = statfit.fit(DATA[key], SX1 - 2 - lx - text_width(label) - 3, key == "loc")
        paint_text(text_pixels(label, lx, base), s[3])
        dw = bigfont.digit_width(val)
        vx = SX1 - 2 - dw
        assert vx - (lx + text_width(label)) >= 3, f"stat row too wide: {label}"
        pix = set(bigfont.digit_pixels(val, vx, top))
        for (X, Y) in pix:
            q = (X + 1, Y + 1)                             # 1 px drop shadow, keeps digits crisp
            if q not in pix:
                px(q[0], q[1], m[0])
        for (X, Y) in pix:
            px(X, Y, s[6] if (X, Y - 1) not in pix else s[5])
    # glass glare: one soft diagonal band, top right, only on the background
    bgs = (m[0], s[0], s[1])
    for y in range(TB + 1, SY1):
        for x in range(SX0, SX1):
            t = (SX1 - x) + (y - TB) * 1.3
            if 14 < t < 22 and (x + y) % 2 == 0 and get(x, y) in bgs:
                px(x, y, s[1] if get(x, y) != s[1] else s[2])
    if ANIM.get("cursor"):                                  # blinking block cursor after "$ stats"
        cxx = lx + text_width("$ stats ") + 1
        rect(cxx, PB - 5, cxx + 3, PB, s[4])

POT_STYLE = {
    "Python":     (["blue"], [0, 1, 2, 3, 4], "light"),
    "HTML":       (None, None, "light"),
    "JavaScript": (["brass"], [1, 2, 3, 4, 5], "dark"),
    "TypeScript": (["blue"], [1, 2, 3, 4, 5], "light"),
    "CSS":        (["purple"], [0, 1, 2, 3], "light"),
    "Shell":      (["green"], [3, 4, 5, 6, 7], "darkgreen"),
    "Java":       (["wood"], [3, 4, 5, 6, 7], "light"),
    "C":          (["metal"], [1, 2, 3, 4, 5], "light"),
    "SCSS":       (["pink"], [0, 1, 2, 3], "light"),
    "Dockerfile": (["slate"], [0, 1, 2, 3], "light"),
    "Makefile":   (["green"], [1, 2, 3, 4, 5], "light"),
}


def pot_ramp(name):
    if name == "HTML":
        return [R["red"][2], R["red"][3], R["red"][4], R["cat"][2], R["light"][0]]
    rn, idx, _ = POT_STYLE.get(name, (["slate"], [0, 1, 2, 3], "light"))
    return [R[rn[0]][i] for i in idx]


def pot_width(name):
    label = potfit.label(name)
    return text_width(label) + 8 if len(label) > 1 else 14


def rubber_plant(x0, wd, top, scale=1.0):
    """HTML: rubber plant: one woody trunk from the soil with a side branch;
    large glossy oval leaves, each on a short petiole from a node."""
    g = R["green"]
    cx = x0 + wd // 2
    soil = top - 1
    trunk = _path([(cx, soil), (cx - 1, soil - 26), (cx + 1, soil - 46)])
    branch = _path([(cx - 1, soil - 18), (cx + 3, soil - 25), (cx + 8, soil - 32)])
    leaves = [(trunk, 7, -2.55, 12), (trunk, 11, -0.5, 12), (trunk, 20, -2.7, 12), (branch, len(branch) - 1, -0.7, 12),
              (trunk, 30, -2.25, 12), (trunk, 38, -0.95, 11), (trunk, len(trunk) - 1, -1.75, 10), (trunk, 35, -2.85, 10)]
    def wood_line(pts, wide):
        for (x, y) in pts:
            px(x, y, w_[5] if float(lamp_light(x, y)) > 0.4 else w_[4])
            if wide:
                px(x + 1, y, w_[3])
    wood_line(trunk, True)
    wood_line(branch, False)
    for (path, j, a, ln) in leaves:
        x, y = path[min(j, len(path) - 1)]
        bx, by_ = x + round(math.cos(a) * 2), y + round(math.sin(a) * 2)
        leaf(bx, by_, a, ln, 5.0, [g[1], g[2], g[3], g[4], g[5], g[6]], g[6], ol=g[0])
        px(round(bx + math.cos(a) * ln * 0.45 - math.sin(a) * 1.5),
           round(by_ + math.sin(a) * ln * 0.45 + math.cos(a) * 1.5) - 1, g[7])
        for (qx, qy) in _path([(x, y), (bx, by_)]):
            px(qx, qy, w_[4])
    # the trunk passes in front of the lower leaf bases; its red sheath at the top
    wood_line(trunk[:32], True)
    tx, ty = trunk[-1]
    px(tx, ty - 1, R["red"][3]); px(tx, ty - 2, R["red"][4])


def jade(x0, wd, top):
    """CSS: small jade plant: forked brown stems, plump paired leaves."""
    g = R["green"]
    cx = x0 + wd // 2
    stem([(cx, top), (cx, top - 6), (cx - 4, top - 11)], w_[4])
    stem([(cx, top - 6), (cx + 4, top - 12)], w_[4])
    for (lx, ly) in ((cx - 4, top - 11), (cx + 4, top - 12), (cx, top - 6)):
        for (dx, dy) in ((-3, -1), (2, -2), (0, -4), (-2, 1), (3, 1)):
            for (ex, ey, c) in ((0, 0, 5), (1, 0, 4), (0, 1, 4), (1, 1, 3), (-1, 0, 6)):
                px(lx + dx + ex, ly + dy + ey, g[c])
            px(lx + dx + 2, ly + dy + 1, g[2])


def ball_cactus(x0, wd, top):
    """SCSS: the smallest plant, a little round cactus with a pink flower."""
    g = R["green"]
    cx = x0 + wd // 2
    for dy in range(-5, 1):
        for dx in range(-4, 5):
            if (dx / 4.4) ** 2 + ((dy + 2.5) / 3.0) ** 2 > 1:
                continue
            v = 0.6 - 0.3 * dx / 4 - 0.3 * (dy + 2.5) / 3.0 + (-0.15 if dx % 3 == 0 else 0)
            px(cx + dx, top + dy, int(ramp_q(v, g[2:7], cx + dx, top + dy, 0.2)))
    for (dx, dy, c) in ((0, -7, 3), (-1, -6, 2), (1, -6, 2), (0, -6, 1)):
        px(cx + dx, top + dy, R["pink"][c])


# Plants belong to the place, pot glaze and icon to the language: if the
# order of the languages changes, the pots swap and the plants stay.
SILL_PLANTS = ["monstera", "anthurium", "snake_plant", "boston_fern", "lavender"]
HANG_PLANTS = ["string_of_pearls", "hoya", "barrel_cactus", "fuchsia"]
POT_H = [26, 25, 24, 22, 21, 20, 19, 18, 18]
# hanging macrame planters (rank 6-9): centre x, pot bottom row, ring row.
# Kept in the sky above the city, clear of the moon, tower and pyramids.
# Evenly spaced (48 px) across the upper panes, symmetric about the mullion;
# bowls, gathering knots and tassels stay inside the panes (top rail ends at
# row 33, transom starts at row 72), clear of the frame. The moon is in the
# lower-left pane.
HANG_H = [23, 24, 22, 23]
HANG = [(240, 60, 17), (288, 60, 17), (336, 60, 17), (384, 60, 17)]


def cord(points, c, c_lit=None):
    """1 px cotton cord through the points; lit pixels on steep left runs."""
    pts = []
    for (a, b) in zip(points, points[1:]):
        nn = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(int(nn) + 1):
            t = i / nn
            pts.append((round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)))
    for j, (x, y) in enumerate(pts):
        px(x, y, c_lit if (c_lit is not None and j % 3 == 0) else c)
    return pts


def hanging_planters():
    """Four smaller languages in macrame hangers from the curtain rod:
    an S-hook on the rod, a wooden ring, cords that knot once and split
    into a diamond, run down the pot's sides (never across the name),
    gather under the pot and end in a tassel."""
    p, b = R["paper"], R["brass"]
    for slot, name in enumerate(LANGS[5:9]):
        cx, by, ring_y = HANG[slot]
        wd = pot_width(name) + 4                     # bowls: a little extra width keeps the name in the light
        ht = potfit.height(name, wd, HANG_H[slot])                            # v11: taller so icon + name fit
        x0 = cx - wd // 2
        y0 = by - ht + 1
        # S-hook on the rod (rod spans rows 10-12)
        vline(cx, 13, ring_y - 2, b[2]); px(cx, 13, b[4]); px(cx + 1, ring_y - 2, b[2])
        # wooden ring
        for (dx, dy, c) in ((-1, -1, 5), (0, -1, 6), (1, -1, 4), (-1, 0, 5), (1, 0, 3), (-1, 1, 4), (0, 1, 3), (1, 1, 2)):
            px(cx + dx, ring_y + dy, w_[c])
        # cords: outer pair to the rim corners, inner pair knot then diamond
        knot_y = ring_y + max(6, (y0 - ring_y) // 3)
        mid_y = (knot_y + y0) // 2 + 2
        cord([(cx - 1, ring_y + 2), (x0 - 1, y0 + 1)], p[0], p[1])
        cord([(cx + 1, ring_y + 2), (x0 + wd, y0 + 1)], p[0])
        cord([(cx - 1, ring_y + 2), (cx - 2, knot_y)], p[1], p[2])
        cord([(cx + 1, ring_y + 2), (cx + 2, knot_y)], p[0])
        # the plant sits in the cords
        top = y0
        getattr(plants, HANG_PLANTS[slot])(x0, wd, top)
        pot(x0, wd, ht, name, by, from_below=True)
        front = getattr(plants, HANG_PLANTS[slot] + "_front", None)
        # front diamond over the foliage/rim (above the painted name only)
        for (xa, xb) in (((cx - 2), x0 + 3), ((cx + 2), x0 + wd - 4)):
            cord([(xa, knot_y + 2), (xb, min(mid_y, y0 - 1))], p[1] if xb < cx else p[0], p[2] if xb < cx else None)
        for (dx, c) in ((-2, p[2]), (-1, p[2]), (0, p[1]), (1, p[1]), (2, p[0])):
            px(cx + dx, knot_y, c); px(cx + dx, knot_y + 1, p[0] if dx > 0 else p[1])
        # side cords down the pot's flanks, gathered under it
        g_y = by + 4
        cord([(x0 - 1, y0 + 1), (x0 - 1, by - 3), (cx - 1, g_y)], p[1], p[2])
        cord([(x0 + wd, y0 + 1), (x0 + wd, by - 3), (cx + 1, g_y)], p[0])
        sway = ANIM.get("hang", {}).get(name, 0)    # -1 / 0 / +1 px
        if front:
            before = core.buf.copy()
            front(x0, wd, top, by)
            # what hangs below the rim swings; it bends where it leaves the rim
            sel = (core.buf != before) & (YY >= y0 + 6)
            core.shift_layer(before, sel, sway, 0)
        # gathering knot + tassel
        for (dx, dy, c) in ((-1, 0, 2), (0, 0, 2), (1, 0, 1), (-1, 1, 1), (0, 1, 1), (1, 1, 0)):
            px(cx + dx, g_y + dy, p[c])
        before = core.buf.copy()
        for i, dx in enumerate((-2, -1, 0, 1, 2)):
            ln = 4 + (1 if dx in (-1, 1) else 0) - (1 if abs(dx) == 2 else 0)
            for y in range(g_y + 2, g_y + 2 + ln):
                px(cx + dx, y, p[1] if dx < 0 else p[0])
        core.shift_layer(before, (core.buf != before) & (YY >= g_y + 4), sway, 0)


def guitar():
    """Acoustic guitar leaning against the desk's end panel, front right.
    Spruce top, dark binding, rosette, bridge, fretboard with frets and
    dots, slotted headstock with brass pegs, strings. Drawn in its own
    (across, along) coordinates and rotated; lit from behind/left."""
    gw, gp, gb = w_, R["paper"], R["brass"]
    BX, BY_ = 344, 548          # bottom of the body, on the floor
    th = 0.20                   # lean, top to the right
    ca, sa = math.cos(th), math.sin(th)
    L = 186

    def to_g(x, y):
        dx, dy = x - BX, BY_ - y
        return dx * ca - dy * sa, dx * sa + dy * ca      # across, along

    def half_body(g):
        lo = 33 * math.sqrt(max(0.0, 1 - ((g - 29) / 29.0) ** 2))
        up = 25 * math.sqrt(max(0.0, 1 - ((g - 70) / 21.0) ** 2))
        waist = 22 if 40 < g < 66 else 0
        return max(lo, up, waist)

    xs = range(BX - 45, BX + 80)
    ys = range(BY_ - L - 6, BY_ + 2)
    # floor shadow (lamp behind left -> falls forward and right)
    for y in range(BY_ - 2, BY_ + 5):
        for x in range(BX - 26, BX + 46):
            e = ((x - BX - 8) / 36.0) ** 2 + ((y - BY_ - 1) / 4.0) ** 2
            if e < 1 and ((x + y) % 2 == 0 or e < 0.5):
                px(x, y, darken(get(x, y), 1))
    body_pix = {}
    for y in ys:
        for x in xs:
            a, g = to_g(x, y)
            hb = half_body(g) if 0 <= g <= 92 else 0
            if hb and abs(a) <= hb:
                body_pix[(x, y)] = (a, g, hb)
    # sides of the body: a 2 px rim on the left (we look slightly at its left side)
    for (x, y), (a, g, hb) in body_pix.items():
        if (x - 1, y) not in body_pix:
            px(x - 1, y, gw[2]); px(x - 2, y, gw[1])
    for (x, y), (a, g, hb) in body_pix.items():
        u = a / hb
        # flat spruce top: a gentle fall-off from the upper left (lamp behind
        # the desk), slightly darker toward the floor, a faint sheen band
        v = 0.42 - 0.14 * u + 0.12 * (g / 92.0) + 0.20 * float(lamp_light(x, y - 160))
        if -0.75 < u < -0.45 and 40 < g < 88:
            v += 0.10
        c = ramp_q(v, [gw[3], gw[4], gw[5], gw[6], gw[7]], x, y, 0.15)
        edge = any((x + dx, y + dy) not in body_pix for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            c = gw[1]                                 # dark binding
        px(x, y, int(c))
    # rosette + soundhole
    for (x, y), (a, g, hb) in body_pix.items():
        d = math.hypot(a, g - 60)
        if d < 8.2:
            px(x, y, INK if d < 6.6 else gw[2])
        elif d < 10.2:
            px(x, y, gw[2] if (round(math.atan2(g - 60, a) * 6)) % 2 else gw[3])
        # bridge
        if abs(a) < 11 and 24 <= g <= 27:
            px(x, y, gw[1] if g < 27 else gw[0])
        if abs(a) < 6 and 27.0 <= g < 28.2:
            px(x, y, gp[2])                            # bone saddle
    # neck + fretboard + headstock
    for y in ys:
        for x in xs:
            a, g = to_g(x, y)
            if 88 <= g <= 156:
                hw = 4.6 - 0.9 * (g - 88) / 68.0
                if abs(a) <= hw:
                    fret = any(abs(g - (92 + 60 * (1 - 2 ** (-k / 12.0)) * 1.6)) < 0.5 for k in range(1, 14))
                    c = gw[0] if a > hw - 1.2 else gw[1]
                    if fret and abs(a) < hw - 0.5:
                        c = gp[1]
                    if a < -hw + 1:
                        c = gw[3]                     # lit edge of the neck
                    px(x, y, c)
            elif 156 < g <= L:
                hw = 5.5 + 0.8 * (g - 156) / 30.0
                if abs(a) <= hw:
                    c = gw[2] if a > 0 else gw[3]
                    if abs(a) < 1.6 and 162 < g < L - 3:
                        c = INK                       # slot
                    if g > L - 1.2 or a < -hw + 1:
                        c = gw[4]
                    px(x, y, c)
    # tuning pegs (3 a side), brass
    for k in range(3):
        g = 164 + k * 7
        for side in (-1, 1):
            a = side * 8.0
            x = BX + a * ca + g * sa
            y = BY_ - (-a * sa + g * ca)
            xs_ = BX + side * 6.6 * ca + g * sa
            ys_ = BY_ - (-side * 6.6 * sa + g * ca)
            px(round(xs_), round(ys_), gw[1])                     # peg shaft
            px(round(x), round(y), gb[4] if side < 0 else gb[2])
            px(round(x + side), round(y), gb[2] if side < 0 else gb[1])
    # nut
    for i in range(-4, 5):
        a, g = float(i), 156.0
        px(round(BX + a * ca + g * sa), round(BY_ - (-a * sa + g * ca)), gp[3])
    # strings: bridge -> nut, catch a little light over the dark parts
    for k in range(6):
        a0 = -5 + k * 2.0
        a1 = -3.2 + k * 1.28
        for i in range(0, 131):
            g = 27 + i
            a = a0 + (a1 - a0) * (i / 130.0)
            x = round(BX + a * ca + g * sa)
            y = round(BY_ - (-a * sa + g * ca))
            c = get(x, y)
            if c in (INK, gw[0], gw[1], gw[2]):
                px(x, y, gp[0] if k < 3 else R["metal"][4])
            elif i % 3 == 0 and g < 52:
                px(x, y, gw[3])


def cat_shadow():
    """The sleeping cat presses into the cushion: a 1 px crease right under
    its belly and a soft shadow thrown forward-right onto the cushion."""
    n = R["blue"]
    catc = set(R["cat"]) | {w_[2], w_[1]}
    for x in range(CH_CX - 42, CH_CX + 44):
        col = [y for y in range(420, 460) if get(x, y) in catc]
        if not col:
            continue
        yb = max(col)
        for (dy, dd) in ((1, 2), (2, 1)):
            c = get(x + 1, yb + dy)
            if c in n:
                px(x + 1, yb + dy, n[max(0, n.index(c) - dd)])


def lighten(c, n=1):
    for ramp in _RAMPS_DL:
        if c in ramp:
            return ramp[min(len(ramp) - 1, ramp.index(c) + n)]
    return c


MOONLIT_WOOD = None


def moon_patch():
    """Cool moonlight through the window onto the floor: every floor pixel is
    traced back along the moon direction to the window wall; if the ray
    passes through the glass (not the mullion, transom or curtain) the pixel
    is moonlit. The chair blocks part of it (its moon shadow)."""
    import cam
    import chair3d
    md = cam.MOON_DIR
    Zw = cam.F * cam.EYE / (room.FLOOR_Y - room.VP[1])          # wall plane depth
    blocked = chair3d.shadow_mask(md)
    cool = [wl_[3], wl_[4], wl_[4], wl_[5], wl_[5], wl_[6], wl_[6], wl_[7]]
    rr = R["red"]
    for y in range(room.FLOOR_Y + 1, H):
        Z = cam.F * cam.EYE / (y - room.VP[1])
        for x in range(W):
            X = (x - room.VP[0]) * Z / cam.F
            t = (Zw - Z) / md[2]
            wx, wy = cam.P(X + t * md[0], t * md[1], Zw)
            # inside the glass?  distance to the nearest glass edge, in px
            d = min(wx - room.WIN_X0 - 3, 401 - wx, wy - room.WIN_Y0 - 3, room.WIN_Y1 - wy,
                    abs(wx - room.MULL_X) - 3, abs(wy - room.TRAN_Y - 1) - 2)
            if d < 0 or blocked[y, x]:
                continue
            # faint light: a 50 % dither inside, a sparser one in the penumbra
            if (x + y) % 2 or (d < 3 and (x // 2 + y) % 2):
                continue
            c = get(x, y)
            if c in w_:
                px(x, y, cool[w_.index(c)])
            elif c in rr:
                px(x, y, [wl_[2], wl_[4], wl_[5], wl_[6], wl_[7], wl_[7]][rr.index(c)])
            elif c in R["brass"]:
                px(x, y, R["paper"][min(3, max(0, R["brass"].index(c) - 1))])
            else:
                px(x, y, lighten(c, 1))


def contact_shadows():
    """Soft ambient-occlusion shadows where things meet the floor (the lamp
    cannot reach the floor in front of the desk, so no long cast shadows)."""
    import chair3d
    # bookshelf base
    for y in range(room.FLOOR_Y + 2, room.FLOOR_Y + 7):
        for x in range(SH_X0 - 2, SH_X1 + 3):
            k = y - room.FLOOR_Y - 2
            if k < 2 or (k < 4 and (x + y) % 2 == 0) or (k == 4 and (x + y) % 4 == 0):
                px(x, y, darken(get(x, y), 2 if k < 2 else 1))
    # under the chair: the seat's footprint, darkest near the feet
    feet = chair3d.foot_points()
    order = [feet[0], feet[1], feet[3], feet[2]]
    m = quad_mask([(round(a), round(b)) for a, b in order])
    ys, xs = np.nonzero(m)
    for x, y in zip(xs, ys):
        if (x + y) % 2 == 0:
            px(x, y, darken(get(x, y), 1))
    # each foot: a soft occlusion pad a little wider than the 4 cm leg (legs
    # are ~8-9 px wide here), darkest right at the foot, fading outward
    for (fx, fy) in feet:
        fx, fy = round(fx), round(fy)
        sc = (fy - room.VP[1]) / 400.0                  # nearer feet: bigger pad
        rx, ry = 9 * sc, 3.2 * sc
        for dx in range(-int(rx) - 1, int(rx) + 2):
            for dy in range(-2, int(ry) + 2):
                e = (dx / rx) ** 2 + (dy / ry) ** 2
                if e < 1 and (e < 0.45 or (fx + dx + fy + dy) % 2 == 0):
                    px(fx + dx, fy + dy, darken(get(fx + dx, fy + dy), 2 if e < 0.3 else 1))


def quad_mask(pts):
    return poly_mask(pts)


def wastebasket(cx=241, bot=471):
    """Woven wastepaper basket in the knee space (v8). Drawn like the desk:
    frontal, straight tapered sides on a 1:10 step, a shallow rim, desk wood
    ramp only. Lit dimly from the room in front (the desk top hides the lamp),
    darker up under the apron; a crumpled paper ball inside; contact shadow."""
    w = w_
    Hb, rt, rb, ry = 38, 16, 12, 4
    top = bot - Hb
    # contact shadow on the dark floor under the desk
    for y in range(bot - 2, bot + 4):
        for x in range(cx - rb - 6, cx + rb + 7):
            e = ((x - cx - 1) / (rb + 5.5)) ** 2 + ((y - bot) / 3.2) ** 2
            if e < 1 and (e < 0.5 or (x + y) % 2 == 0):
                px(x, y, darken(get(x, y), 2 if e < 0.5 else 1))
    # inside of the opening (back half of the rim ellipse): dark, a paper ball peeking out
    for y in range(top - ry, top + 1):
        for x in range(cx - rt, cx + rt + 1):
            if ((x - cx) / rt) ** 2 + ((y - top) / ry) ** 2 <= 1:
                px(x, y, w[0])
    pcx, pcy = cx + 4, top - 2
    for y in range(pcy - 4, pcy + 3):
        for x in range(pcx - 5, pcx + 6):
            if ((x - pcx) / 5.0) ** 2 + ((y - pcy) / 4.0) ** 2 <= 1:
                v = 0.45 + 0.08 * (x - pcx) / 5.0 - 0.10 * (y - pcy) / 4.0
                v += 0.12 * (hash01(x, y, 17) - 0.5)
                px(x, y, ramp_q(v, R["paper"][0:3], x, y, 0.3))
    # body: woven rows (3 px) over vertical stakes (every 4 px), cylinder shading
    for y in range(top, bot + 1):
        t = (y - top) / float(Hb)
        hw = rt - int((rt - rb) * t + 0.5)          # whole-pixel taper steps
        for x in range(cx - hw, cx + hw + 1):
            u = (x - cx) / float(hw)
            v = 0.30 + 0.10 * u + 0.10 * (1 - u * u) + 0.10 * t - 0.12 * max(0.0, 1 - (y - top) / 8.0)
            row = (y - top) // 3
            stake = (x - cx + 64) // 4
            ry_in = (y - top) % 3
            if (stake + row) % 2 == 0:
                v += [0.08, 0.02, -0.10][ry_in]      # weaver passing over the stake
            else:
                v += -0.04 if ry_in == 1 else -0.14
            if (x - cx + 64) % 4 == 0:
                v -= 0.08                             # stake line
            px(x, y, ramp_q(v, w[1:6], x, y, 0.2))
        px(cx - hw, y, w[0]); px(cx + hw, y, w[1])  # silhouette, like the desk's edges
    hline(cx - rb, cx + rb, bot, w[0])
    hline(cx - rb + 1, cx + rb - 1, bot - 1, w[1])  # base band
    # rim: front half of the ellipse, a wrapped band that catches the room light
    for x in range(cx - rt - 1, cx + rt + 2):
        u = (x - cx) / (rt + 1.0)
        if abs(u) > 1:
            continue
        yc = top + round(ry * math.sqrt(1 - u * u))
        for j in (-1, 0, 1):
            v = 0.42 + 0.14 * u + (0.10 if j == -1 else -0.12 if j == 1 else 0.0) + (0.06 if (x + j) % 3 == 0 else 0.0)
            px(x, yc + j, ramp_q(v, w[1:7], x, yc + j, 0.2))
        px(x, yc + 2, w[0])
    # back rim, thin, behind the opening
    for x in range(cx - rt, cx + rt + 1):
        u = (x - cx) / float(rt)
        y = top - round(ry * math.sqrt(max(0.0, 1 - u * u)))
        if get(x, y) == w[0]:
            px(x, y, w[3] if u > 0 else w[2])
    px(cx - rt - 1, top, w[0]); px(cx + rt + 1, top, w[0])


def draw_all():
    bookshelf()
    framed_print()
    windowsill()
    contact_shadows()
    desk()
    global DESK_SNAP
    import core
    DESK_SNAP = core.buf.copy()
    wastebasket()
    lamp()
    laptop()
    notebook()
    pencil_cup(343, DESK_Y + 8)
    tea()
    hanging_planters()
    import chair3d
    chair3d.chair()
    S = 1.40                             # v10: a full-size cat for the 44 x 40 cm seat
    ox, oy = place_cat(S)
    import core
    before = core.buf.copy()
    full = cat9(ox, oy, S)
    cat_contact(full, oy)
    cat_anim(full, before, ox, oy, S)
    # v10b: the cat's rear goes behind the backrest. Nothing of it shows right
    # of the front post's left edge (a 1-2 px sliver in the slat gap reads as a
    # stray line), then the backrest is repainted over it.
    bx0 = np.nonzero(chair3d.BACK.any(0))[0].min()
    core.buf[:, bx0:] = before[:, bx0:]
    chair3d.back_over()                  # backrest nearer than the cat (no overlap by placement)
    basket()
    if DAY:
        sun_patches()
    if ANIM.get("peek"):
        peek_cat(**ANIM["peek"])
    if DAY:
        motes(ANIM.get("motes"))


DESK_SNAP = None


def _patch(cells, snap, edge_fn):
    """Light every still-bare pixel of a sun patch: 2 steps inside, 1 step on
    its 1 px rim (hard-edged, no dither)."""
    import core
    for (x, y) in cells:
        if not inb(x, y) or core.buf[y, x] != snap[y, x]:
            continue                      # something stands in front: no change
        px(x, y, lighten(get(x, y), 1 if edge_fn(x, y) else 2))


def sun_patches():
    """Day: the window's light lands on the desk top and on the floor/rug in
    front of the chair, as hard-edged shapes crossed by the bar shadows."""
    # floor and rug: the window's four panes, foreshortened, front right
    cells, info = [], {}
    for y in range(500, H):
        t = (y - 500) / 60.0
        x0, x1 = int(250 + t * 40), int(415 + t * 30)
        ty = 520 + t * 4
        for x in range(x0, min(W, x1)):
            u = (x - x0) / float(max(1, x1 - x0))
            if abs(u - 0.47) < 0.025 or abs(y - ty) < 1:
                continue                                           # bar shadows
            cells.append((x, y))
            info[(x, y)] = (x - x0 < 1 or x1 - x <= 1 or abs(u - 0.47) < 0.035 or abs(y - ty) < 2
                            or y == 500)
    _patch(cells, room.FLOOR_SNAP, lambda x, y: info[(x, y)])
    # desk top: a slanted patch on the bare wood right of the laptop
    cells, info = [], {}
    for y in range(DESK_Y + 2, DESK_F - 1):
        a = 328 + (y - DESK_Y) * 0.75
        b = min(desk_top_x(y)[1] - 3, 386 + (y - DESK_Y) * 0.25)
        for x in range(int(a), int(b) + 1):
            cells.append((x, y))
            info[(x, y)] = (x - a < 1 or b - x < 1 or y in (DESK_Y + 2, DESK_F - 2))
    _patch(cells, DESK_SNAP, lambda x, y: info[(x, y)])


MOTES = [(352, 222, 4, 6, 0.00, 1), (371, 240, 5, 4, 0.30, -1), (338, 256, 3, 5, 0.55, 1),
         (388, 214, 4, 5, 0.75, -1), (362, 272, 5, 3, 0.15, 1)]


def motes(phase):
    """Day animation: a few dust motes drifting in the sunlight above the desk,
    each on a slow closed loop (one turn per GIF loop). Wall pixels only."""
    if phase is None:
        phase = 0.0
    for (cx, cy, rx, ry, ph, sgn) in MOTES:
        a = 2 * math.pi * (phase * sgn + ph)
        x, y = int(round(cx + rx * math.cos(a))), int(round(cy + ry * math.sin(a)))
        if get(x, y) in wl_:
            px(x, y, wl_[7])


def cat_anim(full, before, ox, oy, S):
    """Breathing: the top of the back rises 1 px (outline, rim light and the
    fur under it move up together; the fur stretches by one row). Ear
    twitch: the tip of the front ear flicks 1 px."""
    buf = core.buf
    if ANIM.get("cat_breath"):
        _, (hx, hy, hrx, hry) = cat_shape(S)
        xa = round(ox + hx + hrx) + 3                 # just behind the head
        xb = round(ox + 14 * S)                       # towards the haunch
        for x in range(xa, xb + 1):
            col = np.nonzero(full[:, x])[0]
            if not len(col):
                continue
            yt = col.min()
            seg = buf[yt - 1:yt + 4, x].copy()        # outline, rim, fur...
            buf[yt - 2:yt + 3, x] = seg
    tw = ANIM.get("cat_ear", 0)
    if tw:
        tip = (round(ox - 24.0 * S), round(oy - 20.5 * S))
        x0, x1, y0, y1 = tip[0] - 2, tip[0] + 2, tip[1] - 1, tip[1] + 2
        box = np.zeros_like(full)
        box[y0:y1 + 1, x0:x1 + 1] = True
        core.shift_layer(before, box & (buf != before), -tw, 0)


def cat_shape(S):
    """v9 cat, local coordinates (0, 0) = middle of the belly on the cushion.
    Returns masks-as-functions: body, head, tail centre line."""
    body = [(0.0, -11.0 * S, 21.0 * S, 11.5 * S),          # main curl
            (9.0 * S, -12.5 * S, 12.5 * S, 12.0 * S)]       # haunch, a little higher at the rear
    head = (-16.5 * S, -9.0 * S, 9.5 * S, 8.5 * S)
    return body, head


def cat9(ox, oy, S=1.0, mask_only=False):
    """Ginger tabby curled asleep on the cushion (v9). Round curl with the
    haunch at the rear (right), head tucked at the front (left) resting on a
    white front paw, tail wrapped along the front of the body to the chin.
    Lit from the lamp (upper left), cool rim from the laptop screen on the
    back, darker underside and right side. Only the cat ramp + wood[1-2]
    outline + paper/red for paw, muzzle and inner ears."""
    c = R["cat"]
    ramp = [R["wood"][2]] + c
    body, (hx, hy, hrx, hry) = cat_shape(S)
    X = XX - ox
    Y = YY - oy
    bm = np.zeros((H, W), bool)
    for (bx, by, rx, ry) in body:
        bm |= ((X - bx) / rx) ** 2 + ((Y - by) / ry) ** 2 <= 1
    bm &= Y <= 0
    hm = (((X - hx) / hrx) ** 2 + ((Y - hy) / hry) ** 2 <= 1)
    # ears (head tilted: resting on the paw)
    ears = [[(-24.5, -12.0), (-24.0, -20.5), (-18.5, -15.5)],
            [(-14.0, -16.5), (-9.5, -21.0), (-8.0, -13.0)]]
    ears = [[(round(ox + a * S), round(oy + b * S)) for a, b in e] for e in ears]
    em = [poly_mask(e) for e in ears]
    # tail: from the haunch round the front, tip under the chin
    nt = 80
    tail = []
    for i in range(nt):
        t = i / (nt - 1.0)
        a = math.pi * (0.10 + 0.62 * t)                    # sweep round the front
        tx = 19.0 * S * math.cos(a) * 1.05 + 2.0 * S
        ty = -2.2 * S + 1.4 * S * math.sin(math.pi * t) - 3.5 * S * (1 - math.sin(a)) * 0.35
        tail.append((ox + tx, oy + ty, t))
    tm = np.zeros((H, W), bool)
    tw = 2.4 * S
    for (x, y, t) in tail:
        r = tw * (1.0 - 0.35 * t)
        tm |= (XX - x) ** 2 + (YY - y) ** 2 <= r * r
    tm &= YY <= oy
    full = bm | hm | tm | em[0] | em[1]
    if mask_only:
        return full
    # --- body fur: lamp from the upper left, belly in shade
    ys, xs = np.nonzero(bm & ~hm)
    for x, y in zip(xs, ys):
        nx, ny = (x - ox) / (21.0 * S), (y - oy + 11.0 * S) / (12.0 * S)
        v = 0.70 - 0.26 * nx - 0.42 * ny - 0.20 * max(0.0, ny - 0.35) + 0.12 * float(lamp_light(x, y))
        px(x, y, ramp_q(v, ramp, x, y, 0.25))
    # tabby bands: arcs round the hip, like fur following the curl
    hcx, hcy = ox + 10.0 * S, oy - 4.0 * S
    for x, y in zip(xs, ys):
        r = math.hypot(x - hcx, (y - hcy) * 1.15)
        ang = math.atan2(y - hcy, x - hcx)
        if ang > 0.35 or ang < -2.75:                      # not on the belly side; no band
            continue                                       # stub where the arc meets the tail
        if int(r / (2.4 * S) + 0.25 * math.sin(ang * 3)) % 3 == 0 and r > 4 * S:
            cc = get(x, y)
            if cc in ramp:
                px(x, y, ramp[max(1, ramp.index(cc) - 2 if ny_top(y, oy, S) else ramp.index(cc) - 1)])
    # --- tail (in front of the body)
    for (x, y, t) in tail:
        r = tw * (1.0 - 0.35 * t)
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx * dx + dy * dy > r * r:
                    continue
                X2, Y2 = round(x + dx), round(y + dy)
                if Y2 > oy:
                    continue
                v = 0.74 - 0.24 * dy / max(r, 1) + 0.08 * (1 - t)
                if int(t * 11) % 2 == 1 and t < 0.9:
                    v -= 0.16                              # rings
                if t > 0.9:
                    v -= 0.30                              # dark tip
                px(X2, Y2, ramp_q(v, ramp, X2, Y2, 0.2))
    # --- head
    ys, xs = np.nonzero(hm)
    for x, y in zip(xs, ys):
        nx, ny = (x - ox - hx) / hrx, (y - oy - hy) / hry
        v = 0.86 - 0.26 * nx - 0.40 * ny + 0.10 * float(lamp_light(x, y))
        if ny < -0.30 and abs(nx + 0.05) < 0.45 and (x - round(ox + hx)) % 3 == 1:
            v -= 0.25                                      # forehead "M" stripes
        if nx > 0.55 and abs(ny) < 0.4 and (y % 3 == 0):
            v -= 0.18                                      # cheek stripes
        px(x, y, ramp_q(v, ramp, x, y, 0.25))
    # ears
    for ei, (e, m) in enumerate(zip(ears, em)):
        ys, xs = np.nonzero(m & ~hm | (m & (YY < oy + hy * 0.85)))
        for x, y in zip(xs, ys):
            px(x, y, ramp[4] if ei == 0 else ramp[3])
        inner = poly_mask([(e[0][0] + 2, e[0][1] - 1), (e[1][0] + (1 if ei == 0 else 0), e[1][1] + 3), (e[2][0] - 1, e[2][1] - 1)])
        for y, x in zip(*np.nonzero(inner)):
            px(x, y, R["red"][4] if (x + y) % 2 else R["red"][3])
    # outline: dark on the shaded lower/right side, none on the lit top-left
    ring = (np.roll(full, 1, 0) | np.roll(full, -1, 0) | np.roll(full, 1, 1) | np.roll(full, -1, 1)) & ~full
    for y, x in zip(*np.nonzero(ring)):
        lit = (y < oy - 14 * S and x < ox + 6 * S) or (x < ox + hx - 4 * S and y < oy - 6 * S)
        px(x, y, R["wood"][2] if lit else R["wood"][1])
    # head edge against the body (so the head reads in front)
    he = hm & ~(np.roll(hm, -1, 1) & np.roll(hm, -1, 0) & np.roll(hm, 1, 0))
    for y, x in zip(*np.nonzero(he & (XX > ox + hx + 2 * S))):
        if bm[y, x + 1] if x + 1 < W else False:
            px(x + 1, y, ramp[1])
    # tail edge against the body: a 1 px darker line above the tail
    for y, x in zip(*np.nonzero(tm & ~hm)):
        if y - 1 >= 0 and not tm[y - 1, x] and bm[y - 1, x] and not hm[y - 1, x]:
            px(x, y - 1, ramp[max(1, ramp.index(get(x, y - 1)) - 1)] if get(x, y - 1) in ramp else ramp[1])
    # face: closed eyes (two small downward arcs), nose, muzzle, whiskers
    hcxi, hcyi = round(ox + hx), round(oy + hy)
    for ex in (hcxi - round(4.5 * S), hcxi + round(3.5 * S)):
        ey = hcyi + 1
        px(ex - 1, ey - 1, R["wood"][1]); px(ex, ey, R["wood"][1]); px(ex + 1, ey, R["wood"][1]); px(ex + 2, ey - 1, R["wood"][1])
    for (dx, dy, col) in ((-2, 4, 3), (-1, 4, 3), (1, 4, 3), (2, 4, 3), (-2, 5, 3), (-1, 5, 2), (0, 5, 2), (1, 5, 2), (2, 5, 3),
                          (-1, 6, 2), (0, 6, 2), (1, 6, 1)):
        px(hcxi + dx, hcyi + dy, R["paper"][col])
    px(hcxi, hcyi + 3, R["red"][4]); px(hcxi, hcyi + 4, R["red"][2])
    for (dx, dy) in ((-6, 4), (-8, 3), (6, 4), (8, 5)):
        px(hcxi + round(dx * S), hcyi + dy, R["paper"][2])
    # white front paw under the chin
    py = oy - 1
    for dx in range(round(5 * S)):
        x0 = hcxi - round(3 * S) + dx
        px(x0, py - 1, R["paper"][3] if dx < 4 else R["paper"][2])
        px(x0, py, R["paper"][2] if dx < 5 else R["paper"][1])
    px(hcxi - round(3 * S) + 2, py, R["paper"][1])
    # cool rim light from the laptop on the top of the back
    for x in range(round(ox - 12 * S), round(ox + 16 * S)):
        col = np.nonzero(full[:, x])[0]
        if not len(col):
            continue
        y = col.min()
        if hm[y, x] or (x % 4) == 3:
            continue
        px(x, y, R["scr"][5] if x % 4 == 0 else c[4])
    return full


def ny_top(y, oy, S):
    return y < oy - 12 * S


def cat_contact(full, oy):
    """Contact shadow on the cushion: a 1 px crease under the cat and a soft
    shade thrown down-right (lamp upper left)."""
    n = R["blue"]
    ys, xs = np.nonzero(full)
    for x in range(xs.min() - 1, xs.max() + 4):
        col = np.nonzero(full[:, min(W - 1, max(0, x - 1))])[0]
        if not len(col):
            continue
        yb = col.max()
        for (dy, dd, dither) in ((1, 2, False), (2, 1, False), (3, 1, True)):
            X, Y = x, yb + dy
            if full[Y, X] or (dither and (X + Y) % 2):
                continue
            cc = get(X, Y)
            if cc in n:
                px(X, Y, n[max(0, n.index(cc) - dd)])
    # rear: shade on the cushion right of the haunch
    for y in range(oy - 10, oy + 1):
        row = np.nonzero(full[y])[0]
        if not len(row):
            continue
        xr = row.max()
        for dx, dd in ((1, 1), (2, 1)):
            X = xr + dx
            cc = get(X, y + 1)
            if cc in n and ((X + y) % 2 == 0 or dx == 1):
                px(X, y + 1, n[max(0, n.index(cc) - dd)])


def place_cat(S):
    """Find the cushion spot for the cat (v10b): the cat's box centred on the
    whole cushion top (including the part behind the backrest), base on the
    cushion with a 3 px margin. The backrest is nearer the viewer, so it may
    hide the cat's rear (`chair3d.back_over()` repaints it last), but the head
    and face must stay clear of the posts, rails and slats."""
    import chair3d
    back = chair3d.BACK
    bd = back | np.roll(back, 1, 1) | np.roll(back, -1, 1) | np.roll(back, 1, 0) | np.roll(back, -1, 0)
    bd = bd | np.roll(bd, 1, 1) | np.roll(bd, -1, 1)
    # the full cushion top face, projected (not only its visible pixels)
    full_top = poly_mask([(round(x), round(y)) for x, y in
                          (chair3d.scr(*p) for p in chair3d.faces(chair3d.CUSHION)["top"])])
    t3 = full_top.copy()
    for _ in range(3):
        t3 = t3 & np.roll(t3, 1, 0) & np.roll(t3, -1, 0) & np.roll(t3, 1, 1) & np.roll(t3, -1, 1)
    vy, vx = np.nonzero(full_top)
    tcx, tcy = (vx.min() + vx.max()) / 2.0, vy.mean()
    # masks once, then shifted (fast)
    m0 = cat9(200, 300, S, mask_only=True)
    ys, xs = np.nonzero(m0)
    dy, dx = ys - 300, xs - 200
    base = dy == 0
    _, (hx, hy, hrx, hry) = cat_shape(S)
    hm0 = ((XX - 200 - hx) / hrx) ** 2 + ((YY - 300 - hy) / hry) ** 2 <= 1
    hys, hxs = np.nonzero(hm0)
    hdy, hdx = hys - 300, hxs - 200
    # whole head incl. ears: everything left of the head's right edge
    face = dx <= hdx.max()
    ty, tx = np.nonzero(t3)
    best = None
    for oy in range(ty.min(), ty.max() + 1):
        for ox in range(tx.min() - 40, tx.max() + 1):
            X, Y = dx + ox, dy + oy
            if X.min() < 0 or X.max() >= W or not t3[Y[base], X[base]].all():
                continue
            if bd[Y[face], X[face]].any():
                continue                                   # head and face fully visible
            d = ((X.min() + X.max()) / 2.0 - tcx) ** 2 + 2 * (oy - tcy) ** 2
            if best is None or d < best[0]:
                best = (d, ox, oy)
    return best[1], best[2]


# ======================================================================
# EASTER EGG (stage 2): a small black cat peeks out of the cloth basket.
# Hand-drawn head, 15 x 15 px, looking at the viewer. Black fur = night
# blacks; cool violet-blue rim from the window on the top and right, a warm
# edge from the lamp on the lower right cheek; amber-green eyes with one
# shine. Drawn after the basket and clipped by the throw's own mound curve,
# so the cloth stays in front of the cat's body.
PEEK_ROWS = [
    "..K.........r..",
    ".KBB.......BBR.",
    ".KpBB.....BBpR.",
    ".KBBBMMMrrBBBR.",
    ".KBBDDDDDDDBBr.",
    "KBBDDDDDDDDDBBr",
    "KBBeeeDDDeeeBBr",
    "KBBeeeDDDeeeBBw",
    "KBBBBDDnDDBBBBw",
    ".KBBBBDDDBBBBw.",
    "..KBBBBBBBBBw..",
    "...KBBBBBBBw...",
    "..KBBBBBBBBBw..",
    ".KBBBBBBBBBBBw.",
    "KBBBBBBBBBBBBBw",
]
PEEK_X, PEEK_EYES = 51, (3, 9)          # left column of the sprite; eye columns


def throw_top(x):
    """Top row of the bunched throw in basket() at column x (same formula)."""
    cx, rim_y, rx = 58, 496, 44
    nx = (x - cx) / (rx - 4.0)
    mound = rim_y - 4 - 13 * math.sqrt(max(0, 1 - nx * nx)) * (0.8 + 0.2 * math.cos(nx * 6))
    return max(rim_y - 18, math.ceil(mound))


def peek_cat(rise, look=0, lid=0):
    """rise: rows of the head above the cloth (0 = hidden, 12 = whole head).
    look: -1 / 0 / +1 pupils left / ahead / right.  lid: 0 open, 1 half, 2 shut."""
    s, wl, g, L = R["sky"], R["wall"], R["green"], R["light"]
    col = {"K": s[0], "B": wl[0], "D": wl[1], "M": wl[2], "r": s[4], "R": s[5],
           "w": wl[5], "p": R["red"][1], "n": R["red"][1]}
    if DAY:
        # daylight from the window: a neutral grey sheen on the black fur
        # (top/right), a dim warm bounce from the cream wall low on the cheek
        L = [L[0], R["light"][2], L[2]]
        col.update({"r": R["metal"][4], "R": R["metal"][5], "w": wl[3]})
    base = min(throw_top(PEEK_X + i) for i in range(15))   # head top sits `rise` rows above this
    y0 = base - rise
    eye_open = [[g[5], g[6], L[1]], [g[4], g[5], g[5]]]       # iris; warm shine = the lamp
    pc = 1 + look                                              # pupil column
    for j, row in enumerate(PEEK_ROWS):
        y = y0 + j
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x = PEEK_X + i
            if y >= throw_top(x):                              # behind the cloth
                continue
            if ch == "e":
                ei = i - (PEEK_EYES[0] if i < 7 else PEEK_EYES[1])
                ej = j - 6
                if lid == 2:
                    c = wl[0] if ej == 0 else wl[2]            # shut: a soft lid line
                elif lid == 1 and ej == 0:
                    c = wl[1]                                  # half shut: upper lid down
                else:
                    c = eye_open[ej][ei]
                    if ei == pc and not (ej == 0 and ei == 2 and lid == 0):
                        c = s[0]                               # pupil
                    if lid == 1 and ej == 1 and ei == 2:
                        c = L[1]
            else:
                c = col[ch]
            px(x, y, c)
    # the cloth's top edge darkens a step where the cat pushes through it
    for i in range(15):
        x = PEEK_X + i
        yt = throw_top(x)
        j = yt - 1 - y0
        if 0 <= j < len(PEEK_ROWS) and PEEK_ROWS[j][i] != ".":
            c = get(x, yt)
            r = R["red"]
            if c in r[2:]:
                px(x, yt, r[r.index(c) - 1])
