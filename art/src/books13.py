"""v13 skill books: tidy flat stacks of hardcovers on the bookshelf.

Rules (owner's v11 review):
- Real stacks: biggest book at the bottom, smaller ones on top; spines
  lined up on the left (0-2 px natural offsets) so the icons form one
  column; books touch; three standard thicknesses (19 / 17 / 15 px, by
  position from the bottom); length = name + 19 px, padded so that inside
  a stack every book is at least 5 px shorter than the one under it.
- Six deep, muted cover colours spread evenly (no two touching books share
  one).
- Every icon and name stamped in the same gold, with a 1 px pressed-in
  shadow; icons are one 8 x 8 style (bookicons.py).
- Detail: cream page block with fine lines at the right end, boards
  overhanging it by 1 px, a soft highlight along the spine's top edge,
  worn corners, a fine gold rule by the hinge, contact shadows.
- Fill per shelf: small objects (no text). v13 also had plain untitled books;
  v13b (PLAIN_BOOKS = False) has none.
Order and placement are chosen for looks only (not grouped by field).
"""
import math
import sys
from core import R, INK, px, get, hline, vline, rect, ramp_q, lamp_light
import objects as O
import tallfont
import bookicons

# Short names used on the spines (the full names stay in objects.SKILLS)
SHORT = {"scikit-learn": "sklearn", "PostgreSQL": "Postgres", "OpenAI API": "OpenAI"}

THICK = [19, 17, 15]          # bottom, middle, top
STEP = 5                      # minimum length step inside a stack
HEAD = 4                      # page block (3) + board overhang (1)
GAP = 4                       # between two stacks on a shelf

# Each shelf: (left stack, right stack), names bottom to top. A stack whose
# entry ends with None gets a plain (untitled) book on top.
LAYOUT = [
    (["Computer vision", "Transformers", "TensorFlow"], None),
    (["sklearn", "OpenAI", None], ["Matplotlib", "Streamlit", "FastAPI"]),
    (["AI agents", "OpenCV", "Plotly"], ["Three.js", "Ollama", None]),
    (["PyTorch", "Qdrant", None], ["ChromaDB", "pandas", "Redis"]),
    (["Prometheus", "LangGraph", "Postgres"], ["NumPy", "YOLO", "RAG"]),
    (["MediaPipe", "Grafana"], ["Power BI", "Docker", "React"]),
]

# Cover colours: (shadow, dark, mid, light, highlight) palette indices.
COVERS = {
    "oxblood": [R["red"][0], R["red"][1], R["red"][2], R["red"][3], R["red"][4]],
    "navy":    [R["sky"][0], R["blue"][0], R["blue"][1], R["blue"][2], R["blue"][3]],
    "forest":  [R["green"][0], R["green"][1], R["green"][2], R["green"][3], R["green"][4]],
    "ochre":   [R["wood"][1], R["ochre"][0], R["ochre"][1], R["ochre"][2], R["ochre"][3]],
    "slate":   [R["wall"][1], R["slate"][0], R["slate"][1], R["slate"][2], R["slate"][3]],
    "leather": [R["wood"][0], R["wood"][1], R["wood"][2], R["wood"][3], R["wood"][4]],
}
CNAMES = list(COVERS)
N, X, F, C, S, L = "navy", "oxblood", "forest", "ochre", "slate", "leather"
# Covers per stack, bottom to top (same shape as LAYOUT). Chosen by hand so
# each colour is used 4-6 times, touching books always differ, and the
# same colour never repeats in the same place on the next shelf.
COVER_PLAN = [
    ([N, X, C], None),
    ([F, L, S], [C, N, X]),
    ([X, C, N], [S, F, L]),
    ([S, X, C], [F, L, N]),
    ([C, N, L], [X, S, F]),
    ([L, F], [N, X, C]),
]
UPRIGHTS = [(6, 56, S), (7, 61, X), (5, 52, C), (6, 58, F)]
# v13b: the owner wants no unlabelled books at all. False = the plain
# uprights and the plain books on top of stacks are not drawn (their places
# get small objects from decor13.py); True = v13 as first shown.
PLAIN_BOOKS = False
GOLD, GOLD_LIT, GOLD_DIM = R["brass"][4], R["brass"][5], R["brass"][3]
PAGE = R["paper"]


