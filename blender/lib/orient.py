"""Root orientation and ground planting for lying, waking, and prostrate poses."""

from __future__ import annotations

import numpy as np

from .lbs import euler_xyz_matrix, recompute_normals
from .plant import plant_locomotion, reset_locomotion, shift_xyz


PLANT_SUPPORTS = {"lie", "sleep", "wake", "prostrate"}


def orient_points(points: np.ndarray, pivot: np.ndarray, orient_deg: np.ndarray) -> np.ndarray:
    if points is None or getattr(points, "size", 0) == 0:
        return points
    if np.allclose(orient_deg, 0.0):
        return points
    rx, ry, rz = np.deg2rad(np.asarray(orient_deg, dtype=np.float64))
    rotation = euler_xyz_matrix(float(rx), float(ry), float(rz))
    pivot = np.asarray(pivot, dtype=np.float32)
    return ((points - pivot) @ rotation.T + pivot).astype(np.float32)


def _min_y(points: np.ndarray | None) -> float | None:
    if points is None or getattr(points, "size", 0) == 0:
        return None
    return float(points[:, 1].min())


def plant_delta(points: list[np.ndarray | None], support: str, clearance: float = 0.012) -> float:
    mins = [value for value in (_min_y(item) for item in points) if value is not None]
    if not mins:
        return 0.0
    min_y = min(mins)
    if support in PLANT_SUPPORTS or min_y < -0.002:
        return clearance - min_y
    return 0.0


def shift_y(points: np.ndarray, dy: float) -> np.ndarray:
    if points is None or getattr(points, "size", 0) == 0 or abs(dy) < 1e-8:
        return points
    out = points.copy()
    out[:, 1] += dy
    return out


def apply_orient_and_plant(evaluated: dict) -> dict:
    pose = evaluated["pose"]
    names = evaluated["asset"]["manifest"]["jointNames"]
    hips = names.index("hips") if "hips" in names else 0
    pivot = np.asarray(evaluated["joints"][hips], dtype=np.float32)
    orient = np.asarray(getattr(pose, "orient", np.zeros(3)), dtype=np.float32)

    body = orient_points(evaluated["body"], pivot, orient)
    hair = orient_points(evaluated["hair"], pivot, orient)
    beard = orient_points(evaluated["beard"], pivot, orient)
    layers = []
    for layer in evaluated["layers"]:
        layers.append({**layer, "posed": orient_points(layer["posed"], pivot, orient)})

    dy = plant_delta([body, hair, beard, *[layer["posed"] for layer in layers]], pose.support)
    body = shift_y(body, dy)
    hair = shift_y(hair, dy)
    beard = shift_y(beard, dy)
    for layer in layers:
        layer["posed"] = shift_y(layer["posed"], dy)

    joints = shift_y(orient_points(evaluated["joints"], pivot, orient), dy)
    plant_key = str(evaluated.get("id", "hero"))
    if pose.support in {"walk", "run"}:
        delta = plant_locomotion(body, evaluated["asset"]["positions"], pose.support, float(evaluated.get("time", 0.0)), plant_key, continuous=getattr(pose, "continuous_contact", False))
        body = shift_xyz(body, delta)
        hair = shift_xyz(hair, delta)
        beard = shift_xyz(beard, delta)
        for layer in layers:
            layer["posed"] = shift_xyz(layer["posed"], delta)
        joints = shift_xyz(joints, delta)
    else:
        reset_locomotion(plant_key)

    evaluated["body"] = body
    evaluated["hair"] = hair
    evaluated["beard"] = beard
    evaluated["layers"] = layers
    evaluated["normals"] = recompute_normals(body, evaluated["asset"]["indices"])
    evaluated["joints"] = joints
    return evaluated


def look_height(clip: str, time: float = 0.0) -> float:
    key = clip or "idle"
    if key in {"sleep", "lie_down", "sleep_supine", "sleep_side", "sleep_curl"}:
        return 0.34
    if key in {"prostrate", "pray_prostrate"}:
        return 0.42
    if key in {"get_up", "wake_up"}:
        u = max(0.0, min(1.0, time / 8.0))
        return 0.34 + (0.95 - 0.34) * u
    if key in {"sit", "kneel", "pray", "pray_gassho_sit", "crouch"}:
        return 0.72
    if key in {"orans", "pray_orans"}:
        return 1.12
    return 0.95
