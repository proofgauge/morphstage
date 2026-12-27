"""Secondary measurements on joints. Run next to the current or baseline package."""

from pathlib import Path
import sys
import csv
import numpy as np
from rig import Body, unit
from score import Score


def sample(w, name, duration, speed=None):
    score = Score(w, [(name, duration)], **({"speed": speed} if speed else {}))
    clip = score.clips[0]
    return clip, np.asarray([f.joints for f in score])


def measurements():
    try:
        from human import Profile
    except ImportError:
        Profile = None
    rows = []
    for age in (25, 78):
        if Profile:
            w = Body(profile=Profile(age, "man", 1.70))
        else:
            w = Body(1.70, age)
        clip, q = sample(w, "walk", 7, 1.2 if Profile and age == 25 else None)
        tr = clip.walk

        def put(metric, value, unit):
            rows.append(
                dict(
                    version=2 if Profile else 1,
                    age=age,
                    measurement=metric,
                    value=round(float(value), 6),
                    unit=unit,
                )
            )

        if Profile:
            stride = np.array(
                [
                    tr.sample(k * tr.dt)[2][1 if k % 2 == 0 else -1][0][2]
                    for k in range(5)
                ]
            )
        else:
            stride = np.array(tr.centers)[:5, 2]
        for i, x in enumerate(np.diff(stride)):
            put("step_" + str(i + 1), x * w.scale, "m")
        for origin, m in [("pelvis", q[:, 0:1]), ("world", 0)]:
            d = np.diff(q[:, [57, 61]] - m, axis=0)
            put("knee_delta_" + origin, np.linalg.norm(d, axis=2).max() * 1000, "mm")
        if Profile:
            for event, u in [("strike", 0), ("push", 1.077)]:
                put(
                    event + "_foot_pitch",
                    np.rad2deg(tr.sample(u * tr.dt)[2][1][2]),
                    "deg",
                )
        if age > 25:
            continue
        clip, q = sample(w, "wait", 8)
        put("wait_hip_range", np.ptp(q[:, 0, 0]) * 1000, "mm")
        put("hand_fore_aft_range", np.ptp(q[:, 11, 2]) * 1000, "mm")
        if Profile:
            for t, j in [(0, 60), (6.5, 56)]:
                first, second = np.diff(q[round(t * 24), j : j + 3], axis=0)
                put(
                    "rest_knee_" + str(j),
                    np.rad2deg(np.arccos(unit(first) @ unit(second))),
                    "deg",
                )
        clip, q = sample(w, "sit", 3)
        axis = q[:, 4] - q[:, 0]
        lean = np.rad2deg(np.arctan2(axis[:, 2], axis[:, 1]))
        put("sit_before_slide", lean[int(0.28 * (len(q) - 1))], "deg")
        put("sit_settled", lean[-1], "deg")
        clip, q = sample(w, "talk", 10)
        put("talk_hip_range", np.ptp(q[:, 0, 0]) * 1000, "mm")
        if Profile:
            from cues import ink

            a = [ink(frame / 24.0) for frame in range(336)]
            put(
                "writing_intervals",
                np.count_nonzero(np.diff(np.array([m for p, m in a], int)) > 0),
                "per_14s",
            )
            put("nib_min_x", min(p[0] for p, m in a) * 1000, "mm")
    return rows


if __name__ == "__main__":
    data = measurements()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)
