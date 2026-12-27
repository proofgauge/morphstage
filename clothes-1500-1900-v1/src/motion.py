"""Motion tests on every frame, at two heights and four actions per cut."""

from pose import *
import csv, multiprocessing, argparse

HEADER = [
    "role",
    "motion",
    "height_cm",
    "frame",
    "body_cloth_pairs",
    "support_mm",
    "min_z_mm",
    "step_mm",
    "midpoint_mm",
]


def write(file, rows):
    with file.open("w") as stream:
        csv.writer(stream, lineterminator="\n").writerows(rows)


def audit(a, act, height, collect=None):
    rows = []
    previous = older = None

    def dist(v):
        return np.sqrt(np.einsum("ij,ij->i", v, v).max())

    for i in range(FRAMES):
        p = a.frame(act, i, height * 0.01)
        assert np.isfinite(p).all()
        hit = a.check(p)
        feet = np.abs([p[f, 2].min() for f in a.feet])
        error = feet.min() if act == "walk" else feet.max()
        move = dist(p - previous) if i else 0
        mid = dist(p - 2 * previous + older) * 0.5 if i > 1 else 0
        rows.append(
            [
                a.suit.key,
                act,
                height,
                i,
                hit,
                *[round(float(x) * 1000, 6) for x in [error, p[:, 2].min(), move, mid]],
            ]
        )
        if hit and not any(r[4] for r in rows[:-1]):
            print(a.suit.key, act, height, i, end=" ")
            a.check(p, True)
        if collect:
            collect(i, p)
        older, previous = previous, p
    return rows


def summary(rows):
    m = V([r[4:] for r in rows])
    return [
        *rows[0][:3],
        len(rows),
        int(m[:, 0].sum()),
        m[:, 1].max(),
        m[:, 2].min(),
        m[:, 3].max(),
        m[:, 4].max(),
    ]


def valid(r):
    return (
        r[3] == FRAMES
        and r[4] == 0
        and r[5] <= 10
        and r[6] >= -0.1
        and r[7] < 100
        and r[8] < 16
    )


def run(name):
    a = player(name)
    rows = []
    for h in heights(name):
        for act in ACTIONS:
            section = audit(a, act, h)
            rows += section
            r = summary(section)
            if not valid(r):
                print("FAIL", r, flush=True)
    write(ROOT / "work" / f"{name}.csv", [HEADER, *rows])
    print(name, len(rows), flush=True)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    with multiprocessing.Pool(args.jobs) as pool:
        rows = sum(pool.map(run, args.names or list(catalog), chunksize=1), [])
    results = [summary(rows[i : i + FRAMES]) for i in range(0, len(rows), FRAMES)]
    assert all(valid(r) for r in results)
    if not args.names:
        write(ROOT / "frames.csv", [HEADER, *rows])
        write(ROOT / "results.csv", [[*HEADER[:3], "frames", *HEADER[4:]], *results])
