"""Room shell: wall, ceiling, window with the Giza night view, sill,
curtain, floor, rug and the moonlight patch."""
import math
import numpy as np
from core import *

# window geometry
WIN_X0, WIN_X1 = 213, 423      # glass area (runs under the right curtain)
WIN_Y0, WIN_Y1 = 31, 190
MULL_X = 312                   # centre bar
TRAN_Y = 72                    # transom bar
HORIZON = 140
SILL_Y = 191                   # top surface of the sill


def hash01(x, y, seed=0):
    h = (np.asarray(x) * 374761393 + np.asarray(y) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


# ---------------------------------------------------------------- wall
def wall():
    ys, xs = YY.ravel(), XX.ravel()
    if DAY:   # cream plaster, a touch lighter toward the window
        v = 0.20 + 0.85 * lamp_light(xs, ys) + 0.04 * screen_light(xs, ys)
    else:
        v = 0.30 + 0.92 * lamp_light(xs, ys)
        v += 0.10 * screen_light(xs, ys)
    # plaster: soft low-frequency mottling + very fine grain
    v += 0.035 * (np.sin(xs * 0.09 + ys * 0.05) * np.sin(ys * 0.07 - xs * 0.03))
    v += (hash01(xs // 2, ys // 2, 3) - 0.5) * 0.05
    # ambient occlusion under the ceiling and toward the floor
    v -= np.clip((22 - ys) / 22.0, 0, 1) * 0.18
    v -= np.clip((ys - 400) / 80.0, 0, 1) * 0.10
    vv = v.reshape(H, W)
    stripe = ((XX % 14) == 0) | ((XX % 14) == 3)
    vv = vv - 0.07 * stripe * ((YY % 2) == 0)
    # small diamond motif between the stripes, every 14 px
    dm = (np.abs((XX % 14) - 8) + np.abs((YY % 14) - 7)) == 2
    vv = vv - 0.06 * dm
    buf[:, :] = ramp_q(vv, R["dwall"] if DAY else R["wall"], XX, YY, 0.5)


def ceiling():
    # crown moulding: a lit lip, a shadowed cove, and a deep shadow strip
    w = R["wood"]
    rect(0, 0, W - 1, 3, w[1])
    hline(0, W - 1, 4, w[3])
    hline(0, W - 1, 5, w[4])
    hline(0, W - 1, 6, w[2])
    rect(0, 7, W - 1, 8, w[1])
    for x in range(W):
        l = lamp_light(x, 5)
        if l > 0.18:
            px(x, 5, w[5])
        if l > 0.28 and x % 2 == 0:
            px(x, 4, w[4])
    # dither the shadow under the moulding into the wall
    for x in range(W):
        if (x % 2) == 0:
            px(x, 9, (R["dwall"] if DAY else R["wall"])[0 if not DAY else 2])


# ---------------------------------------------------------------- night view
STARS = []        # (x, y, tier) in drawing order, for the animation
WINDOWS = []      # (x, y, colour) lit city windows in drawing order
def sky():
    if DAY:
        return sky_day()
    k = R["sky"]
    ys, xs = np.nonzero((YY >= WIN_Y0) & (YY <= WIN_Y1) & (XX >= WIN_X0) & (XX <= WIN_X1))
    t = (ys - WIN_Y0) / float(HORIZON - WIN_Y0)
    v = 0.05 + 0.80 * np.clip(t, 0, 1) ** 1.9
    # city glow is stronger toward the left (Cairo) and low on the horizon
    v += 0.16 * np.clip(t - 0.55, 0, 1) * np.clip((360 - xs) / 150.0, 0, 1)
    # moon halo
    d = np.hypot(xs - MOON[0], ys - MOON[1])
    v += 0.28 * np.clip(1 - d / 26.0, 0, 1) ** 1.5
    buf[ys, xs] = ramp_q(v, k, xs, ys, 0.9)

    # stars (fixed seed, avoid the moon); brightness tiers
    rng = np.random.default_rng(1127)
    tw = ANIM.get("stars", {})            # star number -> 1 = dimmed this frame (twinkle)
    STARS.clear()
    for _ in range(85):
        x = int(rng.integers(WIN_X0 + 2, WIN_X1))
        y = int(rng.integers(WIN_Y0 + 2, HORIZON - 30))
        if math.hypot(x - MOON[0], y - MOON[1]) < 20:
            continue
        r = rng.random()
        i = len(STARS)
        STARS.append((x, y, 2 if r >= 0.9 else 1 if r >= 0.62 else 0))
        dim = tw.get(i, 0)
        if r < 0.62:
            px(x, y, (k[5] if y < 100 else k[6]) if not dim else k[4])
        elif r < 0.9:
            px(x, y, R["metal"][6] if not dim else k[5])
        else:
            px(x, y, R["light"][2] if dim < 2 else R["metal"][6])
            if not dim:                                     # twinkle: the cross arms fade out
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    px(x + dx, y + dy, k[5])
    moon()


SUN = (234, 88)    # day: where the moon hangs at night
CLOUDS = [(334, 41, ["......XXXX............",
                     "....XXXXXXXX..XXXX....",
                     "..XXXXXXXXXXXXXXXXXX..",
                     "XXXXXXXXXXXXXXXXXXXXXX",
                     "..XXXXXXXXXXXXXXXXX..."]),
          (256, 106, ["....XXX.........",
                      "..XXXXXXX.XXX...",
                      "XXXXXXXXXXXXXXXX",
                      ".XXXXXXXXXXXXX.."])]
BIRD = {"up":   ["X...X", ".X.X.", "..X.."],
        "glide": ["XX.XX", "..X.."]}


def sky_day():
    """Clear afternoon sky: light blue ramp to a hazy horizon, a soft sun,
    two small fair-weather clouds and (animation) a few distant birds."""
    k = R["dsky"]
    ys, xs = np.nonzero((YY >= WIN_Y0) & (YY <= WIN_Y1) & (XX >= WIN_X0) & (XX <= WIN_X1))
    t = (ys - WIN_Y0) / float(HORIZON - WIN_Y0)
    v = 0.04 + 0.86 * np.clip(t, 0, 1) ** 1.35
    d = np.hypot(xs - SUN[0], ys - SUN[1])
    v += 0.30 * np.clip(1 - d / 30.0, 0, 1) ** 1.5
    buf[ys, xs] = ramp_q(v, k, xs, ys, 0.9)
    STARS.clear()
    # sun: pale disc, one hard rim ring
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            dd = math.hypot(dx, dy)
            if dd <= 4.6:
                px(SUN[0] + dx, SUN[1] + dy, R["light"][2])
            elif dd <= 6.1:
                px(SUN[0] + dx, SUN[1] + dy, R["dcloud"][2])
    # clouds: flat-bottomed, sunlit tops, shaded undersides (3 tones, no blur)
    c = R["dcloud"]
    for (cx, cy, rows) in CLOUDS:
        hgt, wdt = len(rows), len(rows[0])
        for i in range(wdt):
            col = [j for j in range(hgt) if rows[j][i] == "X"]
            if not col:
                continue
            for j in col:
                tone = c[1]
                if j == col[0]:
                    tone = c[2]
                if j == col[-1] and len(col) > 1:
                    tone = c[0]
                px(cx + i, cy + j, tone)
    # birds (animation): only over open sky; later layers cover the rest
    for (bx, by, kind) in ANIM.get("birds", []):
        for j, row in enumerate(BIRD[kind]):
            for i, ch in enumerate(row):
                x, y = bx - 2 + i, by + j
                if ch == "X" and WIN_X0 <= x <= WIN_X1 and WIN_Y0 <= y <= HORIZON:
                    px(x, y, R["metal"][3])


def moon():
    """Waning gibbous (about 4 days after the 24 Nov 2026 full moon, ~85% lit,
    lit limb on the left as seen from Cairo)."""
    cx, cy, r = MOON[0], MOON[1], 7.5
    k = 0.70  # terminator ellipse: x > k*sqrt(r^2-y^2) is in shadow
    maria = {(-3, -3), (-2, -3), (-3, -2), (-2, -2), (-1, -2), (0, -1), (1, -1), (-4, 1), (-3, 1), (-3, 2)}
    craters = {(-1, 4)}
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            d = math.hypot(dx, dy)
            x, y = cx + dx, cy + dy
            if d > r + 0.4:
                continue
            edge = d > r - 0.6
            lim = k * math.sqrt(max(r * r - dy * dy, 0))
            if dx > lim + 0.5:
                c = R["sky"][3] if not edge else R["sky"][2]
            elif dx > lim - 0.6:
                c = R["paper"][1]
            elif (dx, dy) in maria:
                c = R["paper"][2]
            elif (dx, dy) in craters:
                c = R["paper"][1]
            elif edge:
                c = R["paper"][3] if dx < 0 else R["paper"][2]
            else:
                c = R["light"][2]
            px(x, y, c)


def pyramids():
    """Three pyramids of Giza on the desert horizon, seen from the city.
    Left faces catch the moon, right faces fall into shadow."""
    k, wl = R["sky"], R["wall"]
    lit, mid, dark, deep = k[6], k[5], wl[2], wl[1]
    if DAY:
        sd = R["dsand"]
        lit, mid, dark, deep = sd[3], sd[2], sd[1], sd[0]
        k = list(k); k[7] = sd[4]
    # (apex x, apex y, half base, name)
    pyr = [(327, 124, 11), (352, 107, 26), (384, 109, 27)]   # Menkaure, Khafre, Khufu
    for i, (ax, ay, hb) in enumerate(pyr):
        base = HORIZON + 2
        for y in range(ay, base + 1):
            f = (y - ay) / float(base - ay)
            half = hb * f
            xl, xr = ax - half, ax + half
            for x in range(int(math.floor(xl)), int(math.ceil(xr)) + 1):
                if x < xl - 0.5 or x > xr + 0.5:
                    continue
                left = x <= ax
                if left:
                    c = lit if (y - ay) % 4 else mid          # stone courses
                    if x < xl + 1.2:
                        c = mid                               # anti-aliased edge
                    # city glow warms the lower left face
                    if f > 0.72 and BAYER[y % 4, x % 4] > 0.1 and not DAY:
                        c = k[7]
                else:
                    c = dark if (y - ay) % 4 else deep
                    if x > xr - 1.2:
                        c = deep
                px(x, y, c)
        # ridge highlight
        for y in range(ay, ay + 5):
            px(ax, y, k[7])
    # Khafre still has its casing stones near the apex: lighter cap
    ax, ay = 352, 107
    for y in range(ay, ay + 7):
        f = (y - ay) / float(HORIZON + 2 - ay)
        half = 26 * f
        for x in range(int(ax - half), ax + 1):
            if DAY:
                px(x, y, R["dsand"][4] if (x + y) % 3 else R["dsand"][3])
            else:
                px(x, y, R["paper"][1] if (x + y) % 3 else R["paper"][0])
        for x in range(ax + 1, int(ax + half) + 1):
            px(x, y, R["dsand"][2] if DAY else k[5])
    px(ax, ay, R["dsand"][4] if DAY else R["paper"][2])


def city():
    """Giza / Cairo rooftops: dark blocks with lit windows, tanks, dishes,
    a minaret and the Cairo Tower lattice on the left."""
    k, wl, L = R["sky"], R["wall"], R["light"]
    if DAY:
        # daylight: far blocks pale (haze), near blocks sand-washed concrete,
        # windows are dark glass, a few catch the sky; no lights anywhere
        dc = R["dcity"]
        k = list(k); wl = list(wl)
        k[1], k[2], wl[0], wl[1], wl[2] = dc[3], dc[4], dc[2], dc[3], R["dsand"][3]
    rng = np.random.default_rng(310)
    WINDOWS.clear()
    # desert strip at the foot of the pyramids
    for x in range(WIN_X0, WIN_X1 + 1):
        for y in range(HORIZON + 1, HORIZON + 4):
            if DAY:
                px(x, y, R["dsand"][2] if (x + y) % 5 else R["dsand"][3])
            else:
                px(x, y, wl[1] if (x + y) % 5 else wl[2])
    # far road lights
    for x in range(WIN_X0, WIN_X1 + 1, 3) if not DAY else ():
        y = HORIZON + 4 + int(1.5 * math.sin(x * 0.05))
        px(x, y, L[0] if x % 6 else L[1])

    def block(x0, w, top, far):
        body = k[1] if far else wl[0]
        edge = k[2] if far else wl[1]
        for x in range(x0, x0 + w):
            for y in range(top, WIN_Y1 + 1):
                px(x, y, body)
        hline(x0, x0 + w - 1, top, edge)
        # rooftop clutter
        if w > 7 and rng.random() < 0.7:
            tx = x0 + int(rng.integers(1, w - 4))
            rect(tx, top - 3, tx + 2, top - 1, edge)        # water tank
            px(tx + 1, top - 4, edge)
        if w > 9 and rng.random() < 0.5:
            dx = x0 + int(rng.integers(1, w - 3))
            px(dx, top - 2, edge); px(dx + 1, top - 1, edge); px(dx + 2, top - 2, edge)
        # lit windows on a grid, some warm, some cool TV glow
        for y in range(top + 2, WIN_Y1, 3):
            for x in range(x0 + 1, x0 + w - 1, 2):
                r = rng.random()
                if r < (0.18 if far else 0.28):
                    c = L[1] if r < 0.12 else L[0]
                    if r < 0.035:
                        c = R["scr"][4]
                    j = len(WINDOWS)
                    WINDOWS.append((x, y, c))
                    fl = ANIM.get("city", {}).get(j)   # flicker: "dim" one step, "off" = dark window
                    if fl == "dim":
                        c = {L[1]: L[0], L[0]: R["red"][4], R["scr"][4]: R["scr"][3]}[c]
                    elif fl == "off":
                        c = body
                    if DAY:
                        c = R["dsky"][4] if r < 0.035 else (R["dcity"][1] if far else R["dcity"][0])
                    px(x, y, c)

    # far layer
    x = WIN_X0
    while x < WIN_X1:
        w = int(rng.integers(6, 14))
        block(x, w, HORIZON + int(rng.integers(-4, 6)), True)
        x += w
    # near layer, taller
    x = WIN_X0 - 3
    while x < WIN_X1:
        w = int(rng.integers(9, 20))
        block(x, w, HORIZON + int(rng.integers(6, 16)), False)
        x += w + int(rng.integers(0, 3))
    # Cairo Tower: slim lattice shaft with a lit lotus top
    tx = 296
    if DAY:
        dc = R["dcity"]
        k[2], wl[0], wl[1] = dc[2], dc[3], dc[1]
        L = [dc[2], dc[3], dc[3]]
    for y in range(95, HORIZON + 12):
        wdt = 1 if y < 109 else 2
        for x in range(tx - wdt, tx + wdt + 1):
            px(x, y, k[2] if (x + y) % 2 else wl[1])
    rect(tx - 3, 91, tx + 3, 95, wl[1])
    for x in range(tx - 3, tx + 4):
        px(x, 93, L[1] if x % 2 else L[0])
    px(tx, 87, wl[1]); px(tx, 88, wl[1]); px(tx, 89, wl[1]); px(tx, 90, wl[1])
    px(tx, 86, wl[1] if DAY else R["red"][4])                # aircraft light
    # minaret with balcony and crescent
    mx = 232
    for y in range(109, HORIZON + 14):
        for x in range(mx - 1, mx + 2):
            px(x, y, wl[0])
    hline(mx - 3, mx + 3, 121, wl[1]); hline(mx - 2, mx + 2, 122, wl[0])
    hline(mx - 2, mx + 2, 131, wl[1])
    px(mx, 108, wl[0]); px(mx, 107, wl[0])
    crescent = R["brass"][3] if DAY else L[1]
    px(mx, 105, crescent); px(mx + 1, 106, crescent)
    for y in (117, 127):
        px(mx, y, wl[0] if DAY else R["green"][6])                            # green minaret lamps


def glass_reflections():
    """Faint diagonal sheen on each pane (only over the sky)."""
    panes = [(WIN_X0, WIN_Y0, MULL_X - 2, TRAN_Y - 1), (MULL_X + 3, WIN_Y0, WIN_X1, TRAN_Y - 1),
             (WIN_X0, TRAN_Y + 3, MULL_X - 2, WIN_Y1), (MULL_X + 3, TRAN_Y + 3, WIN_X1, WIN_Y1)]
    k = R["dsky"] if DAY else R["sky"]
    up = {k[i]: k[min(i + 1, len(k) - 1)] for i in range(len(k))}
    for (x0, y0, x1, y1) in panes:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                s = (x - x0) + (y - y0)
                band = (8 <= s < 15) or (19 <= s < 21)
                if band and (x - x0) < 46:
                    c = get(x, y)
                    if c in up and (s < 13 or (x + y) % 2 == 0):
                        px(x, y, up[c])


def window_frame():
    w = R["wood"]
    WL = R["dwall"] if DAY else R["wall"]
    # reveal (the wall thickness) on the left, lit by the lamp
    for y in range(WIN_Y0 - 6, SILL_Y):
        for x in range(206, WIN_X0):
            v = 0.33 + 0.5 * lamp_light(x, y) + (x - 206) * 0.03
            px(x, y, ramp_q(v + (0.25 if DAY else 0), WL, x, y))
    vline(206, WIN_Y0 - 6, SILL_Y - 1, WL[1 if not DAY else 3])
    # top reveal shadow
    rect(206, WIN_Y0 - 6, WIN_X1, WIN_Y0 - 1, WL[1 if not DAY else 3])
    hline(206, WIN_X1, WIN_Y0 - 6, WL[0 if not DAY else 2])
    # frame: painted dark wood, 3 px with a lit inner bevel
    def bar_v(x0, y0, y1, wdt):
        for x in range(x0, x0 + wdt):
            for y in range(y0, y1 + 1):
                c = w[2]
                if x == x0:
                    c = w[3]
                if x == x0 + wdt - 1:
                    c = w[1]
                px(x, y, c)

    def bar_h(x0, x1, y0, hgt):
        for y in range(y0, y0 + hgt):
            for x in range(x0, x1 + 1):
                c = w[2]
                if y == y0:
                    c = w[3]
                if y == y0 + hgt - 1:
                    c = w[1]
                px(x, y, c)

    bar_h(WIN_X0, WIN_X1, WIN_Y0, 3)
    bar_v(WIN_X0, WIN_Y0, WIN_Y1, 3)
    bar_v(MULL_X - 2, WIN_Y0, WIN_Y1, 5)
    bar_h(WIN_X0, WIN_X1, TRAN_Y, 3)
    # leaf frames inner lines (casement leaves)
    for x0 in (WIN_X0 + 3, MULL_X + 3):
        vline(x0, TRAN_Y + 3, WIN_Y1, w[1])
    # moonlight catches the top of the transom and the mullion's left edge
    for x in range(WIN_X0 + 1, WIN_X1):
        if (x % 3):
            px(x, TRAN_Y, w[4])
    # handles (brass)
    for hx in (MULL_X - 4, MULL_X + 4):
        rect(hx, 118, hx, 124, R["brass"][2])
        px(hx, 118, R["brass"][4])
        px(hx, 121, R["brass"][3])


def sill():
    w = R["wood"]
    x0 = 200
    # top surface: moonlit from behind (cool rim at back), lamp warms the left
    for x in range(x0, W):
        for y in range(SILL_Y, SILL_Y + 5):
            v = 0.42 + 0.45 * lamp_light(x, y) + (0.12 if y == SILL_Y else 0) + (0.15 if DAY else 0)
            px(x, y, ramp_q(v, w[1:7], x, y))
        if DAY:
            px(x, SILL_Y, w[6] if x % 2 else w[5])            # sun on the back edge
        else:
            px(x, SILL_Y, R["sky"][5] if x % 2 else w[4])      # moon rim on the back edge
    # front lip
    for x in range(x0, W):
        px(x, SILL_Y + 5, w[5] if lamp_light(x, SILL_Y + 5) > 0.15 else w[4])
        for y in range(SILL_Y + 6, SILL_Y + 11):
            v = 0.25 + 0.35 * lamp_light(x, y) - (y - SILL_Y - 6) * 0.04
            px(x, y, ramp_q(v, w[1:6], x, y))
        px(x, SILL_Y + 11, w[1])
    # left end grain
    for y in range(SILL_Y, SILL_Y + 12):
        px(x0, y, w[2]); px(x0 + 1, y, w[3] if y < SILL_Y + 5 else w[2])
    # shadow under the sill
    for x in range(x0 + 1, W):
        sc = R["dwall"][2] if DAY else R["wall"][0]
        px(x, SILL_Y + 12, sc)
        if x % 2 == 0:
            px(x, SILL_Y + 13, sc)


def curtain():
    """Heavy red curtain on the right, gathered by a tie-back, with folds."""
    r = R["red"]
    top = 12
    for y in range(top, 470):
        # silhouette: full width at top, pinched at the tie-back (y~150), flare below
        if y < 150:
            left = 403 + int(12 * ((y - top) / 138.0) ** 2)
        elif y < 206:
            left = 415 - int(2 * math.sin((y - 150) / 56.0 * math.pi))
        else:
            t = min(1.0, (y - 206) / 70.0)
            left = 415 - int(round(19 * math.sin(t * math.pi / 2)))
        # animation: the free edge below the tie-back ripples by 1 px; the
        # folds stay anchored to the still's edge so the cloth doesn't shimmer
        edge = left + ANIM.get("curtain", {}).get(y, 0)
        for x in range(min(left, edge), W):
            if x < edge:
                continue
            u = (x - edge)
            # folds: cosine ridges whose phase drifts with y
            fold = math.cos((x - left) * (0.75 if y < 206 else 0.5) + (0.03 * y if y < 150 else 0.012 * (y - 150)))
            v = 0.40 + 0.28 * fold + 0.25 * lamp_light(x - 150, y) - 0.12 * max(0, (y - 300) / 170.0)
            if u == 0:
                v = 0.15
            elif u == 1:
                v += 0.25                                     # rim toward the room
            px(x, y, ramp_q(v, r, x, y, 0.5))
    # tie-back band (brass tassel cord)
    for y in range(146, 154):
        for x in range(412, W):
            px(x, y, R["brass"][2] if (x + y) % 3 else R["brass"][3])
    hline(412, W - 1, 146, R["brass"][4])
    hline(412, W - 1, 153, R["brass"][1])
    # hem shadow
    for y in range(462, 470):
        for x in range(390, W):
            if get(x, y) in r and (y > 465 or (x + y) % 2):
                px(x, y, r[0])
    # rod
    rect(196, 10, W - 1, 12, R["brass"][2])
    hline(196, W - 1, 10, R["brass"][4])
    hline(196, W - 1, 12, R["brass"][1])
    rect(193, 9, 196, 13, R["brass"][3]); px(193, 9, R["brass"][1])
    # rings
    for x in range(406, W, 6):
        px(x, 13, R["brass"][3]); px(x, 14, R["brass"][1])


# ---------------------------------------------------------------- floor
FLOOR_Y = 474
# one vanishing point for the whole room: eye level = the horizon seen in the window
VP = (284.0, 140.0)


def floor_uz(x, y):
    """Floor coordinates: u = x projected to the front edge along lines to the
    vanishing point, z = depth (bigger = farther)."""
    VX, VY = VP
    u = VX + (x - VX) * (H - VY) / max(1.0, (y - VY))
    z = 1000.0 / max(1.0, (y - VY))
    return u, z


PW = 30.0          # plank width at the front edge


def floor_light(x, y):
    """One light logic for the floor: the warm lamp light spilling over the
    desk's front edge onto the floor in front of it, falling off with
    distance, and darker corners (no direct light reaches them)."""
    if DAY:
        # day: even light from the window, a little darker at the near corners
        corner = max(0.0, (abs(x - 260) - 170) / 80.0) + max(0.0, (y - 525) / 45.0) * 0.5
        return 0.24 - 0.12 * min(1.2, corner)
    spill = math.exp(-((x - 190) / 125.0) ** 2 - ((y - 478) / 55.0) ** 2)
    corner = max(0.0, (abs(x - 211) - 140) / 70.0) + max(0.0, (y - 525) / 45.0) * 0.5
    return 0.55 * spill - 0.16 * min(1.2, corner)


def floor_color(x, y):
    """Walnut planks running into the room toward the vanishing point;
    staggered butt joints, per-plank tone, grain, lamp pool."""
    w = R["doak"] if DAY else R["wood"]
    u, z = floor_uz(x, y)
    u2, _ = floor_uz(x + 1, y)
    k = math.floor(u / PW)
    seam = math.floor(u2 / PW) != k
    zz = z * 5.8 + (k * 0.37) % 1.0
    _, z2 = floor_uz(x, y + 1)
    joint = math.floor(zz) != math.floor(z2 * 5.8 + (k * 0.37) % 1.0)
    tone = (hash01(k, int(zz), 5) - 0.5) * 0.12
    v = 0.30 + tone + floor_light(x, y)
    v += 0.035 * math.sin(z * 40 + k * 2.3 + 1.5 * math.sin(u * 0.3))
    v -= 0.22 * min(1.0, max(0, 1 - (y - FLOOR_Y) / 12.0))
    c = int(ramp_q(v, w[1:7], x, y, 0.2))
    if seam or joint:
        c = w[1] if v < 0.55 else w[2]
    return c


def floor():
    for y in range(FLOOR_Y, H):
        for x in range(W):
            px(x, y, floor_color(x, y))


def baseboard():
    w = R["wood"]
    for x in range(W):
        l = lamp_light(x, 460)
        hline(x, x, 465, w[3] if l < 0.2 else w[5])
        for y in range(466, FLOOR_Y):
            px(x, y, ramp_q(0.3 + 0.5 * l - (y - 466) * 0.02, w[1:6], x, y))
        px(x, FLOOR_Y - 1, w[0])


def moon_patch():
    """Cool moonlight from the window falling on the floor in the front-right,
    with the window bars as shadow lines."""
    k = R["sky"]
    for y in range(500, H):
        t = (y - 500) / 60.0
        x0 = int(250 + t * 40)
        x1 = int(415 + t * 30)
        for x in range(x0, min(W, x1)):
            u = (x - x0) / float(max(1, x1 - x0))
            if abs(u - 0.47) < 0.025 or abs(y - (520 + t * 4)) < 1:
                continue                                       # bar shadows
            if (x + y) % 2 == 0 or (x - x0) < 2 or x1 - x < 2:
                if (x - x0) < 2 or x1 - x < 2:
                    if (x + y) % 2:
                        continue
                c = get(x, y)
                # replace wood with a cooler lifted tone
                if c in R["wood"]:
                    i = R["wood"].index(c)
                    px(x, y, [R["wall"][3], R["wall"][4], R["wall"][4], R["wall"][5], R["wall"][5], R["wall"][6], R["wall"][6], R["wall"][7]][i])


def rug():
    """Kilim in perspective: border, field of stepped diamonds, back fringe.
    Coordinates live on the floor plane so the pattern foreshortens."""
    r, b, br = R["red"], R["blue"], R["brass"]
    U0, U1 = 60.0, 470.0
    ZB = 1000.0 / (492 - VP[1])              # back edge depth
    for y in range(492, H):
        for x in range(W):
            u, z = floor_uz(x, y)
            if not (U0 <= u <= U1):
                continue
            pu = (u - U0)                     # across, px at the front edge
            pz = (ZB - z) * 187.0             # into the rug, same scale
            border = pu < 14 or U1 - u < 14 or pz < 9
            edge = pu < 3 or U1 - u < 3 or pz < 2.5
            if edge:
                c = r[1]
            elif border:
                # running-dog band: alternating hooks
                t = int((pu + pz) / 6) % 2
                inner = 5 < min(pu, U1 - u, pz) < 10 if pz >= 9 or True else False
                c = br[2] if (inner and t) else r[2]
            else:
                cu = (pu - 14) % 46 - 23
                cz = (pz - 9) % 40 - 20
                # stepped diamond: quantise to 3-px steps for a woven look
                su, sz = (abs(cu) // 3) * 3 / 23.0, (abs(cz) // 3) * 3 / 20.0
                dd = su + sz
                c = r[2]
                if dd < 0.14:
                    c = br[2]
                elif dd < 0.30:
                    c = r[3]
                elif dd < 0.46:
                    c = b[1]
                elif dd < 0.54:
                    c = r[1]
                elif dd < 0.70:
                    c = r[3]
                elif 0.86 < dd < 0.95:
                    c = r[1]
                # small crosses between medallions
                if abs(abs(cu) - 23) < 2 and abs(abs(cz) - 20) < 2 and (abs(abs(cu) - 23) < 1 or abs(abs(cz) - 20) < 1):
                    c = R["paper"][0]
            # light: lamp from the upper left, darker toward the front right
            L = 0.12 + floor_light(x, y)
            if c in r:
                i = r.index(c)
                if L > 0.30 and i < len(r) - 2:
                    c = r[i + 1]
                elif L < 0.10 and i > 1:
                    c = r[i - 1]
            px(x, y, c)
    # fringe on the back edge
    for x in range(W):
        u, z = floor_uz(x, 491)
        if U0 + 2 <= u <= U1 - 2 and x % 2 == 0:
            px(x, 491, R["paper"][1]); px(x, 490, R["paper"][0])


