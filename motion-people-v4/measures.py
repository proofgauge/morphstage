"""The 24 Hz checks operate on the actual posed surfaces and joints."""

import numpy as np


def flex(p, j):
    a, b = np.diff(p[:, j : j + 3], axis=1).transpose(1, 0, 2)
    c = (a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def inspect(take, score, fs, metrics, bad):
    name = take.name
    w = score.actor
    p = np.array([f.joints for f in fs])
    q = p - p[:, 0:1]
    tr = score.clips[0].walk
    columns = "corr_a corr_b knee_low knee_high elbow_low elbow_high flight belly_min_cm belly_max_cm below_cm"
    metrics.update(dict.fromkeys(columns.split(), ""))

    def require(condition, what):
        if not condition:
            bad.append({"criterion": what})

    if name in ("run", "gate", "walk", "lead", "jar") and not hasattr(tr, "terrain"):
        for key, h, j in [("corr_a", 11, 58), ("corr_b", 35, 62)]:
            corr = np.corrcoef(q[:, h, 2], q[:, j, 2])[0, 1]
            metrics[key] = corr
            require(corr < -0.6, key)
    if name in (
        "run",
        "gate",
        "sit",
        "rise",
        "knead",
        "wrap",
        "wait",
        "stand",
        "jar_rest",
    ):
        knees = np.stack([flex(p, j) for j in [56, 60]], 1)
        if name in ("run", "gate"):
            phase = np.arange(len(fs)) / 24 / tr.dt
            samples = []
            for k in range(int(phase[-1]) + 1):
                idx = (phase - k >= 0.54) & (phase - k <= tr.lift_end)
                if idx.any() and phase[-1] - k >= tr.lift_end:
                    samples.append(knees[idx, 1 - k % 2].min())
            low, high = 15, 25
            heights = np.array(
                [[f.body[w.soles[s], 1].min() for s in (-1, 1)] for f in fs]
            )
            metrics["flight"] = float((heights.min(1) > 0.0015).mean())
            require(0.2 <= metrics["flight"] <= 0.3, "flight")
        else:
            u = np.linspace(0, 1, len(fs))
            stand = (
                u < 0.21 if name == "sit" else u > 0.79 if name == "rise" else u >= 0
            )
            samples = knees[stand].ravel()
            low, high = 5, 12
        if len(samples):
            metrics["knee_low"] = min(samples)
            metrics["knee_high"] = max(samples)
            require(low <= min(samples) <= max(samples) <= high, "knee")
    if name in ("run", "gate") or (name == "wait" and score.wait == 0):
        elbows = np.r_[flex(p, 9), flex(p, 33)]
        metrics.update(elbow_low=elbows.min(), elbow_high=elbows.max())
        if name == "wait":
            require(60 <= elbows.min() <= elbows.max() <= 100, "folded")
            depths = []
            core = np.flatnonzero(w.labels < 4)
            for f in fs:
                v = f.body[core]
                for wrist in f.joints[[11, 35]]:
                    nearby = (abs(v[:, 0] - wrist[0]) < 0.04) & (
                        abs(v[:, 1] - wrist[1]) < 0.024
                    )
                    depths.append(100 * (wrist[2] - v[nearby, 2].max()))
            metrics.update(belly_min_cm=min(depths), belly_max_cm=max(depths))
            require(5 <= min(depths) <= max(depths) <= 12, "waist")
        else:
            require(70 <= elbows.min() <= elbows.max() <= 110, "running")
            require(
                q[:, [11, 35], 1].min() > 0
                and (q[:, [11, 35], 1] - q[:, [9, 33], 1]).max() < 0,
                "arms",
            )
    if (name == "assist" and score is take.b) or (
        name == "shoulder" and score is take.a
    ):
        j = 9 if name == "assist" else 33
        metrics["below_cm"] = 100 * (p[:, j, 1] - p[:, j + 1, 1]).min()
        require(metrics["below_cm"] > 0, "elbow")
