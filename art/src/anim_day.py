"""Day version (GitHub light mode) of the loop, and the rounded-corner GIF
writer used for both. core.DAY is on when STUDY_DAY=1 is set before the first
import (../build.py does that). Birds and dust motes replace stars, city
lights and lamp."""
import math

import numpy as np
from PIL import Image

import core
import anim
import anim_full
import objects

N = anim_full.N
# corner staircase in art pixels (rows from the corner): 3, 1, 1 -> a radius
# of about 3 art px = 6 px at the final 2x size
CORNER = [3, 1, 1]

# birds: (lane y, start offset along the path, x speed px/frame); the path runs
# from behind the window's left bar (x 200) to behind the curtain (x 440),
# 240 px = 1.5 px x 160 frames, so each bird crosses exactly once per loop
BIRDS = [(84, 0, 0), (88, -9, 4), (55, 120, 9)]      # a pair + one higher up, half a loop later


def birds(f):
    out = []
    for (y, off, wph) in BIRDS:
        x = 200 + int(math.floor((1.5 * f + off) % 240))   # steps of 1 and 2 px, evenly
        g = (f + wph) % 16                               # a few wing beats, then a glide
        bob = 1 if 4 <= (f + wph) % 40 < 20 else 0       # a slow 1 px rise and fall
        out.append((x, y - bob, "up" if g < 4 else "glide"))
    return out


def params(f):
    a = anim_full.params(f)
    for k in ("stars", "city", "lamp"):
        a.pop(k, None)
    a["birds"] = birds(f)
    a["motes"] = f / float(N)
    return a


def frame(f):
    core.ANIM.clear()
    core.ANIM.update(params(f) if f is not None else {})
    core.buf[:] = core.INK
    import render
    render.build()
    core.apply_shared_colours()
    core.ANIM.clear()
    return core.buf.copy()


def corner_mask(h, w):
    """True = outside the rounded corner (transparent), at 1x art pixels."""
    m = np.zeros((h, w), bool)
    for j, n in enumerate(CORNER):
        for (yy, xs) in ((j, slice(0, n)), (j, slice(w - n, w)),
                         (h - 1 - j, slice(0, n)), (h - 1 - j, slice(w - n, w))):
            m[yy, xs] = True
    return m


def write_gif(frames, path, pal_rgb):
    """anim.write_gif plus rounded corners: the transparent index outside the
    corner staircase in every frame (unchanged pixels stay transparent too)."""
    used = np.unique(np.array(frames))
    lut = np.full(len(pal_rgb), 255, np.uint8)
    lut[used] = np.arange(len(used))
    T = len(used)
    assert T < 255
    pal = np.zeros((256, 3), np.uint8)
    pal[:T] = pal_rgb[used]
    flat = pal.flatten().tolist()
    cm = corner_mask(*frames[0].shape).repeat(2, 0).repeat(2, 1)
    ims, prev = [], None
    for fr in frames:
        big = lut[fr].repeat(2, 0).repeat(2, 1)
        big[cm] = T
        if prev is None:
            im = Image.fromarray(big, "P")
        else:
            d = big.copy()
            d[big == prev] = T
            im = Image.fromarray(d, "P")
        im.putpalette(flat)
        ims.append(im)
        prev = big
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=anim.MS, loop=0,
                disposal=1, transparency=T, optimize=False)
    return len(used)
