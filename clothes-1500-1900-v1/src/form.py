"""Metric Z-up authoring, with embedded textures and standard Y-up glTF output."""

import json, struct
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import numpy as np
from numpy import array as V, sin, cos, pi
from math import ceil

ROOT = Path(__file__).resolve().parents[1]
MAPS = ["cut", "plank", "tarred", "flax"]
NAMES = MAPS + [
    "plaster",
    "foliage",
    "wick",
    "basalt",
    "gold",
    "cedar",
    "clay",
    "bronze",
    "shade",
    "linen",
    "pigment",
]
SPAN = [1.7, 2.4, 1.6, 0.57] + [1] * 15


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-15)


def xyz(*a):
    return np.stack(np.broadcast_arrays(*a), axis=-1)


def lin(a, b, n):
    return np.linspace(a, b, n + 1)


def yaw(t):
    return V([[cos(t), sin(t), 0], [-sin(t), cos(t), 0], [0, 0, 1]])


def gl(a):
    return np.asarray(a)[..., [0, 2, 1]] * [1, 1, -1]


@lru_cache(None)
def faces(m, n):
    j = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1, 1)
    return np.stack([j + [0, 1, n + 1], j + [0, n + 1, n]], axis=1).reshape(-1, 3)


def surface(p, uv, c):
    m, n = p.shape[:2]
    f = faces(m, n)
    u, v = np.gradient(p, axis=(1, 0))
    norm = unit(np.cross(u, v))
    if np.any((norm * norm).sum(-1) < 0.99):
        weak = (norm * norm).sum(-1) < 0.99
        norm[weak] = np.roll(norm, 1, axis=0)[weak]
        norm[(norm * norm).sum(-1) < 0.99] = [0, 0, 1]
    colors = np.broadcast_to(c, p.shape)
    return np.concatenate([p, norm, uv, colors], axis=-1).reshape(-1, 11).astype("f"), f


def merge(pieces):
    off = 0
    vs = []
    fs = []
    for v, f in pieces:
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    return np.vstack(vs).astype("f"), np.vstack(fs).astype("i")


