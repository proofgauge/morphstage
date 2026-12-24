"""Conservative spherical-cap culling for exact radial triangle queries.

A ray from a sphere center intersecting a triangle has a direction in
the normalized convex cone of its three vertex directions. A positive
spherical cap containing these directions therefore contains the hit
direction, with a conservative extra margin for barycentric tolerance.
The actual intersection remains Moller-Trumbore; this is not an
approximate sphere intersection or a geometry modification.
"""
from __future__ import annotations

import numpy as np

_BARY_EPS = 1e-8
_DET_EPS = 1e-12
_CHUNK = 256


class CorneaRayIndex:
    def __init__(self, center: np.ndarray, triangles: np.ndarray):
        c = np.asarray(center, dtype=np.float64)
        t = np.asarray(triangles, dtype=np.float64)
        if (c.shape != (3,) or t.ndim != 3 or t.shape[1:] != (3, 3)
                or len(t) == 0 or not np.isfinite(c).all() or not np.isfinite(t).all()):
            raise ValueError("Radial index requires a finite center and nonempty triangles")
        with np.errstate(over="ignore", invalid="ignore"):
            t = t - c
            radius = np.linalg.norm(t, axis=2)
        if not np.isfinite(t).all() or not np.isfinite(radius).all():
            raise ValueError("Triangle coordinates are too large for radial indexing")
        self.e1 = t[:, 1] - t[:, 0]
        self.e2 = t[:, 2] - t[:, 0]
        self.tv = -t[:, 0]
        self.q = np.cross(self.tv, self.e1)
        self.tn = np.sum(self.e2 * self.q, axis=1)
        directions = t / np.maximum(radius[:, :, None], 1e-30)
        cap_sum = directions.sum(axis=1)
        cap_norm = np.linalg.norm(cap_sum, axis=1)
        self.caps = cap_sum / np.maximum(cap_norm[:, None], 1e-30)
        threshold = np.min(np.einsum("fij,fj->fi", directions, self.caps), axis=1)
        # Accepted numerical hits may lie just beyond an exact triangle
        # edge by barycentric epsilon. Widen conservatively by the bounded
        # direction perturbation from at most two negative weights. Any
        # cap not safely in a positive hemisphere is unbounded.
        pad = 8.0 * _BARY_EPS * radius.max(axis=1) / np.maximum(
            radius.min(axis=1) * threshold, 1e-30,
        ) + 1e-11
        self.unbounded = (cap_norm < 1e-8) | (radius.min(axis=1) < 1e-12) | (threshold <= pad)
        self.thresholds = threshold - pad
        self.face_count = len(t)
        self.last_candidate_pairs = 0
        self.last_fallback_rays = 0

    def _dense(self, direction: np.ndarray) -> np.ndarray:
        hx = np.cross(direction[:, None, :], self.e2[None, :, :])
        det = np.einsum("fj,nfj->nf", self.e1, hx)
        inv = np.divide(1.0, det, out=np.zeros_like(det), where=np.abs(det) > _DET_EPS)
        u = np.einsum("fj,nfj->nf", self.tv, hx) * inv
        v = np.einsum("nj,fj->nf", direction, self.q) * inv
        t = self.tn[None, :] * inv
        ok = ((np.abs(det) > _DET_EPS) & (u >= -_BARY_EPS) & (v >= -_BARY_EPS)
              & (u + v <= 1.0 + _BARY_EPS) & (t > 0))
        return np.min(np.where(ok, t, np.inf), axis=1)

    def radii(self, directions: np.ndarray, *, dense: bool = False) -> np.ndarray:
        """Nearest positive hit distance in source units; infinity for no hit."""
        d = np.asarray(directions, dtype=np.float64)
        if d.ndim != 2 or d.shape[1] != 3 or not np.isfinite(d).all():
            raise ValueError("Rays must be finite (N,3) directions")
        lengths = np.linalg.norm(d, axis=1)
        if np.any(~np.isfinite(lengths)) or np.any(lengths <= 1e-30):
            raise ValueError("Ray directions must be finite and nonzero")
        d = d / lengths[:, None]
        output = np.full(len(d), np.inf)
        self.last_candidate_pairs = 0
        self.last_fallback_rays = 0
        for start in range(0, len(d), _CHUNK):
            chunk = d[start:start + _CHUNK]
            if dense:
                output[start:start + len(chunk)] = self._dense(chunk)
                self.last_candidate_pairs += len(chunk) * self.face_count
                continue
            rows, faces = np.where(
                (chunk @ self.caps.T >= self.thresholds[None, :]) | self.unbounded[None, :],
            )
            self.last_candidate_pairs += len(rows)
            rv = chunk[rows]
            hx = np.cross(rv, self.e2[faces])
            det = np.sum(self.e1[faces] * hx, axis=1)
            inv = np.divide(1.0, det, out=np.zeros_like(det), where=np.abs(det) > _DET_EPS)
            u = np.sum(self.tv[faces] * hx, axis=1) * inv
            v = np.sum(rv * self.q[faces], axis=1) * inv
            t = self.tn[faces] * inv
            ok = ((np.abs(det) > _DET_EPS) & (u >= -_BARY_EPS) & (v >= -_BARY_EPS)
                  & (u + v <= 1.0 + _BARY_EPS) & (t > 0))
            out = output[start:start + len(chunk)]
            np.minimum.at(out, rows[ok], t[ok])
            missed = ~np.isfinite(out)
            if np.any(missed):
                count = int(missed.sum())
                self.last_fallback_rays += count
                self.last_candidate_pairs += count * self.face_count
                out[missed] = self._dense(chunk[missed])
        return output
