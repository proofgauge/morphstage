"""One warm compiler invocation is assumed. Count actual high-level mesh rebuilds."""

from time import perf_counter
import numpy as np
from street import make, ROOT, MODES
from audit import write


def main():
    summary = []
    samples = []
    for k in MODES:
        start = perf_counter()
        g = make(k, count=100)
        build = perf_counter() - start
        end = []
        # Every 24 Hz output frame, CPU only. No image encoder in the timed region.
        for i in range(len(g.t)):
            start = perf_counter()
            g.frame(i, 640, 1)
            end.append(perf_counter() - start)
            samples.append([k, i, 640, 1, round(end[-1], 6)])
            if i % 120 == 119:
                print(k, i + 1, round(max(end), 3), flush=True)
        fills = g.refreshes()
        distant = g.data[:, 1] == 0
        assert fills[distant].max() == 61 and fills[~distant].max() == 480
        full = []
        for i in range(0, len(g.t), 24):
            start = perf_counter()
            g.frame(i, 960, 2)
            full.append(perf_counter() - start)
            samples.append([k, i, 960, 2, round(full[-1], 6)])
        summary.append(
            [
                k,
                100,
                len(end),
                int(distant.sum()),
                int(fills[distant].max()),
                *[
                    round(float(v), 6)
                    for v in (
                        build,
                        np.median(end),
                        np.percentile(end, 95),
                        max(end),
                        max(full),
                        build + end[0],
                    )
                ],
            ]
        )
        print(summary[-1], flush=True)
        assert max(max(end), max(full), build + end[0]) < 1
    write(
        ROOT / "results/timing.csv",
        "mode n frames far_count far_builds_max plan_s median_640_s p95_640_s worst_640_s worst_960_sample_s first_with_plan_s",
        summary,
    )
    write(ROOT / "results/frame_times.csv", "mode frame width samples_per_axis seconds", samples)


if __name__ == "__main__":
    main()
