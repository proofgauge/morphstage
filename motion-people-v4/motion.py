"""Export and verify full surface and joint caches, one or two actors at 24 Hz."""

from pathlib import Path
import argparse
import csv
import numpy as np
from human import Profile
from audit import Audit, summary, problems
from score import FPS
from partners import Take, PAIR, attachment
from touch import gap
from rig import V, unit
from cues import ink
from scipy.spatial import cKDTree

ACTIONS = (
    "walk",
    "run",
    "gate",
    "cane",
    "jar",
    "jar_rest",
    "wait",
    "talk",
    "sit",
    "rise",
    "kneel",
    "write",
    "wrap",
    "knead",
    *PAIR,
)

JOIN = [("walk", 5.5), ("stop", 3.0), ("sit", 3.5), ("write", 8.0)]


def program(name, seconds):
    if name == "joined":
        return JOIN
    if ":" not in name:
        if name not in ACTIONS:
            raise ValueError(f"Use one of {', '.join(ACTIONS)} or joined")
        return [(name, seconds)]
    return [(action, float(t)) for action, t in (s.split(":") for s in name.split(","))]


def export(take, dest=None, report=None, diagnostic=False):
    if (dest and dest.exists()) or (report and report.exists()):
        raise FileExistsError("Choose unused output paths")
    tracks = list(zip(*take))
    if not tracks or any(len(fs) != take.frames for fs in tracks):
        raise ValueError("Empty or unequal tracks")
    data = {"fps": FPS}
    results = []
    rows = []
    bad = []
    crossings = 0
    if len(tracks) == 2:
        from surface import Between

        test = Between(take.w, take.b.actor)
        for i, (a, b) in enumerate(zip(*tracks)):
            hits = test.pair(a.body, b.body)
            if len(hits):
                crossings += 1
                bad.append(
                    {
                        "frame": i,
                        "between": len(hits),
                        "regions": [
                            np.unique(actor.labels[actor.skin[column]]).tolist()
                            for actor, column in zip([take.w, take.b.actor], hits.T)
                        ],
                    }
                )
    for k, (score, fs) in enumerate(zip(take.tracks, tracks)):
        w = score.actor
        r = Audit(w).check(score, fs)
        metrics = summary(r)
        metrics["cross_frames"] = crossings if not k else ""
        bad.extend(problems(r))
        for detail in r:
            detail["track"] = k
            if detail["slip_mm"] > 3:
                bad.append(detail)
            if (
                not (take.name in ("run", "gate") or (take.name == "lift" and k == 1))
                and detail["floor_mm"] > 1.5
            ):
                bad.append(detail)
        rows.extend(r)
        p = V([f.joints for f in fs])
        knees = p[:, [57, 61]]
        delta = lambda a: round(
            float(np.linalg.norm(np.diff(a, axis=0), axis=-1).max()) * 1000, 4
        )
        metrics["knee_world_mm"] = delta(knees)
        metrics["knee_pelvis_mm"] = delta(knees - p[:, 0:1])
        metrics["shift_mm"] = round(float(np.ptp(p[:, 0, 0])) * 1000, 4)
        metrics["step_m"] = metrics["stance_min_deg"] = metrics["stance_max_deg"] = ""
        metrics["contact_samples"] = 0
        metrics["gap_mm"] = metrics["depth_mm"] = ""
        clip = score.clips[0]
        if clip.walk and not hasattr(clip.walk, "terrain"):
            tr = clip.walk
            flex = []
            steps = []
            for j in (56, 60):
                ab, bc = np.diff(p[:, j : j + 3], axis=1).transpose(1, 0, 2)
                angle = np.rad2deg(
                    np.arccos(
                        np.clip(
                            (ab * bc).sum(1)
                            / np.linalg.norm(ab, axis=1)
                            / np.linalg.norm(bc, axis=1),
                            -1.0,
                            1.0,
                        )
                    )
                )
                phase = (np.arange(take.frames) / FPS / tr.dt + (j == 56)) % 2
                flex.extend(angle[phase < (tr.lift_end if tr.run else 1)])
            for step in range(int((take.frames - 1) / FPS / tr.dt) + 1):
                t = step * tr.dt
                side = 1 if step % 2 == 0 else -1
                steps.append(tr.sample(t)[2][side][0][2] * w.scale)
            if len(steps) > 1:
                metrics["step_m"] = round(float(np.mean(np.diff(steps))), 5)
            metrics["stance_min_deg"] = round(min(flex), 4)
            metrics["stance_max_deg"] = round(max(flex), 4)
        contact = []
        if len(tracks) == 2 and k == 0:
            for pair in zip(*tracks):
                contact.extend(take.connect(pair, True))
        if take.name in ("sit", "rise"):
            for f in fs:
                u = f.progress if take.name == "sit" else 1 - f.progress
                if 0.49 <= u <= 0.86:
                    A = w, f.body, f.joints
                    contact.append(
                        gap(
                            A,
                            A,
                            ("hand", -1),
                            ("leg", -1),
                            unit(V([0, 1, 0.49])),
                            step=0.00071,
                        )
                    )
        if take.name == "wait" and score.wait == 3:
            for f in fs:
                a = w, f.body, f.joints
                contact.append(
                    gap(
                        a,
                        a,
                        ("hand", 1),
                        ("hand", -1),
                        V([0.0, 1.0, 0.0]),
                        step=0.00071,
                    )
                )
        if take.name == "wait" and score.wait == 0:
            for f in fs:
                if f.name == "wait":
                    for lo, hi in [(-0.018, 0.03), (0.081, 0.171)]:

                        def points(s):
                            hand = w.hands[s]
                            return f.body[hand.dst[(hand.s >= lo) & (hand.s <= hi)]]

                        contact.append(cKDTree(points(1)).query(points(-1))[0].min())
        if contact and not np.isfinite(contact).all():
            raise ValueError("Missing or invalid contact")
        if contact:
            metrics["contact_samples"] = len(contact)
            metrics["gap_mm"] = max(0, max(contact) * 1000)
            metrics["depth_mm"] = max(0, -min(contact) * 1000)
            if max(abs(V(contact))) > 0.005:
                bad.append({"contact": (min(contact), max(contact))})
        if (
            take.name == "walk"
            and not hasattr(clip.walk, "terrain")
            and w.age == 25
            and abs(w.height - 1.70) < 1.0e-6
            and abs(clip.walk.speed - 1.2) < 1.0e-6
        ):
            if (
                metrics["knee_pelvis_mm"] >= 40
                or metrics["stance_min_deg"] < 5
                or metrics["stance_max_deg"] > 12
                or not 0.65 <= metrics["step_m"] <= 0.72
            ):
                bad.append({"stride": metrics["knee_pelvis_mm"]})
        from measures import inspect

        inspect(take, score, fs, metrics, bad)
        results.append(
            dict(
                action=take.name,
                track=k,
                age=w.age,
                height=w.height,
                **{
                    a: round(float(b), 5) if isinstance(b, (float, np.floating)) else b
                    for a, b in metrics.items()
                },
            )
        )
        if dest:
            fields = dict(
                scale=w.scale,
                body=V([f.body for f in fs]),
                joints=p,
                object_position=V([f.object_pos for f in fs]),
                object_axes=V([f.object_rot for f in fs]),
                prop=V([f.prop for f in fs]),
                action=V([f.name for f in fs]),
                contacts=V(
                    [
                        [
                            (
                                f.body[w.soles[s], 1]
                                - (
                                    clip.walk.terrain(f.body[w.soles[s]])
                                    if hasattr(clip.walk, "terrain")
                                    else 0
                                )
                            ).min()
                            <= 0.0015
                            for s in (-1, 1)
                        ]
                        for f in fs
                    ]
                ),
            )
            if not k:
                objects, coords, axes = zip(
                    *(attachment(take, frames) for frames in zip(*tracks))
                )
                fields.update(
                    prop=V(objects), object_position=V(coords), object_axes=V(axes)
                )
            data.update(
                {name + ("_b" if k else ""): val for name, val in fields.items()}
            )
    if hasattr(take, 'verify'):
        take.verify(tracks,results,bad)
    if report:
        table(rows, report)
    if bad and not diagnostic:
        raise ValueError(f"{len(bad)} issues. First {bad[0]}")
    if dest:
        if bad:
            raise ValueError("Cannot export a failed cache")
        if take.name == "write":
            marks = [ink(f.time) for f in tracks[0]]
            data["tip_local"] = V([pt for pt, mark in marks])
            data["tip_world"] = (
                data["tip_local"] + V([0, take.a.chair + 0.2975, 0.012])
            ) * take.w.scale
            data["writing"] = V([mark for pt, mark in marks])
        with dest.open("xb") as out:
            np.savez(out, **data)
    return results, bad


