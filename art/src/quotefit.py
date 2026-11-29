"""Set the daily quote in the framed print.

The hand-drawn display letters (bigfont) only cover the first approved
quote, so that one is set exactly as approved. Every other quote uses the
book font (tallfont), thickened to 2 px stems when it still fits."""
import bigfont
import pixfont
import tallfont

APPROVED = {"Well begun is half done.": ["Well", "begun", "is half", "done."]}
ROOM = 53                 # px of paper available to a line
TYPO = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"'}


def _greedy(words, width_of, room):
    lines = []
    for w in words:
        if width_of(w) > room:
            return None
        if lines and width_of(lines[-1] + " " + w) <= room:
            lines[-1] += " " + w
        else:
            lines.append(w)
    return lines


def _wrap(words, width_of):
    """As few lines as possible, then as even as possible."""
    lines = _greedy(words, width_of, ROOM)
    for room in range(ROOM - 1, 0, -1):
        tighter = lines and _greedy(words, width_of, room)
        if not tighter or len(tighter) > len(lines):
            break
        lines = tighter
    return lines


def tallfont_bold(s):
    """(width, pixels at x=0, base=0) with every stem doubled to the right."""
    pix, pen = set(), 0
    for ch in s:
        g = tallfont.TALL[ch]
        glyph = tallfont.text_pixels(ch, pen, 0)
        pix.update(glyph)
        pix.update((x + 1, y) for (x, y) in glyph)
        pen += g["dw"] + (1 if ch != " " else 0)
    return pen - 1, pix


def _plain(s):
    return tallfont.text_width(s), set(tallfont.text_pixels(s, 0, 0))


def _author_lines(author):
    lines = _wrap(author.split(), pixfont.text_width)
    if lines is None or len(lines) > 2:
        raise ValueError("author does not fit the frame: %r" % author)
    return lines


def layout(text, author, y0):
    """{"text": pixels, "author": pixels, "rule_y": row}; x is relative to the
    centre of the frame."""
    for k, v in TYPO.items():
        text, author = text.replace(k, v), author.replace(k, v)
    names = _author_lines(author)
    out, aut = [], []
    if text in APPROVED:
        y = y0 + 17
        for ln in APPROVED[text]:
            tw = bigfont.quote_width(ln)
            out += bigfont.quote_pixels(ln, -(tw // 2), y)
            y += 15
        rule = y - 1
    else:
        free = 84 - 12 * (len(names) - 1)      # rows for the quote above the rule
        for style, pitch in ((tallfont_bold, 13), (_plain, 12), (_plain, 11)):
            lines = _wrap(text.split(), lambda s: style(s)[0])
            if lines and (len(lines) - 1) * pitch + 11 <= free:
                break
        else:
            raise ValueError("quote does not fit the frame: %r" % text)
        used = (len(lines) - 1) * pitch + 11
        block = used + 9 + 12 * len(names)       # quote, rule, author
        top = y0 + 17 + max(0, (96 - block) // 2)
        for i, ln in enumerate(lines):
            w, pix = style(ln)
            base = top + 8 + i * pitch
            out += [(x - w // 2, y + base) for (x, y) in sorted(pix)]
        rule = top + used + 2
    y = rule + 12
    for ln in names:
        aut += pixfont.text_pixels(ln, -(pixfont.text_width(ln) // 2), y)
        y += 11
    return {"text": out, "author": aut, "rule_y": rule}

