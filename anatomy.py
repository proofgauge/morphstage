"""Bind-space measurements, articulation and surface appearance (millimetres)."""

import os
from math import cos, pi, sin

import numpy as np
from scipy.sparse import csr_matrix

from model import load_gnm_asset

V = np.array


def normalize(x):
    return x / np.maximum(1e-10, np.linalg.norm(x, axis=-1, keepdims=True))


def sat(x):
    return np.clip(x, 0.0, 1.0)


def ramp(a, b, x):
    t = sat((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def bell(x, w):
    return np.exp(-0.5 * (x / w) ** 2)


def rx(x):
    c, s = cos(x), sin(x)
    return V([[1.0, 0, 0], [0, c, -s], [0, s, c]])


def ry(x):
    c, s = cos(x), sin(x)
    return V([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def rz(x):
    c, s = cos(x), sin(x)
    return V([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


X, Y, Z = np.eye(3)


def basis(y, z):
    y = normalize(y)
    x = normalize(np.cross(y, z))
    return np.stack([x, y, np.cross(x, y)], 1)


def adjacency(f, n):
    i, j = f.ravel(), np.roll(f, 1, axis=1).ravel()
    a = csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n))
    a = a + a.T
    return a.multiply(1 / np.maximum(1, a.sum(axis=1).A)).tocsr()


def subdivide(a, f):
    edges = np.stack((f, np.roll(f, -1, axis=1)), 2).reshape(-1, 2)
    keys, index = np.unique(
        edges.min(1) * np.int64(len(a)) + edges.max(1), return_inverse=True
    )
    e = np.stack(np.divmod(keys, len(a)), 1)
    i, j, k = f.T
    u, v, w = index.reshape(-1, 3).T + len(a)
    f = np.concatenate(
        [np.stack(t, 1) for t in [(i, u, w), (j, v, u), (k, w, v), (u, v, w)]]
    ).astype("i")
    a = np.concatenate([a, a[e].mean(1)])
    a += 0.51 * (adjacency(f, len(a)) @ a - a)
    return a, f


def extract(gnm):
    asset = load_gnm_asset(gnm or os.environ.get("GNM_DIR", "assets/gnm"))
    p = asset["positions"].astype(float) * 1000
    idx = asset["skin_index"]
    wt = asset["skin_weight"]

    def joint(i, j):
        a = ((idx == i) & (wt > 0.14)).any(1) & ((idx == j) & (wt > 0.14)).any(1)
        return p[a].mean(0)

    w = joint(10, 11)
    y = normalize(joint(20, 11) - w)
    z = normalize(np.cross(joint(16, 11) - joint(28, 11), y))
    frame = np.stack([np.cross(y, z), y, z], 1)
    v = (p - w) @ frame
    lab = idx[np.arange(len(idx)), wt.argmax(1)]
    f = asset["parts"]["skin"].reshape(-1, 3)
    keep = (lab >= 10) & (lab < 32) & (v[:, 1] > -105)
    f = f[keep[f].all(1)]
    ids, remap = np.unique(f, return_inverse=True)
    f = remap.reshape(-1, 3).astype("i")
    q = v[ids]
    weights = np.zeros((len(q), 5))
    for i, h in enumerate(range(12, 32, 4)):
        weights[:, i] = np.sum(wt[ids] * ((idx[ids] >= h) & (idx[ids] < h + 4)), 1)
    weights[lab[ids] == 10] = 0
    j = np.array(
        [
            [
                (joint(11, i) - w) @ frame,
                (joint(i, i + 1) - w) @ frame,
                (joint(i + 1, i + 2) - w) @ frame,
            ]
            for i in range(12, 32, 4)
        ]
    )
    return q, f, weights, j, ids, frame, w


# Means in millimetres, Egyptian subgroup, Scientific Reports 2025, table 2.
# Surface lengths start at a skin crease. They are not bone segment lengths.
SIZE = {
    "m": V([184.4, 87.5, 62.8, 71.9, 80.5, 74.7, 59.1]),
    "f": V([173.3, 78.0, 58.8, 70.1, 79.8, 69.9, 54.8]),
}


def surface(p, f):
    n = np.zeros_like(p)
    a, b, c = p[f].transpose(1, 0, 2)
    g = np.cross(b - a, c - a)
    for i in range(3):
        np.add.at(n, f[:, i], g)
    return normalize(n)


def foldline(d, width=1.0):
    return bell(d, width * 0.38) - 0.22 * bell(abs(d) - width, width * 0.65)


def plate(p, faces, L, width, work, age):
    # Cast parallel rays into the actual distal phalanx. Keep the nail's
    # sides tucked into its folds while lifting the free, unvascularised rim.
    u, t = np.meshgrid(np.linspace(-1, 1, 23), np.linspace(0, 1, 31))
    i = np.arange(u.size).reshape(u.shape)[:-1, :-1].ravel()
    f = np.concatenate(
        [np.stack(a, 1) for a in [(i, i + 23, i + 1), (i + 1, i + 23, i + 24)]]
    )
    u = u.ravel()
    t = t.ravel()
    length = width * 2.08
    mask = p[:, 1] > L - length - 4
    strip = p[mask & (p[:, 1] < L - 4)]
    xc = (np.max(strip[:, 0]) + np.min(strip[:, 0])) * 0.5
    x = xc + width * u * (1 - 0.23 * abs(2 * t - 1) ** 5)
    y = L - 2.15 - length + length * t + 1.9 * u * u * (1 - t) - 1.8 * t * u * u
    # The fingertip narrows quickly. Fit the transverse extent at every
    # row of the plate before intersecting, including on the rotated thumb.
    ys = np.linspace(L - length - 4, L - 0.8, 36)
    span = np.stack([p[(np.abs(p[:, 1] - h) < 1.32) & mask, 0].min() for h in ys])
    right = np.stack([p[(np.abs(p[:, 1] - h) < 1.32) & mask, 0].max() for h in ys])
    lo = np.interp(y, ys, span)
    hi = np.interp(y, ys, right)
    x = 0.5 * (lo + hi) + (x - xc) * np.minimum(1.0, 0.406 * (hi - lo) / width)
    z = np.zeros_like(y) + 100
    tri = p[faces[mask[faces].any(1)]]
    for a, b, c in tri:
        b = b - a
        c = c - a
        area = b[0] * c[1] - b[1] * c[0]
        if abs(area) < 1e-8:
            continue
        i = ((x - a[0]) * c[1] - (y - a[1]) * c[0]) / area
        j = ((y - a[1]) * b[0] - (x - a[0]) * b[1]) / area
        k = (i >= 0) & (j >= 0) & (i + j <= 1)
        z[k] = np.minimum(z[k], (a[2] + b[2] * i + c[2] * j)[k])
    if np.any(z == 100):
        # Withdraw an outlying rim sample to the nearest covered nail row.
        from scipy.spatial import cKDTree

        good = z < 100
        xy = np.stack([x, y], 1)
        k = cKDTree(xy[good]).query(xy[~good])[1]
        x[~good], y[~good], z[~good] = x[good][k], y[good][k], z[good][k]
    z -= (
        0.18 + 0.215 * (1 - u**2) + 0.14 * t - 0.36 * abs(u) ** 10 - 0.34 * (1 - t) ** 9
    )
    root = ramp(0.21, 0.095, t + 0.092 * u * u)
    tip = ramp(0.82, 0.865, t + 0.057 * u * u + 0.014 * np.sin(u * 5))
    col = (
        V([208.0, 142, 122])
        + root[:, None] * V([17, 29, 24])
        + tip[:, None] * V([37, 67, 58])
    )
    dirt = ramp(0.71, 0.93, t + 0.04 * np.sin(14 * u) + 0.017 * np.sin(28 * u)) * ramp(
        1.04, 0.9, t
    )
    col -= work**2 * 0.76 * (dirt[:, None] * V([126, 111, 104]) + V([12, 26, 28]))
    col -= age * V([3, 9, 16])
    col -= V([34, 35, 33]) * (abs(u) ** 10)[:, None]
    return np.stack([x, y, z], 1), f, col, np.stack([u * width, t * length, z * 0], 1)


def hinge(local, s, theta, radius):
    # Circular arc through a finite hinge zone. No discontinuous vertex cuts.
    x, y, z = local.T
    k = np.clip((y - s + radius) * (0.5 / radius), 0, 1)
    a = theta * k
    arc = k * 2 * radius * np.sinc(a / (2 * pi))
    tail = np.maximum(y - s - radius, 0)
    b = np.minimum(y, s - radius)
    return np.stack(
        [
            x,
            b + arc * np.cos(a / 2) + tail * np.cos(a) - z * np.sin(a),
            arc * np.sin(a / 2) + tail * np.sin(a) + z * np.cos(a),
        ],
        1,
    )


class Hand:
    def __init__(
        self,
        age=45,
        sex="m",
        build="normal",
        work=0.4,
        seed=3,
        gnm=None,
        level=2,
        plain=False,
    ):
        if sex not in SIZE or not (18 <= age <= 99 and 0 <= work <= 1 and seed >= 0):
            raise ValueError("Use m or f, 18–99 years, 0–1 work, nonnegative seed")
        self.age = age
        self.sex = sex
        self.work = work
        self.seed = seed
        self.plain = plain
        self.years = old = float(ramp(23, 78, age))
        heavy = {"thin": -1.0, "normal": 0.0, "strong": 1.0}[build]
        self.build = build
        rng = np.random.default_rng(seed)
        q, f, w, j, _, _, _ = extract(gnm)
        # Straighten the forearm of the exported rest pose. Blend the dorsal
        # and volar outlines separately near the carpus.
        x, y, z = q.T
        xp = [-110, -92, -70, -50, -35, -22, -10, 0, 8, 12, 16, 20, 28, 35]
        top = np.interp(y, xp, [12, 9, 2, 12, 20, 25, 28, 29, 30, 34, 36, 38, 40, 43])
        low = np.interp(
            y,
            xp,
            [-73, -72, -74, -76, -78, -78, -75, -63, -40, -30, -21, -15, -12, -12],
        )
        t = ramp(25, 0, y)
        z[:] = mix(
            z, 6 + (2 * (z - low) / (top - low) - 1) * (21.4 + 11 * ramp(0, -115, y)), t
        )
        x -= t * np.interp(y, [-102, -60, -25, 0], [22, 13, 5, 2])
        x *= 1 + 0.049 * ramp(0, -85, y)
        self.scale = sy = SIZE[sex][0] / 171.0 * (1 + rng.uniform(-0.023, 0.023))
        sx = SIZE[sex][1] / 84.0 * (1 + 0.039 * heavy + rng.uniform(-0.021, 0.021))
        sz = (sy + sx) * 0.5 * (0.95 + 0.064 * heavy - 0.026 * old)
        self.factors = g = V([sx, sy, sz])
        x *= sx
        y *= sy
        z *= sz
        j *= g
        self.finger_length = (
            (SIZE[sex][2:] / SIZE["m"][2:])
            / (SIZE[sex][0] / SIZE["m"][0])
            * rng.uniform(0.972, 1.035, 5)
        )
        a = np.column_stack([q, w])
        for _ in range(level):
            a, f = subdivide(a, f)
        # Loft the single open wrist ring to continue the forearm past the
        # camera gate. Retain the measured elliptical section and winding.
        edges = np.concatenate([f[:, [i, (i + 1) % 3]] for i in range(3)])
        _, ids, count = np.unique(
            np.sort(edges, axis=1), axis=0, return_counts=True, return_index=True
        )
        first, second = edges[ids[count == 1]].T
        if len(first) != len(set(first)) or np.max(a[first, 1]) > -76:
            raise ValueError("Unexpected wrist boundary")
        ring = a[first].copy()
        lookup = np.full(len(a), -1, dtype=int)
        lookup[first] = np.arange(len(first))
        offset = lookup[second]
        for at in [116, 129, 144, 165, 194, 228, 271, 315]:
            new = ring.copy()
            new[:, 1] = -sy * at
            new[:, [0, 2]] *= 1 + 0.185 * ramp(106, 208, at)
            new[:, 2] -= 3 * ramp(138, 295, at)
            left = len(a) + np.arange(len(first))
            right = left[offset]
            a = np.concatenate([a, new])
            f = np.concatenate(
                [
                    f,
                    np.stack([second, first, left], 1),
                    np.stack([left, right, second], 1),
                ]
            ).astype("i")
            first, second = left, right
        # Relax the carpal transition without softening the fingertips.
        adj = adjacency(f, len(a))
        gate = ramp(38, 7, a[:, 1])[:, None]
        for _ in range(13):
            a += 0.76 * gate * (adj @ a - a)
        self.f = f
        self.j = j
        self.v = q = a[:, :3].copy()
        w = a[:, 3:]
        self.skin_count = len(q)
        self.weights = w
        self.dominant = np.where(w.max(1) > 0.35, 1 + w.argmax(1), 0)
        # Axes from actual skin-weight overlap rings. GNM joint binds are
        # in the skeleton rest frame, not the hand's neutral surface frame.
        self.orig = []
        self.R = []
        self.length = []
        self.curves = []
        for i, m in enumerate(j):
            base = m[int(i == 0)]
            rot = basis(m[-1] - base, -X if i == 0 else Z)
            p = (q - base) @ rot
            k = w[:, i] > 0.65
            L = p[k, 1].max()
            self.orig.append(base)
            self.R.append(rot)
            self.length.append(L)
        self.length = V(self.length) * self.finger_length
        self.orig = V(self.orig)
        self.paint(rng, heavy)
        self.groups = []
        n = self.skin_count
        plates = []
        nails = []
        nail_t = []
        self.nail_ranges = []
        for i, ori in enumerate(self.orig):
            ix = np.flatnonzero(w[:, i] > 1e-6)
            p = (q[ix] - ori) @ self.R[i]
            L = self.length[i]
            p[:, 1] *= self.finger_length[i]
            # Keep the free edges of all five plates attached even in flexion.
            if not plain:
                k = np.full(len(q), -1)
                k[ix] = np.arange(len(ix))
                local = k[f[(k[f] >= 0).all(1)]]
                nail, tri, col, uv = plate(
                    p, local, L, sx * [6.65, 5.7, 5.85, 5.35, 4.72][i], work, old
                )
                self.nail_ranges.append(slice(n, n + len(nail)))
                plates.append(tri + n)
                n += len(nail)
                nails.append(col)
                nail_t.append(uv)
                p = np.concatenate([p, nail])
            self.groups.append((ix, p, w[ix, i, None]))
        self.tri = np.concatenate([f] + plates).astype("i")
        self.mat = np.ones(n)
        self.mat[len(q) :] = 2
        self.color = np.concatenate([self.color] + nails)
        self.tex = np.concatenate([q] + nail_t)
        self.fold = np.pad(self.fold, (0, n - len(q)))
        # Distribute a change of support over the interdigital web.
        # Only the MCP fan and thumb saddle move together.
        a = adjacency(self.f, len(q))
        g = np.zeros(len(q))
        for i, base in enumerate(self.orig):
            local = (q - base) @ self.R[i]
            k = (
                bell(local[:, 1] - 2, 16 if i == 0 else 13)
                * bell(local[:, 0], 13)
                * bell(local[:, 2], 15)
            )
            g = np.maximum(g, k)
        self.soft = np.flatnonzero(g > 0.04)
        self.softness = ramp(0.08, 0.68, g[self.soft])[:, None]
        self.avg = a[self.soft]
        self.origv = q.copy()
        self.base = self.avg @ q - q[self.soft]
        for _ in range(16):
            w[self.soft] += 0.86 * (self.avg @ w - w[self.soft]) * self.softness
        self.groups = [
            (ix, v, w[ix, i, None]) for i, (ix, v, sw) in enumerate(self.groups)
        ]
        self.links = []
        self.offsets = []
        for i, L in enumerate(self.length):
            self.links.append(V([0.49, 0.76]) * L if i else V([0.46]) * L)
        self.members = [
            np.flatnonzero(
                (self.dominant == i + 1)
                & (((q - self.orig[i]) @ self.R[i])[:, 1] > self.length[i] * 0.54)
            )
            for i in range(5)
        ]

    def paint(self, rng, heavy):
        old = self.years
        work = self.work
        q = self.v
        n = surface(q, self.f)
        x, y, _ = (q / self.factors).T
        normal = n[:, 2]
        dorsal = ramp(0.23, -0.52, normal)
        palm = ramp(-0.2, 0.62, normal)
        tint = rng.uniform(-11, 12)
        color = np.tile(
            V([186.0, 123.0, 87.0]) + tint * V([1, 0.98, 0.86]), (len(q), 1)
        )
        self.fold = np.zeros(len(q))
        self.color = color
        if self.plain:
            return
        color += palm[:, None] * V([22, 23, 22])
        color -= old * V([6, 7, 7]) + work * V([4, 6, 6])
        # Radial and ulnar eminences, styloid processes and major palm lines.
        bump = palm * (
            bell(x - 21, 13) * bell(y - 36, 22) * 2.9
            + bell(x + 27, 9) * bell(y - 36, 23) * 2.0
        )
        bump += (
            bell(y - 4, 7) * bell(x + 28, 5) * 2.9
            + bell(y - 9, 7) * bell(x - 28, 6) * 1.9
        )
        folds = np.zeros(len(q))
        for d, gate, width in [
            (x - 1 - 0.016 * (y - 29) ** 2, ramp(0, 17, y) * ramp(70, 57, y), 1.35),
            (
                y - 52 - 0.37 * x + 0.0018 * x * x,
                ramp(35, 20, x) * ramp(-44, -18, x),
                1.28,
            ),
            (
                y - 63 - 0.093 * x - 0.007 * x * x,
                ramp(20, 1, x) * ramp(-49, -32, x),
                1.22,
            ),
            (y - 1 + 0.0025 * x * x, bell(x, 22), 1.24),
            (y + 6 + 0.003 * x * x, bell(x, 20), 1.56),
        ]:
            folds += palm * gate * foldline(d + 0.22 * np.sin(0.73 * x), width)
        # Tendon tracks fan towards the metacarpal heads. Veins take less
        # regular, shallow paths and contribute a low-saturation blue-green tint.
        for i, base in enumerate(self.orig[1:]):
            bx, by, _ = base / self.factors
            line = mix(bx * 0.52, bx, ramp(-14, by, y))
            gate = dorsal * ramp(-85, -21, y) * ramp(by + 8, by - 2, y)
            tendon = gate * bell(x - line, 2.6)
            bump += tendon * (0.81 + old * 0.65 - heavy * 0.33)
            color += tendon[:, None] * V([7, 6, 8])
            hill = bell(x - bx, 6.3) * bell(y - by + 4, 6.2) * dorsal
            bump += hill * (1.35 + old * 0.73 + work * 0.79 + 0.65 * (i == 1))
            color += hill[:, None] * V([10, -7, -5])
        veins = np.zeros(len(q))
        for i, (a, b) in enumerate(
            [(-27, -19), (-15, -8), (1, 13), (21, 30), (-8, -30)]
        ):
            lateral = (
                mix(a, b, ramp(-12, 65, y))
                + 1.7 * np.sin(0.079 * y + 1.7 * i)
                + 0.75 * np.cos(0.164 * y + i)
            )
            veins += (
                dorsal * bell(x - lateral, 1.39) * ramp(-56, -20, y) * ramp(80, 38, y)
            )
        veins *= 0.49 + 0.78 * old - 0.19 * heavy
        bump += 0.74 * veins
        color += veins[:, None] * V([-14, -1, 6])
        # Individual transverse knuckle folds and pads.
        for i, ori in enumerate(self.orig):
            u, s, h = ((q - ori) @ self.R[i]).T
            group = self.weights[:, i]
            length = self.length[i] / self.finger_length[i]
            for j, r in enumerate([0.46] if not i else [0.49, 0.76]):
                delta = s - r * length
                joint = bell(delta, 4.4) * group
                back = ramp(2, -3, h)
                bump += (
                    joint * (0.48 + 0.45 * old + 0.77 * work) * (1 if j == 0 else 0.80)
                )
                color += joint[:, None] * V([6, -7, -6])
                for off in (-2.43, 0.0, 1.98):
                    side = back**1.3 * (0.74 + 0.26 * np.cos(u * 0.5 + off))
                    side += ramp(1.2, 5.4, h) * (0.83 if off == 0 else 0.26)
                    folds += (
                        group
                        * side
                        * foldline(
                            delta
                            + off * (1 + 0.17 * np.sin(0.47 * u + i))
                            - 0.021 * u * u
                            + 0.21 * np.sin(0.83 * u + off),
                            1.18,
                        )
                        * (0.34 + 0.45 * old + 0.26 * work)
                    )
                folds += (
                    group
                    * ramp(1, 5, h)
                    * foldline(delta - 1.39 + 0.027 * u * u, 1.17)
                    * 0.42
                )
                self.fold += joint
            bump += group * bell(s - 0.84 * length, 5.8) * ramp(1, 6, h) * 1.11
            edges = group * bell(s - 0.86 * length, 6.9)
            color += edges[:, None] * V([11, -4, -2])
            color -= work**2 * (edges * ramp(2, 6, h))[:, None] * V([22, 17, 13])
        for k in range(22):
            spot = (
                bell(x - rng.uniform(-33, 29), rng.uniform(0.5, 2.1))
                * bell(y - rng.uniform(-28, 82), rng.uniform(0.61, 1.9))
                * dorsal
            )
            color -= (old**1.7 * spot)[:, None] * V([49, 45, 30])
        # Local pigmentation and wear are independent of the geometry.
        # The high pressure region below the finger bases develops a wider
        # callus. Short creases break up along the ridges of the palm.
        pad = palm * bell(y - 65 + 0.12 * x, 8.7) * bell(x + 7, 32)
        thumb = palm * bell(x - 21, 11) * bell(y - 40, 22)
        color += work * (pad + 0.65 * thumb)[:, None] * V([10.0, 1.0, -11.0])
        color -= (old * palm * bell(x + 4, 29) * bell(y - 42, 43))[:, None] * V(
            [6.0, 10.0, 10.0]
        )
        dry = (0.12 + 0.86 * old + 0.64 * work) * (pad + thumb * 0.48)
        self.fold += dry
        small = np.zeros_like(y)
        for i in range(14):
            u = x + 29 - 6 * (i % 9)
            d = (
                y
                - 17
                - 3.61 * i
                + (0.26 + 0.62 * sin(i * 4.5)) * u
                + 0.004 * u * u
                + 0.41 * np.sin(0.8 * x + 0.65 * i)
            )
            small += foldline(d, 1.22) * bell(u, 6 + 4 * abs(sin(i * 7.4)))
        small += (
            0.73
            * foldline(y - 51 - 0.36 * x + 0.0018 * x * x + 2.65, 1.2)
            * bell(x, 17)
        )
        small += (
            0.75 * foldline(x + 1.75 - 0.016 * (y - 29) ** 2, 1.15) * bell(y - 42, 17)
        )
        fine = (
            small
            * palm
            * (0.25 + 0.76 * old + 0.37 * work)
            * ramp(-4, 10, y)
            * ramp(80, 68, y)
        )
        color -= fine[:, None] * V([41.0, 34.0, 27.0])
        color -= (palm * folds * (0.4 * old + 0.34 * work - 0.17))[:, None] * V(
            [31.0, 32.0, 27.0]
        )
        self.fold += abs(fine)
        bump -= 0.43 * folds
        color -= folds[:, None] * V([35, 33, 29])
        self.fold += np.abs(folds) * 0.7
        q += n * bump[:, None]

    def pose(self, angles):
        # Angles in degrees. Thumb: opposition, azimuth, elevation, IP bend.
        # Others: radial splay, MCP, PIP, DIP. Return all surface points.
        out = self.v.copy()
        nails = []
        joints = []
        for i, (ix, p, w) in enumerate(self.groups):
            v, chain = self.digit(i, angles, p)
            joints.append(chain)
            out[ix] += w * (v[: len(ix)] - self.v[ix])
            if len(v) > len(ix):
                nails.append(v[len(ix) :])
        for _ in range(14):
            out[self.soft] += 0.79 * self.softness * (self.avg @ out - out[self.soft])
        return np.concatenate([out] + nails), V(joints)

    def digit(self, i, angles, p):
        a, b, c, d = np.radians(angles[i])
        if i:
            root = self.orig[i]
            R = rz(-a)
            start = R @ rx(b)
            s, t = self.links[i]
            v = hinge(p, t, d, 7.3 * self.scale)
            v = hinge(v, s, c, 8.8 * self.scale)
            v = hinge(v, 0, b, 12.4 * self.scale)
            v = root + v @ R.T
            mid = root + start[:, 1] * s
            end = mid + (start @ rx(c))[:, 1] * (t - s)
            tip = end + (start @ rx(c + d))[:, 1] * (self.length[i] - t)
            return v, [root, mid, end, tip]
        else:
            root = self.orig[0] + V([-16.0, -4.0, 14.0]) * a * self.scale
            toward = V([cos(b), 0, sin(b)])
            R = basis(Y * cos(c) + toward * sin(c), V([-sin(b), 0, cos(b)]))
            s = self.links[0][0]
            v = root + hinge(p, s, d, 10 * self.scale) @ R.T
            mid = root + R[:, 1] * s
            tip = mid + (R @ rx(d))[:, 1] * (self.length[0] - s)
            return v, [self.j[0, 0], root, mid, tip]
