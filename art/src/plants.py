"""The nine language plants (revision 7), one real houseplant each, placed
leaf by leaf (no random scatter):

  Python      monstera            big split leaves on long petioles
  HTML        red anthurium       dark glossy heart leaves, red spathes
  JavaScript  snake plant         upright banded blades, yellow edges
  TypeScript  Boston fern         arching fronds, kept under the pyramids
  CSS         lavender            grey-green tufts, purple flower spikes
  Shell       string of pearls    bead strands hanging over the rim
  Java        hoya                waxy oval leaves, short trailing vines, pink umbel
  C           barrel cactus       round, ribbed, a small yellow flower
  SCSS        fuchsia             small leaves, pink-and-purple hanging flowers

Light: warm lamp from the lower left (core.LAMP), cool moonlight from behind
(a thin cool rim on upper edges). Every leaf, flower and strand hangs from a
stem drawn from the soil. Each sill plant has `<name>` (drawn before the pot,
so the pot's front lip covers the stem bases) and, where something hangs over
the rim, `<name>_front` (drawn after the pot, never over the painted name).
"""
import math
import numpy as np
from core import *

g_, w_ = R["green"], R["wood"]
RIM_COOL = R["slate"][2]
RIM_COOL_HI = R["slate"][3]
LDIR = (-0.45, 0.89)            # toward the lamp (left and below the sill)


