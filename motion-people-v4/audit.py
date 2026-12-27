"""Run the delivery-v5 temporal limits and geometry checks on exported points."""

import numpy as np
from rig import ry
from surface import Contact


class Audit:
    def __init__(self, w):
        self.w = w
        self.tree = Contact(w.v, w.skin)

    def check(self, score, frames):
        w = self.w
        foot = np.concatenate(list(w.soles.values()))
        anchor = None
        old = prev = None
        rows = []
        quiet = 0
        for i, f in enumerate(frames):
            v = f.body
            if (
                v.shape != (37105, 3)
                or v.dtype != np.float32
                or not np.isfinite(v).all()
            ):
                raise ValueError("Invalid Body 4.0 cache frame")
            feet = v[foot]
            if anchor is None:
                anchor = feet.copy()
                last = np.zeros(len(foot), bool)
            route = score.clips[0].walk if hasattr(score, "clips") else None
            height = (
                v[:, 1] - route.terrain(v) if hasattr(route, "terrain") else v[:, 1]
            )
            contact = height[foot] <= 0.0015
            anchor[~(last & contact)] = feet[~(last & contact)]
            slip = np.linalg.norm((feet - anchor)[:, ::2], axis=1).max()
            last = contact
            seat = 0
            for at, a, y in score.furniture:
                # Square solid under the whole seat surface, plus a 1 mm
                # horizontal safety margin. Test surface triangles too.
                q = (v - at) @ ry(a)
                hi = q[:, 1] < y
                lo = q[:, 2] < -0.3 * w.scale + 0.001
                inside = (
                    hi
                    & lo
                    & (q[:, 2] > -0.69 * w.scale - 0.001)
                    & (abs(q[:, 0]) < 0.245 * w.scale + 0.001)
                )
                seat += int(inside.sum())
                if np.any(hi & lo):
                    t = q[w.skin[(hi & lo)[w.skin].any(1)]]
                    seat += int(
                        np.count_nonzero(
                            (t[:, :, 1].min(1) < y)
                            & (t[:, :, 2].min(1) < -0.3 * w.scale)
                            & (t[:, :, 2].max(1) > -0.69 * w.scale)
                            & (abs(t[:, :, 0]).min(1) < 0.245 * w.scale)
                        )
                    )
            hits = self.tree(v)
            groups = " ".join(map(str, np.unique(w.labels[w.skin[hits]])))
            if prev is not None:
                d = v - prev
                length = lambda u: np.sqrt(np.einsum("ij,ij->i", u, u))
                quiet = quiet + 1 if length(d).max() < 1.0e-5 else 0
                if old is not None:
                    a = prev - old
                    back = 0.5 * np.max(length(a) + length(d) - length(a + d))
                    mid = 0.5 * length(d - a).max()
                    row = rows[-1]
                    row["reverse_mm"] = 1000.0 * float(back)
                    row["midpoint_mm"] = 1000.0 * float(mid)
                    row["jump"] = int(back > 0.030 * w.scale or mid > 0.065 * w.scale)
            old, prev = prev, v
            rows.append(
                dict(
                    frame=i,
                    name=f.name,
                    slip_mm=float(slip) * 1000,
                    floor_mm=float(height.min()) * 1000,
                    seat=seat,
                    self_pairs=len(hits),
                    reverse_mm=0.0,
                    midpoint_mm=0.0,
                    jump=0,
                    quiet=quiet,
                    regions=groups,
                )
            )
        if len(rows) != score.frames:
            raise ValueError("Wrong frame count")
        return rows


def summary(rows):
    def mx(key):
        return max(r[key] for r in rows)

    def total(key):
        return sum(r[key] for r in rows)

    return dict(
        frames=len(rows),
        slip_mm=mx("slip_mm"),
        min_y_mm=min(r["floor_mm"] for r in rows),
        max_y_min_mm=mx("floor_mm"),
        seat_hits=total("seat"),
        skin_hits=total("self_pairs"),
        reversals_mm=mx("reverse_mm"),
        midpoints_mm=mx("midpoint_mm"),
        jumps=total("jump"),
        quiet_frames=mx("quiet"),
    )


def problems(rows):
    for r in rows:
        if (
            r["slip_mm"] >= 5
            or r["floor_mm"] < 0
            or r["seat"] > 0
            or r["self_pairs"] > 0
            or r["jump"]
            or r["quiet"] > 48
        ):
            yield r
