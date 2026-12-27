"""Separate checks for pale sleeves showing through dark outer surfaces."""

from multiprocessing import Pool

from assemble import build, parts, styles
from fit import Audit
from grading import POSES, SHAPES, store


def measure(item):
    k, action, frame, shape = item
    m = build(k, action, frame, shape)
    a = Audit()

    def take(nodes, key):
        return a.group(
            key,
            [(n, x) for n in nodes if n in parts for l in parts[n].values() for x in l],
        )[0]

    if m.cape:
        upper = ["Chasuble" if m.cape == "mass" else "Mantle"]
        under = ["Sleeves"]
    else:
        upper = ["Cowl"]
        under = ["Tunic", "Sleeves", "Buttons", "Placket"]
    hits = take(upper, 2).hits(take(under, 3))[0]
    counts = [a.contact(), hits]
    if any(counts):
        print(item, counts, flush=True)
    return [*item, *counts]


if __name__ == "__main__":
    jobs = [(k, "stand", 0, "mid") for k in ("child_1350", "elder_1350", "beggar_1350")]
    for k, v in styles.items():
        if v.cape in ("preach", "mass", "rain"):
            jobs.extend((k, act, f, s) for s in SHAPES for act, f in POSES)
    jobs.extend(
        (k, a, f, "mid")
        for f in range(66)
        for k, a in [("bishop_1150", "lower"), ("preacher_monk_up", "kneel")]
    )
    with Pool(3) as pool:
        rows = pool.map(measure, jobs)
    store("layers.csv", "name action frame shape body_hits outer_hits", rows)
    print(len(rows), sum(row[-1] for row in rows))
    assert all(r[-2:] == [0, 0] for r in rows)
