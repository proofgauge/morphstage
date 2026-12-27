"""Measure the ungulate feet and twenty centimetres of each proximal limb."""

from pathlib import Path
import csv, sys
from field import solo, frame, subject
import numpy as np


def measure(out):
    a = subject(solo("sheep"))
    p = a.pieces[3][0][:, :3] * a.s.height
    left, right = np.split(p, 2)
    gap = right[:, 1].min() - left[:, 1].max()
    toe = left[(left[:, 0] > 0.014) & (left[:, 2] < 0.001)]
    heel = left[(left[:, 0] < 0) & (left[:, 2] < 0.001)]
    assert gap > 0 and np.ptp(toe[:, 1]) < np.ptp(heel[:, 1])
    print(
        "cleft",
        gap * 1000,
        "toe",
        np.ptp(toe[:, 1]) * 1000,
        "heel",
        np.ptp(heel[:, 1]) * 1000,
        flush=True,
    )
    with Path(out).open("x") as f:
        rows = csv.writer(f, lineterminator="\n")
        rows.writerow(
            [
                "case",
                "frame",
                "leg",
                "width_0_mm",
                "width_50_mm",
                "width_100_mm",
                "width_150_mm",
                "width_200_mm",
            ]
        )
        for k in ["donkey", "pack"]:
            w = solo(k)
            a = subject(w)
            for i in range(96):
                v, faces, r = frame(w, i / 24)
                for name, (start, end) in a.hide.extent.items():
                    loops = np.split(
                        v[start:end, :3],
                        np.cumsum([48] * 5 + [24] * 4 + [12] * 20)[:-1],
                    )
                    widths = np.array([np.ptp(q[:, 1]) for q in loops])
                    axis = np.stack([q.mean(0) for q in loops])
                    length = np.r_[
                        0.0, np.linalg.norm(np.diff(axis, axis=0), axis=1).cumsum()
                    ]
                    top = np.argmax(widths[:4])
                    dist = length - length[top]
                    assert dist[10] >= 0.20
                    # Require monotone decrease at mesh resolution, not just endpoints.
                    assert max(np.diff(widths[top:11])) < 0
                    sample = np.interp([0, 0.05, 0.1, 0.15, 0.2], dist, widths)
                    assert np.all(np.diff(sample) < 0)
                    rows.writerow([k, i, name, *np.round(1000 * sample, 3)])


if __name__ == "__main__":
    measure(sys.argv[1])
