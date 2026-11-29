"""v13b shelf decoration: small objects that replace every unlabelled book.

Each function takes the row the object stands on (ybot = its lowest row;
the row below is the book or board it rests on), draws in the existing
palette with the lamp on the right (lit right edges, shaded left), and
lays a contact shadow on that surface plus a soft shadow on the back
panel to its left."""
import math
from core import R, px, get, hline, vline, rect, lamp_light
import objects as O

B, P, W = R["brass"], R["paper"], R["wood"]


def _dk(x, y, n=1):
    px(x, y, O.darken(get(x, y), n))


def contact(x0, x1, ybot, back=True, ht=6):
    """Shadow on the surface under the object, and on the back panel left of it."""
    for x in range(x0 - 1, x1 + 1):
        _dk(x, ybot + 1, 1)
    if back:
        for y in range(ybot - ht, ybot + 1):
            if x0 - 1 >= O.INNER_X0:
                _dk(x0 - 1, y, 1)


def globe(cx, ybot):
    """Desk globe: wooden foot, brass stem and meridian ring, blue sea, green land."""
    contact(cx - 5, cx + 5, ybot, ht=20)
    # foot and stem
    hline(cx - 5, cx + 5, ybot, W[2]); hline(cx - 4, cx + 4, ybot - 1, W[4]); px(cx + 4, ybot - 1, W[5])
    px(cx - 4, ybot - 1, W[3])
    vline(cx, ybot - 6, ybot - 2, B[2]); vline(cx + 1, ybot - 6, ybot - 2, B[3])
    # sphere, radius 8, centre above the stem
    r = 8
    gy = ybot - 7 - r
    land = set()
    for (ax, ay, rx, ry) in ((-3, -3, 3, 2), (-1, 1, 1, 3), (3, -4, 2, 1), (4, -1, 1, 1), (3, 3, 2, 2), (-5, 2, 1, 1)):
        for dy in range(-ry, ry + 1):
            for dx in range(-rx, rx + 1):
                if (dx / (rx + 0.5)) ** 2 + (dy / (ry + 0.5)) ** 2 <= 1:
                    land.add((ax + dx, ay + dy))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r + 2:
                continue
            l = (dx * 0.55 - dy * 0.45) / r          # lit from the upper right
            if (dx, dy) in land:
                ramp = [R["green"][1], R["green"][2], R["green"][3], R["green"][4]]
            else:
                ramp = [R["blue"][0], R["blue"][1], R["blue"][2], R["blue"][3]]
            i = int(round(1.5 + 1.6 * l))
            px(cx + dx, gy + dy, ramp[max(0, min(3, i))])
    px(cx + 4, gy - 4, R["blue"][4]); px(cx + 3, gy - 5, R["blue"][4])   # glint
    # brass meridian half ring on the right, pins top and bottom
    for a in range(-90, 91, 4):
        t = math.radians(a)
        px(cx + int(round((r + 1.4) * math.cos(t))), gy + int(round((r + 1.4) * math.sin(t))), B[3])
    px(cx, gy - r - 1, B[4]); px(cx, gy + r + 1, B[2])


def mini_photo(x, ybot):
    """Framed mini photo (portrait) on a little easel back: wood frame, a moonlit landscape."""
    w, h = 11, 22
    contact(x, x + w - 1, ybot, ht=h)
    y0 = ybot - h + 1
    rect(x, y0, x + w - 1, ybot, W[3])
    vline(x + w - 1, y0, ybot, W[5]); hline(x, x + w - 1, y0, W[5]); vline(x, y0, ybot, W[2])
    hline(x, x + w - 1, ybot, W[2])
    # picture
    for y in range(y0 + 2, ybot - 1):
        for xx in range(x + 2, x + w - 2):
            t = (y - y0 - 2) / float(h - 4)
            c = R["sky"][3] if t < 0.35 else R["sky"][5] if t < 0.6 else R["green"][2]
            px(xx, y, c)
    px(x + w - 4, y0 + 3, R["light"][2])               # moon
    px(x + 3, ybot - 4, R["green"][3]); px(x + 4, ybot - 5, R["green"][3])   # a hill
    px(x + 5, ybot - 4, R["green"][3])


