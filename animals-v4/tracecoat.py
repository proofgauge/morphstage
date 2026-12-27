"""Independent checks on every tuft and every vertex in the walking mesh."""

import numpy as np


def root_error(obj, v):
    """Undo burial of all attached roots, compare to bind triangle barycentrics."""
    h = obj.s.height
    locks = obj.hide.locks
    index = len(obj.hide.p)
    peak = 0.0
    for (ids, w), (a, f, rel, *_) in zip(locks.roots, locks.pieces):
        skin = v[ids]
        source = (skin[:, :, :3] * w[:, :, None]).sum(1)
        normal = (skin[:, :, 3:6] * w[:, :, None]).sum(1)
        normal /= np.maximum(1e-10, np.linalg.norm(normal, axis=1, keepdims=True))
        roots = v[index : index + len(a), :3].reshape(len(ids), -1, 3)[:, :2].mean(1)
        roots = roots - normal * rel[:, 0, 2:3] * h
        peak = max(peak, float(np.linalg.norm(roots - source, axis=1).max()))
        index += len(a)
    assert index == len(obj.pieces[0][0])
    return peak


class FrameCheck:
    """All explicitly modelled fibres. Raw distance bound from gait checks."""

    def __init__(self, speed, fps=24):
        self.limit = 6.6 * speed / fps
        self.last = None
        self.peak = self.drift = 0.0
        self.jump_vertices = self.jump_fibres = self.jump_frames = self.n = 0

    def visit(self, obj, v, f):
        if self.last is None:
            self.ids = np.flatnonzero((v[:, 9] == -3) | (v[:, 9] == -5))
            self.reference = v[self.ids, 6:13].copy()
            self.count = len(self.ids)
            self.triangles = sum(n for _, n in obj.chunks)
        assert np.array_equal(v[self.ids, 6:13], self.reference)
        assert np.count_nonzero((v[:, 9] == -3) | (v[:, 9] == -5)) == self.count
        if hasattr(obj, "hide"):
            self.drift = max(self.drift, root_error(obj, v))
        sample = v[self.ids, :3]
        if self.last is not None:
            moves = np.linalg.norm(sample - self.last, axis=1)
            self.peak = max(self.peak, float(moves.max()))
            bad = moves > self.limit
            self.jump_vertices += int(bad.sum())
            self.jump_frames += int(bad.any())
            if bad.any():
                self.jump_fibres += int(np.unique(self.groups[bad]).size)
        else:
            # New fleece uses 7 vertices per tuft, fine hair uses 3.
            # Stored bent locks in other parts have 5 vertices.
            self.groups = fibres(v, f, self.ids)
        self.n += 1
        self.last = sample

    def report(self):
        r = dict(
            frames=self.n,
            triangles=self.triangles,
            vertices=self.count,
            fibres=int(self.groups[-1] + 1),
            vertex_steps=self.count * (self.n - 1),
            peak_mm=round(self.peak * 1000, 6),
            limit_mm=round(self.limit * 1000, 6),
            jumping_vertices=self.jump_vertices,
            jumping_fibres=self.jump_fibres,
            jumping_frames=self.jump_frames,
            root_drift_mm=round(self.drift * 1000, 6),
        )
        assert (
            self.jump_frames == 0 and self.drift < 1e-5 and self.triangles <= 60000
        ), r
        return r


def fibres(v, f, ids):
    # Each tuft occupies one consecutive vertex interval. Mark every edge
    # crossed by a triangle, then count the intervals between components.
    mask = np.zeros(len(v), bool)
    mask[ids] = True
    tri = f[mask[f[:, 0]]]
    assert mask[tri].all()
    delta = np.bincount(tri.min(1), minlength=len(v)) - np.bincount(
        tri.max(1), minlength=len(v)
    )
    end = np.cumsum(delta)[ids] == 0
    groups = np.cumsum(np.r_[False, end[:-1]])
    assert end[-1] and np.isin(np.bincount(groups), [3, 5, 7]).all()
    return groups
