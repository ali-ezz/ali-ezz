"""Draw the two GIFs from art/data.json.

    python art/build.py [--out DIR]      -> study-room-night.gif, study-room-day.gif

Night and day are drawn in separate processes: the palette is chosen when the
generator is first imported (STUDY_DAY)."""
import argparse
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

ART = Path(__file__).resolve().parent
sys.path.insert(0, str(ART / "src"))
MAX_BYTES = 5_000_000


def _pool(init=None, args=()):
    return Pool(os.cpu_count() or 4, initializer=init, initargs=args)


def night(tmp):
    import numpy as np
    import anim
    import anim_full
    still = anim_full.frame(None)
    anim_full.pick(still)
    with _pool(anim_full._init, (anim.TWINKLE, anim.FLICKER)) as pool:
        frames = pool.map(anim_full.frame, range(anim_full.N))
    np.save(tmp / "night.npy", np.array(frames))


def day(tmp, out):
    import numpy as np
    import core
    import anim_day
    assert core.DAY
    with _pool() as pool:
        frames = pool.map(anim_day.frame, range(anim_day.N))
    anim_day.write_gif(frames, out / "study-room-day.gif", core.PAL_RGB)
    # the night palette is the first part of the day palette (same indices)
    anim_day.write_gif(list(np.load(tmp / "night.npy")), out / "study-room-night.gif", core.PAL_RGB)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ART / "out"))
    ap.add_argument("--part", choices=["night", "day"])
    ap.add_argument("--tmp")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if a.part == "night":
        return night(Path(a.tmp))
    if a.part == "day":
        return day(Path(a.tmp), out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for part in ("night", "day"):
            env = dict(os.environ, STUDY_DAY="1" if part == "day" else "0")
            subprocess.run([sys.executable, __file__, "--part", part, "--tmp", tmp, "--out", str(out)],
                           env=env, check=True)
    for name in ("study-room-night.gif", "study-room-day.gif"):
        size = (out / name).stat().st_size
        print(name, size, "bytes")
        if size > MAX_BYTES:
            sys.exit("%s is larger than %d bytes" % (name, MAX_BYTES))


if __name__ == "__main__":
    main()
