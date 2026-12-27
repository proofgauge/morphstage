"""Static glTF 2.0 export with embedded, code-generated swatches."""

import io
import json
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from audit import Checks, scene
from forge import norm
from parade import NAMES, model, pose

SHADERS = [
    "Skin",
    "Wool",
    "Linen",
    "Leather",
    "Bronze",
    "Iron rings",
    "Forged iron",
    "Timber",
    "Fire",
]
PERIOD = (1.0, 0.216, 0.216, 0.216, 0.216, 0.1, 0.216, 0.216, 1.0)


def png(values):
    b = io.BytesIO()
    a = (255 * np.clip(values, 0.0, 1.0) + 0.5).astype("u1")
    Image.fromarray(a).save(b, format="PNG", compress_level=4)
    return b.getvalue()


@lru_cache(None)
def sample(mat):
    n = 512 if mat == 5 else 256
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    rng = np.random.default_rng(3971 + mat)

    def noise(k, l=None):
        l = l or k
        a = rng.standard_normal((l, k))

        def interpolate(f, axis, count):
            x = (np.arange(n) + 0.5) * count / n
            indices = x.astype(int)
            t = x - indices
            if axis == 0:
                t = t[:, None]
            t = t * t * (3 - 2 * t)
            return (1 - t) * f.take(indices, axis) + t * f.take((indices + 1) % count, axis)

        return interpolate(interpolate(a, 0, l), 1, k)

    p = noise(5)
    dust = noise(24)
    grain = noise(116)
    fine = noise(212)
    patina = 0.31 * p + 0.41 * dust + 0.15 * grain + 0.14 * fine
    rough = np.full_like(p, [0.61, 0.85, 0.77, 0.55, 0.4, 0.55, 0.51, 0.72, 0.81][mat])
    normal = None
    metal = np.full_like(p, 0.78 if mat in [4, 5, 6] else 0.0)
    if mat == 5:
        # 16 by 28 rings / 100 mm. Alternate which row tips towards
        # the viewer. Colour, micro-normal and roughness share a wire mask.
        h = np.zeros_like(p)
        light = np.zeros_like(p)
        depth = np.full_like(p, -1.5)
        U = u * 16 + 0.041 * noise(9)
        W = v * 28 + 0.031 * noise(12)
        seeds = rng.random((28, 16))
        for j in [-1, 0, 1]:
            row = np.floor(W + 0.5).astype(int) + j
            slope = np.where(row % 2, 1.0, -1.0)
            center = U - (row % 2) * 0.5
            y = (W - row) * 1.41
            for k in range(2):
                col = np.floor(center).astype(int) + k
                seed = seeds[row % 28, col % 16]
                x = (center - col) * 2.12 + y * (0.24 * slope + 0.17 * (seed - 0.5))
                d = (np.sqrt(x * x + y * y) - (0.89 + 0.051 * seed)) / 0.185
                nz = np.sqrt(np.clip(1.0 - d * d, 0.0, 1.0))
                z = 0.31 * slope * y + 0.19 * nz
                mask = (z > depth) & (nz > 0.0)
                depth[mask] = z[mask]
                h[mask] = (0.47 + z)[mask]
                light[mask] = ((0.64 + 0.29 * nz + 0.06 * seed) * np.minimum(nz * 3, 1.0))[mask]
        tint = 0.122 + 0.93 * light + 0.088 * patina
        rust = np.maximum(0, patina - 0.43)
        tint = np.stack([tint + 0.16 * rust, tint - 0.38 * rust, tint - 0.54 * rust], -1)
        amp = 2.0
        rough += 0.21 * (1 - light) + 0.136 * rust
        metal -= 0.53 * rust
    else:
        h = 0.18 * dust + 0.3 * grain + 0.21 * fine
        tint = 0.855 + 0.063 * patina + 0.05 * h
        amp = 0.16
        if mat in (1, 2):
            thread = np.sin(u * 2 * np.pi * 82) * np.sin(v * 2 * np.pi * 82)
            tint += 0.074 * thread
            h += thread
        elif mat == 3:
            crack = np.clip(1.0 - 7 * abs(grain + 0.36 * dust), 0, 1) * np.clip(
                0.44 + 0.3 * p, 0, 1
            )
            h -= crack
            tint -= 0.39 * crack
        elif mat == 7:
            ray = noise(145, 9)
            tint += 0.078 * ray
            h += ray * 0.45
        else:
            age = np.maximum(0, patina - 0.29)
            rough += age * 0.46
            metal -= age * 0.55
            tint = np.stack([tint, tint - 0.216 * age, tint - 0.37 * age], -1)
        if tint.ndim == 2:
            tint = np.repeat(tint[:, :, None], 3, axis=2)
    rough += 0.048 * dust + 0.027 * grain
    dx, dy = [np.roll(h, -1, k) - np.roll(h, 1, k) for k in [1, 0]]
    normal = norm(np.stack([-dx * amp, -dy * amp, np.ones_like(dx)], -1))
    return (
        png(np.clip(tint, 0.0, 1.0) ** (1 / 2.2)),
        png(0.5 + 0.5 * normal),
        png(np.stack([np.ones_like(p), rough, metal], -1)),
    )


