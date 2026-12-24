"""A bounded shoulder-motion proxy using the rig's existing local Euler convention."""
from __future__ import annotations

import math
from typing import Sequence


def finite(value: float, default: float = 0.0) -> float:
    return float(value) if math.isfinite(value) else default


def bounded(value: float, low: float, high: float, default: float = 0.0) -> float:
    return min(high, max(low, finite(value, default)))


def elevation_rise(
    angles: Sequence[float],
    signs: Sequence[float],
    bind_direction: Sequence[float] | None,
) -> float:
    """Change in humeral elevation from the neutral bind direction; not scapula motion."""
    if bind_direction is None or len(bind_direction) != 3:
        return 0.0
    x, y, z = map(float, bind_direction)
    length = math.sqrt(x * x + y * y + z * z)
    if not math.isfinite(length) or length < 1e-8:
        return 0.0
    rx, ry, rz = (math.radians(finite(angle) * sign) for angle, sign in zip(angles, signs))
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # Rz * Ry * Rx matches lbs.euler_xyz_matrix and the existing SIGN map.
    xy, xz = cx * y - sx * z, sx * y + cx * z
    yx = cy * x + sy * xz
    rotated_y = sz * yx + cz * xy
    neutral = math.acos(bounded(-y / length, -1.0, 1.0))
    elevated = math.acos(bounded(-rotated_y / length, -1.0, 1.0))
    return max(0.0, math.degrees(elevated - neutral))


def shoulder_drive(
    angles: Sequence[float],
    signs: Sequence[float],
    bind_direction: Sequence[float] | None,
    onset: float,
) -> float:
    onset = bounded(onset, 0.0, 180.0, 30.0)
    legacy = max(0.0, finite(angles[0]) - onset)
    geometric = max(0.0, elevation_rise(angles, signs, bind_direction) - onset)
    # Conservative compatibility floor: fix roll-driven support without
    # removing the already-authored forward-flex response of other clips.
    return min(180.0, max(legacy, geometric))
