"""Small movements shared by the loop: which stars twinkle and which city
windows flicker, and the swing of the hanging pots."""
import math

import numpy as np

import core
import render
import room
import objects

N = 80                      # 80 frames x 50 ms = 4.0 s loop
MS = 50


def pendulum(f, period, phase):
    """-1 / 0 / +1 px, slow: 0 -> +1 -> 0 -> -1 over one period."""
    s = math.sin(2 * math.pi * (f / period + phase))
    return 1 if s > 0.5 else -1 if s < -0.5 else 0


def on(f, start, length):
    return (f - start) % N < length


# chosen once from the still (visible, not hidden behind pots or the frame)
TWINKLE = []                # (star number, start frame, length)
FLICKER = []                # (window number, mode, frames)


def sh(c):
    """palette index after the still's shared-colour folding"""
    return core.PAL.index(core.SHARED.get(core.PAL[c], core.PAL[c]))


def pick(still):
    vis = []
    for i, (x, y, tier) in enumerate(room.STARS):
        if core.inb(x, y) and still[y, x] in [sh(c) for c in (core.R["light"][2], core.R["metal"][6], core.R["sky"][5], core.R["sky"][6])]:
            vis.append((i, x, y, tier))
    big = [v for v in vis if v[3] == 2]
    small = [v for v in vis if v[3] < 2]
    chosen = big[::3][:3] + small[::7][:5]
    for k, (i, x, y, tier) in enumerate(chosen):
        TWINKLE.append((i, (k * 23 + 5) % N, 5 if tier == 2 else 4))
        TWINKLE.append((i, (k * 23 + 45) % N, 3))
    wins = [(j, x, y, c) for j, (x, y, c) in enumerate(room.WINDOWS) if core.inb(x, y) and still[y, x] == sh(c)]
    tv = [w for w in wins if w[3] == core.R["scr"][4]]
    warm = [w for w in wins if w[3] == core.R["light"][1]]
    FLICKER.append((tv[len(tv) // 2][0], "dim", {3, 4, 9, 22, 23, 24, 41, 47, 48, 63, 70}))
    FLICKER.append((warm[len(warm) // 3][0], "off", set(range(20, 50))))
    FLICKER.append((warm[2 * len(warm) // 3][0], "dim", set(range(52, 76))))
    return chosen