def tangents(p, n, uv, f):
    # Accumulate on each UV island, then orthogonalise to the already
    # smoothed geometric normal. Keep handedness for mirrored charts.
    a, b, c = p[f].transpose(1, 0, 2)
    d, e, g = uv[f].transpose(1, 0, 2)
    x, y = e - d, g - d
    det = x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]
    scale = np.sign(det)[:, None]
    t = ((b - a) * y[:, 1:2] - (c - a) * x[:, 1:2]) * scale
    v = ((c - a) * x[:, :1] - (b - a) * y[:, :1]) * scale
    T = np.zeros_like(p, dtype=float)
    V = np.zeros_like(T)
    for j in range(3):
        np.add.at(T, f[:, j], norm(t))
        np.add.at(V, f[:, j], norm(v))
    T -= n * (n * T).sum(1, keepdims=True)
    absent = np.linalg.norm(T, axis=1) < 1.0e-4
    normal = n[absent]
    T[absent] = np.cross(normal, np.eye(3)[abs(normal).argmin(1)])
    T = norm(T)
    return np.c_[T, np.where((np.cross(n, T) * V).sum(1) < 0, -1.0, 1.0)]


class Binary:
    def __init__(self):
        self.store = bytearray()
        self.materials = {}
        self.obj = {
            "asset": {
                "version": "2.0",
                "generator": "Procedural auxiliary kit",
                "copyright": "Includes modified Google GNM Body 4.0 surfaces. See NOTICE.md and Apache-2.0.txt.",
            },
            "scenes": [{"nodes": []}],
            "scene": 0,
            "bufferViews": [],
            "accessors": [],
            "nodes": [],
            "meshes": [],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
            "images": [],
            "textures": [],
            "materials": [],
        }

    def push(self, key, values):
        a = self.obj[key]
        a.append(values)
        return len(a) - 1

    def blob(self, data):
        start = len(self.store)
        self.store.extend(data)
        self.store.extend(b"\0" * (-len(self.store) % 4))
        return self.push("bufferViews", {"buffer": 0, "byteOffset": start, "byteLength": len(data)})

    def accessor(self, values, kind="f", bounds=False):
        x = np.ascontiguousarray(values, dtype=kind)
        count = len(x)
        a = {
            "bufferView": self.blob(x.tobytes()),
            "count": count,
            "componentType": {"f": 5126, "H": 5123, "I": 5125}[kind],
            "type": "SCALAR" if x.ndim == 1 else "VEC" + str(x.shape[1]),
        }
        self.obj["bufferViews"][a["bufferView"]]["target"] = 34962 if x.ndim > 1 else 34963
        if bounds:
            a.update(min=x.min(0).tolist(), max=x.max(0).tolist())
        return self.push("accessors", a)

    def material(self, mat):
        if mat in self.materials:
            return self.materials[mat]
        surface = {"metallicFactor": 0, "roughnessFactor": 0.61}
        info = {"name": SHADERS[mat], "doubleSided": True, "pbrMetallicRoughness": surface}
        if mat in range(1, 8):
            textures = []
            for data in sample(mat):
                view = self.blob(data)
                image = self.push("images", {"bufferView": view, "mimeType": "image/png"})
                tex = self.push("textures", {"source": image, "sampler": 0})
                textures.append({"index": tex})
            surface.update(
                baseColorTexture=textures[0],
                metallicRoughnessTexture=textures[2],
                metallicFactor=1.0,
                roughnessFactor=1.0,
            )
            info.update(normalTexture=textures[1])
        if mat == 8:
            info.update(emissiveFactor=[1.0, 0.38, 0.026])
        i = self.push("materials", info)
        self.materials[mat] = i
        return i

    def mesh(self, it):
        face = it.f.copy()
        tri = it.p[face]
        normals = norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
        if (normals * (tri[:, 0] - it.p.mean(0))).sum() < 0 and it.name != "Body":
            normals *= -1
            face = face[:, ::-1]
            uv = it.uv[:, ::-1]
        else:
            uv = it.uv
        N = np.zeros_like(it.p)
        for k in range(3):
            np.add.at(N, face[:, k], normals)
        N[np.linalg.norm(N, axis=1) < 1e-7] = [0, 1, 0]
        N = norm(N)
        ix = face.ravel()
        if it.mat in range(1, 8):
            # Split the UV seam, keeping its matched vertex normals.
            source = np.ascontiguousarray(uv.reshape(-1, 2), "f")
            key = np.empty((len(ix), 3), "i")
            key[:, 0] = ix
            key[:, 1:] = source.view("i")
            _, sel, idx = np.unique(key.view("V12"), return_index=True, return_inverse=True)
            tex = source[sel] / PERIOD[it.mat]
            ids = ix[sel]
        else:
            ids, idx = np.unique(ix, return_inverse=True)
        attrs = {
            "POSITION": self.accessor(it.p[ids], bounds=True),
            "NORMAL": self.accessor(N[ids]),
            "COLOR_0": self.accessor(it.c[ids].clip(0, 1)),
        }
        if it.mat in range(1, 8):
            attrs["TEXCOORD_0"] = self.accessor(tex)
            attrs["TANGENT"] = self.accessor(tangents(it.p[ids], N[ids], tex, idx.reshape(-1, 3)))
        ind = self.accessor(idx.reshape(-1), "H" if len(ids) < 65535 else "I")
        primitive = {"attributes": attrs, "indices": ind, "material": self.material(it.mat)}
        mesh = self.push("meshes", {"name": it.name, "primitives": [primitive]})
        node = self.push("nodes", {"name": it.name, "mesh": mesh, "extras": {"part": it.group}})
        self.obj["scenes"][0]["nodes"].append(node)

    def write(self, path):
        self.obj["buffers"] = [{"byteLength": len(self.store)}]
        data = json.dumps(self.obj, separators=(",", ":"), allow_nan=False).encode()
        data += b" " * (-len(data) % 4)
        size = 28 + len(data) + len(self.store)
        assert size <= 12000000
        with path.open("wb") as f:
            f.write(struct.pack("<4s4I", b"glTF", 2, size, len(data), 0x4E4F534A))
            f.write(data)
            f.write(struct.pack("<II", len(self.store), 0x004E4942))
            f.write(self.store)
        print(path.name, size, flush=True)


def export(directory, i, action="watch", f=0):
    w = model(i)
    m = pose(w, action, f)
    items = scene(m)
    for it in items:
        it.p = (it.p * w.scale).astype("f")
    hits = Checks().step(items)
    if hits:
        raise ValueError(hits)
    b = Binary()
    for it in items:
        b.mesh(it)
    name = NAMES[i] if action == "watch" and f == 0 else f"{NAMES[i]}-{action}-{f}"
    directory.mkdir(exist_ok=True, parents=True)
    b.write(directory / (name + ".glb"))


if __name__ == "__main__":
    import sys

    for i in list(map(int, sys.argv[2:])) or range(13):
        export(Path(sys.argv[1]), i)
