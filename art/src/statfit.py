"""Fit a laptop number into the room left of its label: with a comma, then
without, then short (12.3k, 182k, 1.2M)."""
import bigfont


def forms(v, loc=False):
    if v >= 999_500:
        short = ["%.1fM" % (v / 1e6), "%dM" % round(v / 1e6)]
    elif v >= 1000:
        short = ["%dk" % round(v / 1e3)]
        if v < 99_950:
            short.insert(0, "%.1fk" % (v / 1e3))
    else:
        short = []
    return ["{:,}".format(v), str(v)] + short


def fit(v, room, loc=False):
    for s in forms(int(v), loc):
        if bigfont.digit_width(s) <= room:
            return s
    raise ValueError("number %r does not fit the laptop screen (%d px)" % (v, room))
