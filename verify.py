"""Measure the transmitted surfaces, including each piece of the studio props."""

import argparse
import csv
from multiprocessing import Pool

import numpy as np

from anatomy import Hand
from sequence import KNOB, Sequence, handover
from studio import object_mesh
from surface import Contact

PROFILES = [
    (25, "f", "normal", 0.06, 5),
    (45, "m", "normal", 0.48, 2),
    (70, "m", "thin", 0.8, 3),
    (70, "f", "thin", 0.42, 6),
    (45, "f", "strong", 0.88, 1),
    (25, "m", "strong", 0.1, 7),
]
STUDIES = {
    "write": 2,
    "lamp": 1,
    "cloth": 0,
    "page": 3,
    "scroll": 5,
    "cane": 2,
    "bread": 4,
    "warm": 1,
    "pray": 3,
    "relax": 0,
}
# Units are millimetres at 24 fps. Test the reversal component separately
# from changes in speed so a one-frame outlier cannot hide on a fast arc.
LIMITS = {
    "gap_mm": 1.0,
    "compression_mm": 2.0,
    "midpoint_mm": 3.0,
    "reversal_mm": 1.2,
    "jerk_mm": 3.5,
}
HITS = (
    "penetration_frames",
    "skin_pairs",
    "other_hand_pairs",
    "prop_pairs",
    "angles_invalid",
    "jumps",
    "shakes",
)
FIELDS = [
    "pose",
    "age",
    "sex",
    "build",
    "work",
    "seed",
    "start",
    "frames",
    "hands",
    "digits",
    "nails",
    *LIMITS,
    *HITS,
    "pass",
]


class Stage:
    def __init__(self, seq, frame):
        self.points = []
        self.faces = []
        self.offset = 0
        object_mesh(self, seq, frame)
        if self.points:
            self.p = np.ascontiguousarray(np.concatenate(self.points), "f")
            self.f = np.ascontiguousarray(np.concatenate(self.faces), "i")

    def add(self, p, f, *extra):
        self.points.append(p)
        self.faces.append(f + self.offset)
        self.offset += len(p)


def norm(v):
    return np.sqrt(np.einsum("...i,...i->...", v, v))


def valid_angles(a):
    lo = np.array([[0.0, 22.0, 0.0, 1.0]] + [[-30.0, -7.0, 0.0, 0.0]] * 4)
    hi = np.array([[61.0, 163.0, 67.0, 75.0]] + [[26.0, 90.0, 105.0, 75.0]] * 4)
    return bool(np.all((a >= lo) & (a <= hi)))


def witnesses(seq, frame, p, index):
    # A single point on each distal pad gives a conservative upper bound
    # on the gap of that entire pad to the triangulated object.
    o = seq.prop
    if not o.contacts:
        return
    center, R = frame.props[min(index, len(frame.props) - 1)]
    if seq.name == "lamp":
        closed, released = handover(frame.u)
        if (index == 0 and released > 0) or (index == 1 and closed < 1):
            return
        if index == 1:
            o = seq.knob
            center = center + R @ KNOB * seq.s
    for digit in o.contacts:
        pad = p[seq.h.members[digit]]
        d = o.dist((pad - center) @ R @ o.R.T + o.center)
        yield pad[np.argmin(d)]


