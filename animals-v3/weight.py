"""Measure motion in a complete stride, including phase at the loaded saddle."""

from reel import individual
from motion import pose, stride
import numpy as np
import json
from pathlib import Path


def degrees(u, v):
    return np.degrees(np.arccos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))


def load_test(name):
    a, speed = individual(name)
    s = a.s
    T = s.height * stride(s, speed) / speed
    n = 600
    rows = []
    for j in range(n):
        phase = j / n
        t = phase * T
        r = pose(s, t, "walk", speed)
        _, _, shoulder, elbow, carpus, ankle, _ = r["legs"]["LF"]
        _, _, hip, stifle, hock, rear, _ = r["legs"]["LH"]
        angle = degrees(elbow - carpus, ankle - carpus)
        hind = degrees(stifle - hock, rear - hock)
        p = r["center"] + r["tilt"] @ [-0.03, 0, 1.0]
        rows.append(
            [
                p[2],
                shoulder[1],
                hip[1],
                r["poll"][2],
                r["cargo"][1],
                p[1],
                angle,
                r["tips"]["LF"][0] - p[0],
                hind,
                r["tips"]["LF"][2],
                r["tips"]["LH"][2],
            ]
        )
    data = np.array(rows)
    back, arm, hip, head, load, sway, knee, px, hock, forelift, hindlift = data.T
    step = np.round(np.ptp(back.reshape(2, -1), axis=1) * 100, 4)
    lat = np.round(100 * np.ptp(data[:, 1:3], axis=0), 4)
    touches = [int(round((s.rate + side) * n)) for side in (0, 0.5)]
    drops = 100 * np.array([head[j - n // 4] - head[j] for j in touches])
    delay = [
        round(T * ((j - n // 16 + head[j - n // 16 : j + n // 16].argmin()) - j) / n, 4) for j in touches
    ]
    swing = np.roll(np.arange(n), -round((s.rate + s.duty[0]) * n))[: int((1 - s.duty[0]) * n)]
    lead = knee[swing].argmin()
    advance = np.flatnonzero(px[swing] > s.front + s.tip)[0]
    tip = np.round(100 * np.array([forelift.max(), hindlift.max()]), 4)
    results = dict(
        frames=n,
        stride_m=round(speed * T, 6),
        period_s=round(T, 6),
        back_excursion_percent=step.tolist(),
        lateral_shoulder_hip_percent=lat.tolist(),
        poll_dip_percent=np.round(drops, 4).tolist(),
        head_min_after_touch_s=delay,
        carpus_min_degrees=round(float(knee[swing].min()), 3),
        peak_flexion_before_pass_s=round(float(advance - lead) * T / n, 5),
        hock_max_stance_deg=round(float(hock[: int(n * s.duty[1])].max()), 3),
        toe_height_percent=tip.tolist(),
    )
    if name == "pack":
        delta = int((load.argmax() - sway.argmax()) % n)
        results["pack_delay_s"] = round(delta * T / n, 5)
        assert abs(results["pack_delay_s"] - 0.1) <= T / n
    print(name, results, flush=True)
    assert (step >= 1).all() and (step <= 2).all() and (lat >= 1).all() and (lat <= 2).all()
    assert abs(max(delay, key=abs)) < 0.03 and min(drops) > 0
    assert (tip >= 5).all() and (tip <= 6).all() and lead < advance
    return results


if __name__ == "__main__":
    rows = {key: load_test(key) for key in ["sheep", "pack", "donkey"]}
    assert rows["sheep"]["stride_m"] == 0.69
    assert min(rows["pack"]["poll_dip_percent"]) > max(rows["sheep"]["poll_dip_percent"])
    Path("weight.json").write_text(json.dumps(rows, indent=2) + "\n")
