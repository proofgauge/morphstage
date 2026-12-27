"""Obstacle tests on both original garment topology and the Body 4.0 validation skin."""

import csv
import os
from pathlib import Path
from time import perf_counter
import numpy as np
from view import pack, trace
from mesh import X, Y, Z, V, rz
from guard import soldier, ACTIONS, FPS, DURATION, HINGE, PUSH, travel
from kit import LEVELS, make, HANDLE


def surface(s, names):
    g = make("subset")
    g.parts = [p for p in s.parts if p.node in names]
    v, f, _ = pack(g)
    return v[:, :3], f


def crossing(a, b):
    # Query in both directions, including the starting end of the edge.
    v, f = a
    w, g = b
    keep = []
    for x, i, y in [(v, f, w), (w, g, v)]:
        low, high = y.min(0), y.max(0)
        ok = ((x >= low) & (x <= high)).all(1)
        ids = i[ok[i].any(1)]
        other = i[~ok[i].any(1)]
        p = x[other]
        other = other[((p.max(1) >= low) & (p.min(1) <= high)).all(1)]
        keep.append((x, np.concatenate((ids, other))))
    if any(len(t[1]) == 0 for t in keep):
        return 0
    total = 0
    for n in [0, 1]:
        x, i = keep[n]
        y, j = keep[1 - n]
        edges = np.stack([i, np.roll(i, 1, axis=1)], -1).reshape(-1, 2)
        q = x[edges]
        q = q[np.linalg.norm(q[:, 0] - q[:, 1], axis=1) > 1.0e-7]
        vertices = np.zeros((len(y), 8), "f")
        vertices[:, :3] = y
        if len(q):
            total += int(
                np.count_nonzero(
                    trace((vertices, np.ascontiguousarray(j, "i"), None), q)[:, 1] >= 0
                )
            )
    return total


def inspect(s):
    core = surface(s, ("cuirass",))
    plate = surface(s, ("shield",))
    mesh = surface(
        s,
        (
            "tunic",
            "neck",
            "face",
            "trousers",
            "skirt",
            "boots",
            "sleeves",
            "hand",
            "mantle",
        ),
    )
    skin = s.fit.scan()
    return [crossing(u, v) for u in [core, plate] for v in [mesh, skin]]


def measure(rank, a, i):
    t = i / FPS
    s = soldier(rank, a, t)
    hits = inspect(s)
    boots = surface(s, ["boots"])[0]
    foot = float(abs(boots[:, 2].min()) * 1000)
    assert foot < 0.01
    if a == "open":
        center, R = travel(a, t)
        gap = float(np.linalg.norm(s.grips[0] - (center + R @ PUSH)) * 1000)
        assert gap < 0.01
        carry = None
    else:
        shaft = surface(s, ["shaft"])[0]
        hand = surface(s, ["hand"])[0]
        # Cross-section of the exported cylinder, and four distinct pads.
        point = s.grips[0]
        delta = shaft - point
        sections = np.isclose(shaft[:, 2] - s.butt[2], 2.095, atol=1.0e-6)
        diam = np.max(np.linalg.norm(delta[sections, :2], axis=1)) * 2
        assert abs(diam - HANDLE * 2) < 0.0001, diam
        gap = 0
        for j in range(4):
            near = hand[np.abs(hand[:, 2] - point[2] - (1.5 - j) * 0.0202) < 0.004]
            clearance = 1000 * (
                np.min(np.linalg.norm(near[:, :2] - point[:2], axis=1)) - HANDLE
            )
            gap = max(abs(clearance), gap)
        assert gap < 0.6, (i, gap)
        carry = shaft[:, 2].min() * 1000
        assert (35 <= carry <= 72) if a == "escort" else abs(carry) < 0.01
    if a == "escort":
        other = soldier("civil", a, t)
        ox = max(p.p[:, 0].max() for p in other.parts)
        gapx = 1000 * (min(p.p[:, 0].min() for p in s.parts) - ox)
        assert gapx > 100
    else:
        gapx = None
    return [
        rank,
        a,
        i,
        *hits,
        round(foot, 5),
        round(gap, 5),
        None if carry is None else round(float(carry), 4),
        None if gapx is None else round(float(gapx), 2),
    ]


def audit(file):
    t = perf_counter()
    ok = True
    with open(file, "x") as out:
        rows = csv.writer(out, lineterminator="\n")
        rows.writerow(
            "rank act frame vest_cloth vest_skin shield_cloth shield_skin foot_mm grip_mm butt_mm escort_mm".split()
        )
        for rank in LEVELS:
            for a in ACTIONS:
                for i in range(DURATION * FPS):
                    row = measure(rank, a, i)
                    rows.writerow(row)
                    if sum(row[3:7]):
                        print(row, flush=True)
                        ok = False
                out.flush()
                print(rank, a, round(perf_counter() - t, 2), flush=True)
    assert ok, "Surface crossings"


if __name__ == "__main__":
    import sys

    audit(sys.argv[1])
