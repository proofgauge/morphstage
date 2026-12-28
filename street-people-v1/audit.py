"""Audit the emitted meshes, including loads. Fail closed when separation cannot be established."""

import csv
from street import make, FPS, ROOT, MODES, JOINTS
import numpy as np


def write(path, header, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def planted_errors(g, a):
    feet = a[:, :, 8:32].reshape((*g.support.shape, 4, 3))
    floor = a[:, :, 32:40].reshape((*g.support.shape, 4))
    # Measure displacement since contact began, not only differences between adjacent frames.
    start = g.support & ~np.concatenate([np.zeros_like(g.support[:1]), g.support[:-1]])
    initial = np.maximum.accumulate(start * np.arange(len(a))[:, None, None], axis=0)
    ref = feet[initial, np.arange(g.n)[None, :, None], np.arange(2)[None, None, :]]
    drift = np.linalg.norm(feet - ref, axis=-1).max(-1)
    return np.where(g.support, drift * 1000, 0), np.where(g.support, abs(floor).max(-1) * 1000, 0)


def audit(g):
    a, pairs = g.inspect()
    assert np.isfinite(a).all() and np.isfinite(g.points).all() and np.isfinite(g.keys).all()
    stance, contact = planted_errors(g, a)
    assert np.all(g.support.any(-1))
    d = np.linalg.norm(np.diff(g.points, axis=0), axis=-1)
    peak = d[:, :, [7, 8, 9, 15, 16, 17]].max()
    assert peak < 0.16 and d[:, :, 0].max() < 0.1 and d.max() < 0.26, (peak, d[:, :, 0].max(), d.max())
    # Look at each landmark in space, including ankles and knees hidden by a garment.
    coords = g.points.astype(float)
    mid = (coords[:-2] + coords[2:]) * 0.5
    residual = 1000 * np.linalg.norm(coords[1:-1] - mid, axis=-1)
    metres = np.linalg.norm(coords[-1, :, 0, :2] - coords[0, :, 0, :2], axis=-1)
    limit = np.where(metres > 1, 22, 12)
    assert (residual <= limit[None, :, None]).all(), (g.mode, residual.max())
    deviation = np.pad(residual.max((1, 2)), 1)
    # Compare actual cloth palette, trim and cut, plus stride/height, lifting and arm travel.
    looks = np.round(g.data[:, [6, 7, 8, *range(21, 30)]], 5)
    gait = np.array([[p["step"] / p["height_m"], p["lift"], p["swing"]] for p in g.people]).round(5)
    ix, jx = np.triu_indices(g.n, 1)
    same = (looks[ix] == looks[jx]).all(1) & (gait[ix] == gait[jx]).all(1)
    hips = g.points[:, :, 0]
    near = np.linalg.norm(hips[:, ix] - hips[:, jx], axis=-1) <= 10
    duplicates = (near & same).sum(1)
    rows = []
    for t in range(20):
        s = slice(t * FPS, (t + 1) * FPS)
        rows.append(
            [
                g.mode,
                g.n,
                t,
                len(a[s]),
                len(ix) * FPS,
                int(near[s].sum()),
                int(pairs[s].sum()),
                int((a[s, :, 6] < 0).sum()),
                round(float(a[s, :, 6].min()), 6),
                int(g.support[s].sum()),
                round(float(stance[s].max()), 7),
                round(float(contact[s].max()), 7),
                int(duplicates[s].sum()),
                int(g.events[s, :, 0].sum()),
                int(g.events[s, :, 1].sum()),
                int(g.events[s, :, 2].sum()),
                round(float(deviation[s].max()), 4),
            ]
        )
    if pairs.any():
        f, i, j = np.argwhere(pairs)[0]
        raise AssertionError((g.mode, "not separated", f, i, j))
    assert a[:, :, 6].min() >= 0 and (stance <= 3).all() and contact.max() <= 0.01
    assert a[:, :, 40:].min() > -1.0e-5 and not duplicates.any()
    return rows, a


def activity(g, a):
    def who(s):
        return next(p["id"] for p in g.people if p["action"] == s)

    first, other = who("brake"), who("pass")
    paused = g.speed[:, first] < 0.005
    gap = g.s[:, other] - g.s[:, first]
    lateral = abs(g.x[:, other] - g.x[:, first])
    crossing = np.argmin(abs(gap))
    assert paused.sum() >= FPS and abs(gap[crossing]) < 0.085 and gap[0] > 0 > gap[-1]
    assert lateral[crossing] > 0.9 and lateral[-1] < 0.52 and g.events[:, other, 0].any()
    assert g.events[:, who("wait"), 2].sum() >= FPS and g.events[:, :, 1].any()
    assert any(p["role"] == "door" and np.ptp(g.x[:, p["id"]]) > 0.62 for p in g.people)
    door = next(p["id"] for p in g.people if p["role"] == "door")
    hand = []
    for p in g.people:
        if p["role"] != "escort":
            continue
        i, j = p["id"], p["peer"]
        left = g.points[:, i, 17] - [0.037, 0, 0]
        right = g.points[:, j, 9] + [0.03, 0, 0]
        hand.append(np.linalg.norm(left - right, axis=1).max())
    assert hand and max(hand) < 1e-6
    lamps = [p for p in g.people if p["lamp"]]
    assert len(lamps) == (len(hand) + 2 if g.mode == "home" else 0)
    for p in lamps:
        i = p["id"]
        assert p["role"] in ("escort", "door")
        offset = (g.points[:, i, 18] - g.points[:, i, 9]) * (1.72 / p["height_m"])
        assert np.max(abs(offset[:, 2] - 0.143)) < 1e-5
        assert np.max(abs(np.linalg.norm(offset[:, :2], axis=1) - 0.109)) < 1e-5
    steps, grade, tight = g.road.features(g.s)
    base = np.array([p["speed"] for p in g.people])
    moving = g.speed > 0.28
    terrain = [(steps == 0) & (grade == 0) & (tight == 0), steps > 0.96, abs(grade) > 0.09, tight > 0.98]
    rates = [round(float(np.median((g.speed / base)[idx & moving])), 4) for idx in terrain]
    turn = np.abs(g.keys[:, :, 4] - np.where(np.array([p["lane"] for p in g.people]) < 0, np.pi, 0))
    swing = np.degrees(turn[terrain[-1] & moving])
    assert np.median(swing) > 48 and max(rates[1:]) < rates[0]
    levels = g.data[:, 1]
    triangles = [int(np.median(a[:, levels == j, 7])) for j in (2, 1, 0)]
    assert triangles[0] > triangles[1] > triangles[2]
    return [
        g.mode,
        g.n,
        int(paused.sum()),
        int(crossing),
        round(float(lateral[crossing]), 4),
        int(g.events[:, who("wait"), 2].sum()),
        round(float(np.ptp(g.x[:, door])), 4),
        len(hand),
        round(float(max(hand)) * 1000, 6),
        round(float(np.median(swing)), 2),
        *rates,
        *triangles,
    ]


def main():
    rows = []
    details = []
    roster = []
    for k in MODES:
        for count in (None, 100):
            g = make(k, count=count)
            out, a = audit(g)
            rows += out
            details.append(activity(g, a))
            print(details[-1], flush=True)
            if count is None:
                g.save(ROOT / "points")
                with np.load(ROOT / "points" / (k + ".npz"), allow_pickle=False) as z:
                    assert np.array_equal(z["xyz"], g.points) and np.array_equal(z["planted"], g.support)
                    assert z["xyz"].shape == (480, g.n, len(JOINTS), 3)
            for p in g.people:
                roster.append(
                    [
                        k,
                        g.n,
                        p["id"],
                        p["role"],
                        p["peer"],
                        p["action"],
                        *p["cloth"],
                        round(p["step"] / p["height_m"], 4),
                        p["lift"],
                        round(p["swing"], 4),
                        p["detail"],
                        p["interval"],
                        int(p["lamp"]),
                    ]
                )
            if g.n == 100:
                break
    out = ROOT / "results"
    write(
        out / "seconds.csv",
        "mode n second frames pairs within10m unresolved wall_hits wall_clear_m supports slip_mm contact_mm duplicates passing slowing waiting deviation_mm",
        rows,
    )
    write(
        out / "events.csv",
        "mode n stopped_frames passed_frame side_gap_m wait_frames doorway_m pairs hand_gap_mm turn_deg level_ratio steps_ratio slope_ratio narrow_ratio near_tri mid_tri far_tri",
        details,
    )
    write(
        out / "cast.csv",
        "mode n actor role peer action tunic trim cut step_per_height lift_m swing_m detail interval lamp",
        roster,
    )


if __name__ == "__main__":
    main()
