"""Exact nearest *skin triangle* witnesses for ambiguous vertex-normal contact.

A nearest referenced skin vertex provides a finite upper bound. Indexed
triangle bounding boxes cover every cell they intersect, so a cube with that
radius includes every triangle that could beat the bound. Only a unique
oriented face-interior witness authorizes an oriented contact correction;
edges, vertices, ties, degenerate faces and uncertain orientation do not.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class FaceWitness:
    distance: float
    signed: float | None
    normal: np.ndarray | None
    triangle: int


class SkinFaceGrid:
    CELL = .04

    def __init__(self, points, indices, geometric_normals):
        self.points = np.asarray(points, dtype=np.float64)
        self.indices = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
        self.geometric_normals = np.asarray(geometric_normals, dtype=np.float64)
        self.used = np.zeros(len(points), dtype=bool)
        self.used[self.indices.reshape(-1)] = True
        tri = self.points[self.indices]
        self.lower, self.upper = tri.min(axis=1), tri.max(axis=1)
        self.a, self.b, self.c = tri[:, 0], tri[:, 1], tri[:, 2]
        self.ab, self.ac = self.b - self.a, self.c - self.a
        self.cross = np.cross(self.ab, self.ac)
        self.nn = np.einsum("ij,ij->i", self.cross, self.cross)
        self.d00 = np.einsum("ij,ij->i", self.ab, self.ab)
        self.d01 = np.einsum("ij,ij->i", self.ab, self.ac)
        self.d11 = np.einsum("ij,ij->i", self.ac, self.ac)
        self.den = self.d00 * self.d11 - self.d01 * self.d01
        lo = np.floor(self.lower / self.CELL).astype(np.int64)
        hi = np.floor(self.upper / self.CELL).astype(np.int64)
        self.buckets = defaultdict(list)
        for i, (start, end) in enumerate(zip(lo, hi)):
            for x in range(start[0], end[0] + 1):
                for y in range(start[1], end[1] + 1):
                    for z in range(start[2], end[2] + 1):
                        self.buckets[x, y, z].append(i)

    def nearest(self, point, nearest_vertex, upper_bound):
        if not self.used[nearest_vertex] or not math.isfinite(upper_bound) or upper_bound < 0:
            return None
        q = np.asarray(point, dtype=np.float64)
        if not np.isfinite(q).all():
            return None
        r = upper_bound + 1e-7
        start = np.floor((q - r) / self.CELL).astype(np.int64)
        end = np.floor((q + r) / self.CELL).astype(np.int64)
        candidates = set()
        for x in range(start[0], end[0] + 1):
            for y in range(start[1], end[1] + 1):
                for z in range(start[2], end[2] + 1):
                    candidates.update(self.buckets.get((x, y, z), ()))
        if not candidates:
            return None
        k = np.asarray(sorted(candidates), dtype=np.int64)
        k = k[np.all(self.lower[k] <= q + r, axis=1) & np.all(self.upper[k] >= q - r, axis=1)]
        if not len(k):
            return None
        a, b, c, n, ab, ac, nn = self.a[k], self.b[k], self.c[k], self.cross[k], self.ab[k], self.ac[k], self.nn[k]
        valid = nn > 1e-20
        t = np.divide(np.einsum("ij,ij->i", q - a, n), nn, out=np.zeros_like(nn), where=valid)
        plane = q - t[:, None] * n
        aq = plane - a
        va = np.einsum("ij,ij->i", aq, ab)
        vb = np.einsum("ij,ij->i", aq, ac)
        v = np.divide(self.d11[k] * va - self.d01[k] * vb, self.den[k], out=np.full_like(va, -1), where=self.den[k] > 1e-20)
        w = np.divide(self.d00[k] * vb - self.d01[k] * va, self.den[k], out=np.full_like(vb, -1), where=self.den[k] > 1e-20)
        inside = valid & (v >= 0) & (w >= 0) & (v+w <= 1)
        best = np.where(inside, np.sum((plane - q)**2, axis=1), np.inf)
        kind = np.where(inside, 0, -1)
        for edge, (first, second) in enumerate(((a,b),(b,c),(c,a)), 1):
            chord = second - first
            length = np.einsum("ij,ij->i", chord, chord)
            f = np.clip(np.divide(np.einsum("ij,ij->i", q-first, chord), length, out=np.zeros_like(length), where=length>1e-20), 0, 1)
            p = first + f[:, None] * chord
            d2 = np.sum((p-q)**2, axis=1)
            choose = d2 < best
            best[choose] = d2[choose]
            kind[choose] = edge
        i = int(np.argmin(best))
        distance = float(np.sqrt(best[i]))
        if not math.isfinite(distance) or distance > r:
            return None
        face_id = int(k[i])
        # Ambiguous ties/edge/vertex witnesses retain their true distance, but
        # may not authorize a change of collision direction or suppression.
        oriented = (
            kind[i] == 0 and min(v[i], w[i], 1-v[i]-w[i]) > 1e-5
            and np.count_nonzero(best <= best[i]+1e-12) == 1
            and float(np.dot(n[i], self.geometric_normals[self.indices[face_id]].mean(axis=0))) > 0
        )
        return FaceWitness(distance, float(t[i]*np.sqrt(nn[i])) if oriented else None,
                           n[i]/np.sqrt(nn[i]) if oriented else None, face_id)
