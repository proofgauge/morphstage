"""Filmic toe roll-off so night scenes stay readable without crushing to black."""

from __future__ import annotations

import numpy as np

from .lighting import resolve_lighting


def _srgb_to_linear(x: np.ndarray) -> np.ndarray:
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, None)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def filmic_toe(linear: np.ndarray, shadow_lift: float) -> np.ndarray:
    """Lift the toe with a smooth shoulder so shadows keep pigment instead of going pure black."""
    lift = max(0.0, min(1.0, float(shadow_lift)))
    toe = 0.006 + lift * 0.048
    # Softplus-like toe: values near zero rise, highlights stay put.
    lifted = linear + toe * np.exp(-linear * (7.5 - lift * 3.0))
    # Gentle filmic shoulder.
    shoulder = lifted / (1.0 + lifted * 0.18)
    return shoulder


def apply_grade(image: np.ndarray, lighting: dict | None) -> np.ndarray:
    resolved = resolve_lighting(lighting)
    rgb = np.clip(image[..., :3].astype(np.float32), 0.0, 1.0)
    linear = _srgb_to_linear(rgb)
    # Exposure is applied in stops on top of the renderer view transform, kept mild.
    linear *= 2.0 ** (resolved["exposure"] * 0.15)
    linear = filmic_toe(linear, resolved["shadow_lift"])
    ratio = max(1.0, resolved["contrast_ratio"])
    # Key-to-fill: higher ratio deepens mid contrast without clipping the toe.
    contrast = 0.92 + 0.035 * (ratio - 1.0)
    mid = 0.18
    linear = mid * np.power(np.clip(linear / mid, 1e-6, None), contrast)
    out = np.clip(_linear_to_srgb(linear), 0.0, 1.0)
    if image.shape[-1] == 4:
        return np.concatenate([out, image[..., 3:4]], axis=-1)
    return out


def grade_png(path, lighting: dict | None) -> None:
    from .looks import _read_png, _write_png

    image = _read_png(path)
    graded = apply_grade(image, lighting)
    _write_png(path, graded)


def grade_sequence(out_dir, lighting: dict | None) -> None:
    from pathlib import Path

    for path in sorted(Path(out_dir).glob("frame_*.png")):
        grade_png(path, lighting)