def clock(cx, ybot):
    """Little round brass alarm clock on two feet, cream face, two hands."""
    contact(cx - 4, cx + 4, ybot, ht=10)
    px(cx - 3, ybot, B[1]); px(cx + 3, ybot, B[2])     # feet
    r = 5
    cy = ybot - 1 - r
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = dx * dx + dy * dy
            if d > r * r + 1:
                continue
            if d >= (r - 1) * (r - 1) + 1:
                l = dx * 0.6 - dy * 0.4
                px(cx + dx, cy + dy, B[4] if l > 1.5 else B[3] if l > -1.5 else B[2])
            else:
                px(cx + dx, cy + dy, P[3] if dx + dy > -2 else P[2])
    vline(cx, cy - 3, cy, R["wood"][1]); hline(cx, cx + 2, cy, R["wood"][1])     # 12:15 ish
    px(cx, cy, R["red"][3])
    # bells on top
    px(cx - 3, cy - r - 1, B[3]); px(cx - 2, cy - r - 1, B[3]); px(cx + 2, cy - r - 1, B[4]); px(cx + 3, cy - r - 1, B[4])
    px(cx, cy - r - 1, B[2])


def cat_figurine(cx, ybot):
    """Small sitting cat in cream glazed ceramic, lit from the right."""
    rows = [".#...#..",
            ".##.##..",
            ".#####..",
            ".#.#.#..",
            ".#####..",
            "..###...",
            ".#####..",
            "#######.",
            "#######.",
            "#######.",
            "#######.",
            ".######."]
    h = len(rows)
    contact(cx - 4, cx + 3, ybot, ht=h)
    y0 = ybot - h + 1
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "#":
                continue
            x, y = cx - 4 + i, y0 + j
            u = i / 6.0
            c = P[3] if u > 0.6 else P[2] if u > 0.2 else P[1]
            px(x, y, c)
    px(cx - 2, y0 + 3, R["wood"][1]); px(cx, y0 + 3, R["wood"][1])      # eyes
    px(cx - 1, y0 + 4, R["red"][3])                                       # nose
    # tail curling round the front paws
    for (dx, dy) in ((3, -1), (3, -2), (2, 0), (1, 0), (0, 0)):
        px(cx + dx, ybot + dy, P[1])
    px(cx + 3, ybot - 3, P[2])


def index_cards(x, ybot):
    """A neat stack of index cards tied with red string and a small bow."""
    w, h = 15, 7
    contact(x, x + w - 1, ybot, ht=h)
    y0 = ybot - h + 1
    for y in range(y0, ybot + 1):
        k = (y - y0)
        for xx in range(x, x + w):
            c = P[3] if xx > x + w - 5 else P[2]
            if k % 2 == 1:
                c = P[1] if xx < x + 3 else P[2]    # card edges seen from the front
            if xx == x:
                c = P[1]
            px(xx, y, c)
    hline(x, x + w - 1, y0, P[3])
    for y in range(y0, ybot + 1):                 # string round the stack
        px(x + 9, y, R["red"][3])
    for (dx, dy, c) in ((-2, -1, 2), (-1, -2, 3), (0, -1, 3), (1, -2, 4), (2, -1, 4), (-1, 0, 3), (1, 0, 4)):
        px(x + 9 + dx, y0 + dy, R["red"][c])


def desk_bell(cx, ybot):
    """Brass desk bell: dark base, domed bell, push button."""
    contact(cx - 4, cx + 4, ybot, ht=7)
    hline(cx - 4, cx + 4, ybot, W[1]); hline(cx - 4, cx + 4, ybot - 1, W[3]); px(cx + 4, ybot - 1, W[4])
    dome = [(-3, 3), (-3, 3), (-2, 2), (-1, 1)]
    for k, (a, b) in enumerate(dome):
        y = ybot - 2 - k
        for dx in range(a, b + 1):
            u = (dx - a) / max(1.0, b - a)
            px(cx + dx, y, B[4] if u > 0.66 else B[3] if u > 0.3 else B[2])
    px(cx + 2, ybot - 3, B[5])
    vline(cx, ybot - 7, ybot - 6, B[2]); px(cx, ybot - 8, B[4]); px(cx - 1, ybot - 8, B[3]); px(cx + 1, ybot - 8, B[4])


def reading_glasses(x, ybot):
    """Folded reading glasses lying on a book: two round lenses, brass wire."""
    contact(x, x + 11, ybot, back=False)
    for ox in (0, 6):
        for (dx, dy) in ((1, 0), (2, 0), (3, 0), (0, -1), (4, -1), (1, -2), (2, -2), (3, -2)):
            px(x + ox + dx, ybot + dy, B[3] if dx >= 2 else B[2])
        px(x + ox + 2, ybot - 1, R["metal"][5]); px(x + ox + 3, ybot - 1, R["blue"][5] if ox else R["metal"][4])
    px(x + 5, ybot - 2, B[3])                     # bridge
