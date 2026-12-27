"""24 fps. Validate each body against every dressing layer, including headwear."""

import csv, itertools, time, sys, argparse, multiprocessing
from fit import Audit
from assemble import *

FRAMES = 80
HEIGHTS = (168, 185)
ACTIONS = ("stand", "walk", "sit")
HEADER = [
    "role",
    "motion",
    "height_cm",
    "frame",
    "body_cloth_pairs",
    "feet_mm",
    "lowest_mm",
    "step_mm",
    "midpoint_mm",
]


def audit(role, motion, height, consume=None):
    a = Audit()
    prev = older = None
    table = []
    for i in range(FRAMES):
        m = build(role, motion, i, height * 0.01)
        v = np.vstack(
            [
                x[0]
                for group in parts.values()
                for items in group.values()
                for x in items
            ]
        )
        assert np.isfinite(v).all()
        soles = parts["Shoes"]["Leather"]
        lo = np.array([min(v[:, 1]) for v, *_ in soles])
        feet = np.array([lo[: len(lo) // 2].min(), lo[len(lo) // 2 :].min()])
        error = abs(feet).min() if motion == "walk" else abs(feet).max()
        if i == 0:
            head = tuple(
                (node, mat, len(items), sum(len(x[0]) for x in items))
                for node, g in parts.items()
                for mat, items in g.items()
            )
        else:
            assert head == tuple(
                (node, mat, len(items), sum(len(x[0]) for x in items))
                for node, g in parts.items()
                for mat, items in g.items()
            )
        step = maxnorm(v - prev) if prev is not None else 0
        jump = maxnorm(v - 2 * prev + older) * 0.5 if older is not None else 0
        hits = a.contact()
        table.append(
            [
                role,
                motion,
                height,
                i,
                hits,
                *[
                    round(float(n) * 1000, 5)
                    for n in [error, v[:, 1].min(), step, jump]
                ],
            ]
        )
        older, prev = prev, v
        if consume:
            consume(i, m)
    return table


def maxnorm(a):
    return np.sqrt((a * a).sum(1).max())


def summary(rows):
    tab = np.array([r[4:] for r in rows])
    return [
        *rows[0][:3],
        len(rows),
        int(tab[:, 0].sum()),
        int((tab[:, 0] > 0).sum()),
        tab[:, 1].max(),
        tab[:, 2].min(),
        tab[:, 3].max(),
        tab[:, 4].max(),
    ]


def valid(r):
    return (
        r[3] == FRAMES
        and r[4] == 0
        and r[6] <= 10
        and r[7] >= -0.1
        and r[8] < 100
        and r[9] < 16
    )


def write(path, rows):
    with path.open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def worker(job):
    role, act, height = job
    t = time.perf_counter()
    rows = audit(*job)
    result = summary(rows)
    path = ROOT / "out" / f"{role}-{act}-{height}.csv"
    write(path, [HEADER, *rows])
    print(
        "PASS" if valid(result) else "FAIL",
        role,
        act,
        height,
        *[float(v) for v in result[4:]],
        round(time.perf_counter() - t, 2),
        flush=True,
    )
    return result


def jobs(roles):
    return [(r, a, h) for r in roles for a in ("walk", "sit", "stand") for h in HEIGHTS]


def merge():
    full = []
    report = []
    for r, a, h in jobs(styles):
        with (ROOT / "out" / f"{r}-{a}-{h}.csv").open() as f:
            tab = list(csv.reader(f))
        assert tab[0] == HEADER
        rows = [
            [k, v, int(i), int(j), int(n), *map(float, z)]
            for k, v, i, j, n, *z in tab[1:]
        ]
        assert all(row[:4] == [r, a, h, i] for i, row in enumerate(rows))
        full += rows
        report.append(summary(rows))
    assert all(valid(r) for r in report), [r for r in report if not valid(r)]
    write(ROOT / "frames.csv", [HEADER, *full])
    write(
        ROOT / "results.csv",
        [
            [
                "role",
                "motion",
                "height_cm",
                "frames",
                "pairs",
                "frames_hit",
                "feet_mm",
                "lowest_mm",
                "step_mm",
                "midpoint_mm",
            ],
            *report,
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("roles", nargs="*")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--merge", action="store_true")
    arg = p.parse_args()
    (ROOT / "out").mkdir(exist_ok=True)
    if not arg.merge:
        with multiprocessing.Pool(arg.jobs) as pool:
            results = pool.map(worker, jobs(arg.roles or styles), chunksize=1)
        assert all(map(valid, results))
    if not arg.roles:
        merge()