def warm(x, y):
    """Lamp from the right: warmer and lighter toward the right."""
    return min(0.16, 0.8 * float(lamp_light(x, y))) + 0.10 * (x - O.INNER_X0) / float(O.INNER_X1 - O.INNER_X0)


def nat_len(name):
    return tallfont.text_width(name) + 19


def stack_lengths(stack):
    """Lengths bottom to top; a plain top book is STEP shorter than the one under it."""
    L = [nat_len(n) if n else 0 for n in stack]
    if stack[-1] is None:
        L[-1] = max(30, L[-2] - STEP - 2)
    for i in range(len(L) - 2, -1, -1):
        L[i] = max(L[i], L[i + 1] + STEP)
    for i in range(len(L) - 1):
        assert L[i] >= L[i + 1] + STEP
    return L


def darken_bg(x, y, n=1):
    px(x, y, O.darken(get(x, y), n))


# ---------------------------------------------------------------- one book
def flat_book(x0, ybot, L, th, name, cover, seed):
    s = COVERS[cover]
    y0 = ybot - th + 1
    x1 = x0 + L - 1                # last column (board overhang)
    xs = x1 - HEAD + 1             # first page-block column
    bt = 2 if th >= 17 else 1
    # spine
    for y in range(y0, ybot + 1):
        r = y - y0
        t = r / float(th - 1)
        for x in range(x0, xs):
            v = 0.60 - 0.42 * t + (warm(x, y) if r < 2 else 0.6 * warm(x, y))
            if r == 0:
                v += 0.30          # soft highlight along the spine's top edge
            elif r == 1:
                v += 0.12
            if r == th - 1:
                v -= 0.25
            if x == x0:
                v -= 0.22          # rounded left end
            if x >= xs - 2:
                v -= 0.10 if x == xs - 2 else 0.22   # hinge groove before the boards
            c = ramp_q(v, s, x, y, 0.22)
            px(x, y, int(c))
    # head: cover boards top and bottom, cream page block between
    for x in range(xs, x1 + 1):
        lit = warm(x, y0) > 0.11
        px(x, y0, s[4] if lit else s[3])
        if bt == 2:
            px(x, y0 + 1, s[2])
        px(x, ybot, s[1])
        if bt == 2:
            px(x, ybot - 1, s[2])
    for y in range(y0 + bt, ybot - bt + 1):
        for x in range(xs, x1):
            r = y - y0 - bt
            if x == xs:
                c = PAGE[1]                     # pages meet the spine in shade
            elif r == 0:
                c = PAGE[1] if bt == 2 else PAGE[2]   # under the top board
            elif y == ybot - bt:
                c = PAGE[1]
            else:
                c = PAGE[3] if r % 2 == 1 else PAGE[2]   # fine page lines
            px(x, y, c)
        darken_bg(x1, y, 2)                     # the boards overhang the pages
    # worn corners
    px(x0, ybot, s[0])
    px(x0, y0, s[2])
    if O.hash01(seed, 2, 14) > 0.45:
        px(x1, y0, s[4])
    if O.hash01(seed, 3, 14) > 0.5:
        px(x1, ybot, s[2])
    if O.hash01(seed, 4, 14) > 0.5:
        px(x0 + 1, ybot, s[2])
    if not name:
        return
    # stamped icon + name, same gold everywhere
    caps_top = y0 + (th - 9) // 2
    base = caps_top + 7
    pix = []
    for rr, row in enumerate(bookicons.icon(name)):
        for cc, ch in enumerate(row):
            if ch == "#":
                pix.append((x0 + 2 + cc, caps_top + rr))
    pix += tallfont.text_pixels(name, x0 + 12, base)
    pset = set(pix)
    for (x, y) in pix:
        if (x, y + 1) not in pset and y + 1 <= ybot - 1:
            px(x, y + 1, s[0])                  # pressed-in shadow
    for (x, y) in pix:
        c = GOLD
        if (x, y - 1) not in pset and warm(x, y) > 0.12:
            c = GOLD_LIT                        # foil catches the lamp
        px(x, y, c)


