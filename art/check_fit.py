"""Check that every quote and long values fit the picture.

    python art/check_fit.py"""
import datetime as dt
import json
import sys
from pathlib import Path

ART = Path(__file__).resolve().parent
sys.path[:0] = [str(ART / "src"), str(ART)]
import collect
import quotefit
import statfit

bad = 0
quotes = [l.split("|") for l in (ART / "quotes.txt").read_text(encoding="utf-8").splitlines()
          if l.strip() and not l.startswith("#")]
for q in quotes:
    try:
        lay = quotefit.layout(q[0].strip(), q[1].strip(), 36)
        xs = [x for x, y in lay["text"] + lay["author"]]
        ys = [y for x, y in lay["text"] + lay["author"]]
        assert -26 <= min(xs) and max(xs) <= 27 and 36 + 14 <= min(ys) and max(ys) <= 150 - 7, \
            "outside the paper: x %d..%d y %d..%d" % (min(xs), max(xs), min(ys), max(ys))
    except (ValueError, AssertionError, KeyError) as e:
        bad += 1
        print("BAD", q[0].strip(), "|", q[1].strip(), "|", e)
print(len(quotes), "quotes,", bad, "do not fit; dates cycle every", len(quotes), "days")
assert collect.quote_of(dt.date(2026, 11, 29)) == collect.quote_of(dt.date(2026, 11, 29))
for v in (845, 9999, 12345, 99999, 123456, 179463, 999499, 1200000, 12345678):
    print(v, "-> 'lines of code' %s, 'contributions' %s" % (statfit.fit(v, 38), statfit.fit(v, 37)))
import books13
import objects

width = objects.INNER_X1 - objects.INNER_X0 - 1
full = [r["name"] for r in json.loads((ART / "skills.json").read_text())["keep"]]
layout, _, left = books13.plan(full, width)
same = [[[n for n in st or [] if n] for st in row] for row in books13.LAYOUT]
assert not left and [[[n for n in st if n] for st in row] for row in layout] == same, "the full list moved books"
swapped = [n for n in full if n != "TensorFlow"] + ["Kubernetes"]
assert not books13.plan(swapped, width)[2], "a freed place was not reused"
assert books13.plan(full + ["Kubernetes"], width)[2] == ["Kubernetes"], "a 30th book must be left out"
print("shelf: all %d books placed; freed place reused; extra book left out" % len(full))
sys.exit(1 if bad else 0)
