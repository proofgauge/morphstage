"""Calibrate continuous optical boundaries against official source groups.

This is a research tool, not a new runtime format or a replacement eye mesh.
No image, texture or derived array is bundled.
"""
from __future__ import annotations
import numpy as np


def calibrate_eye_optics(asset: dict) -> tuple[np.ndarray, np.ndarray, list[tuple[float, ...]]]:
    """Return local optical unit vectors and two shared angle thresholds.

    The source is the pinned GNM template with official eye/cornea/iris/pupil
    masks. One idealized circular cap per region is chosen strictly in the
    source vertices' angular gaps. Reject non-separable groups rather than
    silently painting an arbitrary new eye.
    """
    p = np.asarray(asset["positions"], dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise ValueError("Optical calibration needs finite source positions")
    masks = {k: np.asarray(asset["masks"][k], dtype=bool)
             for k in ("eye", "cornea", "iris", "pupil")}
    if any(x.shape != (len(p),) for x in masks.values()):
        raise ValueError("Optical source mask shape mismatch")
    if np.any(masks["pupil"] & ~masks["iris"]) or np.any(masks["iris"] & ~masks["eye"]):
        raise ValueError("Optical source containment mismatch")
    local = np.zeros_like(p, dtype=np.float32)
    bands = []
    for sign in (-1, 1):
        # GNM's fixed Y-up median plane is X=0, +Z forward. Source calibration
        # is not a world-space pose estimator; callers must use the rest data.
        eye = (p[:, 0] * sign > 0) & masks["eye"]
        cornea = (p[:, 0] * sign > 0) & masks["cornea"]
        pupil = eye & masks["pupil"]
        iris = eye & masks["iris"]
        ring, sclera = iris & ~pupil, eye & ~iris
        if min(pupil.sum(), ring.sum(), sclera.sum(), cornea.sum()) < 4:
            raise ValueError("Missing bilateral ocular source groups")
        pts = p[cornea]
        # Shift to the centroid for better conditioning, then fit the spherical
        # center in meters. This is only a stable optical-coordinate basis.
        origin = pts.mean(axis=0)
        t = pts - origin
        M = np.column_stack((2*t, np.ones(len(t))))
        coeff, _, rank, _ = np.linalg.lstsq(M, np.sum(t*t, axis=1), rcond=None)
        if rank != 4 or not np.isfinite(coeff).all():
            raise ValueError("Degenerate source corneal center fit")
        center = origin + coeff[:3]
        axis = np.median(p[pupil], axis=0) - center
        norm = np.linalg.norm(axis)
        if not norm > 1e-8:
            raise ValueError("Degenerate source optical axis")
        axis /= norm
        x = np.array([1., 0., 0.])
        x -= np.dot(x, axis)*axis
        tangent_norm = np.linalg.norm(x)
        if not tangent_norm > 1e-8:
            raise ValueError("Source optical tangent is degenerate")
        x /= tangent_norm
        y = np.cross(axis, x)
        q = p[eye] - center
        lengths = np.linalg.norm(q, axis=1, keepdims=True)
        if np.any(lengths <= 1e-8):
            raise ValueError("Ocular vertex is at the optical center")
        local[eye] = (q/lengths) @ np.column_stack((x, y, axis))
        angles = np.rad2deg(np.arccos(np.clip(local[:, 2], -1, 1)))
        bands.append((float(angles[pupil].max()), float(angles[ring].min()),
                      float(angles[ring].max()), float(angles[sclera].min())))
    pmax, rmin = max(x[0] for x in bands), min(x[1] for x in bands)
    rmax, smin = max(x[2] for x in bands), min(x[3] for x in bands)
    if not 0 < pmax < rmin <= rmax < smin < 180:
        raise ValueError("Official groups are not angularly separable in both eyes")
    thresholds = np.asarray(((pmax+rmin)/2, (rmax+smin)/2), dtype=np.float32)
    angle = np.rad2deg(np.arccos(np.clip(local[:, 2], -1, 1)))
    eye = masks["eye"]
    if (not np.allclose(np.linalg.norm(local[eye], axis=1), 1., rtol=0, atol=2e-7)
            or not np.array_equal((angle < thresholds[0]) & eye, masks["pupil"])
            or not np.array_equal((angle < thresholds[1]) & eye, masks["iris"])):
        raise ValueError("Continuous optical calibration changed a source vertex label")
    return local, thresholds, bands