# ---------------------------------------------------------------- one stack
def draw_stack(x_left, yb, stack, covers, seed):
    L = stack_lengths(stack)
    n = len(stack)
    ths = THICK[:n] if n <= 3 else THICK + [15] * (n - 3)
    offs = [0] + [int(O.hash01(seed, j, 31) * 3) for j in range(1, n)]   # 0-2 px natural offsets
    # shadows first: on the board under the stack and on the back panel left of each book
    ybot = yb
    if not PLAIN_BOOKS:
        n = len([s_ for s_ in stack if s_])        # plain books only ever sit on top
    for j in range(n):
        x0 = x_left + offs[j]
        y0 = ybot - ths[j] + 1
        for y in range(y0 + 2, ybot + 1):
            for x in (x0 - 1, x0 - 2):
                if x >= O.INNER_X0:
                    darken_bg(x, y, 1)
        ybot = y0 - 1
    for x in range(max(O.INNER_X0, x_left - 2), x_left + L[0] + 1):
        darken_bg(x, yb + 1, 1)
    # books, bottom to top
    ybot = yb
    spans = []
    for j in range(n):
        x0 = x_left + offs[j]
        flat_book(x0, ybot, L[j], ths[j], stack[j], covers[j], seed * 7 + j)
        if spans:
            pa, pb, py = spans[-1]
            for x in range(x0, x0 + L[j]):      # contact: the book above darkens the top edge below
                if pa <= x <= pb:
                    px(x, py, O.darken(get(x, py), 1))
        spans.append((x0, x0 + L[j] - 1, ybot - ths[j] + 1))
        ybot -= ths[j]
    a, b, ytop = spans[-1]
    return spans, ytop - 1


# ---------------------------------------------------------------- fill
def upright(x0, ybot, wd, ht, cover, lean=0):
    """Plain upright book, no title: rounded spine, gold bands."""
    s = COVERS[cover]
    y0 = ybot - ht + 1
    for y in range(y0, ybot + 1):
        sh = int(round(lean * (ybot - y) / max(1, ht - 1)))
        for x in range(x0 - sh, x0 - sh + wd):
            u = (x - (x0 - sh)) / max(1, wd - 1)
            v = 0.25 + 0.5 * math.sin(min(1.0, u * 1.1) * math.pi * 0.85) + warm(x, y)
            if u == 0:
                v -= 0.2
            c = int(ramp_q(v, s[:4], x, y, 0.25))
            if y in (y0 + 4, ybot - 5):
                c = GOLD_DIM
            if y == y0:
                c = s[3]
            px(x, y, c)
        if x0 - sh - 1 >= O.INNER_X0:
            darken_bg(x0 - sh - 1, y, 1)
    px(x0 - int(round(lean)), y0, get(x0 - int(round(lean)) - 1, y0))


def bookend(x, ybot):
    """Brass bookend holding the uprights from the right; its foot runs under them."""
    b = R["brass"]
    rect(x, ybot - 16, x + 2, ybot, b[2])
    vline(x + 2, ybot - 16, ybot, b[3] if warm(x, ybot) < 0.15 else b[4])
    hline(x, x + 2, ybot - 16, b[4])
    vline(x, ybot - 16, ybot, b[1])
    hline(x - 5, x + 2, ybot, b[1])


def _fits(a, b, width):
    wa = stack_lengths(a)[0] if a else 0
    wb = stack_lengths(b)[0] if b else 0
    return wa + wb + (GAP if a and b else 0) <= width


