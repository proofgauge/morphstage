"""Fit the heel of each palm and pads independently after the reach solve."""

import numpy as np
from scipy.spatial import cKDTree

from rig import curve
from touch import prepare


def regions(body, which):
    if which == "back":
        return (body.labels <= 3) & (body.v[:, 2] < 0.01)
    if which == "upper":
        return (body.labels == 8) | (body.labels == 9)
    if which == "support":
        return (body.labels == 32) | (body.labels == 33)
    raise ValueError(which)


def distances(w, v, s, tree):
    h = w.hands[s]
    results = []
    for lo, hi in ((0.018, 0.078), (0.081, 0.16)):
        pts = v[h.dst[(h.s > lo) & (h.s < hi)]]
        d, j = tree.query(pts)
        k = d.argmin()
        results.append((d[k], tree.data[j[k]] - pts[k]))
    return results


def settle(actor, target, s, which, mix):
    # Fade the displacement into the forearm. Avoid projecting the entire hand
    # onto a single plane on the curved shoulder blade.
    w, v, p = actor
    b, u, _ = target
    prepare(w)
    tree = cKDTree(u[regions(b, which)])
    hand = w.hands[s]
    ind, amount = w.patch["move", s]
    part = np.zeros(len(v))
    part[ind] = amount[:, 0]
    part[hand.dst] *= curve(0.117, 0.055, hand.s)
    d, direction = distances(w, v, s, tree)[0]
    delta = direction * (mix * min(0.010, max(0, d - 0.0034)) / max(d, 1e-6))
    v[ind] += part[ind, None] * delta
    j = hand.h
    p[j : j + 21] += delta * curve(0.117, 0.055, w.b[j, 1] - w.b[j : j + 21, 1])[:, None]
