"""Costume studies. Pose the original GNM point order through the articulated skeleton."""

import actors as ac
from actors import rz


def swivel(p, r, j, end, q):
    chain = slice(j, end)
    p[chain] = p[j] + (p[chain] - p[j]) @ q.T
    r[chain] = q @ r[chain]


def neutral(w):
    p, r = ac.at(w, 0, 0.0)
    for side, _, arm in ac.SIDES:
        for j, a in ((arm + 1, 0.062), (arm + 2, 0.183)):
            swivel(p, r, j, arm + 24, rz(-side * a))
    return p, r