class Scene:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)
        self.parts = defaultdict(list)
        self.place = {}

    def add(self, name, k, mesh):
        self.parts[name, k].append(mesh)

    def at(self, name, p=(0, 0, 0), angle=0, s=1):
        self.place.setdefault(name, []).append((p, angle, s))

    def items(self):
        for (name, mat), chunks in self.parts.items():
            yield name, mat, *merge(chunks), self.place.get(name, [((0, 0, 0), 0, 1)])

    def grid(self, name, k, p, a, b, tone=1.0, phase=True):
        uv = np.stack(np.broadcast_arrays(a, b), -1) / SPAN[k]
        if phase:
            uv = uv + self.r.random(2)
        self.add(name, k, surface(p, uv, tone))

    def plane(self, name, k, o, a, b, spacing=0.054, depth=0.009, c=1.0, edge=0, lip=0):
        A, B = np.linalg.norm(a), np.linalg.norm(b)
        s, t = np.meshgrid(lin(0, 1, ceil(A / spacing)), lin(0, 1, ceil(B / spacing)))
        r = self.r
        u = s * A
        v = t * B
        p = V(o) + s[..., None] * a + t[..., None] * b
        w = np.minimum.reduce([u, A - u, v, B - v])
        h = depth * (
            0.51 * sin(6 * u + v) * sin(v * 10 + 1)
            + 0.28 * sin(29 * v - u * 3)
            + 0.14 * sin(75 * v + u * 7)
            + r.normal(0, 0.21, s.shape)
        )
        if edge:
            h -= edge * (1 - (w / spacing).clip(0, 1)) * r.uniform(0.12, 1, s.shape)
        if lip:
            h -= lip * np.exp(-w * 41)
        p += h[..., None] * unit(np.cross(a, b))
        self.grid(
            name,
            k,
            p,
            u,
            v,
            (
                c
                * (
                    1
                    - 0.12 * np.exp(-w * 12)
                    + 0.043 * sin(6 * u - 3 * v)
                    + 0.035 * cos(17 * v + u)
                )
            )[..., None],
        )

    def solid(self, name, k, o, dims, ang=0, c=1.0, rounding=0.17, rough=0.055, n=4):
        """An eroded block. Adjacent faces share the displacement at their edges."""
        r = self.r
        u, v = np.meshgrid(lin(-1, 1, n), lin(-1, 1, n))
        a = np.vstack(
            [
                xyz(u, v, 1),
                xyz(-u, v, -1),
                xyz(1, u, v),
                xyz(-1, -u, v),
                xyz(-u, 1, v),
                xyz(u, -1, v),
            ]
        )
        d = V(dims) * 0.5
        core = np.clip(a, -1 + rounding, 1 - rounding)
        b = core + unit(a - core) * rounding
        coefficients = r.normal(0, 1, (3, 3))
        noise = sin((a @ coefficients) * 3.4 + r.uniform(-5, 5, 3))
        b = (
            b
            + rough * (noise + 0.58 * sin(a @ coefficients * 7.4))
            + 0.3 * rough * np.sign(a) * sin(noise * 9)
        )
        p = (b * d) @ yaw(ang) + o
        c0 = np.broadcast_to(c, (3,))
        tint = c0 * (0.94 + 0.059 * noise[..., :1] + 0.062 * a[..., 2:3])
        for i, (A, B) in enumerate([(0, 1), (0, 1), (1, 2), (1, 2), (0, 2), (0, 2)]):
            sl = slice(i * (n + 1), (i + 1) * (n + 1))
            self.grid(name, k, p[sl], u * d[A], v * d[B], tint[sl])

    def ball(self, name, k, o, radii, c=1, angles=None, n=18):
        u, v = np.meshgrid(lin(0, 2 * pi, n), lin(-1.57075, 1.57075, n // 2))
        p = xyz(cos(u) * cos(v), sin(u) * cos(v), sin(v)) * radii
        if angles is not None:
            p = p @ angles
        self.grid(name, k, p + o, u * radii[0], v * radii[2], c)

    def save(self, file):
        data = bytearray()
        D = dict(
            asset={"version": "2.0", "generator": "Dress studies"},
            scene=0,
            scenes=[dict(nodes=[])],
            nodes=[],
            meshes=[],
            accessors=[],
            bufferViews=[],
            materials=[],
            images=[],
            textures=[],
        )

        def push(key, item):
            D[key].append(item)
            return len(D[key]) - 1

        def view(raw, target=0):
            desc = dict(buffer=0, byteOffset=len(data), byteLength=len(raw))
            if target:
                desc.update(target=target)
            data.extend(raw)
            data.extend(bytes(-len(data) % 4))
            return push("bufferViews", desc)

        def acc(a, dtype="f", pos=False, motion=False):
            b = np.ascontiguousarray(a, dtype=dtype)
            desc = dict(
                componentType={"f": 5126, "H": 5123, "I": 5125, "B": 5121}[dtype],
                type="SCALAR" if b.ndim == 1 else "VEC" + str(b.shape[1]),
                count=len(b),
                bufferView=view(
                    b.tobytes(), 0 if motion else (34963 if b.ndim == 1 else 34962)
                ),
            )
            if dtype == "B":
                desc.update(normalized=True)
            if pos:
                desc.update(
                    min=b.reshape(len(b), -1).min(0).tolist(),
                    max=b.reshape(len(b), -1).max(0).tolist(),
                )
            return push("accessors", desc)

        def tex(name):
            i = push(
                "images",
                dict(
                    name=name,
                    mimeType="image/jpeg",
                    bufferView=view((ROOT / "textures" / (name + ".jpg")).read_bytes()),
                ),
            )
            return push("textures", dict(source=i))

        materials = {}
        moving = []
        for name, k, v, f, places in self.items():
            if k not in materials:
                pbr = dict(metallicFactor=0.0, roughnessFactor=0.86)
                m = dict(name=NAMES[k], doubleSided=True, pbrMetallicRoughness=pbr)
                if k < 4:
                    pbr["baseColorTexture"] = dict(index=tex(MAPS[k] + "_base"))
                    m["normalTexture"] = dict(index=tex(MAPS[k] + "_normal"))
                if k == 2:
                    pbr["roughnessFactor"] = 0.55
                if k == 8:
                    pbr.update(metallicFactor=0.966, roughnessFactor=0.237)
                if k == 11:
                    pbr.update(metallicFactor=0.832, roughnessFactor=0.39)
                if k == 6:
                    m["emissiveFactor"] = [1.0, 0.43, 0.06]
                materials[k] = push("materials", m)
            cols = np.round(
                np.column_stack([np.clip(v[:, 8:11], 0, 1), np.ones(len(v))]) * 255
            )
            a = dict(
                POSITION=acc(gl(v[:, :3]), pos=True),
                NORMAL=acc(gl(v[:, 3:6])),
                COLOR_0=acc(cols, "B"),
            )
            if k < 4:
                a["TEXCOORD_0"] = acc(v[:, 6:8])
                # Accumulate surface derivatives per vertex and encode UV handedness.
                va, vb, vc = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
                u = vb - va
                w = vc - va
                det = u[:, 6] * w[:, 7] - u[:, 7] * w[:, 6]
                T = (u[:, :3] * w[:, 7:8] - w[:, :3] * u[:, 7:8]) * np.sign(det)[
                    :, None
                ]
                tang = np.zeros((len(v), 3))
                sign = np.zeros(len(v))
                for i in range(3):
                    np.add.at(tang, f[:, i], T)
                    np.add.at(sign, f[:, i], np.sign(det))
                N = v[:, 3:6].astype(float)
                tang = unit(np.cross(N, np.cross(tang, N)))
                bad = np.linalg.norm(tang, axis=1) < 0.99
                if bad.any():
                    A = np.eye(3)[np.argmin(abs(N[bad]), axis=1)]
                    tang[bad] = unit(np.cross(A, N[bad]))
                a["TANGENT"] = acc(
                    np.column_stack([gl(tang), np.where(sign < 0, -1, 1)])
                )
            idx = acc(f.ravel(), "H" if len(v) < 65536 else "I")
            mesh = push(
                "meshes",
                dict(
                    name=name,
                    primitives=[dict(attributes=a, indices=idx, material=materials[k])],
                ),
            )
            for i, (o, angle, scale) in enumerate(places):
                t = dict(
                    name=name + ("-%03d" % i if len(places) > 1 else ""),
                    mesh=mesh,
                    translation=gl(o).tolist(),
                    rotation=[0.0, sin(angle / 2), 0.0, cos(angle / 2)],
                    scale=np.broadcast_to(scale, (3,))[[0, 2, 1]].tolist(),
                )
                D["scenes"][0]["nodes"].append(push("nodes", t))
        for key in ("textures", "images"):
            if not D[key]:
                del D[key]
        D["buffers"] = [dict(byteLength=len(data))]
        j = json.dumps(D, separators=(",", ":"), allow_nan=False).encode()
        j += b" " * (-len(j) % 4)
        file = ROOT / "scenes" / (file + ".glb")
        file.write_bytes(
            struct.pack(
                "<4s4I", b"glTF", 2, 28 + len(j) + len(data), len(j), 0x4E4F534A
            )
            + j
            + struct.pack("<2I", len(data), 0x004E4942)
            + data
        )
        print(file.name, file.stat().st_size, "bytes", flush=True)
        assert file.stat().st_size <= 20000000
