"""Trajectory fitting, contact checks and repeatable motion exports."""

import csv
import sys
from pathlib import Path

import numpy as np

from dress import contacts, outfit
from series import CLOTH, SEQUENCES, N


def raw(folder, c):
    fields = {}
    for i in range(N):
        with np.load(Path(folder) / f"{c}-{i:02d}.npz", allow_pickle=False) as z:
            for name in z.files:
                fields.setdefault(name, []).append(z[name])
    return {k: np.array(v, dtype=float) for k, v in fields.items()}


def fair(a, k=3):
    d = np.diff(np.eye(len(a)), n=2, axis=0)
    return np.linalg.solve(np.eye(len(a)) + k * d.T @ d, a.reshape(len(a), -1)).reshape(
        a.shape
    )


def change(p):
    v = np.diff(p.astype("d"), axis=0) * 1000
    speed = np.linalg.norm(v, axis=2)
    accel = np.linalg.norm(np.diff(v, axis=0), axis=2)
    turn = (v[:-1] * v[1:]).sum(axis=2) < 0
    reversal = np.minimum(speed[:-1], speed[1:]) * turn
    return speed, accel, reversal


def stats(x):
    arrays = {}
    for key, a in x.items():
        if key == "body":
            continue
        v, d, j = change(a)
        # First, second order changes and repeated reversals, in millimetres.
        flip = j > 1.0
        jitter = np.zeros_like(j, dtype=bool)
        jitter[1:] = flip[1:] & flip[:-1]
        arrays[key] = np.array(
            [
                np.r_[0, v.max(1)],
                np.r_[0, d.max(1), 0],
                np.r_[0, j.max(1), 0],
                np.r_[0, (j > 2).sum(1), 0],
                np.r_[0, jitter.sum(1), 0],
            ]
        ).T
    return arrays


def publish(c, src, dst):
    x = raw(src, c)
    pieces, _m = outfit(*SEQUENCES[c])
    data = {"fps": 24, "time": np.linspace(0, 1, N), "settings": np.array(SEQUENCES[c])}
    for it in pieces:
        if it.group in CLOTH:
            key = it.group
            x[key] = fair(x[key], 8).astype("f")
            data.update(
                {
                    key + "_p": x[key],
                    key + "_f": it.f,
                    key + "_uv": it.uv,
                    key + "_rgb": it.c,
                    key + "_material": it.mat,
                }
            )
    log = []
    for k, rows in stats(x).items():
        for i, (speed, accel, rev, jump, jitter) in enumerate(rows):
            for item in pieces:
                if item.name == "Body":
                    item.p = x["body"][i]
                if item.group in CLOTH:
                    item.p = x[item.group][i]
            hits = contacts(
                [item for item in pieces if item.group in ("skin", "seat", k)]
            )
            n = sum(b for _, b, _ in hits)
            s = sum(h for _, _, h in hits)
            log.append(
                [
                    c + 1,
                    i,
                    k,
                    n,
                    s,
                    round(speed, 4),
                    round(accel, 4),
                    round(rev, 4),
                    int(jump),
                    int(jitter),
                ]
            )
            assert not (n or s or jump or jitter) and speed < 50 and accel < 12, (
                c,
                k,
                i,
                log[-1],
            )
    path = Path(dst) / f"{c + 1:02}-{SEQUENCES[c][-1]}.npz"
    np.savez_compressed(path, **data)
    with np.load(path, allow_pickle=False) as z:
        for k, v in data.items():
            np.testing.assert_array_equal(z[k], v)
    print(path, len(log), flush=True)
    return log


def play(c, i, root="motion"):
    """Get the whole dressed figure and seat. c and i start at 0."""
    a = SEQUENCES[c]
    with np.load(Path(root) / f"{c + 1:02}-{a[-1]}.npz", allow_pickle=False) as z:
        items, _m = outfit(*a, t=i / (N - 1))
        for it in items:
            if it.group in CLOTH:
                it.p = z[it.group + "_p"][i]
                it.uv = z[it.group + "_uv"]
        return items


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    path = Path(sys.argv[2])
    path.mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        jobs = [
            pool.submit(publish, c, sys.argv[1], path) for c in range(len(SEQUENCES))
        ]
        with open(path / "frames.csv", "w", newline="") as file:
            w = csv.writer(file, lineterminator="\n")
            w.writerow(
                [
                    "clip",
                    "frame",
                    "part",
                    "body_pairs",
                    "seat_pairs",
                    "max_step_mm",
                    "max_2nd_diff_mm",
                    "max_reversal_mm",
                    "jump",
                    "jitter",
                ]
            )
            for j in jobs:
                w.writerows(j.result())