class Audit:
    def __init__(self, seq, start=0):
        self.seq = seq
        h = seq.h
        if len(h.groups) != 5 or len(h.nail_ranges) != 5 or seq.count < 1:
            raise ValueError("Incomplete hand")
        self.tree = Contact(
            np.concatenate(
                [h.v]
                + [
                    v[len(ix) :] @ h.R[j].T + h.orig[j]
                    for j, (ix, v, _) in enumerate(h.groups)
                ]
            ),
            h.tri,
        )
        # The lateral nail margins and roots are embedded in their own bed.
        # All other nail crossings, even nail against nail, are errors.
        self.nail_id = np.zeros(len(h.mat), int)
        for i, r in enumerate(h.nail_ranges, 1):
            self.nail_id[r] = i
        self.digit_id = self.nail_id.copy()
        self.digit_id[: len(h.v)] = h.dominant
        self.history = []
        self.summary = {
            "pose": seq.name,
            "age": h.age,
            "sex": h.sex,
            "build": h.build,
            "work": h.work,
            "seed": h.seed,
            "start": start,
            "frames": 0,
            "hands": seq.count,
            "digits": 5,
            "nails": 5,
        }
        self.summary.update(dict.fromkeys(LIMITS, 0.0))
        self.summary.update(dict.fromkeys(HITS, 0))

    def self_hits(self, p):
        pairs = self.tree(p)
        tri = self.seq.h.tri
        if not len(pairs):
            return 0
        a, b = np.sort(pairs, axis=1).T
        plate = self.nail_id[tri[b, 0]]
        own = (
            (plate > 0)
            & (self.nail_id[tri[a, 0]] == 0)
            & (self.digit_id[tri[a]] == plate[:, None]).all(1)
        )
        return int(np.count_nonzero(~own))

    def check(self, f):
        s = self.seq
        h = s.h
        if (
            len(f.hands) != s.count
            or np.shape(f.skeleton) != (s.count, 5, 4, 3)
            or not np.isfinite(f.skeleton).all()
        ):
            raise ValueError("Invalid hand or joint count")
        if not np.isfinite([f.squash, f.gap, f.clearance, f.nail]).all():
            raise ValueError("Invalid contact")
        # Round through the actual export unit and precision first.
        p = (np.asarray(f.hands) * 0.001).astype("f").astype(float) * 1000
        if not np.isfinite(p).all():
            raise ValueError("Invalid vertices")
        stage = Stage(s, f)
        out = dict.fromkeys(HITS, 0)
        out["angles_invalid"] = int(not valid_angles(f.angles))
        out["compression_mm"] = f.squash
        out["gap_mm"] = f.gap
        for j, hand in enumerate(p):
            out["skin_pairs"] += self.self_hits(hand)
            if stage.points:
                out["prop_pairs"] += len(self.tree.against(hand, stage.p, stage.f))
                for pt in witnesses(s, f, hand, j):
                    out["gap_mm"] = max(
                        out["gap_mm"], self.tree.gap(pt, stage.p, stage.f)
                    )
        if len(p) == 2:
            out["other_hand_pairs"] = len(self.tree.against(p[0], p[1], h.tri))
        out["penetration_frames"] = int(
            f.clearance < 0 or f.nail < 0 or out["prop_pairs"] > 0
        )
        out.update(midpoint_mm=0.0, reversal_mm=0.0, jerk_mm=0.0)
        v = p.reshape(-1, 3)
        if len(self.history) >= 2:
            a, b = self.history[-2:]
            out["midpoint_mm"] = float(norm(v - 2 * b + a).max() * 0.5)
            out["reversal_mm"] = float(
                (norm(v - b) + norm(b - a) - norm(v - a)).max() * 0.5
            )
            if len(self.history) == 3:
                out["jerk_mm"] = float(norm(v - 3 * b + 3 * a - self.history[0]).max())
        self.history = self.history[-2:] + [v]
        out["jumps"] = int(out["midpoint_mm"] > LIMITS["midpoint_mm"])
        out["shakes"] = int(
            out["reversal_mm"] > LIMITS["reversal_mm"]
            or out["jerk_mm"] > LIMITS["jerk_mm"]
        )
        for k in HITS:
            self.summary[k] += out[k]
        for k in LIMITS:
            self.summary[k] = max(self.summary[k], out[k])
        self.summary["frames"] += 1
        out["pass"] = int(
            not any(out[k] for k in HITS)
            and all(out[k] <= v for k, v in LIMITS.items())
        )
        return out

    def result(self):
        row = self.summary.copy()
        row["pass"] = int(
            row["frames"] >= 24
            and not any(row[k] for k in HITS)
            and all(row[k] <= v for k, v in LIMITS.items())
        )
        return {k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()}


def validate(case):
    name, num = case
    h = Hand(*PROFILES[num])
    seq = Sequence(h, name)
    a = Audit(seq)
    for i in range(seq.frames):
        out = a.check(seq.pose(i))
        if not out["pass"]:
            print(
                "failure",
                name,
                num,
                i,
                {k: round(v, 4) for k, v in out.items() if v},
                flush=True,
            )
    return a.result()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--output", default="measurements.csv")
    parser.add_argument(
        "--poses", nargs="+", choices=list(STUDIES), default=list(STUDIES)
    )
    args = parser.parse_args()
    cases = [(k, n) for k in args.poses for n in range(len(PROFILES))]
    cases.sort(key=lambda x: x[1] != STUDIES[x[0]])
    rows = {}
    with Pool(args.jobs) as pool, open(args.output, "x", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=FIELDS)
        writer.writeheader()
        for row in pool.imap_unordered(validate, cases):
            writer.writerow(row)
            dest.flush()
            rows[row["pose"], row["age"], row["sex"]] = row
            print(
                len(rows), row["pose"], row["age"], row["sex"], row["pass"], flush=True
            )
    if len(rows) != len(cases) or not all(row["pass"] for row in rows.values()):
        raise SystemExit(1)
