"""Kinematics and timing checks on exported three-dimensional points."""

from acting import *
from itertools import product
import csv, tempfile


def save(name, cols, rows):
    with (ROOT / "results" / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols.split())
        for row in rows:
            w.writerow([round(float(v), 7) if isinstance(v, (float, np.floating)) else v for v in row])


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    return v / np.maximum(1e-12, norm(v)[..., None])


def dot(a, b):
    return (a * b).sum(-1)


def angle(a, b):
    return np.rad2deg(np.arccos(np.clip(dot(unit(a), unit(b)), -1, 1)))


def backward(seg, root):
    first = seg[..., 0, :]
    tangent = unit(first - root * dot(first, root)[..., None])
    angles = np.arctan2(dot(seg, root[..., None, :]), dot(seg, tangent[..., None, :]))
    angles = np.degrees(np.unwrap(angles, axis=-1))
    return min(np.min(np.diff(angles, axis=-1)), angles[..., 0].min())


def regression():
    for sequence, want in [([31, 82, 108], 26), ([32, 90, 79], -11), ([-8, 4, 6], -8), ([5, 5, 4], -1)]:
        t = np.radians(sequence)
        test = np.stack([np.cos(t), np.zeros(3), np.sin(t)], axis=1)
        assert abs(backward(test, np.array([0.0, 0.0, 1.0])) - want) < 0.00001


def frame_tests(a):
    p = a.points.astype(float)
    assert p.shape == (round(FPS * a.duration), 2, 68, 3) and np.isfinite(p).all()
    soles = p[:, :, 14:16]
    slip = norm(soles - soles[:1]).max() * 1000
    gap = np.max(np.abs(soles[..., 2])) * 1000
    assert slip <= 3 and gap < 1e-4
    flex = angle(p[:, :, 20:22] - p[:, :, 18:20], p[:, :, 22:24] - p[:, :, 20:22])[:, a.modes == 1]
    knees = ["", ""]
    if flex.size:
        knees = [flex.min(), flex.max()]
        assert 5 <= knees[0] <= knees[1] <= 12, knees
    palm = unit(p[:, :, 12:14] - p[:, :, 10:12])
    front = unit(p[:, :, 66:68] - p[:, :, 12:14])
    forearm = unit(p[:, :, 10:12] - p[:, :, 8:10])
    deflection = angle(palm, forearm)
    side = np.degrees(np.arcsin(np.clip(dot(forearm, np.cross(front, palm)), -1, 1)))
    assert np.max(abs(side)) <= 25 and np.max(deflection) <= 25
    digits = p[:, :, 24:64].reshape(len(p), 2, 2, 5, 4, 3)
    seg = unit(np.diff(digits, axis=-2))
    root = front[:, :, :, None, :]
    # Signed bend relative to the palm side, not an unsigned angle between bones.
    # A closed fingertip can pass 90 degrees. Use both coordinates of its bend plane.
    minimum = backward(seg, root)
    assert minimum >= -5, minimum
    dv = np.diff(p, axis=0)
    speed = norm(dv)
    acceleration = norm(np.diff(dv, axis=0))
    jump = int((speed > 0.100).any(axis=(1, 2)).sum() + (acceleration > 0.033).any(axis=(1, 2)).sum())
    # A single spike with a reversal also counts, independent of overall velocity.
    jump += int(
        ((dot(unit(dv[1:]), unit(dv[:-1])) < -0.75) & (np.minimum(speed[1:], speed[:-1]) > 0.008))
        .any(axis=(1, 2))
        .sum()
    )
    assert jump == 0, (speed.max(), acceleration.max(), jump)
    upper = norm(p[:, :, 8:10] - p[:, :, 6:8])
    lower = norm(p[:, :, 10:12] - p[:, :, 8:10])
    assert max(np.ptp(upper, axis=0).max(), np.ptp(lower, axis=0).max()) < 0.000002
    return [
        len(p),
        *knees,
        max(0.0, -minimum),
        np.max(abs(side)),
        deflection.max(),
        slip,
        gap,
        speed.max() * 1000,
        acceleration.max() * 1000,
        jump,
    ]


