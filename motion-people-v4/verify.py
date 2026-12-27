"""Require complete coverage and re-check acceptance thresholds in a matrix table."""

import argparse
import csv
from matrix import cases
from partners import PAIR


def validate(path):
    with open(path, newline="", encoding="utf8") as inp:
        data = list(csv.DictReader(inp))
    expect = {(a, p, t, k) for a, p, t in cases() for k in range(2 if a in PAIR else 1)}
    for r in data:
        name = r["case"]
        k = (name, r["profile"], int(r["seconds"]), int(r["track"]))

        def check(good, what):
            if not good:
                raise ValueError(f"{k} {what}")

        check(k in expect, "duplicate or unexpected")
        expect.remove(k)
        check(int(r["frames"]) == k[2] * 24, "frame count")
        for field in ("issues", "skin_hits", "seat_hits", "jumps", "cross_frames"):
            check(int(r[field] or 0) == 0, field)
        check(0 <= float(r["slip_mm"]) <= 3 and float(r["min_y_mm"]) >= 0, "support")
        if name not in ("run", "gate") and not (name == "lift" and k[3] == 1):
            check(float(r["max_y_min_mm"]) <= 1.5, "floor")
        if (name in PAIR and k[3] == 0) or name in ("sit", "rise", "wait0", "wait3"):
            check(int(r["contact_samples"]) > 0, "contacts")
        if int(r["contact_samples"]):
            check(
                0 <= float(r["gap_mm"]) <= 5 and 0 <= float(r["depth_mm"]) <= 5,
                "separation",
            )
        if name in ("walk", "lead", "jar", "run", "gate") or name.startswith("v"):
            check(all(float(r[f]) < -0.6 for f in ("corr_a", "corr_b")), "phase")
        if name in ("run", "gate"):
            check(15 <= float(r["knee_low"]) <= float(r["knee_high"]) <= 25, "push-off")
            check(70 <= float(r["elbow_low"]) <= float(r["elbow_high"]) <= 110, "elbow")
            check(0.2 <= float(r["flight"]) <= 0.3, "flight")
        if name in ("sit", "rise", "jar_rest", "wrap", "knead") or name.startswith(
            "wait"
        ):
            check(5 <= float(r["knee_low"]) <= float(r["knee_high"]) <= 12, "standing")
        if name == "wait0":
            check(60 <= float(r["elbow_low"]) <= float(r["elbow_high"]) <= 100, "join")
            check(
                5 <= float(r["belly_min_cm"]) <= float(r["belly_max_cm"]) <= 12, "waist"
            )
        if name == "assist" and k[3] or name == "shoulder" and not k[3]:
            check(float(r["below_cm"]) > 0, "raised elbow")
    if expect:
        raise ValueError(f"Missing {len(expect)} tracks including {min(expect)}")
    print(f"{len(data)} tracks, {sum(int(r['frames']) for r in data)} person frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("table")
    validate(parser.parse_args().table)
