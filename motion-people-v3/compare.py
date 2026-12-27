"""Collect matching traces from two BUILT, locally checked out directories."""

import argparse
import csv
from pathlib import Path
import sys
import subprocess
import numpy as np
from samples import create, CLIPS, N


def measure(path, old):
    from pose import pose
    from measures import flex
    from touch import gap
    from rig import Z

    rows = []
    for k, (action, role, _) in enumerate(CLIPS[:N]):
        take = create(action, role, old)
        for j in range(0, 72, 2):
            frames = tuple(pose(s, s.clips[0], j) for s in take.tracks)
            if len(frames) == 2:
                take.connect(frames)
            for index, f in enumerate(frames):
                w = take.tracks[index].actor
                p = f.joints
                q = p - p[0]
                row = dict(
                    clip=k + 1, action=action, profile=role, frame=j, actor=index
                )
                for label, joint in [
                    ("wrist_a", 11),
                    ("wrist_b", 35),
                    ("ankle_a", 58),
                    ("ankle_b", 62),
                ]:
                    row[label] = q[joint, 2]
                for label, joint in [
                    ("knee_a", 56),
                    ("knee_b", 60),
                    ("elbow_a", 9),
                    ("elbow_b", 33),
                ]:
                    row[label] = flex(p[None], joint)[0]
                row["elbow_drop_cm"] = 100 * (
                    q[9, 1] - q[10, 1] if index else q[33, 1] - q[34, 1]
                )
                row["wrist_height_cm"] = 100 * q[11, 1]
                row["lateral_ankles_cm"] = 100 * abs(q[58, 0] - q[62, 0])
                row["air"] = int(
                    min(f.body[w.soles[s], 1].min() for s in [-1, 1]) > 0.0015
                )
                row["trunk_mm"] = ""
                if action in ("hug", "lift") and index == 0:
                    both = [
                        (s.actor, f.body, f.joints) for f, s in zip(frames, take.tracks)
                    ]
                    d = gap(*both, ("flank", 1), ("flank", -1), -Z, offset=p[3])
                    if abs(d) < 1:
                        row["trunk_mm"] = 1000 * d
                rows.append(row)
    with path.open("x", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary(paths, out):
    rows = []
    for label, path in zip(["v2", "v3"], paths):
        with open(path, newline="", encoding="utf8") as stream:
            data = list(csv.DictReader(stream))
        for k, idx in sorted({(int(r["clip"]), int(r["actor"])) for r in data}):
            a = [r for r in data if int(r["clip"]) == k and int(r["actor"]) == idx]

            def trace(key):
                return np.array([float(r[key]) if r[key] else np.nan for r in a])

            action = a[0]["action"]
            row = dict(
                version=label, clip=k, action=action, profile=a[0]["profile"], actor=idx
            )
            for field in (
                "corr_a",
                "corr_b",
                "knee_min",
                "elbow_min",
                "elbow_max",
                "flight",
                "standing_max",
                "elbow_drop_cm",
                "trunk_mid_mm",
                "ankle_span_end_cm",
                "wrist_rise_cm",
            ):
                row[field] = ""
            if action in ("walk", "lead", "jar", "run", "gate"):
                for axis in ("a", "b"):
                    row["corr_" + axis] = np.corrcoef(
                        trace("wrist_" + axis), trace("ankle_" + axis)
                    )[0, 1]
            knees = np.stack([trace("knee_a"), trace("knee_b")], 1)
            if action in ("run", "gate"):
                row.update(knee_min=knees.min(), flight=trace("air").mean())
            if action in ("run", "gate", "wait0"):
                elbow = np.r_[trace("elbow_a"), trace("elbow_b")]
                row.update(elbow_min=elbow.min(), elbow_max=elbow.max())
            if action in ("wait0", "sit", "rise", "knead", "wrap"):
                section = (
                    knees[:7]
                    if action == "sit"
                    else knees[-7:] if action == "rise" else knees
                )
                row["standing_max"] = section.max()
            if action == "assist" and idx or action == "shoulder" and not idx:
                row["elbow_drop_cm"] = trace("elbow_drop_cm").min()
            if action in ("hug", "lift") and not idx:
                row["trunk_mid_mm"] = trace("trunk_mm")[30 if action == "lift" else 18]
            if action == "lift" and idx:
                row["ankle_span_end_cm"] = trace("lateral_ankles_cm")[-1]
                row["wrist_rise_cm"] = (
                    trace("wrist_height_cm")[-1] - trace("wrist_height_cm")[0]
                )
            rows.append(
                {
                    key: round(float(v), 5) if isinstance(v, np.floating) else v
                    for key, v in row.items()
                }
            )
    with out.open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--reference", type=Path)
    ap.add_argument("--traces", choices=["old", "new"])
    opt = ap.parse_args()
    if opt.traces:
        if opt.traces == "old":
            if not opt.reference or not (opt.reference / "pose.py").is_file():
                ap.error("Specify a built reference directory")
            sys.path.insert(0, str(opt.reference.resolve()))
        measure(opt.folder / (opt.traces + ".csv"), opt.traces == "old")
    else:
        if not opt.reference:
            ap.error("Specify --reference")
        opt.folder.mkdir(parents=True)
        for name in ("old", "new"):
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    str(opt.folder),
                    "--reference",
                    str(opt.reference),
                    "--traces",
                    name,
                ],
                check=True,
            )
        summary(
            [opt.folder / "old.csv", opt.folder / "new.csv"],
            opt.folder / "comparison.csv",
        )
