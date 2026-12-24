"""Lock the stance foot to the ground so a walk or run does not slide."""

from __future__ import annotations

import math

import numpy as np

_STATE: dict[str, dict] = {}


def foot_masks(bind: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    # GNM Body places the left-side joints on +X.
    left = (bind[:, 1] < 0.16) & (bind[:, 0] > 0.015)
    right = (bind[:, 1] < 0.16) & (bind[:, 0] < -0.015)
    return left, right


def _contact(points: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, float]:
    foot = points[mask]
    ymin = float(foot[:, 1].min())
    sole = foot[foot[:, 1] <= ymin + 0.016]
    return sole.mean(axis=0), ymin


def _stance_interval(support: str, time: float) -> int:
    period = 0.70 if support == "run" else 1.08
    return math.floor((max(0.0, time) / period) * 2)


def stance_side(support: str, time: float) -> str:
    return "left" if _stance_interval(support, time) % 2 == 0 else "right"


def reset_locomotion(key: str = "hero") -> None:
    _STATE.pop(key, None)


def plant_locomotion(body: np.ndarray, bind: np.ndarray, support: str, time: float, key: str = "hero") -> tuple[float, float, float]:
    """Return the XYZ shift that pins the stance sole. Caller applies it to every layer."""
    if support not in {"walk", "run"} or body is None or body.shape[0] == 0:
        reset_locomotion(key)
        return 0.0, 0.0, 0.0
    if bind.shape != body.shape:
        raise ValueError("Stance bind and posed vertices must match")
    left, right = foot_masks(bind)
    interval = _stance_interval(support, time)
    mask = left if interval % 2 == 0 else right
    if not np.any(mask):
        # A missing bind-side candidate must not invent a contact or crash.
        reset_locomotion(key)
        return 0.0, 0.0, 0.0
    contact, ymin = _contact(body, mask)
    state = _STATE.get(key)
    # A half-cycle is one stance interval. Reusing the side alone would
    # retain an old anchor when a seek skips a whole stride.
    if (
        state is None
        or time + 1e-6 < float(state["time"])
        or state["support"] != support
        or state["interval"] != interval
    ):
        state = {"time": time, "support": support, "interval": interval, "anchor": contact.copy()}
    anchor = state["anchor"]
    dx = float(anchor[0] - contact[0])
    dz = float(anchor[2] - contact[2])
    # The stance sole stays on the floor. A dipping swing foot is a pose problem,
    # and lifting the body to clear it would unplant the stance foot.
    dy = 0.012 - ymin
    state["time"] = time
    _STATE[key] = state
    return dx, dy, dz


def shift_xyz(points: np.ndarray, delta: tuple[float, float, float]) -> np.ndarray:
    if points is None or getattr(points, "size", 0) == 0:
        return points
    if abs(delta[0]) < 1e-8 and abs(delta[1]) < 1e-8 and abs(delta[2]) < 1e-8:
        return points
    out = points.copy()
    out[:, 0] += delta[0]
    out[:, 1] += delta[1]
    out[:, 2] += delta[2]
    return out
