"""Full HD spot checks. Include the procedural background and mesh generation."""

import csv
import time
from pathlib import Path

from scenes import frame


def benchmark():
    rows = []
    for name in ("swallow", "sparrow"):
        for n in (0, 64, 128, 191):
            start = time.perf_counter()
            im = frame(name, n / 48, w=1920, h=1080, samples=3, q=0)
            elapsed = time.perf_counter() - start
            assert im.size == (1920, 1080)
            rows.append([name, n, elapsed])
            print(name, n, elapsed, flush=True)
    with Path("full-hd.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["species", "sample", "seconds"])
        writer.writerows(rows)
    assert max(r[2] for r in rows) <= 2.0


if __name__ == "__main__":
    benchmark()
