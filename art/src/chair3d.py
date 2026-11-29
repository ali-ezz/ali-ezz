"""Wooden desk chair, drawn in the room's own flat pixel-art projection (v8; v9: bigger).

The chair is still built from real boxes (legs, aprons, box stretcher, seat
board, back posts, rails, slats, cushion) with a depth buffer, so nearer
parts always cover farther ones. But it is no longer a perspective render:
it uses a fixed oblique projection on whole-pixel steps, like the desk:

  u (across the seat, sitter's right, into the room) = (2, -1) px per unit  -> 2:1 slope
  v (seat depth, forward = toward the desk's knee space) = (-4, -1) px per unit -> 4:1 slope
  y (up) = 1 px per unit                                                     -> verticals

So the seat faces left and a little into the room (pulled out, turned toward
the knee space, as in v4/v5); the viewer sees its top, its near side and the
back of the backrest. Every face is one flat tone of the desk's wood ramp
(w[1:7], same Bayer dither, same lamp falloff as the desk's front faces),
with the desk's edge language: lit lip on top edges, dark seams where parts
meet, a w[0] outline."""
import numpy as np
from core import *

w_, n_ = R["wood"], R["blue"]

OX, OY = 330, 512                       # screen point of the seat centre on the floor
EU = (2.0, -1.0)
EV = (-4.0, -1.0)

SW, SD = 22, 20                         # v9: seat 22 u-units wide (was 16), 20 v-units deep (was 18)
U = SW / 2
VC = SD / 2
LEG_U, LEG_V = 2, 1.5
SEAT_Y = 88                             # v9: 60 % of the 146 px desk (was 92)
BOARD = 6
SB = SEAT_Y - BOARD
BACK_H = 172                            # v9: was 160


def scr(u, v, y):
    vv = v - VC
    return (OX + u * EU[0] + vv * EV[0], OY + u * EU[1] + vv * EV[1] - y)


def depth(u, v, y):
    """Distance along the view direction (bigger = farther). The direction
    d = (u, v, y) = (2, 1, -3) projects to zero: 2*EU + 1*EV - 3*(0,-1) = (0, 0),
    so pixels are ordered by p . d."""
    return 2.0 * u + (v - VC) - 3.0 * y


def parts():
    P = []
    fl, fr = (-U, -U + LEG_U), (U - LEG_U, U)
    # front legs (toward the desk) up to the seat board; back legs run up as posts
    P += [("leg", (*fl, SD - LEG_V, SD, 0, SB)), ("leg", (*fr, SD - LEG_V, SD, 0, SB))]
    P += [("post", (*fl, 0, LEG_V, 0, BACK_H)), ("post", (*fr, 0, LEG_V, 0, BACK_H))]
    # seat aprons between the leg tops, set back half a unit from the leg faces
    P += [("apron", (-U + 0.5, -U + 1.5, LEG_V, SD - LEG_V, SB - 15, SB)),
          ("apron", (U - 1.5, U - 0.5, LEG_V, SD - LEG_V, SB - 15, SB)),
          ("apron", (-U + LEG_U, U - LEG_U, SD - 1.5, SD - 0.5, SB - 15, SB)),
          ("apron", (-U + LEG_U, U - LEG_U, 0.5, 1.5, SB - 15, SB))]
    # box stretcher: sides low, front/back a little higher
    P += [("str", (-U + 0.5, -U + 1.5, LEG_V, SD - LEG_V, 28, 34)),
          ("str", (U - 1.5, U - 0.5, LEG_V, SD - LEG_V, 28, 34)),
          ("str", (-U + LEG_U, U - LEG_U, SD - 1.5, SD - 0.5, 44, 49)),
          ("str", (-U + LEG_U, U - LEG_U, 0.5, 1.5, 44, 49))]
    # seat board: flush with the posts at the back, overhangs front and sides
    P += [("seat", (-U - 0.5, U + 0.5, 0, SD + 0.5, SB, SEAT_Y))]
    # back: crest rail, lower rail, three slats (all set back a little)
    P += [("rail", (-U + LEG_U, U - LEG_U, 0.5, 1.25, BACK_H - 22, BACK_H - 3)),
          ("rail", (-U + LEG_U, U - LEG_U, 0.5, 1.25, 110, 116))]
    for s in (-4.5, 0.0, 4.5):
        P += [("slat", (s - 0.9, s + 0.9, 0.75, 1.25, 116, BACK_H - 22))]
    return P


CUSHION = (-U + 0.5, U - 0.5, LEG_V + 0.5, SD, SEAT_Y, SEAT_Y + 9)


def faces(b):
    """The three faces the viewer can see: top (+y), near side (-u), back (-v)."""
    u0, u1, v0, v1, y0, y1 = b
    return {
        "top":  [(u0, v0, y1), (u1, v0, y1), (u1, v1, y1), (u0, v1, y1)],
        "side": [(u0, v0, y0), (u0, v1, y0), (u0, v1, y1), (u0, v0, y1)],
        "back": [(u0, v0, y0), (u1, v0, y0), (u1, v0, y1), (u0, v0, y1)],
    }


# flat light per face, like the desk (top catches the lamp, near side mid, back faces the dark)
BASE = {"top": 0.50, "side": 0.30, "back": 0.14}

MASK = np.zeros((H, W), bool)
TOP = np.zeros((H, W), bool)          # v9: visible cushion top (where the cat may lie)
BACK = np.zeros((H, W), bool)         # v9: back posts, rails, slats (nearer than the seat)
SAVED = {}                             # final colours of BACK pixels, repainted over the cat


