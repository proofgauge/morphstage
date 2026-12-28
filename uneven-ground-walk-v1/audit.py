"""Independent measures from the animated skin and world joints at each tick."""

import csv
from pathlib import Path
from math import acos, degrees
import numpy as np
from scipy.spatial import cKDTree
from rig import SIDES, unit, Z, V
from ground import SINK
from walk import walk, Person
from examples import CASES, take, Take

PROFILES = (
    Person(23, 1.77, 71, "man", 6),
    Person(76, 1.56, 58, "woman", 0, True),
    Person(35, 1.70, 65),
    Person(62, 1.498, 47, "woman", 3),
    Person(49, 1.88, 98, "man", 14),
)
GROUNDS = ("up", "down", "stone", "sand", "mud", "rock", "slope")
TRACK = [0, 3, 5, 6, 7, 9, 10, 11, 33, 34, 35, 56, 57, 58, 59, 60, 61, 62, 63]
NAMES = "root chest head eyeA eyeB shoulderL elbowL wristL shoulderR elbowR wristR hipL kneeL ankleL toeL hipR kneeR ankleR toeR".split()
LIMIT = 0.16
ERROR = 0.030


def angle(p, j):
    a = unit(p[j + 1] - p[j])
    b = unit(p[j + 2] - p[j + 1])
    return degrees(acos(np.clip(a @ b, -1.0, 1.0)))


def inspect(t, points=None):
    gap, drift, penetration = 0.0, 0.0, 0.0
    palm, tip, lintel = 0.0, 0.0, 10.0
    flex = []
    q = []
    printed = {}
    support_samples = 0
    for f in range(t.count):
        frames = t.sample(f, True)
        q.append([frame.p[TRACK] for frame in frames])
        if t.name == "help":
            a, b = [
                frame.skin[walker.w.hands[s].dst]
                for walker, frame, s in zip(t.actors, frames, (1, -1))
            ]
            palm = max(palm, cKDTree(a).query(b)[0].min())
        for index, (walker, frame, d) in enumerate(zip(t.actors, frames, t.offsets)):
            p = frame.p
            v = frame.skin
            if not np.isfinite(v).all() or not np.isfinite(p).all():
                raise AssertionError((t.name, f))
            if walker.gate:
                mid, axis, high = walker.gate
                under = v[abs((v - mid) @ axis) < 0.06]
                if len(under):
                    lintel = min(lintel, high - under[:, 1].max())
            if frame.cane is not None:
                end, grip = frame.cane
                hand = frame.r[11] @ walker.w.hands[-1].axes
                tip = max(
                    tip,
                    walker.ground(*end[::2]) - walker.sink - end[1],
                    np.linalg.norm(
                        grip - p[11] - hand @ V([0.035, -0.085, 0]) * walker.w.scale
                    ),
                )
            if walker.brace:
                shelf, lo, hi = walker.brace
                if lo <= f + d <= hi:
                    a = v[walker.w.hands[1].dst] - shelf
                    a = a[(abs(a[:, 0]) < 0.149) & (abs(a[:, 2]) < 0.158)]
                    palm = max(palm, abs(a[:, 1].min()))
            for s, j, _ in SIDES:
                shoe = walker.sole[s]
                foot = v[shoe.ids]
                distances = (
                    foot[:, 1] - walker.ground(foot[:, 0], foot[:, 2]) + walker.sink
                )
                penetration = max(penetration, -distances.min())
                if s not in frame.contacts:
                    continue
                contacts = foot[shoe.low]
                gap = max(gap, np.max(abs(distances[shoe.low])))
                flex.append(angle(p, j))
                support_samples += len(contacts)
                key = index, s, frame.contacts[s].station
                old = printed.setdefault(key, contacts)
                drift = max(drift, np.linalg.norm(old - contacts, axis=1).max())
            if points:
                row = [
                    t.name,
                    f,
                    index,
                    int(-1 in frame.contacts),
                    int(1 in frame.contacts),
                ]
                cane = frame.cane.ravel() if frame.cane is not None else []
                points.writerow(
                    row
                    + [f"{x:.6f}" for x in [*p[TRACK].ravel(), *frame.focus, *cane]]
                    + [""] * (6 - len(cane))
                )
    q = V(q)
    speed = np.linalg.norm(np.diff(q, axis=0), axis=-1)
    residual = np.linalg.norm(q[1:-1] - (q[:-2] + q[2:]) / 2, axis=-1)
    jumps = speed.max((1, 2)) > LIMIT
    jumps[:-1] |= residual.max((1, 2)) > ERROR
    result = dict(
        case=t.name,
        frames=t.count,
        plant_samples=support_samples,
        slip_mm=1000 * drift,
        plane_mm=1000 * gap,
        through_mm=1000 * penetration,
        knee_min=min(flex),
        knee_max=max(flex),
        step_mm=1000 * speed.max(),
        residual_mm=1000 * residual.max(),
        pops=int(jumps.sum()),
        palm_mm=1000 * palm,
        cane_mm=1000 * tip,
        lintel_mm=1000 * lintel if lintel != 10 else "",
    )
    ok = (
        gap <= 0.005
        and drift <= 0.003
        and penetration <= 0.005
        and min(flex) >= 5
        and max(flex) <= 15
        and not np.any(jumps)
        and palm <= 0.003
        and tip <= 0.003
        and lintel > 0
    )
    result["pass"] = int(ok)
    return {
        k: round(float(v), 5) if isinstance(v, (float, np.floating)) else v
        for k, v in result.items()
    }


def matrix():
    for i, p in enumerate(PROFILES):
        for ground in GROUNDS:
            a = walk(ground, 4, p)
            yield Take(f"{ground}-{i+1}", (a,), (0,), a.frames, 0.0, 0.0)


def export(directory, matrix_only=False):
    output = Path(directory)
    output.mkdir(exist_ok=True, parents=True)
    title = "matrix" if matrix_only else "checks"
    results = []
    with (output / (title + ".csv")).open("w", newline="") as dst:

        def record(t, writer):
            r = inspect(t, writer)
            results.append(r)
            if len(results) == 1:
                csv.writer(dst, lineterminator="\n").writerow(r)
            csv.writer(dst, lineterminator="\n").writerow(r.values())
            print(*r.values(), flush=True)
            dst.flush()

        if matrix_only:
            for t in matrix():
                record(t, None)
        else:
            with (output / "tracks.csv").open("w", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(
                    [
                        "case",
                        "frame",
                        "actor",
                        "lockL",
                        "lockR",
                        *[
                            name + "_" + axis
                            for name in NAMES + ["focus", "tip", "grip"]
                            for axis in "xyz"
                        ],
                    ]
                )
                for name in CASES:
                    record(take(name), writer)
    if not all(row["pass"] for row in results):
        raise AssertionError("outside limits")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--matrix", action="store_true")
    args = parser.parse_args()
    export(args.output, args.matrix)