def table(rows, path):
    with Path(path).open("x", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--seconds", type=float, default=3.0)
    parser.add_argument("--age", type=float)
    parser.add_argument("--height", type=float)
    parser.add_argument("--shape", choices=["man", "woman", "adult", "mother"])
    parser.add_argument("--speed", type=float)
    parser.add_argument("--gesture", choices=range(6), type=int)
    parser.add_argument("--report", type=Path)
    import json

    parser.add_argument("--stoop", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument("--wait", type=int, choices=range(6))
    parser.add_argument("--path", type=json.loads)
    parser.add_argument("--stair", type=float, default=0.0)
    parser.add_argument("--slope", type=float, default=0.0)
    parser.add_argument("--hem", action=argparse.BooleanOptionalAction)
    args = parser.parse_args()
    profile = None
    if args.age is not None or args.shape or args.height:
        profile = Profile(
            args.age if args.age is not None else 25, args.shape or "adult", args.height
        )
    take = Take(
        args.action,
        args.seconds,
        profile,
        speed=args.speed,
        gesture=args.gesture,
        stoop=args.stoop,
        seed=args.seed,
        wait=args.wait,
        path=args.path,
        slope=args.slope,
        stair=args.stair,
        hem=args.hem,
    )
    print(export(take, args.dest, args.report)[0])
