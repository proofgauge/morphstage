"""Numerical checks on the rig and the same clothed meshes used in each shot."""

from inspect_meal import *
import csv


def test(a, threads=4):
    k = a.action
    log, stats = audit(a, threads=threads)
    assert np.isfinite(a.j).all() and np.isfinite(a.obj).all()
    assert np.all(log[:, 0] == a.n * (a.n - 1) // 2)
    assert log[:, [1, 2, 3, 4, 5, 7]].sum() == 0, (k, a.n, "intersections")
    held = np.sum(a.hold >= 0)
    assert 0 < held == log[:, 6].sum()
    assert stats[:, 0].max() <= 5 and stats[:, 1].max() <= 7
    assert stats[:, 2].min() > 0
    joints = np.r_[0:15, 16:18, 21:43, 46:68]
    movement = np.linalg.norm(np.diff(a.j[:, :, joints], axis=0), axis=-1)
    step = movement.max() * 1000
    assert step < 40, (k, a.n, step)
    error = 0
    for j, h, d in [(7, 66, 0.31), (8, 67, 0.31), (66, 16, 0.271), (67, 41, 0.271)]:
        error = max(error, np.max(abs(np.linalg.norm(a.j[:, :, j] - a.j[:, :, h], axis=-1) - d)))
    assert error < 1e-6, (k, error)
    if a.mode == 0:
        assert np.max(np.ptp(a.j[:, :, 67], axis=0)) < 1e-8
        assert np.max(abs(a.j[:, :, 67, 2] - 0.046 - 0.028)) < 1e-7
    peaks = a.e[0, :, 9]
    assert len(set(peaks.round(3))) == a.n and np.all(a.e[:, 1:, 7].max(0) > 0.65)
    # Verify that a listener actually turns towards the speaker. Guests already
    # facing the speaker may only need the eyes and a small head movement.
    yaw = a.e[:, :, 0]
    turned = 0
    for j, (x, y, turn) in enumerate(a.places):
        if not j:
            continue
        local = rot(-turn, vec(a.lead - x, -y, 0))
        angle = np.arctan2(local[0], -local[1])
        if abs(angle) < 0.14:
            continue
        p = a.e[:, j, 7].argmax()
        if abs(yaw[p, j] - angle) < abs(yaw[0, j] - angle):
            turned += 1
    assert turned > 0, (k, a.n)
    bend = 0
    for i, f, key, sign, start, end, *_ in a.catches:
        u = (a.t >= start) & (a.t <= end)
        w = a.j[u, i, 16 + 25 * f]
        reach = unit(w - a.j[u, i, 66 + f])
        palm = unit(a.j[u, i, 17 + 25 * f] - w)
        bend = max(bend, np.rad2deg(np.arccos(np.clip(np.min((reach * palm).sum(axis=1)), -1, 1))))
    assert bend < 80, bend
    overlap = 0
    if k in ["offer", "drink"]:
        A = a.hold[:, 0, 0] >= 0
        B = a.hold[:, 1, 1] >= 0
        overlap = np.sum(A & B)
        assert overlap >= 8 and np.all((A | B)[A.argmax() : np.where(B)[0][-1] + 1])
        if k == "offer":
            assert np.allclose(a.prop["loafR"][:, 1:4] - a.prop["loafL"][:, 1:4], X * 0.136)
        else:
            assert np.all(a.hold[A & B, 0, 0] == a.hold[A & B, 1, 1])
    if k == "split":
        s = a.prop["loafR"][:, 1] - a.prop["loafL"][:, 1] - 0.136
        assert np.max(abs(s[a.t < 2.51])) < 1.0e-7 and s[a.t > 3.23].min() > 0.121
    for label, start, end, emit, receive in a.sockets:
        on = (a.t >= start) & (a.t <= end)
        v = (emit - receive)[on]
        assert len(v) > 3 and np.linalg.norm(v[:, :2], axis=1).max() < 0.010
        if label == "mouth":
            assert np.linalg.norm(v, axis=1).max() < 1e-6
        elif label == "dip":
            assert v[:, 2].max() < 0
        else:
            assert v[:, 2].min() > 0.05
    return [
        k,
        a.n,
        len(a.t),
        *log[:, :8].sum(0),
        round(stats[:, 0].max(), 5),
        round(stats[:, 1].max(), 5),
        round(stats[:, 2].min(), 4),
        round(step, 4),
        round(error * 1000, 8),
        round(bend, 3),
        overlap,
        turned,
    ]


def fail_if_blind():
    # Inject intersecting bodies, an unreachable grip, and a tray through a sleeve.
    for defect in ["twins", "float", "tray"]:
        a = Plan("split", 3)
        a.t = a.t[40:41]
        a.hold = a.hold[40:41].copy()
        a.j = a.j[40:41].copy()
        a.e = a.e[40:41].copy()
        a.obj = a.obj[40:41].copy()
        if defect == "twins":
            a.j[:, 1] = a.j[:, 0] + X * 0.033
        if defect == "float":
            a.j[:, 0, 16:18] += Y * 0.097
            a.j[:, 0, 21:41] += Y * 0.097
        if defect == "tray":
            a.obj[0, 0, 1:4] = 0.5 * (a.j[0, 0, 7] + a.j[0, 0, 66])
        r, s = audit(a, threads=1)
        assert {"twins": r[0, 1] > 0, "float": s[0, 0] > 5, "tray": r[0, 2] > 0}[defect]


def scan(threads):
    dest = ROOT / "results/geometry.csv"
    with dest.open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "scene people frames body_pairs body_overlap sleeve_dish hand_prop forearm_prop arm_table held_hand_frames hand_or_forearm_head tip_gap_mm depth_mm sleeve_clearance_mm step_mm bone_error_mm wrist_deg dual_grip_frames turned".split()
        )
        for k in SCENES:
            for n in range(3, 14):
                out.writerow(test(Plan(k, n), threads))
                f.flush()
    fail_if_blind()
    print("66 conditions and 3 sensitivity tests passed")


if __name__ == "__main__":
    scan(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
