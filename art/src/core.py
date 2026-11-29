"""Canvas, palette and pixel helpers for the Study Room still.

Everything is drawn into an index buffer; only palette colours can exist.
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw

W, H = 423, 560

# ---------------------------------------------------------------- palette
# One planned palette, as ramps (dark -> light). Shared colours are reused
# across materials so the whole picture stays at about 60 colours.
RAMPS = {
    "ink":   ["#0a0911"],
    # night wall, cool violet in shadow, warming toward the lamp
    "wall":  ["#141120", "#1b1729", "#231d32", "#2d243c", "#3a2d45", "#4c3a4b", "#664a4d", "#88624f"],
    # walnut wood (shelf, desk, frames, floor); hue shifts warm/orange in light
    "wood":  ["#1a0f0d", "#291812", "#3c2317", "#54321e", "#6f4526", "#8f5b2f", "#b0722e", "#d79c55"],
    # deep red fabric (curtain, rug)
    "red":   ["#250c1b", "#3d1325", "#5c1b2e", "#822a36", "#a7403d", "#c86b4f"],
    # indigo / blue (cushion, Python + TypeScript pots, glass shade depth)
    "blue":  ["#131932", "#1c294e", "#24416e", "#2f5f98", "#3178c6", "#6ea2dc"],
    # leaf greens (also banker's-lamp glass, Shell pot)
    "green": ["#0b1914", "#12281c", "#1c3d25", "#295a30", "#3d7a39", "#5d9c44", "#89c859", "#c3e481"],
    # brass / yellow (lamp, JavaScript pot, gold foil)
    "brass": ["#2d1f10", "#563f17", "#8a6922", "#c39a33", "#eacb52", "#f7ea92"],
    # cool greys (monitor, keyboard, C pot, moon shadow)
    "metal": ["#111219", "#1c1d27", "#2a2b37", "#3c3d4b", "#555666", "#767787", "#a3a3b0"],
    # screen phosphor
    "scr":   ["#061419", "#0a262c", "#0f3f42", "#16655d", "#2a9e88", "#62dbb6", "#cdfbe8"],
    # night sky, zenith -> horizon glow
    "sky":   ["#05081a", "#0a0f2a", "#10173b", "#18224d", "#252e5e", "#3b386b", "#5c4470", "#8a5468"],
    # warm light: lamp bulb, city lights, moon
    "light": ["#ff9a48", "#ffd17f", "#fff3d4"],
    # ginger cat
    "cat":   ["#5a2715", "#8d4420", "#c26a2d", "#e5944a", "#f6c486"],
    # language pot glazes that no other ramp covers (CSS, SCSS, Dockerfile)
    "purple": ["#2e1c4d", "#4a2a78", "#663399", "#9166c8"],
    "pink":   ["#6e2650", "#a8416f", "#c6538c", "#e58ab5"],
    "slate":  ["#22303a", "#384d54", "#56717a", "#86a2a8"],
    # paper / print (parchment)
    "paper": ["#6b5a4c", "#9c8670", "#c8b393", "#e6d6b4"],
    # v13: deep ochre book cloth (kept last so every earlier index is unchanged)
    "ochre": ["#3e2c12", "#5f4418", "#7c5a1e", "#9a742a"],
}

# Day mode (GitHub light theme): STUDY_DAY=1 in the environment before the
# first import. The day ramps are appended after every night ramp, so every
# night index (and the night picture) stays exactly as it was.
DAY = os.environ.get("STUDY_DAY") == "1"
if DAY:
    RAMPS.update({
        # warm cream plaster, shadow -> sunlit
        "dwall": ["#6e4f3e", "#8a6650", "#a37f64", "#b99878", "#cdae8c", "#dcc19f", "#e8d3b4", "#f3e6cd"],
        # clear afternoon sky, zenith -> hazy horizon
        "dsky":  ["#3f86d0", "#4f95da", "#62a4e2", "#78b4e9", "#90c3ee", "#a9d2f1", "#c3e0f3", "#dcedf4"],
        # desert and pyramid limestone in sunlight
        "dsand": ["#8a6a48", "#b08a5c", "#cfa66e", "#e3c48c", "#f2dcaa"],
        # Cairo buildings in daylight (concrete, sand-washed)
        "dcity": ["#56505a", "#857873", "#a69583", "#c4b39c", "#ddcfb8"],
        # small fair-weather clouds: shade, body, sunlit top
        "dcloud": ["#c9dcec", "#e6f0f7", "#fbfdff"],
        # honey oak floor (same 8-step layout as the walnut ramp)
        "doak":  ["#3a2516", "#5a3a22", "#7a522e", "#96683a", "#b08048", "#c69a5c", "#d9b475", "#e9cc94"],
    })

PAL = []
R = {}
for name, cols in RAMPS.items():
    R[name] = []
    for c in cols:
        if c not in PAL:
            PAL.append(c)
        R[name].append(PAL.index(c))
INK = R["ink"][0]


def rgb(hexc):
    return tuple(int(hexc[i:i + 2], 16) for i in (1, 3, 5))


PAL_RGB = np.array([rgb(c) for c in PAL], dtype=np.uint8)

# ---------------------------------------------------------------- canvas
buf = np.full((H, W), INK, dtype=np.int16)

# Stage 2 animation: per-frame parameters set by anim.py. Empty = the still.
# Mutate it (clear/update), never rebind: modules hold it via `from core import *`.
ANIM = {}


def shift_layer(before, sel, dx, dy):
    """Move the pixels of a just-drawn layer (mask `sel`, where buf differs
    from the snapshot `before`) by (dx, dy): their old spots get back what
    was under them, then they are painted at the offset."""
    if not (dx or dy):
        return
    ys, xs = np.nonzero(sel)
    vals = buf[ys, xs].copy()
    buf[ys, xs] = before[ys, xs]
    ny, nx = ys + dy, xs + dx
    ok = (nx >= 0) & (nx < W) & (ny >= 0) & (ny < H)
    buf[ny[ok], nx[ok]] = vals[ok]


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.469


def inb(x, y):
    return 0 <= x < W and 0 <= y < H


def px(x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H and c is not None:
        buf[y, x] = c


def get(x, y):
    if inb(x, y):
        return int(buf[y, x])
    return INK


def rect(x0, y0, x1, y1, c):
    """Inclusive rectangle fill."""
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    if x0 <= x1 and y0 <= y1:
        buf[y0:y1 + 1, x0:x1 + 1] = c


def hline(x0, x1, y, c):
    rect(min(x0, x1), y, max(x0, x1), y, c)


def vline(x, y0, y1, c):
    rect(x, min(y0, y1), x, max(y0, y1), c)


def poly_mask(points):
    img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(img).polygon([tuple(p) for p in points], fill=1, outline=1)
    return np.array(img, dtype=bool)


def ellipse_mask(x0, y0, x1, y1):
    img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(img).ellipse([x0, y0, x1, y1], fill=1, outline=1)
    return np.array(img, dtype=bool)


YY, XX = np.mgrid[0:H, 0:W]


def ramp_q(v, ramp, x, y, spread=0.45):
    """Quantise light value v (0..1, numpy or float) to a ramp, dithering only
    close to band edges (spread = fraction of a band that is dithered)."""
    n = len(ramp)
    b = BAYER[np.asarray(y) % 4, np.asarray(x) % 4]
    t = np.clip(np.asarray(v, dtype=float), 0, 1) * (n - 1) + b * spread + 0.5
    i = np.clip(np.floor(t).astype(int), 0, n - 1)
    return np.asarray(ramp)[i]


def fill_mask(mask, value_fn, ramp, spread=0.45):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return
    v = value_fn(xs, ys)
    buf[ys, xs] = ramp_q(v, ramp, xs, ys, spread)


def outline_mask(mask, c, only_where=None):
    """Draw a 1px outline just outside mask (4-neighbour)."""
    m = mask
    edge = np.zeros_like(m)
    edge[1:, :] |= m[:-1, :]
    edge[:-1, :] |= m[1:, :]
    edge[:, 1:] |= m[:, :-1]
    edge[:, :-1] |= m[:, 1:]
    edge &= ~m
    if only_where is not None:
        edge &= only_where
    buf[edge] = c


def inner_edge(mask, dx, dy):
    """Pixels of mask whose neighbour at (dx,dy) is outside the mask."""
    sh = np.zeros_like(mask)
    ys, xs = np.nonzero(mask)
    nx, ny = xs + dx, ys + dy
    ok = (nx >= 0) & (nx < W) & (ny >= 0) & (ny < H)
    out = np.ones(len(xs), dtype=bool)
    out[ok] = ~mask[ny[ok], nx[ok]]
    sh[ys[out], xs[out]] = True
    return sh


def sprite(rows, x, y, key, flip=False):
    """Paint a character sprite; key maps characters to palette indices
    (None / missing = transparent)."""
    for j, row in enumerate(rows):
        if flip:
            row = row[::-1]
        for i, ch in enumerate(row):
            c = key.get(ch)
            if c is not None:
                px(x + i, y + j, c)


# ---------------------------------------------------------------- lights
LAMP = (178, 258)      # bulb under the banker's-lamp shade
SCREEN = (268, 267)    # centre of the laptop screen
MOON = (234, 90)      # low in the lower-left pane, clear of the planters, tower and pyramids


WINC = (318, 110)      # centre of the window glass (day light source)


def day_light(x, y):
    """Day: the lamp is off; soft daylight from the window, brightest near it,
    falling off slowly across the room (no pools, no glow)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    d = np.hypot(x - WINC[0], (y - WINC[1]) * 1.1)
    return 0.30 + 0.30 * np.clip(1 - d / 380.0, 0, 1)


