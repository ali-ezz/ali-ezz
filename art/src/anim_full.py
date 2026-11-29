"""The full 8.0 s loop (160 frames) with the basket-cat easter egg. Reuses
anim.py (star/window picking, hanging-pot swing); every movement's period
divides 160, so the loop is seamless. Rendered by ../build.py."""
import math
from multiprocessing import Pool

import numpy as np

import anim
import core
import objects
import room

N = 160                     # 160 frames x 50 ms = 8.0 s
PEEK_START = 66

# rows of head above the cloth per frame of the peek (rise slowly, ears first,
# then the eyes, a calm hold, then duck back down a little quicker)
RISE = ([1, 1, 1, 2, 2, 2, 3, 3] + [3] * 4 + [4, 4, 5, 5, 6, 6, 7, 7, 8, 8]
        + [9, 10, 10, 11, 11, 12] + [12] * 20 + [11, 9, 7, 5, 4, 3, 2, 1])
LOOK = {t: -1 for t in range(32, 38)}          # a slow look to the left (towards the room)
LID = {41: 1, 42: 2, 43: 2, 44: 1}             # one blink


def peek(f):
    t = f - PEEK_START
    if not 0 <= t < len(RISE):
        return None
    return {"rise": RISE[t], "look": LOOK.get(t, 0), "lid": LID.get(t, 0)}


def pick(still):
    """Same stars and windows as the preview, events spread over N frames."""
    anim.TWINKLE[:] = []
    anim.FLICKER[:] = []
    anim.pick(still)                           # fills TWINKLE/FLICKER for 80 frames
    chosen_stars = sorted({i for (i, s, ln) in anim.TWINKLE})
    tw = []
    for k, i in enumerate(chosen_stars):
        big = any(ln == 5 for (j, s, ln) in anim.TWINKLE if j == i)
        for m, (off, ln) in enumerate(((5, 5 if big else 4), (45, 3), (93, 4), (131, 3))):
            tw.append((i, (k * 23 + off + 7 * (m % 2) * k) % N, ln))
    fl = []
    (tv, _, _), (w1, _, _), (w2, _, _) = anim.FLICKER
    fl.append((tv, "dim", {3, 4, 9, 22, 23, 24, 41, 47, 48, 63, 70,
                           88, 89, 95, 110, 111, 112, 128, 135, 136, 150}))
    fl.append((w1, "off", set(range(20, 50))))
    fl.append((w2, "dim", set(range(52, 76)) | set(range(118, 140))))
    anim.TWINKLE[:] = tw
    anim.FLICKER[:] = fl


def on(f, start, length):
    return (f - start) % N < length


def params(f):
    a = {}
    a["stars"] = {i: 1 for (i, s, ln) in anim.TWINKLE if on(f, s, ln)}
    a["city"] = {j: mode for (j, mode, fr) in anim.FLICKER if f in fr}
    g = f % 80                                  # the preview's 4 s cycles, twice per loop
    a["hang"] = {name: anim.pendulum(g, 80, ph) for name, ph in
                 zip(objects.LANGS[5:9], (0.0, 0.35, 0.6, 0.15))}
    leaf = {}
    if anim.pendulum(g, 40, 0.1) > 0:
        leaf[("monstera", (213, 126))] = (-1, 0)
    if anim.pendulum(g, 80, 0.55) > 0:
        leaf[("anthurium", 1)] = (0, 1)
    if anim.pendulum(g, 80, 0.85) > 0:
        leaf[("anthurium", 0)] = (0, 1)
    a["leaf"] = leaf
    a["lamp"] = (0, 1, 0, -1)[g // 20]
    a["cursor"] = (f % 20) < 10
    a["steam"] = (f % 40) / 40.0
    a["steam_plus"] = True
    a["cat_breath"] = 10 <= (f % 40) < 30
    a["cat_ear"] = 1 if f in (136, 137, 139) else 0   # once, well away from the peek
    c = 180 + g * 4
    a["curtain"] = {y: -1 for y in range(max(210, c - 22), min(465, c + 22))}
    p = peek(f)
    if p:
        a["peek"] = p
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


def _init(tw, fl):
    anim.TWINKLE[:] = tw
    anim.FLICKER[:] = fl
