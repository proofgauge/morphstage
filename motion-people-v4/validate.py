"""Independent validation of the distributed acceptance matrix."""

import argparse
import csv
from pathlib import Path

from examine import KEYS, cases


def validate(path, times=(3, 6, 20)):
    expected = set()
    for name, t, *heights in cases(times):
        for i in range(len(KEYS[name])):
            expected.add(
                (name, t, i, heights[i] if heights else 1.70 if name == "shoulder" else None)
            )
    with path.open(encoding="utf8") as src:
        rows = list(csv.DictReader(src))
    for r in rows:
        name = r["case"]
        i = int(r["track"])
        t = float(r["seconds"])
        key = name, t, i, float(r["height"]) if name == "shoulder" else None

        def require(cond, label):
            if not cond:
                raise ValueError(f"{key} {label}")

        require(key in expected, "unexpected or duplicate")
        expected.remove(key)
        require(KEYS[name][i] == r["source"], "source")
        require(int(r["frames"]) == 24 * t, "clock")
        require(int(r["points"]) > 37105 * 24 * t and int(r["hand_points"]) > 0, "surface coverage")
        for column in ["issues", "skin_hits", "seat_hits", "jumps", "cross_frames"] + [
            k for k in r if k.endswith("_count")
        ]:
            require(float(r[column] or 0) == 0, column)
        require(0 <= float(r["slip_mm"]) <= 3 and 0 <= float(r["min_y_mm"]), "contact")
        if name != "run" and not (name == "lift" and i):
            require(0 <= float(r["sole_max_mm"]) <= 3 and float(r["max_y_min_mm"]) <= 1.5, "height")
        if name.startswith("wait"):
            require(float(r["shift_window_mm"]) > 27, "weight")
            require(5 <= float(r["knee_low"]) <= float(r["knee_high"]) <= 12, "knees")
        if name == "run":
            require(3 <= float(r["speed_m_s"]) <= 3.5, "speed")
            require(70 <= float(r["elbow_low"]) <= float(r["elbow_high"]) <= 110, "elbow")
            require(15 <= float(r["knee_low"]) <= float(r["knee_high"]) <= 25, "push-off")
            require(0.20 <= float(r["flight"]) <= 0.30, "flight")
            require(max(float(r[k]) for k in ("corr_a", "corr_b")) < -0.6, "opposition")
        if name in ("assist", "stairs", "slope"):
            require(5 <= float(r["loaded_lo"]) <= float(r["loaded_hi"]) <= 12, "stance")
        if name == "lift" and not i:
            require(
                abs(float(r["back_deg"]) - 10) < 0.01 and float(r["chest_max_mm"]) <= 5, "carry"
            )
        if name == "hug":
            require(float(r["hem_travel_mm"]) < 0.01, "hem")
        if name in ("wait0", "wait3") or (len(KEYS[name]) == 2 and not i):
            require(int(r["contact_samples"]) > 0, "contact count")
            require(0 <= float(r["gap_mm"]) <= 5 and 0 <= float(r["depth_mm"]) <= 5, "gap")
        if (name == "assist" and i) or (name == "shoulder" and not i):
            require(float(r["below_cm"]) > 0, "raised elbow")
    if expected:
        raise ValueError(f"Missing rows {expected}")
    print(
        len(rows),
        "tracks",
        sum(int(r["frames"]) for r in rows),
        "actor frames",
        sum(int(r["points"]) for r in rows),
        "point samples",
    )
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("table", type=Path)
    ap.add_argument("--seconds", type=float, nargs="+", default=[3, 6, 20])
    opt = ap.parse_args()
    validate(opt.table, opt.seconds)