def lamp_light(x, y):
    """Warm lamp: bright pool below the shade, a soft leak above."""
    if DAY:
        return day_light(x, y)
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    dx = x - LAMP[0]
    dy = y - LAMP[1]
    # the shade's lower edge throws a soft, slightly slanted cut-off line on
    # the wall: blend from leak to pool over ~14 px instead of a hard seam
    edge = dy + 0.08 * np.abs(dx)
    k = np.clip((edge + 4) / 14.0, 0, 1)
    k = k * k * (3 - 2 * k)
    d = np.hypot(dx, dy * 1.35)
    pool = np.clip(1 - d / 150.0, 0, 1) ** 1.7
    leak = np.clip(1 - np.hypot(dx * 0.8, dy) / 170.0, 0, 1) ** 2.2 * 0.5
    return leak + (np.maximum(pool, leak) - leak) * k


def screen_light(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    # the laptop screen faces the room: light falls forward and down
    dx = np.maximum(np.abs(x - SCREEN[0]) - 50, 0)
    dy = np.maximum(np.abs(y - SCREEN[1]) - 27, 0)
    v = np.clip(1 - np.hypot(dx, dy * 0.8) / 110.0, 0, 1) ** 1.6
    return v * 0.35 if DAY else v


def _dist(a, b):
    # weighted RGB distance ("redmean"), good enough for near-duplicates
    a = a.astype(float); b = b.astype(float)
    rm = (a[0] + b[0]) / 2
    d = a - b
    return math.sqrt((2 + rm / 256) * d[0] ** 2 + 4 * d[1] ** 2 + (2 + (255 - rm) / 256) * d[2] ** 2)


def reduce_palette(limit=60, verbose=True):
    """Fold the closest near-duplicate colours together (rarer one into the
    commoner one) until at most `limit` colours remain in the picture."""
    merges = []
    while True:
        used, counts = np.unique(buf, return_counts=True)
        if len(used) <= limit:
            break
        best = None
        for i in range(len(used)):
            for j in range(i + 1, len(used)):
                d = _dist(PAL_RGB[used[i]], PAL_RGB[used[j]])
                if best is None or d < best[0]:
                    best = (d, i, j)
        d, i, j = best
        keep, drop = (used[i], used[j]) if counts[i] >= counts[j] else (used[j], used[i])
        buf[buf == drop] = keep
        merges.append((PAL[drop], PAL[keep], round(d, 1)))
    if verbose:
        for m in merges:
            print("merge", *m)
    return merges


# Hand-picked shared colours: near-duplicates between ramps are folded into
# one entry so the final picture stays close to 60 colours.
SHARED = {
    "#1c1d27": "#1b1729",   # metal 1  -> wall 1
    "#0b1914": "#061419",   # green 0  -> screen 0
    "#18224d": "#1c294e",   # sky 3    -> blue 1
    "#2d1f10": "#291812",   # brass 0  -> wood 1
    "#131932": "#10173b",   # blue 0   -> sky 2
    "#2a2b37": "#2d243c",   # metal 2  -> wall 3
    "#0a0911": "#05081a",   # ink      -> sky 0
    "#250c1b": "#141120",   # red 0    -> wall 0
    "#5a2715": "#54321e",   # cat 0    -> wood 3
    "#563f17": "#54321e",   # brass 1  -> wood 3
    "#6b5a4c": "#664a4d",   # paper 0  -> wall 6
    "#c86b4f": "#c26a2d",   # red 5    -> cat 2
    "#f6c486": "#ffd17f",   # cat 4    -> light 1
    "#111219": "#141120",   # metal 0  -> wall 0
    "#12281c": "#0a262c",   # green 1  -> screen 1
    "#a3a3b0": "#6ea2dc",   # metal 6  -> blue 5 (stars)
    "#c3e481": "#f7ea92",   # green 7  -> brass 5
    "#6e2650": "#5c1b2e",   # pink 0   -> red 2
    "#2e1c4d": "#3a2d45",   # purple 0 -> wall 4
    "#22303a": "#2d243c",   # slate 0  -> wall 3
    "#86a2a8": "#767787",   # slate 3  -> metal 5
}


def apply_shared_colours():
    for a, b in SHARED.items():
        buf[buf == PAL.index(a)] = PAL.index(b)


def save(path1x, path2x):
    img = Image.fromarray(PAL_RGB[buf], "RGB")
    img.save(path1x)
    img.resize((W * 2, H * 2), Image.NEAREST).save(path2x)
    return img
