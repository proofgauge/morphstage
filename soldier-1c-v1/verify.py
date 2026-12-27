"""Check every displayed triangle and every animated vertex before export."""

import csv
import sys
from pathlib import Path

import numpy as np

from audit import Checks, scene
from parade import CAST, FRAMES, MOVES, model, pose


def delta(a, b, c):
    p = b - a
    q = c - b
    norm = lambda x: np.sqrt(np.einsum("ij,ij->i", x, x))
    return 0.5 * np.max(norm(p) + norm(q) - norm(p + q)), 0.5 * norm(q - p).max()


def verify(directory, idx):
    directory = Path(directory)
    directory.mkdir(exist_ok=True, parents=True)
    report = []
    checker = Checks()
    hist = []
    prev = None
    cast = idx == 6
    extra = idx in (7, 8)
    action = "watch" if cast else "march" if extra else MOVES[idx]
    title = "cast" if cast else "march-" + str(idx - 7 + 2) if extra else action
    for f in range(13 if cast else FRAMES):
        w = model(f if cast else [4, 7][idx - 7] if extra else CAST[idx])
        m = pose(w, action, 0 if cast else f)
        parts = scene(m)
        for it in parts:
            it.p = (it.p * m.scale).astype("f")
        bad = checker.step(parts)
        if bad:
            print(title, f, bad, flush=True)
        data = {
            "take": title,
            "actor": w.idx,
            "frame": 0 if cast else f,
            "triangles": sum(len(it.f) for it in parts),
            "contacts": sum(bad.values()),
            "jump": 0,
            "reversal_mm": 0.0,
            "midpoint_mm": 0.0,
            "peak": "",
        }
        report.append(data)
        if cast:
            continue
        if prev:
            assert len(prev) == len(parts)
            for l, r in zip(prev, parts):
                assert l.name == r.name and np.array_equal(l.f, r.f)
        prev = parts
        positions = {p.name: p.p for p in parts}
        assert len(positions) == len(parts)
        hist.append(positions)
        if len(hist) == 3:
            a, b, c = hist
            for k in positions:
                jump, bend = delta(a[k], b[k], c[k])
                r = report[-2]
                if jump > 0.010 * w.scale or bend > 0.025 * w.scale:
                    r["jump"] = 1
                    print(
                        title,
                        f - 1,
                        k,
                        "step",
                        round(jump * 1000, 3),
                        round(bend * 1000, 3),
                        flush=True,
                    )
                if jump * 1000 > r["reversal_mm"]:
                    r["peak"] = k
                r["reversal_mm"] = max(r["reversal_mm"], round(float(jump) * 1000, 5))
                r["midpoint_mm"] = max(r["midpoint_mm"], round(float(bend) * 1000, 5))
            hist.pop(0)
    with (directory / (title + ".csv")).open("w") as f:
        t = csv.DictWriter(f, fieldnames=report[0], lineterminator="\n")
        t.writeheader()
        t.writerows(report)
    print(
        "CHECK",
        title,
        len(report),
        sum(r["contacts"] for r in report),
        sum(r["jump"] for r in report),
        flush=True,
    )
    return all(not r["contacts"] and not r["jump"] for r in report)


if __name__ == "__main__":
    import multiprocessing

    with multiprocessing.Pool(3) as pool:
        tests = pool.starmap(
            verify, [(sys.argv[1], i) for i in (list(map(int, sys.argv[2:])) or range(9))]
        )
    if not all(tests):
        raise SystemExit(1)
