"""Authored full-endpoint slouch contract shared by exporter and runtime.

Morph controls linearly blend exported endpoint deltas. Applying a partial
rotation by the slider angle would not match that additive mesh contract.
"""
from __future__ import annotations

import numpy as np

JOINT_SLOUCH_CONVENTION = "mesh-full-endpoint-v1"
JOINT_SLOUCH_FIELD = "jointMorphSlouch"
SLOUCH_PIVOT_Y = 1.05
SLOUCH_ANGLE = .28


def slouch_endpoint(points: np.ndarray) -> np.ndarray:
    # Identical to the previously authored full mesh endpoint. Keep the
    # original float32 array subtraction and float64 trigonometric math.
    pitched = np.asarray(points, dtype=np.float32).copy()
    pivot_y = SLOUCH_PIVOT_Y
    cy, sy = np.cos(SLOUCH_ANGLE), np.sin(SLOUCH_ANGLE)
    mask = pitched[:, 1] > pivot_y
    y = pitched[mask, 1] - pivot_y
    z = pitched[mask, 2]
    pitched[mask, 1] = pivot_y + y * cy - z * sy
    pitched[mask, 2] = y * sy + z * cy
    return pitched


def validate_joint_slouch(manifest, joint_bind, joint_morphs):
    """Older packs keep their exact data. New declaration must be credible."""
    if JOINT_SLOUCH_FIELD not in manifest:
        return
    if (manifest[JOINT_SLOUCH_FIELD] != JOINT_SLOUCH_CONVENTION
            or "posture_slouch" not in joint_morphs):
        raise ValueError("Invalid or unsupported joint slouch endpoint convention")
    expected = slouch_endpoint(joint_bind) - joint_bind
    delta = joint_morphs["posture_slouch"]
    # Permit at most a tiny float32 math-library rounding difference across
    # platforms; zero or unrelated joint endpoints cannot pass.
    if delta.shape != expected.shape or not np.allclose(delta, expected, rtol=0., atol=2e-7):
        raise ValueError("Joint slouch endpoint does not match the authored mesh endpoint")