def plan(skills, width):
    """The hand-made LAYOUT for the skills that are in the list. A skill that
    disappears leaves its stack; an approved skill that LAYOUT does not place
    takes a place freed that way, if its name fits there (the other places are
    for the small objects). Returns (layout, covers, skills left out)."""
    want = [SHORT.get(s, s) for s in skills]
    layout, covers = [], []
    for (A, B), (ca, cb) in zip(LAYOUT, COVER_PLAN):
        row, crow = [], []
        for st, cv in ((A, ca), (B, cb)):
            keep = [(n, c) for n, c in zip(st or [], cv or []) if n in want]
            row.append([n for n, _ in keep] + ([None] if keep and st[-1] is None else []))
            crow.append([c for _, c in keep] + ([cv[-1]] if keep and st[-1] is None else []))
        layout.append(row)
        covers.append(crow)
    placed = {n for row in layout for st in row for n in st if n}
    left = []
    for name in [n for n in want if n not in placed]:
        spots = [(len([x for x in layout[r][k] if x]), r, k) for r in range(len(layout)) for k in (0, 1)]
        for count, r, k in sorted(spots):
            if count >= sum(1 for x in (LAYOUT[r][k] or []) if x):
                continue
            st = [x for x in layout[r][k] if x] + [name]
            if _fits(st, layout[r][1 - k], width):
                cv = covers[r][k][:count]
                used = set(cv[-1:])
                cv.append(next(c for c in CNAMES[(r + k + count) % len(CNAMES):] + CNAMES if c not in used))
                layout[r][k], covers[r][k] = st, cv
                break
        else:
            left.append(name)
    for r in range(len(layout)):                 # a lone stack stands on the left
        if not layout[r][0] and layout[r][1]:
            layout[r].reverse()
            covers[r].reverse()
    return layout, covers, left


def shelf_books():
    rows = O.shelf_rows()
    lo_x, hi_x = O.INNER_X0 + 1, O.INNER_X1 - 1
    layout, covers, left = plan(O.SKILLS, hi_x - lo_x + 1)
    if left:
        print("warning: no room on the shelf for:", ", ".join(left), file=sys.stderr)
    count = {}
    for row in covers:
        for st in row:
            for c in st or []:
                count[c] = count.get(c, 0) + 1
    for r, ((ya, yb), (A, B), (ca, cb)) in enumerate(zip(rows, layout, covers)):
        if not A:
            continue
        la = stack_lengths(A)[0]
        lb = stack_lengths(B)[0] if B else 0
        width = hi_x - lo_x + 1
        assert la + lb + (GAP if B else 0) <= width, f"shelf {r} too wide by {la + lb + GAP - width}"
        sa, ta = draw_stack(lo_x, yb, A, ca, r * 2 + 1)
        if B:
            xb = hi_x - lb + 1
            sb, tb = draw_stack(xb, yb, B, cb, r * 2 + 2)
        else:
            sb, tb = sa, ta
        # ---- decoration (no text)
        import decor13 as D
        if r == 0:
            if PLAIN_BOOKS:
                x = lo_x + la + 3
                for (wd, hh, c) in UPRIGHTS:
                    upright(x, yb, wd, hh, c); x += wd
                assert x + 2 <= hi_x + 1, x
                bookend(x, yb)
            else:
                D.mini_photo(lo_x + la + 3, yb)
                D.globe(hi_x - 9, yb)
            a, b_, _ = sa[-1]
            O.hourglass(b_ - 12, ta)
        elif r == 1:
            a, b_, _ = sb[-1]
            O.succulent((a + b_) // 2 + 4, tb)
            if not PLAIN_BOOKS:
                a, b_, _ = sa[-1]
                D.clock(a + 14, ta)
        elif r == 2:
            a, b_, _ = sa[-1]
            O.candle(b_ - 8, ta)
            if not PLAIN_BOOKS:
                a, b_, _ = sb[-1]
                D.cat_figurine(a + 22, tb)
        elif r == 3:
            a, b_, _ = sb[-1]
            O.box_stack(b_ - 16, tb)
            if not PLAIN_BOOKS:
                a, b_, _ = sa[-1]
                D.index_cards(a + 4, ta)
                D.desk_bell(a + 30, ta)
        elif r == 4 and not PLAIN_BOOKS:
            a, b_, _ = sa[-1]
            D.reading_glasses(a + 26, ta)
        elif r == 5:
            a, b_, _ = sa[-1]
            O.jar((a + b_) // 2 + 6, ta)
    return count