def _face_depth(xs, ys, pts):
    s0, s1, s3 = (np.array(scr(*p)) for p in (pts[0], pts[1], pts[3]))
    A = np.array([s1 - s0, s3 - s0]).T
    ab = np.linalg.solve(A, np.vstack([xs - s0[0], ys - s0[1]]))
    p0, p1, p3 = (np.array(p, float) for p in (pts[0], pts[1], pts[3]))
    L = p0[:, None] + np.outer(p1 - p0, ab[0]) + np.outer(p3 - p0, ab[1])
    return depth(L[0], L[1], L[2])


def chair():
    boxes = parts() + [("cushion", CUSHION)]
    ZB = np.full((H, W), 1e9)
    FID = np.full((H, W), -1, int)
    meta = []
    for pi, (kind, b) in enumerate(boxes):
        for fname, pts in faces(b).items():
            sp = [scr(*p) for p in pts]
            if abs((sp[1][0] - sp[0][0]) * (sp[3][1] - sp[0][1]) - (sp[1][1] - sp[0][1]) * (sp[3][0] - sp[0][0])) < 1e-6:
                continue
            m = poly_mask([(round(x), round(y)) for x, y in sp])
            ys, xs = np.nonzero(m)
            if not len(xs):
                continue
            z = _face_depth(xs.astype(float), ys.astype(float), pts)
            fid = len(meta)
            meta.append((pi, fname, kind))
            near = z < ZB[ys, xs] - 1e-6
            ZB[ys[near], xs[near]] = z[near]
            FID[ys[near], xs[near]] = fid
    m = FID >= 0
    MASK[m] = True
    ys, xs = np.nonzero(m)
    for x, y in zip(xs, ys):
        pi, fname, kind = meta[FID[y, x]]
        if kind == "cushion":
            v = {"top": 0.62, "side": 0.36, "back": 0.22}[fname] + 0.25 * float(lamp_light(x, y - 25))
            px(x, y, ramp_q(v, n_[0:6], x, y, 0.4))
            continue
        v = BASE[fname] + 0.42 * float(lamp_light(x, y - 25))
        if y > scr(0, VC, SB)[1] - 40 and kind in ("leg", "post", "apron", "str"):
            v -= 0.06                                  # under the seat: the seat shades it
        px(x, y, ramp_q(v, w_[1:7], x, y, 0.5))
    # edges, in the desk's language
    out = {}
    for x, y in zip(xs, ys):
        f = FID[y, x]
        pi, fname, kind = meta[f]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            xx, yy = x + dx, y + dy
            if not (0 <= xx < W and 0 <= yy < H) or FID[yy, xx] < 0 or FID[yy, xx] == f:
                continue
            g = FID[yy, xx]
            if meta[g][0] != pi and ZB[yy, xx] < ZB[y, x] - 0.2:
                out[(x, y)] = "occ"                       # a nearer part covers this one
                break
            if meta[g][0] == pi and fname == "top" and dy == 1:
                out.setdefault((x, y), "lip")             # top folding down: lit lip
            elif meta[g][0] == pi and fname == "side" and meta[g][1] == "back":
                out.setdefault((x, y), "arris")           # near vertical corner
    for (x, y), t in out.items():
        kind = meta[FID[y, x]][2]
        ramp = n_ if kind == "cushion" else w_
        c = get(x, y)
        if c not in ramp:
            continue
        i = ramp.index(c)
        if t == "occ":
            px(x, y, ramp[max(0, i - 2)] if ramp is w_ else ramp[max(0, i - 1)])
        elif kind == "cushion":
            px(x, y, ramp[min(len(ramp) - 1, i + 1)])  # piping
        else:
            px(x, y, ramp[min(7, i + 1)])
    # rounded cushion corners
    for p in faces(CUSHION)["top"]:
        x, y = (round(t) for t in scr(*p))
        if get(x, y) in n_:
            px(x, y, w_[1])
    outline()
    for x, y in zip(xs, ys):
        pi, fname, kind = meta[FID[y, x]]
        if kind == "cushion" and fname == "top":
            TOP[y, x] = True
        if kind in ("post", "rail", "slat") and y < scr(0, 0, SEAT_Y + 9)[1] + 2:
            BACK[y, x] = True
    ring = (np.roll(BACK, 1, 0) | np.roll(BACK, -1, 0) | np.roll(BACK, 1, 1) | np.roll(BACK, -1, 1)) & MASK & ~BACK
    for y, x in zip(*np.nonzero(BACK | (ring & (get_arr() == w_[0])))):
        SAVED[(x, y)] = get(x, y)


def back_over():
    """The backrest is nearer the viewer than the seat: repaint it over
    anything drawn on the cushion afterwards (the cat)."""
    for (x, y), c in SAVED.items():
        px(x, y, c)


def get_arr():
    import core
    return core.buf


def outline():
    m = MASK
    ring = (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & ~m
    ys, xs = np.nonzero(ring)
    for x, y in zip(xs, ys):
        if get(x, y) in R["cat"]:
            continue
        px(x, y, w_[0])


def foot_points():
    """Feet centres on the floor, in the order the contact shadows expect:
    (-U, front), (+U, front), (-U, back), (+U, back)."""
    hu, hv = LEG_U / 2, LEG_V / 2
    return [scr(u, v, 0) for (u, v) in ((-U + hu, SD - hv), (U - hu, SD - hv), (-U + hu, hv), (U - hu, hv))]


def shadow_mask(dirv, y_floor=0.0):
    """Kept for reference (not called)."""
    return np.zeros((H, W), bool)


def bounds():
    ys, xs = np.nonzero(MASK)
    return xs.min(), xs.max(), ys.min(), ys.max()


def seat_top_centre():
    x, y = scr(0, (CUSHION[2] + CUSHION[3]) / 2, CUSHION[5])
    return round(x), round(y)
