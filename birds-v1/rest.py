"""Check landing/takeoff continuity and the start/end seam in the GLB pose source."""

import json
from pathlib import Path

import numpy as np

from birds import bird
from checks import solo
from flight import BIRDS


def equal(poses):
    frames = [bird("dove", s, action)[0] for action, s in poses]
    delta = max(float(np.max(abs(frame[:, :3] - frames[0][:, :3]))) for frame in frames)
    assert delta < 1e-6, delta
    return delta


def run():
    stats = {
        "still_position_m": equal(
            [("land", 3.2), ("launch", 0.8), ("perch", 0), ("perch", 1.37)]
        ),
        "loop_seam_m": equal([("loop", 0.0), ("loop", 1.0 / BIRDS["dove"].hz)]),
    }
    print(stats, flush=True)
    for n, a in [("dove", "land"), ("dove", "launch"), ("eagle", "thermal")]:
        result = solo(n, a)
        assert (
            result["bone_error_m"] < 1e-8
            and not result["jumps"]
            and not result["wing_inside"]
        ), result
        assert (result["post_clear_m"] or 0) >= 0
        stats[a] = result
    Path("rest-checks.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    run()