# ---------------------------------------------------------------- helpers
def line(points):
    """1 px 8-connected path through the points."""
    out = []
    for a, b in zip(points, points[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(int(math.ceil(n)) + 1):
            t = i / math.ceil(n)
            p = (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t))
            if not out or out[-1] != p:
                out.append(p)
    return out


def curve(p0, p1, p2, n=None):
    """Quadratic Bezier as a 1 px path."""
    n = n or int(max(abs(p2[0] - p0[0]), abs(p2[1] - p0[1])) * 1.5) + 2
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return line(pts)


def stem(path, dark, lit, width=1):
    """Stem along a path, lit pixels where the lamp reaches."""
    for j, (x, y) in enumerate(path):
        c = lit if float(lamp_light(x, y)) > 0.30 else dark
        px(x, y, c)
        if width == 2:
            px(x + 1, y, dark)


def blade(base, ang, L, wfun, ramp, ol, bend=0.0, bias=0.0, rib=True, slits=0,
          rim=True, gloss=None, t0=0.0, notch=0.0):
    """One leaf blade. Local frame: t along the axis (0 base .. 1 tip),
    p across it (px). Lit half = the half whose side faces the lamp (a
    one-step fold), midrib one step darker, 1 px outline (one step softer
    where it falls on another leaf), cool moon rim on the upper edge.
    `slits` cuts monstera fenestrations from the margin toward the midrib."""
    bx, by = base
    ca, sa = math.cos(ang), math.sin(ang)
    ext = int(L + 14)
    x0, x1 = int(bx - ext), int(bx + ext)
    y0, y1 = int(by - ext), int(by + ext)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    dx, dy = X - bx, Y - by
    t = (dx * ca + dy * sa) / L
    p = -dx * sa + dy * ca - bend * L * np.clip(t, 0, 1) ** 2
    w = wfun(np.clip(t, t0, 1))
    m = (t >= t0) & (t <= 1) & (np.abs(p) <= w)
    if notch:
        m &= ~((t < notch) & (np.abs(p) < (notch - t) * L * 0.9 + 0.3) & (t < notch))
    sn = p / np.maximum(w, 0.6)
    ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
    m &= ok
    cut = np.zeros_like(m)
    for k in range(slits):
        # fenestrations: 1 px cuts from the margin in toward the midrib, swept back toward the base
        tk = 0.28 + 0.56 * k / max(1, slits - 1) if slits > 1 else 0.5
        d = (t - tk) * L + 0.45 * np.abs(p)
        cut |= (np.abs(d) < 0.6) & (np.abs(sn) > 0.42)
    m &= ~(cut & (np.abs(sn) > 0.80))          # the cut opens the margin
    cut &= m
    # outline first (just outside the blade)
    ring = np.zeros_like(m)
    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring |= np.roll(np.roll(m, ddy, 0), ddx, 1)
    ring &= ~m & ok
    for yy, xx in zip(*np.nonzero(ring)):
        gx, gy = X[yy, xx], Y[yy, xx]
        c = get(gx, gy)
        px(gx, gy, ramp[1] if c in ramp or c in g_ else ol)
    # the side of the blade facing the lamp
    perp = (-sa, ca)
    lit_sign = 1 if perp[0] * LDIR[0] + perp[1] * LDIR[1] > 0 else -1
    ys, xs = np.nonzero(m)
    gx, gy = X[ys, xs], Y[ys, xs]
    tt, ss = t[ys, xs], sn[ys, xs]
    lam = lamp_light(gx, gy)
    v = 0.42 + bias + 0.55 * lam - 0.10 * tt
    v = v + np.where(ss * lit_sign > 0, 0.16, -0.04)
    v = v - 0.10 * np.abs(ss) ** 3
    if rib:
        v = v - np.where((np.abs(p[ys, xs]) < 0.55) & (tt > 0.06) & (tt < 0.88), 0.17, 0)
    c = ramp_q(v, ramp, gx, gy, 0.06)
    c = np.where(cut[ys, xs], ol, c)
    buf[gy, gx] = c
    if gloss is not None:
        gl = (ss * lit_sign > 0.25) & (ss * lit_sign < 0.55) & (tt > 0.2) & (tt < 0.5)
        buf[gy[gl], gx[gl]] = gloss
    if rim:
        # moonlight from behind: the upper edge, away from the lamp
        up = ~np.roll(m, 1, 0)[ys, xs]
        sel = up & (tt > 0.12) & (tt < 0.95) & (lam < 0.55)
        buf[gy[sel], gx[sel]] = RIM_COOL
    return m


def w_monstera(W_):
    return lambda t: W_ * np.sin(np.pi * np.clip(t * 0.92 + 0.08, 0, 1)) ** 0.55 * (1 - 0.30 * t)


def w_heart(W_):
    # widest a quarter of the way up, round basal lobes, a long point
    return lambda t: W_ * np.sin(np.pi * np.clip((t + 0.16) / 1.16, 0, 1)) ** 0.75 * (1 - 0.45 * np.clip(t, 0, 1))


def w_oval(W_):
    return lambda t: W_ * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.6


# ---------------------------------------------------------------- Python: monstera
MON_RAMP = [g_[1], g_[2], g_[3], g_[4], g_[5], g_[6]]
# (soil dx, leaf base, angle deg (screen, 90 = down), length, half width, depth bias, slits, bend)
MON = [
    (-2, (213, 126), 238, 21, 10.5, -0.14, 3, 0.06),    # back, up-left
    (2, (227, 125), 292, 21, 10.0, -0.14, 3, -0.06),    # back, up-right (covers the minaret top whole, clear of the moon)
    (-3, (210, 143), 158, 17, 8.5, -0.06, 3, -0.08),    # left, drooping
    (3, (231, 140), 20, 16, 8.0, -0.06, 3, 0.08),       # right, drooping
    (0, (220, 138), 270, 17, 9.0, 0.04, 3, 0.0),        # middle, facing out
]
MON_FRONT = [
    (-1, (210, 158), 166, 14, 7.0, 0.08, 2, -0.08),     # front left, over the rim
    (1, (229, 157), 14, 13, 6.5, 0.10, 2, 0.08),        # front right, over the rim
]


def _monstera_leaf(cx, soil, spec):
    sdx, base, ang, L, Wd, bias, slits, bend = spec
    s0 = (cx + sdx, soil + 2)
    # petioles rise out of the crown and arch over into the leaf
    mid = (s0[0] + (base[0] - s0[0]) * 0.6, base[1] - 6)
    path = curve(s0, mid, base)
    stem(path, g_[3], g_[5])
    a = math.radians(ang)
    import core
    before = core.buf.copy()
    blade((base[0] - math.cos(a) * 1.0, base[1] - math.sin(a) * 1.0), a, L, w_monstera(Wd), MON_RAMP, g_[0],
          bend=bend, bias=bias, slits=slits, notch=0.12)
    mv = ANIM.get("leaf", {}).get(("monstera", spec[1]))
    if mv:                                     # the blade nods 1 px on its petiole
        core.shift_layer(before, core.buf != before, *mv)
    # the petiole runs into the blade's base: redraw its last pixels on top
    for (x, y) in path[-2:]:
        px(x, y, g_[3])


def monstera(x0, wd, top):
    cx = x0 + wd // 2
    for spec in MON:
        _monstera_leaf(cx, top - 1, spec)


def monstera_front(x0, wd, top):
    cx = x0 + wd // 2
    for spec in MON_FRONT:
        _monstera_leaf(cx, top - 1, spec)


# ---------------------------------------------------------------- HTML: red anthurium
ANT_RAMP = [g_[0], g_[1], g_[2], g_[3], g_[4]]
RED = R["red"]


def anthurium(x0, wd, top):
    cx = x0 + wd // 2
    soil = top - 1
    # leaves on long arching petioles, heart blades hanging tip-down (back to front)
    leaves = [((cx - 3, 136), 150, 12, 5.2, -0.10, -2), ((cx + 6, 134), 40, 12, 5.2, -0.10, 2),
              ((cx - 6, 150), 125, 11, 4.8, 0.0, -1), ((cx + 8, 151), 60, 11, 4.6, 0.0, 1),
              ((cx + 1, 153), 95, 9, 4.2, 0.08, 0)]
    for li, (b, ang, L, Wd, bias, sdx) in enumerate(leaves):
        s0 = (cx + sdx, soil + 2)
        path = curve(s0, (s0[0] + (b[0] - s0[0]) * 0.3, b[1] - 6), b)
        stem(path, g_[2], g_[4])
        import core
        before = core.buf.copy()
        blade(b, math.radians(ang), L, w_heart(Wd), ANT_RAMP, g_[0], bias=bias, gloss=g_[6], t0=-0.16, notch=0.05)
        mv = ANIM.get("leaf", {}).get(("anthurium", li))
        if mv:
            core.shift_layer(before, core.buf != before, *mv)
        px(*path[-1], g_[2])
    # two flowers held above the leaves: a red heart spathe facing us, the
    # cream-yellow spadix rising from its base
    for (fb, ang, L, Wd, sdx, lean) in (((cx - 5, 121), 145, 11, 5.6, -1, 1), ((cx + 6, 127), 35, 10, 5.2, 1, -1)):
        s0 = (cx + sdx, soil + 2)
        path = curve(s0, (s0[0] + (fb[0] - s0[0]) * 0.2, (s0[1] + fb[1]) / 2), fb)
        stem(path, g_[3], g_[5])
        blade(fb, math.radians(ang), L, w_heart(Wd), [RED[2], RED[3], RED[4], RED[5], R["cat"][4]], RED[1],
              bias=0.06, rib=False, t0=-0.16, notch=0.10, rim=False)
        sx, sy = fb
        for k, (ddx, ddy) in enumerate(((0, 0), (lean, -1), (lean, -2), (2 * lean, -3), (2 * lean, -4))):
            px(sx + ddx, sy + ddy, R["brass"][4] if k < 4 else R["brass"][5])


# ---------------------------------------------------------------- JavaScript: snake plant
def snake_plant(x0, wd, top):
    """Sansevieria: stiff upright blades from the soil, widest a third of the
    way up, a pointed tip; grey-green cross bands, yellow margins."""
    cx = x0 + wd // 2
    soil = top - 1
    # (dx, height, lean px over the height, half width, bias); back blades first
    blades = [(-6, 40, -3, 2.9, -0.10), (6, 37, 3, 2.8, -0.10), (-15, 26, -6, 2.6, -0.04),
              (15, 24, 6, 2.6, -0.04), (0, 44, 0, 3.1, 0.02), (-9, 30, -2, 2.8, 0.06), (9, 32, 2, 2.8, 0.06)]
    gr = [g_[1], g_[2], g_[3], g_[4], g_[5]]
    for (dx, h, lean, hw, bias) in blades:
        cols = {}
        for i in range(h + 1):
            t = i / h
            xc = cx + dx + lean * t * t
            half = hw * (min(1.0, t / 0.33) ** 0.35 if t < 0.33 else (1 - (t - 0.33) / 0.67) ** 0.75) + 0.25
            y = soil + 2 - i
            for x in range(int(math.floor(xc - half - 0.5)), int(math.ceil(xc + half + 0.5)) + 1):
                s = (x - xc) / max(half, 0.6)
                if abs(s) <= 1.0:
                    cols[(x, y)] = (s, t)
        for (x, y), (s, t) in cols.items():
            edge = (x - 1, y) not in cols or (x + 1, y) not in cols
            if edge and t < 0.93:
                c = R["brass"][4] if s < 0 else R["brass"][2]           # yellow margins, lit on the lamp side
            else:
                band = (y + round(2 * abs(s)) + dx) % 6 < 2              # the grey-green cross bands
                v = 0.45 + bias - 0.25 * s + (-0.22 if band else 0.0) + 0.30 * float(lamp_light(x, y)) - 0.1 * t
                c = int(ramp_q(v, gr, x, y, 0.05))
            px(x, y, c)
        # the tip: one dark pixel, moon rim on its upper right
        tx = round(cx + dx + lean)
        px(tx, soil + 1 - h, g_[1])


# ---------------------------------------------------------------- TypeScript: Boston fern
def boston_fern(x0, wd, top):
    """Arching fronds from the crown: each rachis rises and bends over under
    its own weight; the frond is a tapering strip of pinnae with a serrated
    edge (every other edge pixel left out), lit on its upper side."""
    cx = x0 + wd // 2
    soil = top - 1
    # (start heading deg from up, signed: - = left; length px; bend deg per px; bias) back fronds first
    fr = [(-14, 30, 2.7, -0.16), (14, 31, 2.7, -0.16), (-3, 24, 2.6, -0.16), (3, 25, 2.6, -0.16),
          (-30, 32, 3.1, -0.06), (30, 32, 3.1, -0.06), (-8, 28, 2.5, 0.02), (8, 29, 2.5, 0.02),
          (-46, 28, 3.6, 0.08), (46, 28, 3.6, 0.08)]
    ramp = [g_[2], g_[3], g_[4], g_[5], g_[6], g_[7]]
    for (a, L, k, bias) in fr:
        sg = 1 if a > 0 else -1
        th = math.radians(abs(a))
        x, y = cx + sg * (1 + abs(a) / 18.0), soil + 2
        pts = []
        for i in range(L * 2):
            dxv, dyv = sg * math.sin(th), -math.cos(th)
            pts.append((x, y, dxv, dyv))
            x += dxv * 0.5
            y += dyv * 0.5
            th += math.radians(k) * 0.5
        drawn = {}
        n = len(pts)
        for j, (fx, fy, ddx, ddy) in enumerate(pts):
            t = j / n
            hw = 3.6 * (1 - t) ** 0.8 + 0.5
            # normal pointing to the frond's upper side
            nx, ny = (-ddy, ddx) if ddx < 0 else (ddy, -ddx)
            q = -hw
            while q <= hw:
                X, Y = round(fx + nx * q), round(fy + ny * q)
                edge = abs(q) > hw - 1.0
                if not (edge and (j // 3) % 2):
                    up = q > 0
                    v = 0.40 + bias + (0.14 if up else -0.06) - 0.18 * t + 0.45 * float(lamp_light(X, Y))
                    if edge:
                        v += 0.10                     # the pinna tips catch the light
                    if abs(q) < 0.5:
                        v -= 0.16                     # the rachis
                    drawn[(X, Y)] = v
                q += 0.5
        for (X, Y), v in drawn.items():
            px(X, Y, int(ramp_q(v, ramp, X, Y, 0.05)))
    # a few fiddleheads uncurling in the crown
    for (dx, dy) in ((-3, -3), (2, -4)):
        px(cx + dx, soil + dy, g_[5]); px(cx + dx + 1, soil + dy - 1, g_[6]); px(cx + dx + 1, soil + dy, g_[4])


# ---------------------------------------------------------------- CSS: lavender
def lavender(x0, wd, top):
    cx = x0 + wd // 2
    soil = top - 1
    pu, sl = R["purple"], R["slate"]
    # grey-green foliage: narrow leaves in a low tuft
    for (dx, h, lean) in ((-8, 6, -4), (-6, 8, -2), (-3, 9, -1), (0, 8, 0), (3, 9, 1), (6, 8, 2), (8, 6, 4), (-1, 6, 1), (2, 7, -1)):
        path = line([(cx + dx * 0.5, soil + 2), (cx + dx * 0.5 + lean, soil + 2 - h)])
        for j, (x, y) in enumerate(path):
            px(x, y, sl[2] if (dx < 0 or j > len(path) - 3) else sl[1])
    # flower stems, each topped by a spike of tiny florets in whorls
    spikes = [(-9, 22, -6), (-5, 27, -3), (-1, 30, -1), (3, 28, 1), (7, 24, 4), (10, 19, 6), (-12, 17, -8)]
    for (dx, h, lean) in spikes:
        b = (cx + dx * 0.4, soil + 1)
        tip = (cx + dx * 0.4 + lean, soil + 1 - h)
        path = line([b, tip])
        for (x, y) in path[:-7]:
            px(x, y, g_[3] if float(lamp_light(x, y)) < 0.3 else g_[4])
        spike = path[-7:]
        for j, (x, y) in enumerate(spike):
            if j % 2 == 0:
                px(x - 1, y, pu[3]); px(x, y, pu[2]); px(x + 1, y, pu[1])
            else:
                px(x, y, pu[2]); px(x - 1, y, pu[2] if j > 3 else pu[3])
        tx, ty = spike[-1]
        px(tx, ty - 1, pu[3])


# ---------------------------------------------------------------- hanging
def _pearl(x, y):
    """One 2x2 bead: lit lower-left (lamp), dark upper-right."""
    px(x, y, g_[5]); px(x + 1, y, g_[4]); px(x, y + 1, g_[6]); px(x + 1, y + 1, g_[4])
    if get(x + 2, y) not in g_[4:]:
        px(x + 2, y, g_[1])


def string_of_pearls(x0, wd, top):
    """Shell: a low mound of beads in the bowl."""
    cx = x0 + wd // 2
    for (dx, dy) in ((-8, -2), (-5, -3), (-2, -4), (1, -4), (4, -3), (7, -2), (-11, -1), (10, -1),
                     (-6, -5), (2, -6), (-1, -2), (5, -1), (-3, -6)):
        x, y = cx + dx, top + dy
        px(x - 1, y, g_[3])                       # the thread it hangs on
        _pearl(x, y - 1)


def string_of_pearls_front(x0, wd, top, by):
    """Strands over the rim, hanging down beside the bowl (clear of the name)."""
    for (xs, side, ln) in ((x0 + 1, -1, 24), (x0 + 3, -1, 16), (x0 + wd - 2, 1, 21), (x0 + wd - 4, 1, 12), (x0 + 2, -1, 9)):
        # over the lip, out past the side cord, then straight down
        path = curve((xs, top - 2), (xs + side * 3, top - 3), (xs + side * 5, top + 4))
        path += line([(xs + side * 5, top + 5), (xs + side * 5 + side, top + 4 + ln)])[1:]
        for j, (x, y) in enumerate(path):
            px(x, y, g_[3])
        for j in range(2, len(path) - 1, 3):
            x, y = path[j]
            _pearl(x - (1 if side < 0 else 0), y)
        x, y = path[-1]
        _pearl(x - 1 if side < 0 else x, y)


HOYA = [g_[1], g_[2], g_[3], g_[4], g_[5]]


def _hoya_leaf(x, y, ang, L=5):
    a = math.radians(ang)
    blade((x, y), a, L, w_oval(1.9), HOYA, g_[0], rib=False, gloss=R["paper"][3], rim=True)


def hoya(x0, wd, top):
    """Java: a hoya: thick waxy oval leaves in pairs on short stems."""
    cx = x0 + wd // 2
    for (sdx, tip, leaves) in (((-4, (cx - 8, top - 8), [(200, 0), (300, -1)])),
                               ((1, (cx, top - 11), [(250, 0), (300, 1)])),
                               ((5, (cx + 8, top - 7), [(320, 0), (240, 1)]))):
        path = line([(cx + sdx, top + 1), tip])
        stem(path, g_[2], g_[4])
        for k, (ang, off) in enumerate(leaves):
            x, y = path[max(0, len(path) - 1 - k * 3)]
            _hoya_leaf(x, y, ang)
    # a pink umbel of star flowers on its own short peduncle
    ux, uy = cx + 4, top - 13
    for (x, y) in line([(cx + 3, top - 5), (ux, uy + 2)]):
        px(x, y, g_[3])
    for (dx, dy, c) in ((0, 0, 3), (-1, 0, 3), (1, 0, 2), (0, -1, 3), (0, 1, 2), (-1, -1, 2), (1, 1, 1), (1, -1, 2), (-1, 1, 2)):
        px(ux + dx, uy + dy, R["pink"][c])
    for (dx, dy) in ((0, 0), (-1, -1), (1, 1)):
        px(ux + dx, uy + dy, R["paper"][3])


def hoya_front(x0, wd, top, by):
    """Two short vines trailing over the rim, leaves in pairs."""
    for (xs, side, ln) in ((x0 + 2, -1, 15), (x0 + wd - 3, 1, 11)):
        path = curve((xs, top - 1), (xs + side * 3, top - 3), (xs + side * 5, top + 3))
        path += line([(xs + side * 5, top + 4), (xs + side * 6, top + 3 + ln)])[1:]
        stem(path, g_[2], g_[4])
        for j in range(4, len(path), 5):
            x, y = path[j]
            _hoya_leaf(x, y, 90 + side * 60, 4)
            _hoya_leaf(x, y, 90 - side * 70 if j % 2 else 90 + side * 100, 4)


def barrel_cactus(x0, wd, top):
    """C: a small round barrel cactus with curved ribs, pale areoles, a yellow flower."""
    cx = x0 + wd // 2
    rx, ry = 5.6, 5.2
    cy = top - 3.2
    for y in range(int(cy - ry) - 1, top + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            if nx * nx + ny * ny > 1:
                continue
            # ribs: meridians of a sphere seen from the side
            ang = math.asin(max(-1, min(1, nx / max(0.2, math.sqrt(max(0.04, 1 - ny * ny))))))
            rib = (ang * 2.6 / math.pi * 2) % 1.0
            v = 0.55 - 0.32 * nx + 0.18 * ny + (-0.2 if rib < 0.28 else 0.0) + 0.2 * float(lamp_light(x, y))
            px(x, y, int(ramp_q(v, [g_[1], g_[2], g_[3], g_[4], g_[5], g_[6]], x, y, 0.05)))
            if rib > 0.62 and rib < 0.7 and (y % 3 == 0):
                px(x, y, R["paper"][3])
    # outline (dark) on the right, a cool rim on top
    for y in range(int(cy - ry) - 1, top + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 3):
            if get(x, y) in g_ and get(x + 1, y) not in g_ and x > cx:
                px(x + 1, y, g_[0])
    px(cx, int(cy - ry) - 1, R["brass"][4]); px(cx - 1, int(cy - ry), R["brass"][5]); px(cx + 1, int(cy - ry), R["brass"][3])
    px(cx, int(cy - ry), R["brass"][2])


def fuchsia(x0, wd, top):
    """SCSS: a small fuchsia: a few small leaves on red-brown stems."""
    cx = x0 + wd // 2
    for (sdx, tip) in ((-3, (cx - 6, top - 6)), (2, (cx + 4, top - 7)), (0, (cx - 1, top - 8))):
        path = line([(cx + sdx, top + 1), tip])
        for (x, y) in path:
            px(x, y, R["red"][2])
        for k, ang in enumerate((210, 330)):
            x, y = path[-1 - k * 2]
            blade((x, y), math.radians(ang + (k * 20)), 4, w_oval(1.6), [g_[2], g_[3], g_[4], g_[5]], g_[1], rib=False)


def _fuchsia_flower(x, y):
    """Hanging flower: pink tube and swept-back sepals, purple skirt, stamens."""
    pk, pu = R["pink"], R["purple"]
    px(x, y, pk[2]); px(x, y + 1, pk[3])
    px(x - 1, y + 2, pk[3]); px(x, y + 2, pk[2]); px(x + 1, y + 2, pk[1])
    px(x - 2, y + 1, pk[3]); px(x + 2, y + 1, pk[1])
    px(x - 1, y + 3, pu[3]); px(x, y + 3, pu[2]); px(x + 1, y + 3, pu[1])
    px(x - 1, y + 4, pu[2]); px(x, y + 4, pu[2]); px(x + 1, y + 4, pu[1])
    px(x, y + 5, pk[3]); px(x, y + 6, pk[3])


def fuchsia_front(x0, wd, top, by):
    """Arching stems over the rim, each with a flower hanging on a thin pedicel."""
    for (xs, side, drop, out) in ((x0 + 2, -1, 8, 6), (x0 + wd - 3, 1, 5, 4)):
        path = curve((xs, top - 2), (xs + side * 4, top - 5), (xs + side * out, top + 1))
        for (x, y) in path:
            px(x, y, R["red"][2])
        ex, ey = path[-1]
        blade((ex, ey), math.radians(90 + side * 70), 4, w_oval(1.5), [g_[2], g_[3], g_[4], g_[5]], g_[1], rib=False)
        ped = line([(ex, ey), (ex + side, ey + drop)])
        for (x, y) in ped:
            px(x, y, R["red"][3])
        _fuchsia_flower(ped[-1][0], ped[-1][1] + 1)
    # one more flower from the middle stem, hanging just under the rim on the left
