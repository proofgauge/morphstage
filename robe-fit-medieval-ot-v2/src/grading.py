"""Recheck actual surfaces at each of the specified scales, in SI units."""

import csv
import sys
from multiprocessing import Pool

import numpy as np

from assemble import ROOT, build, parts, styles
from fit import Audit
from gate import pieces, run, section

SHAPES = ("slim", "mid", "stout")
HEIGHTS = (1.55, 1.70, 1.82)
POSES = (
    [("stand", 0)]
    + [("walk", i) for i in (0, 4, 8, 12, 15, 19, 23, 27)]
    + [("sit", 12)]
    + [("kneel", i) for i in (0, 22, 31, 43, 60)]
)


def measurements(name):
    build(name, height=1.7149)

    def width(query):
        return 100 * float(np.ptp(section(pieces(query), 1.4)[:, 0]))

    a = width(lambda k: k.startswith("Body."))
    b = width(lambda k: not k.startswith("Body."))
    c = width(lambda k: k == "Sleeves")
    return [name, a, b, b - a, c, Audit().contact(True)]


def sample(job):
    name, shape = job
    data = []
    check = Audit()
    for act, f in POSES:
        m = build(name, act, f, shape, height=1.7149)
        cache = [
            (p, p.copy())
            for g in parts.values()
            for chunks in g.values()
            for p, *_ in chunks
        ]
        x, y, z = m.hands[1][0]
        for h in HEIGHTS:
            scale = h / 1.7149
            for p, b in cache:
                p[:] = b * scale
            hits = check.contact()
            if hits:
                print(name, shape, act, f, h, hits, flush=True)
            data.append(
                [
                    name,
                    shape,
                    h,
                    act,
                    f,
                    scale,
                    float(x * scale),
                    float(y * scale),
                    float(z * scale),
                    float(m.outer[34, :, 1].mean() * scale),
                    float(m.outer[-1, :, 1].min() * scale),
                    hits,
                ]
            )
    print("done", name, shape, flush=True)
    return data


def store(name, cols, rows):
    with (ROOT / name).open("w", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(cols.split())
        for row in rows:
            w.writerow([round(v, 7) if isinstance(v, float) else v for v in row])


if __name__ == "__main__":
    run()
    chosen = sys.argv[1:] or list(styles)
    with Pool(4) as pool:
        widths = pool.map(measurements, chosen)
        jobs = [(k, s) for k in chosen for s in SHAPES]
        rows = [r for result in pool.imap(sample, jobs) for r in result]
    if not sys.argv[1:]:
        store("shoulder.csv", "name body_cm garment_cm ease_cm sleeve_cm hits", widths)
        store(
            "fit.csv",
            "name shape height_m action frame scale right_shoulder_x right_shoulder_y right_shoulder_z waist_y hem_min_y hits",
            rows,
        )
    print(len(widths), len(rows), sum(r[-1] for r in rows))
    assert all(4 <= r[3] <= 6 and r[-1] == 0 for r in widths)
    assert all(row[-1] == 0 for row in rows)
