"""Measure the load in the final buffers, separating motion of back, saddle and sacks."""

from pathlib import Path
import csv, sys
import numpy as np
from field import solo, frame, subject, FPS


def walking(name):
    w = solo(name)
    a = subject(w)
    values = []
    hits = []
    support = False
    for i in range(96):
        v, f, r = frame(w, i / FPS)
        if r["legs"]["LF"][-1]:
            if not support:
                index = sum(n for n, _ in a.chunks[:7]) + a.pieces[3][0][:, 0].argmax()
                hits.append(v[index, 0])
            support = True
        else:
            support = False
        if name == "pack":
            fixed = sum(n for n, _ in a.chunks[:-1])
            obj = a.tack[0][a.fixed :, :3]
            # Median displacement in a strip centred on the top load. Exclude straps.
            keep = (obj[:, 2] > 1.075) & (abs(obj[:, 1]) < 0.038)
            p = v[fixed + a.fixed :, :3][keep]
            model = (obj[keep] - [0, 0, 0.895]) @ r["tilt"].T + [0, 0, 0.895]
            moved = p[:, 2] - a.s.height * model[:, 2]
            root = v[fixed : fixed + a.fixed, :3]
            saddle = a.tack[0][: a.fixed, :3] @ r["tilt"].T
            level = np.median(root[:, 2] - a.s.height * saddle[:, 2])
            delta = np.median(moved) - level
            head = r["poll"][2] * a.s.height
            values.append([i, i / FPS, level, head, delta])
    length = np.diff(hits)
    assert len(length) >= 2 and np.ptp(length) < 1.0e-5
    return np.mean(length), np.array(values)


def test(out):
    empty, _ = walking("donkey")
    loaded, data = walking("pack")
    assert abs(loaded / empty - 0.8) < 0.00002
    _, t, z, head, sway = data.T
    phase = 4 * np.pi * t * solo("pack").speed / loaded

    def harmonic(values):
        x = np.column_stack([np.ones_like(t), -np.cos(phase), -np.sin(phase)])
        _, a, b = np.linalg.lstsq(x, values, rcond=None)[0]
        return 1000 * np.hypot(a, b), np.arctan2(b, a)

    amplitude, lag = harmonic(sway)
    amp0, ref = harmonic(z)
    delay = (lag - ref) * loaded / (4 * np.pi * solo("pack").speed)
    print("stride", float(empty), float(loaded), float(loaded / empty))
    print(
        "motion",
        amplitude,
        delay,
        "back",
        np.ptp(z) * 1000,
        "poll",
        np.ptp(head) * 1000,
    )
    assert 5 <= amplitude <= 15 and 0.06 < delay < 0.11
    assert np.ptp(z) > 0.018 and np.ptp(head) > 0.052
    with Path(out).open("x") as f:
        sheet = csv.writer(f, lineterminator="\n")
        sheet.writerow(
            ["frame", "time_s", "saddle_height_change_m", "poll_z_m", "load_relative_m"]
        )
        sheet.writerows(data.round(8))


if __name__ == "__main__":
    test(sys.argv[1])
