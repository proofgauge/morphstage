"""Test full caches at 24 Hz, including both temporal neighbours of the cut."""

import argparse
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from contact_fit import distances, regions
from measures import flex
from motion import export, table
from perform import KEYS, Capture
from rig import V
from wardrobe import dressed


def length(d):
    return np.sqrt(np.einsum("ij,ij->i", d, d))


def spikes(a, b, c, scale):
    v, w = b - a, c - b
    dist1, dist2, dist3 = length(v), length(w), length(c - a)
    reversal = 0.5 * (dist1 + dist2 - dist3)
    midpoint = 0.5 * length(v - w)
    kick = (np.minimum(dist1, dist2) > 0.003) & (dist3 < 0.001)
    return np.array(
        [
            np.count_nonzero(reversal > 0.030 * scale),
            np.count_nonzero(midpoint > 0.065 * scale),
            np.count_nonzero(kick),
            reversal.max() * 1000,
            midpoint.max() * 1000,
        ]
    )


def advance(walk, T):
    if not walk:
        return V([0.0, 0.0, 0.0])
    z = walk.speed * T
    return V(
        [0.0, z * (walk.grade + walk.riser / walk.pitch) if hasattr(walk, "terrain") else 0.0, z]
    )


def inspect_take(take, tracks, results, bad):
    n = take.frames
    for i, (score, fs, r) in enumerate(zip(take.tracks, tracks, results)):
        w = score.actor
        walk = score.clips[0].walk
        p = np.array([f.joints for f in fs])
        offset = advance(walk, n / 24)
        tally = np.zeros((3, 5))
        count = 0
        pad = []
        finger = []
        hem = []
        chest = []
        tilt = []
        jmask = ((w.labels >= 11) & (w.labels <= 31)) | ((w.labels >= 35) & (w.labels <= 55))
        indices = np.where(jmask)[0]

        def require(condition, label):
            if not condition:
                bad.append(dict(track=i, criterion=label))

        def points(idx):
            scene = dressed(score, fs[idx % n], i)
            hair = scene.parts[2][0]
            fabric = np.concatenate([a for a, _, _ in scene.parts[3:]])
            surface = fs[idx % n].body
            return [
                np.asarray(v, dtype="f") + np.float32(offset * (idx // n))
                for v in (surface, np.concatenate((scene.parts[1][0], hair)), fabric)
            ]

        a, b = points(-1), points(0)
        foot = np.concatenate(list(w.soles.values()))
        sole_gap = []
        for k, f in enumerate(fs):
            c = points(k + 1)
            for group, (x, y, z) in enumerate(zip(a, b, c)):
                require(np.isfinite(y).all(), "nonfinite surface")
                stats = spikes(x, y, z, w.scale)
                tally[group, :3] += stats[:3]
                tally[group, 3:] = np.maximum(tally[group, 3:], stats[3:])
            count += sum(map(len, b))
            if take.name == "hug":
                hem.append(b[2][:52])
            a, b = b, c
            if take.name != "run" and not (take.name == "lift" and i):
                soles = f.body[foot]
                floor = walk.terrain(soles) if hasattr(walk, "terrain") else 0.0
                sole_gap.append((soles[:, 1] - floor).min())
            if take.case == "wait2":
                for s, h in w.hands.items():
                    j = 9 if s > 0 else 33
                    target = (w.labels >= j) & (w.labels <= j + 1)
                    d = distances(w, f.body, s, cKDTree(f.body[target]))
                    pad.append(d[0][0])
                    finger.append(d[1][0])
            if len(tracks) == 2:
                g = tracks[1 - i][k]
                other = take.tracks[1 - i].actor
                if take.name in ("hug", "shoulder", "assist"):
                    for actor, s, key, normal, amount, _ in take.links(f.progress):
                        if i != actor or amount < 0.99999 or (take.name == "assist" and not i):
                            continue
                        area = {"hug": "back", "assist": "support", "shoulder": "upper"}[take.name]
                        tree = cKDTree(g.body[regions(other, area)])
                        d = distances(w, f.body, s, tree)
                        pad.append(d[0][0])
                        finger.append(d[1][0])
                if take.name == "lift" and not i and f.progress >= 0.69:
                    spine = f.joints[4] - f.joints[0]
                    tilt.append(np.degrees(np.arctan2(-spine[2], spine[1])))
                    chest.append(
                        cKDTree(f.body[(w.labels >= 1) & (w.labels <= 3)])
                        .query(g.body[other.labels <= 3])[0]
                        .min()
                    )
        require(tally[:, :3].sum() == 0, "point return or midpoint")
        if sole_gap:
            require(np.max(np.abs(sole_gap)) <= 0.003, "sole height")
        r.update(
            case=take.case,
            seconds=n / 24,
            source=score.driver.key,
            points=count,
            hand_points=len(indices) * n,
            sole_max_mm=round(float(np.max(sole_gap)) * 1000, 3) if sole_gap else "",
            palm_max_mm=round(1000 * max(pad), 2) if pad else "",
            finger_max_mm=round(1000 * max(finger), 2) if finger else "",
            chest_max_mm=round(1000 * max(chest), 2) if chest else "",
            back_deg=round(float(np.mean(tilt)), 4) if tilt else "",
            hem_travel_mm=round(float(np.ptp(hem, axis=0).max()) * 1000, 3) if hem else "",
            speed_m_s=round(float(offset[2] * 24 / n), 4),
            shift_window_mm="",
            loaded_lo="",
            loaded_hi="",
        )
        for group, stats in zip(("body", "head_hair", "fabric"), tally):
            for label, value in zip(
                ("reversal_count", "midpoint_count", "return_count", "reverse_mm", "mid_mm"), stats
            ):
                r[group + "_" + label] = round(float(value), 4)
        if take.name == "wait":
            x = np.tile(p[:, 0, 0], 2)
            size = min(n, 8 * 24)
            shift = min(np.ptp(x[j : j + size]) for j in range(n))
            r["shift_window_mm"] = round(float(shift) * 1000, 2)
            require(shift > 0.027, "weight transfer")
        if take.case == "run":
            require(3 <= r["speed_m_s"] <= 3.5, "speed")
        if take.case in ("stairs", "slope", "assist"):
            step = np.floor(np.arange(n) / 24 / walk.dt + 1e-9).astype(int)
            knees = np.where(step % 2, flex(p, 56), flex(p, 60))
            r["loaded_lo"] = round(float(knees.min()), 4)
            r["loaded_hi"] = round(float(knees.max()), 4)
            require(np.all((knees >= 5) & (knees <= 12)), "loaded knee")
        if hem:
            require(r["hem_travel_mm"] < 0.01, "floor hem")
        if tilt:
            require(np.max(np.abs(np.array(tilt) - 10)) < 0.01, "spine angle")


def run(case):
    key, seconds, *sizes = case
    take = Capture(*case)
    rows, bad = export(take, diagnostic=True)
    for r in rows:
        r["issues"] = len(bad)
    print(
        case,
        len(bad),
        str(bad[:1])[:200],
        [
            (
                r["palm_max_mm"],
                r["finger_max_mm"],
                r["chest_max_mm"],
                [r[k] for k in r if k.endswith("_count")],
            )
            for r in rows
        ],
        flush=True,
    )
    return rows


def cases(times):
    for t in times:
        for key in KEYS:
            yield key, t
        for x, y in [(1.6, 1.8), (1.8, 1.6)]:
            yield "shoulder", t, x, y


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--seconds", nargs="+", type=float, default=[3, 6, 20])
    args = ap.parse_args()
    rows = []
    with Pool(args.jobs) as pool:
        for track in pool.imap(run, cases(args.seconds)):
            rows.extend(track)
    table(rows, args.out)
    if any(r["issues"] for r in rows):
        raise SystemExit("Rejected cases")
