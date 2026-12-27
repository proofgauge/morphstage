"""Checks use the exported frame clock and actual pad paths. All limits in mm or degrees."""

import csv
import itertools

import numpy as np

from digits import TOOLS, axis, grip, measure
from kin import SIDES, T, angle, apply, mag, palm, parents
from move import SMALL, WRITING, Motion
from props import furnished
from timeline import ACTIONS, PEOPLE, Action
from view import View


def inspect(a, with_visibility=True):
    m, p, r = a.m, a.p, a.r
    s = m.scale
    t = m.u
    k = m.key
    mm = s * 1000
    assert p.shape == (m.n, 64, 3) and np.isfinite(p).all()
    assert np.max(abs(T(r) @ r - np.eye(3))) < 1e-6
    off = m.b[1:] - m.b[parents[1:]]
    pred = p[:, parents[1:]] + apply(r[:, parents[1:]], off)
    bone = mag(pred - p[:, 1:]).max() * mm
    assert bone < 0.001, ("length", bone)
    v = np.diff(p, axis=0) * mm
    jump = np.minimum(mag(v[:-1]), mag(v[1:])) * ((v[:-1] * v[1:]).sum(-1) < 0)
    row = {
        "frames": m.n,
        "bone_mm": bone,
        "backtrack_mm": jump.max(),
        "step_mm": mag(v).max(),
        "grip_gap_mm": 0.0,
        "penetration_mm": 0.0,
        "slip_mm": 0.0,
        "floor_mm": 0.0,
        "active_hands": 0,
    }
    assert row["backtrack_mm"] <= (22 if k == "walk" else 12), (
        "jump",
        jump.max(),
        np.unravel_index(jump.argmax(), jump.shape),
    )
    active = np.zeros(m.n, dtype=bool)
    for side, tool, held in a.grasps:
        assert held.any()
        c, _w = a.centres[side]
        if k == "welcome":
            delta = mag(c[held] - m.objects["latch"][0][held])
            assert delta.max() * mm < 0.01
        h = 11 if side < 0 else 35
        center = p[:, h] + apply(r[:, h] @ palm(side, m.b)[1], grip(side, tool))
        assert mag(c[held] - center[held]).max() * mm < 0.01
        gap = measure(a, side, tool, held) * mm
        count = TOOLS[tool][-1]
        # Every participating digit, all three segments. Add half a sample spacing as a lower bound.
        spacing = (
            mag(np.diff(m.b[h + 1 : h + 21].reshape(5, 4, 3), axis=1)).max() * mm / 60
        )
        row["grip_gap_mm"] = max(row["grip_gap_mm"], gap[:, :count].max())
        row["penetration_mm"] = max(row["penetration_mm"], -gap.min() + spacing)
        row["active_hands"] += int(held.sum())
        active |= held
    assert row["grip_gap_mm"] <= 5 and row["penetration_mm"] <= 7, ("grip", row)
    knees = []
    flex = []
    dev = []
    ratios = []
    idle = []
    back = []
    thumb = []
    for side, j, l in SIDES:
        h = l + 3
        on = a.support[j + 2]
        soles = p[:, j + 2] - r[:, j + 2, :, 1] * 0.078
        row["floor_mm"] = max(row["floor_mm"], abs(soles[on, 1]).max() * mm)
        pairs = on[1:] & on[:-1]
        for part in (j + 2, j + 3):
            row["slip_mm"] = max(row["slip_mm"], mag(v[pairs, part]).max())
        if k not in ("wake", "mend", *WRITING):
            mask = (
                (t > 0.73)
                if k == "rise"
                else (t < 0.001) | (t > 0.999)
                if k in ("bow", "walk")
                else np.ones(m.n, bool)
            )
            knees.extend(
                np.rad2deg(angle(p[:, j + 1] - p[:, j], p[:, j + 2] - p[:, j + 1]))[
                    mask
                ]
            )
        if side in a.idle:
            idle.extend(
                np.rad2deg(angle(p[:, h - 1] - p[:, h - 2], p[:, h] - p[:, h - 1]))[
                    a.idle[side]
                ]
            )
        fore = p[:, h] - p[:, h - 1]
        W = r[:, h] @ palm(side, m.b)[1]
        d = apply(T(W), fore / mag(fore)[:, None])
        dev.extend(np.rad2deg(abs(np.arcsin(d[:, 1].clip(-1, 1)))))
        flex.extend(np.rad2deg(abs(np.arctan2(d[:, 0], d[:, 2]))))
        theta = angle(-r[:, 3, :, 1], p[:, l + 2] - p[:, l + 1])
        lift = angle(apply(r[:, 3], m.b[l + 1] - m.b[l]), p[:, l + 1] - p[:, l])
        ratios.extend((lift / np.maximum(theta, 0.00001))[theta > 0.24])
        f = a.curl[side]
        back.append(-f[:, :, :3].min())
        thumb.append(f[:, 0, 0].max())
        assert f[:, 0, 0].min() >= 0 and f[:, 0, 0].max() <= 70
        assert f[:, 0, 1].max() <= 54 and f[:, 0, 2].max() <= 74
    row.update(
        knee_min=min(knees, default=None),
        knee_max=max(knees, default=None),
        wrist_side=max(dev),
        wrist_flex=max(flex),
        shoulder_min=min(ratios, default=None),
        shoulder_max=max(ratios, default=None),
        extension=max(0.0, max(back)),
        thumb_deg=max(thumb),
        elbow_min=min(idle, default=None),
        elbow_max=max(idle, default=None),
    )
    assert row["slip_mm"] <= 3 and row["floor_mm"] <= 3
    assert not knees or (min(knees) >= 5 and max(knees) <= 12), (
        "knee",
        min(knees),
        max(knees),
    )
    assert max(dev) <= 25 and max(flex) <= 60 and max(back) <= 5, (
        "wrist",
        max(dev),
        max(flex),
    )
    assert not ratios or (min(ratios) >= 0.3 and max(ratios) <= 0.4), (
        "clavicle",
        min(ratios),
        max(ratios),
    )
    assert not idle or min(idle) >= 10 and max(idle) <= 20, (
        "idle",
        min(idle),
        max(idle),
    )
    if k == "walk":
        for side, j, l in SIDES:
            val = np.corrcoef(p[:, l + 3, 2] - p[:, 0, 2], p[:, j + 2, 2] - p[:, 0, 2])[
                0, 1
            ]
            row["arm_leg_" + str(side)] = val
            assert val < -0.6
    if k == "read":
        stop = (t >= 0.417) & (t < 0.484)
        motion = np.max(np.ptp(p[stop][:, [11, 35]], axis=0)) * mm
        deg = np.rad2deg(angle(r[np.argmax(stop), 5, :, 2], r[-1, 5, :, 2]))
        row.update(head_up_deg=deg, pre_pause_mm=motion)
        assert deg >= 25 and motion < 0.2 and (t >= 0.628).mean() >= 1 / 3
    if k == "rise":
        row["brow_lead_mm"] = np.max((a.brow[:, 2] - p[:, 57, 2])[t < 0.424]) * mm
        assert row["brow_lead_mm"] > 0
        assert (
            len(
                [
                    1
                    for i in range(1, len(t) - 1)
                    if t[i] < 0.425 and a.tilt[i - 1] < a.tilt[i] > a.tilt[i + 1]
                ]
            )
            == 3
        )
    if k == "bow":
        forehead = a.brow[(t >= 0.319) & (t <= 0.681), 1] * mm
        row["forehead_mm"] = forehead.min()
        assert forehead.min() >= 20 and forehead.max() <= 50
    if k == "wake":
        row["pillow_mm"] = (a.pad_rest - a.pad_height[0]) * mm
        assert abs(row["pillow_mm"] - 20) < 0.001
    if k in WRITING:
        q, W = a.centres[-1]
        tip = q - 0.052 * apply(W, axis(-1, "pen"))
        on = (t < 0.08) | (t > 0.99) if k == "dip" else t >= 0
        row["paper_mm"] = abs(tip[on, 1] - m.desk).max() * mm
        assert row["paper_mm"] <= 1
    if k == "welcome":
        row["invitation"] = (p[:, 35, 0] > 0.448).mean()
        assert row["invitation"] >= 1 / 3
    if k in SMALL and with_visibility:
        view = View(furnished(a))
        area = np.array([view.frame(i, 592, 400, count=True) for i in range(m.n)])
        assert np.min(area[:, 0]) > 0
        row["visible_min"] = (area[:, 1] / area[:, 0]).min()
        assert row["visible_min"] >= 0.5, ("visible", row["visible_min"])
    return row


def job(args):
    k, q, n = args
    try:
        a = Motion(Action(k, PEOPLE[q], seconds=n))
        return dict(key=k, profile=q, seconds=n, **inspect(a))
    except (AssertionError, ValueError, ArithmeticError) as e:
        print(k, q, n, repr(e)[:165], flush=True)
        return None


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    jobs = list(itertools.product(ACTIONS, PEOPLE, [3, 5, 8]))
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(job, jobs, chunksize=6))
    assert all(rows)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with open("metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(
            [
                {
                    k: round(float(v), 7) if isinstance(v, (float, np.floating)) else v
                    for k, v in row.items()
                }
                for row in rows
            ]
        )
    print("conditions", len(rows), sum(r["frames"] for r in rows))
