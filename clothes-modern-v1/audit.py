"""Test animated cloth against all visible GNM triangles. Results are triangle-pair counts."""

import csv
from concurrent.futures import ProcessPoolExecutor
from wardrobe import outfit, inspect
from outfits import LOOKS
from people import HEIGHTS
from pathlib import Path


def measure(test):
    key, profile, act, frame = test
    items, m = outfit(*[key, act, frame, profile])
    hit = inspect(items)
    if hit:
        print(*test, hit, flush=True)
    return [*test, sum(hit.values()), sum(len(i.f) for i in items[1:])]


def suite():
    for a in ["stand", "sit", "kneel", "walk"]:
        for k, l in LOOKS.items():
            yield k, l.profile, a, 8 if a == "walk" else 0
    for k, l in LOOKS.items():
        for profile in HEIGHTS:
            if profile != l.profile:
                for a in ["stand", "walk", "sit", "kneel"]:
                    yield k, profile, a, 8 if a == "walk" else 0
    for k, l in LOOKS.items():
        for f in range(dict(child=32, elder=42).get(l.profile, 36)):
            if f != 8:
                yield k, l.profile, "walk", f


def run(rows, path, jobs=3):
    n = 0
    with ProcessPoolExecutor(jobs) as pool, open(path, "w", encoding="utf8") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["outfit", "size", "pose", "frame", "intersections", "dressed_triangles"])
        for row in pool.map(measure, rows):
            n += row[-2]
            w.writerow(row)
            out.flush()
    if n:
        raise RuntimeError(f"{n} body intersections")


if __name__ == "__main__":
    run(suite(), Path("contacts.csv"))
