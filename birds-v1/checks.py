"""Deterministic geometry and timing checks on the actual vertices at presentation times."""

import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import pdist

from birds import BIRDS, bird
from scenes import flock


def solo(kind, action):
    unit = BIRDS[kind].span / 2
    radius = 1e9
    lowest = 1e9
    misses = 0
    jumps = 0
    limb = 0.0
    max_step = 0.0
    previous = None
    frames = 192 if action in ("hover", "land", "launch", "spiral", "thermal") else 48
    for j in range(frames):
        t = j / 48 if action not in ("land", "launch") else 0.7 + 1.28 * j / 48
        if action == "launch":
            t = 0.1 + 1.28 * j / 48
        if action in ("land", "launch") and t >= 4:
            t = 4.0
        v, f, g, s = bird(kind, t, action)
        assert np.isfinite(v).all() and f.max() < len(v)
        bones = s["bones"]
        error = np.abs(
            np.linalg.norm(np.diff(bones, axis=1), axis=2)
            - unit * np.array([0.137, 0.169, 0.119])
        )
        limb = max(limb, float(error.max()))
        p = v[:, :3]
        local = (p - s["root"]) @ s["r"]
        body = np.abs(local[: g["body"][1], 1]).max()
        wings = np.abs(local[g["primaries_R"][0] :, 1]).min()
        radius = min(radius, float(wings - body))
        misses += int(wings < body)
        if action in ("land", "launch"):
            near = p[np.linalg.norm(p[:, :2], axis=1) < 0.0401, 2]
            lowest = min(lowest, float(near.min(initial=1e9)))
        # Rigid motion removed. Wing tips have the largest travel. The chord
        # bound uses 2*pi*f*dt, a 75 degree amplitude and a 0.70R outboard lever.
        if previous is not None:
            diff = np.linalg.norm(local - previous, axis=1) / unit
            step = diff.max()
            limit = (
                1.75
                if kind in ("swallow", "sparrow") or action in ("land", "launch")
                else 1.29
            )
            jumps += int(step > limit)
            max_step = max(max_step, float(step))
        previous = local
    return {
        "kind": kind,
        "action": action,
        "frames": frames,
        "bone_error_m": limb,
        "wing_inside": misses,
        "wing_clearance_m": radius,
        "post_clear_m": lowest if lowest < 100 else None,
        "jumps": jumps,
        "max_local_step_in_semispans": max_step,
    }


def group(kind):
    first = None
    minimum = 999.0
    contact = 0
    error = 0.0
    jumps = 0
    max_step = 0.0
    previous = None
    for j in range(192):
        v, _f, p, bones = flock(kind, j / 48)
        points = p[:, :3]
        assert len(p) == len(np.unique(p[:, 3:5], axis=0)) == 50
        minimum = min(minimum, float(np.min(pdist(points))))
        lengths = np.linalg.norm(np.diff(bones, axis=2), axis=3)
        if previous is not None:
            error = max(error, float(abs(lengths - first).max()))
            # Remove common flight translation and check relative formation movement.
            d = np.linalg.norm(points - previous - [8.0 / 48, 0, 0], axis=1).max()
            max_step = max(max_step, float(d))
            jumps += int(d > 0.064)
        else:
            first = lengths
        previous = points
        assert np.isfinite(v).all()
        contact += int(np.min(pdist(points)) < BIRDS[kind].span * 1.08)
    return {
        "kind": kind,
        "count": len(points),
        "frames": 192,
        "min_center_m": minimum,
        "max_shift_m": max_step,
        "jumps": jumps,
        "bone_error_m": error,
        "close_centers": contact,
    }


def check():
    checks = []
    for kind, action in [
        ("dove", a) for a in ["hover", "land", "launch", "spiral", "loop"]
    ] + [(k, "thermal" if k == "eagle" else "cruise") for k in BIRDS if k != "dove"]:
        r = solo(kind, action)
        print(r, flush=True)
        checks.append(r)
    for kind in ["swallow", "sparrow"]:
        r = group(kind)
        print(r, flush=True)
        checks.append(r)
    Path("flight-checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    for result in checks:
        assert result["bone_error_m"] < 1e-8 and not result["jumps"], result
        assert not result.get("wing_inside", 0) and not result.get(
            "close_centers", 0
        ), result
        assert (result.get("post_clear_m") or 0) >= 0, result


if __name__ == "__main__":
    check()