def timing(a):
    seen = []
    for m in a.marks:
        # First sampled right-arm deviation after removing the root and shoulder motion.
        k = m["who"]
        j0 = round(m["start"] * 24)
        baseline = a.state[0, k, 38:47]
        away = norm(a.state[:, k, 38:47] - baseline) > 1e-4
        starts = np.flatnonzero(away & ~np.r_[False, away[:-1]])
        f = starts[np.argmin(abs(starts - j0))]
        lead = m["accent"] - a.t[f]
        assert 0.1 <= lead <= 0.3, (m, lead)
        maximum = round((m["start"] + 0.468 * m["span"]) * FPS)
        key = a.state[maximum, k, 28:].reshape(2, 10)[:, :9]
        for before, pose, name in seen:
            if a.t[f] - before < 30:
                assert m["motif"] != name and np.max(abs(key - pose)) > 3, (name, m["motif"])
        seen.append((a.t[f], key, m["motif"]))
        yield [k, m["motif"], m["word"], m["score"], m["accent"], m["start"], f, a.t[f], lead]


def longtest(k, folder):
    spec = json.loads((ROOT / "examples" / (k + ".json")).read_text())
    words = spec["words"]
    spec["words"] = [
        dict(w, start=w["start"] + i * 10, end=w["end"] + i * 10) for i in range(6) for w in words
    ]
    filename = Path(folder) / "minute.wav"
    with (
        wave.open(str(ROOT / "examples" / (k + ".wav")), "rb") as src,
        wave.open(str(filename), "wb") as output,
    ):
        output.setparams(src.getparams())
        output.writeframes(src.readframes(src.getnframes()) * 6)
    a = Pair(filename, spec)
    measured = list(timing(a))
    times = [q[-2] for q in measured]
    counts = [sum(t <= q < t + 10 for q in times) for t in a.t if t <= 50]
    assert len(measured) > 6
    if k in ["tell", "pray", "comfort"]:
        assert min(counts) >= 1 and max(counts) <= 3
    return [k, len(measured), min(counts), max(counts), *frame_tests(a)]


COLS = "frames min_knee_deg max_knee_deg max_backward_deg max_wrist_side_deg max_wrist_total_deg slip_mm sole_gap_mm step_mm second_difference_mm jumps"


def audit():
    regression()
    rows = []
    events = []
    long = []
    control = []
    trial = []
    for k in KINDS:
        a = make(k)
        rows.append([k, *frame_tests(a)])
        events.extend([k, *r] for r in timing(a))
        b = make(k, 4124 + KINDS.index(k))
        assert np.array_equal(a.state[:, :, :28], b.state[:, :, :28])
        trial.append([k, 4124 + KINDS.index(k), *frame_tests(b)])
        for m, n in zip(a.marks, b.marks):
            control.append([k, m["word"], m["accent"], m["start"], n["start"]])
        with tempfile.TemporaryDirectory() as folder:
            long.append(longtest(k, folder))
    save("measure", "intent " + COLS, rows)
    save("timing", "intent actor motif word score accent_s start_s first_frame first_s lead_s", events)
    save("minute", "intent gestures min_in_10s max_in_10s " + COLS, long)
    save("control", "intent seed " + COLS, trial)
    save("control-times", "intent word accent_s matched_s random_s", control)
    rows = []
    for k, posture, body, carry in product(KINDS, POSES, BODY, THINGS):
        meta = json.loads((ROOT / "examples" / (k + ".json")).read_text())
        meta["actors"][0].update(body=body, posture=posture, carry=carry)
        meta["actors"][1]["posture"] = posture
        a = Pair(ROOT / "examples" / (k + ".wav"), meta)
        rows.append([k, posture, body, carry, *frame_tests(a)])
        assert len(list(timing(a))) == len(a.marks)
    save("grid", "intent posture body carry " + COLS, rows)
    print("grid", len(rows))


if __name__ == "__main__":
    audit()
