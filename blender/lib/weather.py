"""Rain intensity, progressive wetness, and wet-surface response."""

from __future__ import annotations

import math

import numpy as np

DEFAULT_WEATHER = {
    "rain_intensity": 0.0,
    "wetness": 0.0,
    "wetness_rate": 0.18,
}


def resolve_weather(scene: dict | None, time: float = 0.0) -> dict:
    raw = dict(DEFAULT_WEATHER)
    if scene:
        raw.update(scene.get("weather") or {})
    rain = float(np.clip(raw.get("rain_intensity", 0.0), 0.0, 1.0))
    base = float(np.clip(raw.get("wetness", 0.0), 0.0, 1.0))
    rate = float(np.clip(raw.get("wetness_rate", 0.18), 0.0, 2.0))
    keys = (scene or {}).get("weather", {}).get("wetness_keys") if scene else None
    if keys:
        wetness = _sample_keys(keys, time)
    else:
        # Progressive wetting: rain accumulates on the body across the timeline.
        wetness = float(np.clip(base + rain * rate * max(0.0, time), 0.0, 1.0))
    return {
        "rain_intensity": rain,
        "wetness": wetness,
        "wetness_rate": rate,
    }


def _sample_keys(keys: list[dict], time: float) -> float:
    ordered = sorted(keys, key=lambda item: float(item["t"]))
    if time <= float(ordered[0]["t"]):
        return float(np.clip(ordered[0]["wetness"], 0.0, 1.0))
    if time >= float(ordered[-1]["t"]):
        return float(np.clip(ordered[-1]["wetness"], 0.0, 1.0))
    for i in range(len(ordered) - 1):
        a = ordered[i]
        b = ordered[i + 1]
        if float(a["t"]) <= time <= float(b["t"]):
            u = (time - float(a["t"])) / max(1e-6, float(b["t"]) - float(a["t"]))
            u = u * u * (3.0 - 2.0 * u)
            value = float(a["wetness"]) + (float(b["wetness"]) - float(a["wetness"])) * u
            return float(np.clip(value, 0.0, 1.0))
    return float(np.clip(ordered[-1]["wetness"], 0.0, 1.0))


def darken_hex(color: str, wetness: float, amount: float = 0.38) -> str:
    raw = color.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    rgb = [int(raw[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    factor = 1.0 - wetness * amount
    out = [max(0, min(255, int(round(c * factor * 255.0)))) for c in rgb]
    return "#{:02x}{:02x}{:02x}".format(*out)


def wet_surface(kind: str, wetness: float, fabric: str = "cotton") -> dict:
    """Return roughness / clearcoat / specular adjustments for a wet surface."""
    w = float(np.clip(wetness, 0.0, 1.0))
    absorb = {
        "linen": 0.85,
        "wool": 0.7,
        "silk": 0.55,
        "cotton": 0.9,
        "denim": 0.95,
        "leather": 0.35,
        "metal": 0.05,
        "marble": 0.08,
    }.get(fabric, 0.75)
    if kind == "skin":
        return {
            "roughness": 0.42 - 0.28 * w,
            "clearcoat": 0.08 + 0.72 * w,
            "specular": 0.35 + 0.45 * w,
            "darken": 0.12 * w,
        }
    if kind == "hair":
        return {
            "roughness": 0.48 - 0.30 * w,
            "clearcoat": 0.05 + 0.55 * w,
            "specular": 0.25 + 0.55 * w,
            "darken": 0.22 * w,
        }
    if kind == "fabric":
        return {
            "roughness": 0.74 - 0.28 * w * absorb,
            "clearcoat": 0.02 + 0.35 * w * absorb,
            "specular": 0.2 + 0.3 * w,
            "darken": 0.38 * w * absorb,
            "wind_damp": 1.0 - 0.45 * w * absorb,
        }
    return {"roughness": 0.3, "clearcoat": 0.1 * w, "specular": 0.5, "darken": 0.05 * w, "wind_damp": 1.0}


def rain_streaks(rain: float, wind_force: np.ndarray, time: float, count: int = 420) -> tuple[np.ndarray, np.ndarray]:
    """Return line-segment endpoints for falling rain, angled by the wind vector."""
    if rain <= 0.01:
        return np.zeros((0, 3), np.float32), np.zeros((0,), np.uint32)
    rng = np.random.default_rng(7)
    seeds = rng.random((count, 3)).astype(np.float32)
    # Volume around the character.
    origin = np.stack(
        [
            (seeds[:, 0] - 0.5) * 3.2,
            0.2 + seeds[:, 1] * 2.4,
            (seeds[:, 2] - 0.5) * 3.2,
        ],
        axis=1,
    )
    fall = np.array([0.0, -1.0, 0.0], dtype=np.float32) + wind_force * 1.8
    fall = fall / max(float(np.linalg.norm(fall)), 1e-5)
    speed = 2.4 + rain * 2.2
    phase = (time * speed + seeds[:, 1] * 2.4) % 2.6
    heads = origin + fall[None, :] * phase[:, None]
    heads[:, 1] = 2.5 - phase
    length = 0.08 + rain * 0.16
    tails = heads - fall[None, :] * length
    positions = np.stack([heads, tails], axis=1).reshape(-1, 3).astype(np.float32)
    indices = np.arange(positions.shape[0], dtype=np.uint32)
    return positions, indices


def wind_damp_factor(wetness: float, fabric: str) -> float:
    return float(wet_surface("fabric", wetness, fabric).get("wind_damp", 1.0))
