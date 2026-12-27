"""Fitted raglan yoke, bound front edges, rolled cuffs and reinforced pockets."""

import numpy as np
from numpy import sin, cos, pi
from cut import tunic, pattern, N, BAND, SKIRT, CIRC, SLEEVE
from base import settle, smooth, smooth_n, normals, WOOL, COTTON, KNIT, DENIM, HARD
from actors import soft
from forge import rgb

TORSO = N * (BAND + SKIRT + 1)


def cut_top(m, surface, l, liner):
    (v, q, uv), raw = tunic(m)
    keep = pattern()[1]
    keys = keep[q]
    sleeve = keys >= TORSO
    end = l.sleeve
    ar = 1 + (np.maximum(0, keys - TORSO) % (SLEEVE * CIRC)) // CIRC
    reached = np.where(sleeve, ar <= end, keys // N <= BAND + l.length).all(1)
    used, f = np.unique(q[reached], return_inverse=True)
    v = v[used]
    f = f.reshape(-1, 4)
    indices = keep[used]
    u = uv[reached].copy()
    u *= np.where(sleeve[reached].any(1)[:, None, None], [0.46, 0.6], [1.24, 1.5])
    row = indices // N
    a = indices % N * 2 * pi / N
    arm = indices >= TORSO
    k = 1 + (indices - TORSO) % (SLEEVE * CIRC) // CIRC
    color = rgb(l.color)
    ease = l.ease
    wide = soft(1, 8, row) * soft(21, 16, row)
    # Reduce the robe's volume. Release it below the belt to clear trouser side seams.
    local = (v - m.p[1]) @ m.r[1]
    neck = soft(8, 0, row)
    local[:, 0] *= 1 - (0.08 * neck + 0.038 * wide) * (~arm)
    local[:, 2] *= 1 - (0.11 * neck + 0.054 * wide) * (~arm)
    local[:, 1] += 0.018 * neck
    v = local @ m.r[1].T + m.p[1]
    legroom = soft(22, 37, row) * (1.0 - 0.77 * soft(48, 67, row)) * (~arm)
    dy = v - m.p[0]
    ease = ease + 0.012 * legroom
    margin = soft(34, 27, row) * soft(14, 25, row)
    if l.kind in ["dress", "formal", "gown"]:
        ease -= 0.026 * margin
    if l.kind in ["shirt", "tab"]:
        ease -= 0.004 * margin
    v[:, 0] += np.sign(dy[:, 0]) * abs(sin(a)) ** 0.8 * ease * (~arm)
    v[:, 2] += cos(a) * ease * (~arm)
    # A shaped back panel gives the waistband room without pulling down on the rim.
    v[:, 2] -= 0.040 * soft(-0.18, -0.92, cos(a)) * soft(23, 34, row) * soft(41, 35, row) * (~arm)
    if m.kneel:
        # Keep the back hem on top of the feet, released at the sides.
        p = m.p[0]
        weight = soft(36, 54, row) * (~arm)
        t = np.clip((row - 45) / (BAND + l.length - 45 if l.length > 11 else 1), 0, 1)
        back = soft(0.52, -0.34, cos(a))
        target = p + np.stack(
            [
                (0.255 + 0.041 * t) * sin(a),
                -0.103 - 0.295 * t + 0.255 * t * back,
                0.189 * cos(a) - 0.042 * t * back,
            ],
            1,
        )
        target[:, 1] += 0.011 * sin(9 * a + 0.3 * t)
        target[:, 2] += 0.015 * cos(8 * a - 0.6 * t + m.seed)
        v += (target - v) * weight[:, None]
    # Grain-dependent tension creases and hem inertia, evaluated at the current stride.
    rate, amount, delay = {
        WOOL: (4.8, 0.006, 0.93),
        KNIT: (7, 0.0055, 0.59),
        DENIM: (6, 0.0048, 0.31),
        COTTON: (10, 0.0036, 0.22),
    }[l.textile]
    angle = np.where(arm, (indices - TORSO) % CIRC * 2 * pi / CIRC, a)
    dist = np.where(arm, k / 40, row / 65)
    tension = sin(
        rate * angle + dist * 2 + 0.26 * sin(dist * 9 + m.seed) - m.walk * delay * sin(m.a - 2 * dist)
    )
    wrinkle = sin(dist * (34 + rate * 4) + 1.2 * sin(3 * angle + dist * 4))
    flap = soft(0.54, 1, dist) * m.walk * sin(m.a - delay * 3)
    n = normals(v, f)
    offset = amount * (tension + 0.64 * wrinkle + 0.78 * flap) * soft(1, 9, row)
    offset += arm * (l.ease * 0.51 - 0.011 * soft(3, 21, k) + 0.0024 * soft(35, 40, k))
    v += n * offset[:, None]
    rolled = arm & (k >= end - (3 if l.kind in ["sweater", "shirt", "overall"] else 1))
    v += n * rolled[:, None] * 0.003
    if liner:
        from base import close

        # The trouser belt ends under the top. Its open rim is not a solid cap.
        loc = (~arm) & (dy[:, 1] < 0.161) & (row >= 29)
        free = close(liner, v, f, 0.009, 3)
        delta = (free - v) * loc[:, None]
        delta[:, 1] = 0
        delta = smooth_n(delta, smooth(f, len(v)), 3)
        v += delta
    v = settle(surface, v, f)
    tint = np.broadcast_to(color, v.shape).copy()
    tint[rolled] *= 0.69
    tint[(~arm) & ((row == BAND + l.length) | (row <= 1))] *= 0.635
    if l.kind == "night":
        band = np.where(arm, indices % CIRC, indices % N) % 7
        tint[band <= 1] *= 0.71
    if l.kind == "patient":
        tint[(row % 3 == 0) & (indices % 5 == 0)] *= 0.77
    if l.kind == "sweater":
        shade = np.cos(angle * 36)
        tint *= 1 + 0.106 * shade[:, None]
    return (v, f, tint, u, indices)


class Garment:
    def __init__(self, g, m, body, l, liner):
        self.g = g
        self.m = m
        self.l = l
        v, q, c, uv, ids = cut_top(m, body, l, liner)
        self.end = BAND + l.length
        self.color = rgb(l.color)
        self.thread = self.color * 0.53 + rgb("edd6b5") * 0.22
        self.mat = l.textile
        g.frame(kind="top")
        g.add("Upper", v, q, c, self.mat, uv)
        self.index = np.full(TORSO + 2 * CIRC * SLEEVE, -1, dtype=int)
        self.index[ids] = np.arange(len(ids))
        self.v = v
        self.n = normals(v, q)
        self.body = body

    def at(self, row, col, z=0.004):
        row, col = np.broadcast_arrays(row, col)
        row = np.clip(row, 0, self.end - 0.0001)
        i = row.astype(int)
        j = np.floor(col).astype(int)
        u = (row - i)[..., None]
        v = (col - j)[..., None]
        p = 0
        for y, a in [(i, 1 - u), (i + 1, u)]:
            for x, b in [(j, 1 - v), (j + 1, v)]:
                loc = self.index[y * N + (x % N)]
                if np.min(loc) < 0:
                    raise ValueError(("armhole overlap", row.min(), row.max(), col.min(), col.max()))
                p += a * b * (self.v[loc] + self.n[loc] * np.asarray(z)[..., None])
        return p

    def line(self, name, points, width=0.0015, color=None, mat=None):
        self.g.tube(
            name,
            points,
            width,
            self.thread if color is None else color,
            self.mat if mat is None else mat,
            n=7,
        )

    def strip(self, name, row, left, right, color, mat, rise=0.006, thick=0.002):
        row = np.array(row)
        x = np.linspace(0, 1, 8)
        col = (1 - x) * np.broadcast_to(left, row.shape)[:, None] + x * np.broadcast_to(
            right, row.shape
        )[:, None]
        p = self.at(row[:, None], col, rise + x[None, :] * (1 - x[None, :]) * 0.007)
        self.g.sheet(name, p, color, mat, False)
        for j in [0, -1]:
            self.line(name + " piping", p[:, j], thick, color * 0.74, mat)
        return p

    def button(self, row, col=0, size=0.0085):
        p = self.at(row, col, 0.013)
        c = (
            rgb("e0d7c2")
            if self.l.kind in ["night", "shirt"]
            else self.color * 0.39 + rgb("443529") * 0.54
        )
        self.g.bead("Shank", p, [size, size, size * 0.57], c, HARD, n=12)
        for s in [-1, 1]:
            self.g.bead("Button holes", p + [s * 0.002, 0, size * 0.57], 0.00132, "382a20", HARD, n=6)

    def pocket(self, k, col, width=4.6):
        h = np.arange(k, k + 9)
        w = width * np.r_[np.ones(7), 0.87, 0.41]
        p = self.strip("Patch pocket", h, col - w, col + w, self.color * 0.91, self.mat, rise=0.008)
        self.line("Pocket binding", p[0], 0.003, self.color * 0.67)
        self.line("Pocket thread", p[1])
        if self.l.kind in ["overall", "rain"]:
            self.strip(
                "Pocket flap",
                np.linspace(k - 0.86, k + 1.2, 6),
                col - width,
                col + width,
                self.color,
                self.mat,
                0.014,
            )
            self.button(k + 0.72, col, 0.0063)

    def finish(self):
        g = self.g
        l = self.l
        g.frame(kind="finish")
        dark = self.color * 0.57
        facing = self.color * 0.81
        for j in range(2):
            start = TORSO + j * CIRC * SLEEVE
            for k in [l.sleeve - 1, l.sleeve - 2]:
                ids = self.index[start + k * CIRC + np.arange(CIRC + 1) % CIRC]
                self.line(
                    "Sleeve hem",
                    self.v[ids] + self.n[ids] * 0.0014,
                    0.0024 if k == l.sleeve - 1 else 0.0009,
                    dark if k == l.sleeve - 1 else self.thread,
                )
        for i, width in [(self.end, 0.0027), (0, 0.0047), (1.43, 0.0014)]:
            self.line("Binding", self.at(i, np.arange(N + 1), 0.002), width, facing)
        if l.placket == "plain":
            if l.kind in ["sweater", "dress", "formal"]:
                self.line("Neck rib", self.at(2.1, np.arange(N + 1), 0.003), 0.006, dark)
            if l.kind in ["dress", "formal"]:
                for j in [30, 31, 32]:
                    self.line("Waistband", self.at(j, np.arange(N + 1), 0.006), 0.008, dark)
            return
        if l.placket == "wrap":
            self.line(
                "Cross front",
                self.at(np.linspace(0, 31, 55), np.linspace(-10, 9, 55), 0.007),
                0.011,
                rgb(l.accent),
            )
            self.line(
                "Cross front",
                self.at(np.linspace(0, 15, 29), np.linspace(10, 0.1, 29), 0.006),
                0.010,
                rgb(l.accent),
            )
            if l.kind == "gown":
                for j in range(29, 34):
                    self.line("Sash", self.at(j, np.arange(N + 1), 0.01), 0.008, facing)
                self.line(
                    "Loose tie",
                    self.at(np.arange(32.0, 53.0), np.linspace(7, 5, 21), 0.018),
                    0.013,
                    dark,
                )
            return
        vneck = l.placket in ["tailor", "v", "vee"]
        depth = {"v": 21, "tailor": 25, "vee": 10}.get(l.placket, 0)
        if vneck:
            row = np.linspace(0.02, depth, depth * 2)
            width = 8.21 * (1.0 - row / (depth + 0.1))
            self.strip("Underlayer", row, -width, width, rgb(l.accent), COTTON, 0.006)
            for side in [-1, 1]:
                w = (
                    np.interp(row, [0, 4.4, 5.2, 6, depth], [3, 5.52, 3.44, 5.71, 0.28])
                    if l.placket == "tailor"
                    else 1.34
                )
                self.strip(
                    "Revere",
                    row,
                    side * width,
                    side * (width + w),
                    self.color * 1.17,
                    self.mat,
                    0.012,
                    0.0024,
                )
            if l.kind == "suit":
                self.strip("Tie", row[:38], -1.4, 1.4, dark, WOOL, 0.018)
        if l.placket != "vee":
            end = self.end - 0.12
            row = np.arange(depth + 0.13, end, 0.43)
            width = 1.22 if l.kind not in ["overall", "rain"] else 1.87
            self.strip("Placket", row, -width, width, facing, self.mat, 0.006)
            if l.placket == "zip":
                self.line("Zip tape", self.at(row, 0, 0.013), 0.0031, rgb("595758"), HARD)
                g.bead("Pull", self.at(6.2, 0, 0.019), [0.005, 0.014, 0.003], "b9ac88", HARD)
            else:
                for h in np.arange(depth + 2, self.end - 2, 7.2 if vneck else 5.7):
                    self.button(h, size=0.0103 if vneck else 0.0062)
        if l.placket in ["button", "snap", "zip"]:
            self.line("Stand collar", self.at(1, np.arange(N + 1), 0.008), 0.009, facing)
            if l.kind == "tab":
                self.strip(
                    "White collar tab",
                    np.linspace(0.12, 2, 6),
                    -2.23,
                    2.23,
                    rgb("faf6e6"),
                    COTTON,
                    0.019,
                )
            elif l.kind not in ["rain", "visitor", "winter"]:
                h = np.linspace(0.1, 6.76, 15)
                for side in [-1, 1]:
                    left = 1 + 5 * h / 6.76
                    self.strip(
                        "Collar leaf",
                        h,
                        left * side,
                        side * (9 - h * 0.417),
                        self.color * 1.09,
                        self.mat,
                        0.014,
                    )
        if l.kind in ["shirt", "night", "overall", "scrubs"]:
            self.pocket(12, 7.6)
            if l.kind == "overall":
                self.pocket(12, -7.6)
        if l.kind in ["rain", "visitor", "scrubs", "winter"]:
            for s in [-1, 1]:
                self.pocket(28, 10 * s, 5.41)
        if l.placket == "tailor":
            for s in [-1, 1]:
                self.strip(
                    "Welt",
                    np.linspace(31, 32.55, 6),
                    s * 5.7,
                    s * 16.5,
                    self.color * 0.84,
                    self.mat,
                    0.007,
                    0.0027,
                )
