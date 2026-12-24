"""Lock the stance foot to the ground so a walk or run does not slide."""

from __future__ import annotations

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


def stance_side(support: str, time: float) -> str:
    period = 0.70 if support == "run" else 1.08
    phase = (max(0.0, time) / period) % 1.0
    return "left" if phase < 0.5 else "right"


def plant_locomotion(body: np.ndarray, bind: np.ndarray, support: str, time: float, key: str = "hero") -> tuple[float, float, float]:
    """Return the XYZ shift that pins the stance sole. Caller applies it to every layer."""
    if support not in {"walk", "run"}:
        return 0.0, 0.0, 0.0
    if body is None or body.shape[0] == 0:
        _STATE.pop(key, None)
        return 0.0, 0.0, 0.0
    if bind.shape != body.shape:
        raise ValueError("Stance bind and posed vertices must match")
    left, right = foot_masks(bind)
    side = stance_side(support, time)
    mask = left if side == "left" else right
    if not np.any(mask):
        # A missing bind-side candidate must not invent a contact or crash.
        _STATE.pop(key, None)
        return 0.0, 0.0, 0.0
    contact, ymin = _contact(body, mask)
    state = _STATE.get(key)
    if state is None or time + 1e-6 < float(state["time"]) or state.get("support") != support:
        state = {"time": time, "support": support, "side": side, "anchor": contact.copy()}
    elif state["side"] != side:
        state = {"time": time, "support": support, "side": side, "anchor": contact.copy()}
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
