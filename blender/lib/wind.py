"""Wind and secondary motion for hair cards, drapes, hems, sleeves, and sashes."""

from __future__ import annotations

import math

import numpy as np

DEFAULT_WIND = {
    "direction_deg": 40.0,
    "strength": 0.0,
    "gust": 0.25,
    "turbulence": 0.2,
}

DRAPE_LAYERS = {
    "shendyt",
    "shendyt_apron",
    "drape",
    "skirt",
    "sash",
    "hood",
    "top",
    "bottom",
    "tunica",
    "chiton",
    "venus_drape",
    "venus_cascade",
    "venus_wrap",
    "deity_drape",
    "deity_fall",
    "himation",
    "toga",
    "cloak",
    "renaissance_cloak",
    "chest_wrap",
    "safe_sash",
    "chiton_fold",
}


def resolve_wind(scene: dict | None) -> dict:
    raw = dict(DEFAULT_WIND)
    if scene:
        raw.update(scene.get("wind") or {})
    return {
        "direction_deg": float(raw.get("direction_deg", 40.0)),
        "strength": float(np.clip(raw.get("strength", 0.0), 0.0, 1.0)),
        "gust": float(np.clip(raw.get("gust", 0.25), 0.0, 1.0)),
        "turbulence": float(np.clip(raw.get("turbulence", 0.2), 0.0, 1.0)),
    }


def wind_vector(wind: dict, time: float, body_velocity: np.ndarray | None = None) -> np.ndarray:
    angle = math.radians(wind["direction_deg"])
    gust = wind["gust"] * (0.55 + 0.45 * math.sin(time * 1.7) + 0.2 * math.sin(time * 3.3 + 0.8))
    strength = wind["strength"] * (0.65 + gust)
    direction = np.array([math.sin(angle), 0.08 * wind["turbulence"] * math.sin(time * 2.4), math.cos(angle)], dtype=np.float32)
    force = direction * strength
    if body_velocity is not None:
        # Relative wind: running into still air still streams hair and hems backward.
        force = force - body_velocity.astype(np.float32) * 0.35
    return force.astype(np.float32)


def _ripple(positions: np.ndarray, time: float, turbulence: float) -> np.ndarray:
    phase = positions[:, 0] * 9.0 + positions[:, 1] * 6.0 + positions[:, 2] * 7.0
    wave = np.sin(phase + time * 5.2) * 0.55 + np.sin(phase * 1.7 - time * 3.1) * 0.45
    return (wave * turbulence).astype(np.float32)


def apply_wind_to_cards(positions: np.ndarray, force: np.ndarray, time: float, turbulence: float, tip_weight: float = 1.0) -> np.ndarray:
    if positions.shape[0] == 0:
        return positions
    out = positions.copy()
    # Cards are quads: verts 0,1 roots and 2,3 tips.
    tips = (np.arange(out.shape[0]) % 4) >= 2
    ripple = _ripple(out, time, turbulence)
    displace = force[None, :] * (0.045 * tip_weight)
    displace = displace + np.stack([ripple * 0.012, np.abs(ripple) * 0.004, ripple * 0.008], axis=1)
    out[tips] += displace[tips]
    # Roots stay planted; tips also lift slightly with strength.
    out[tips, 1] += float(np.linalg.norm(force)) * 0.01 * tip_weight
    return out.astype(np.float32)


def apply_wind_to_garment(
    positions: np.ndarray,
    force: np.ndarray,
    time: float,
    turbulence: float,
    layer_name: str,
    hem_bias: float = 1.0,
) -> np.ndarray:
    if positions.shape[0] == 0:
        return positions
    out = positions.copy()
    y = out[:, 1]
    y_min, y_max = float(y.min()), float(y.max())
    span = max(1e-4, y_max - y_min)
    # Free edges move more: hems and sleeve ends sit lower or farther from the torso.
    freedom = ((y_max - y) / span) ** 1.15
    radial = np.linalg.norm(out[:, [0, 2]], axis=1)
    sleeve = np.clip((radial - 0.16) / 0.22, 0.0, 1.0)
    weight = np.clip(freedom * 0.75 + sleeve * 0.55, 0.0, 1.0) * hem_bias
    if layer_name in DRAPE_LAYERS or layer_name in {"classical_cloak", "hem_trim"}:
        weight = np.clip(weight + 0.25, 0.0, 1.25)
    if (
        layer_name.startswith(("sandal", "boot", "armband", "bracelet"))
        or layer_name in {"belt", "glasses_l", "glasses_r", "circlet", "headband", "usekh", "necklace"}
    ):
        weight *= 0.05
    ripple = _ripple(out, time, turbulence)
    out += force[None, :] * (0.07 * weight)[:, None]
    out[:, 0] += ripple * 0.01 * weight
    out[:, 2] += ripple * 0.012 * weight
    out[:, 1] += np.abs(ripple) * 0.004 * weight
    return out.astype(np.float32)


def body_velocity(prev_root: np.ndarray | None, root: np.ndarray, dt: float) -> np.ndarray:
    if prev_root is None or dt <= 1e-5:
        return np.zeros(3, dtype=np.float32)
    return ((root - prev_root) / dt).astype(np.float32)


# One fixed derivative interval independent of display/render frame cadence.
# Motion curves (not prior calls) give the apparent air velocity. This is not
# a cloth integrator or a fix for the separate foot-plant anchor history.
ROOT_VELOCITY_STEP = 1.0 / 120.0
MAX_ROOT_SPEED = 3.0


def sample_root_velocity(root_at, time: float, current_root: np.ndarray) -> np.ndarray:
    if not math.isfinite(time) or time < 0.0:
        raise ValueError("Wind sample time must be finite and nonnegative")
    current = np.asarray(current_root, dtype=np.float64)
    if time >= ROOT_VELOCITY_STEP:
        other = np.asarray(root_at(time - ROOT_VELOCITY_STEP), dtype=np.float64)
        delta = current - other
    else:
        other = np.asarray(root_at(time + ROOT_VELOCITY_STEP), dtype=np.float64)
        delta = other - current
    if current.shape != (3,) or other.shape != (3,) or not np.isfinite(delta).all():
        raise ValueError("Invalid root velocity sample")
    with np.errstate(over="ignore", invalid="ignore"):
        velocity = delta / ROOT_VELOCITY_STEP
    if not np.isfinite(velocity).all():
        raise ValueError("Nonfinite root velocity")
    speed = math.hypot(*(float(value) for value in velocity))
    if not math.isfinite(speed):
        raise ValueError("Nonfinite root speed")
    if speed > MAX_ROOT_SPEED:
        velocity *= MAX_ROOT_SPEED / speed
    return velocity.astype(np.float32)
