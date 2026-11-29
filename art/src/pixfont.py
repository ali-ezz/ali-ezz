"""Galmuri7 BDF loader (font: art/font/Galmuri7.bdf, OFL 1.1)."""
from pathlib import Path

FONT_PATH = Path(__file__).resolve().parents[1] / "font" / "Galmuri7.bdf"


def load_bdf(path=FONT_PATH):
    glyphs, cur, bitmap = {}, None, None
    for line in Path(path).read_text(encoding="latin-1").splitlines():
        if line.startswith("ENCODING"):
            enc = int(line.split()[1])
            cur = {"enc": enc} if 32 <= enc < 127 or enc in (0x2014, 0x2019, 0x201C, 0x201D) else None
        elif cur is None:
            continue
        elif line.startswith("DWIDTH"):
            cur["dw"] = int(line.split()[1])
        elif line.startswith("BBX"):
            cur["w"], cur["h"], cur["xo"], cur["yo"] = map(int, line.split()[1:])
        elif line == "BITMAP":
            bitmap = []
        elif line == "ENDCHAR":
            nbits = len(bitmap[0]) * 4 if bitmap else 8
            cur["rows"] = [[(int(r, 16) >> (nbits - 1 - c)) & 1 for c in range(cur["w"])] for r in bitmap]
            glyphs[chr(cur["enc"])] = cur
            cur, bitmap = None, None
        elif bitmap is not None:
            bitmap.append(line.strip())
    return glyphs


FONT = load_bdf()


def text_width(s, spacing=0):
    return sum(FONT[ch]["dw"] + spacing for ch in s) - 1 - spacing


def text_pixels(s, x=0, base=0, spacing=0):
    """(x, y) pixels of s, left edge x, baseline row `base` (row of the bottom of capitals)."""
    out, pen = [], x
    for ch in s:
        g = FONT[ch]
        top = base - (g["yo"] + g["h"] - 1)
        for r, row in enumerate(g["rows"]):
            for c, on in enumerate(row):
                if on:
                    out.append((pen + g["xo"] + c, top + r))
        pen += g["dw"] + spacing
    return out
