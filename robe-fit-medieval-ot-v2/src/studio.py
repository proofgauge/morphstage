"""Static views are read from GLB. Animation uses the same mesh and materials in memory."""

import ctypes as ct
from functools import lru_cache

import numpy as np
from numpy import array as V
from numpy import cos, sin
from PIL import Image

from materials import MATS, ROOT
from mesh import collect, parts, tangents, unit
from readback import decode
from wardrobe import styles

lib = ct.CDLL(str(ROOT / "src/light.so"))


def ptr(a):
    return ct.c_void_p(a.ctypes.data)


@lru_cache(None)
def maps():
    tex = []
    mats = {}
    for key, (base, _, rough, metal) in MATS.items():
        i, j = -1, -1
        if base:
            i, j = len(tex), len(tex) + 1
            tex.extend(
                np.array(Image.open(ROOT / "maps" / (base + "_" + k + ".jpg")))
                for k in ("color", "normal")
            )
        mats[key] = (i, j, -1, rough, metal)
    return mats, tex


def packed():
    def zup(p):
        return p[:, [0, 2, 1]] * np.float32([1, -1, 1])

    nodes = {}
    for name, mats in parts.items():
        nodes[name] = {}
        for mat, data in mats.items():
            p, n, uv, rgb, f = collect(data)
            t = (
                tangents(p, n, uv, f)
                if MATS[mat][0]
                else np.tile([1.0, 0.0, 0.0, 1.0], (len(p), 1))
            )
            nodes[name][mat] = (
                np.float32(
                    np.c_[zup(p), zup(n), zup(t), t[:, 3], uv, np.clip(rgb, 0, 1)]
                ),
                f,
            )
    return nodes, *maps()


class Stage:
    def __init__(self, data, gray=False):
        nodes, mats, self.tex = data
        lib.reset()
        for a in self.tex:
            lib.texture(len(a), ptr(a))
        v, f = [], []
        offset = 0
        self.mats = np.array(
            [(-1, -1, -1, 0.82, 0.0)] if gray else list(mats.values()),
            dtype="i,i,i,f,f",
        )
        for group in nodes.values():
            for mat, (verts, faces) in group.items():
                v.append(verts)
                f.append(
                    np.c_[
                        faces + offset,
                        np.full(len(faces), 0 if gray else list(mats).index(mat), "i"),
                    ]
                )
                offset += len(verts)
        self.v, self.f = (
            np.ascontiguousarray(np.vstack(v), "f"),
            np.ascontiguousarray(np.vstack(f), "i"),
        )
        if gray:
            self.v[:, -3:] = 0.437
        self.gray = gray
        lib.setup(
            len(self.v), ptr(self.v), len(self.f), ptr(self.f), ptr(self.mats), 0, None
        )

    def render(self, angle, w, h, samples=4, ao=5, aim=None, span=None, tilt=0.057):
        p = self.v[:, :3]
        if span is None:
            span = (p[:, 2].max() - 0.0) * 1.117
        if aim is None:
            aim = [0, 0, p[:, 2].max() * 0.493]
        a = np.deg2rad(angle)
        d = unit(V([-sin(a), cos(a), -tilt]))
        right = unit(np.cross(d, [0, 0, 1]))
        up = np.cross(right, d)
        eye = aim - d * span * 3.7
        sun = unit(-right * 0.87 - d * 0.844 + up * 1.12)
        l = [[0.958, 0.837, 0.728], [0.822, 0.914, 1.06], [0.28, 0.295, 0.309]]
        if self.gray:
            l = [[v[1]] * 3 for v in l]
        params = np.float32(
            np.concatenate([eye, d * 3.7 * h / w, right, up, sun, *l, [0, 0, 0, 1.0]])
        )
        pixels = np.empty((h, w, 3), "f")
        lib.render(w, h, ptr(params), samples, ao, ptr(pixels))
        assert np.isfinite(pixels).all()
        x = np.maximum(pixels, 0)
        c = x * (2.51 * x + 0.036) / (x * (2.43 * x + 0.59) + 0.14)
        c = np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
        return Image.fromarray(np.uint8(np.clip(c * 255 + 0.5, 0, 255)))


def triptych(stage, width=448, height=792, spp=5):
    out = Image.new("RGB", (width * 3 + 4, height), "#ece9df")
    p = stage.v[:, :3]
    span = max(p[:, 2].max() * 1.122, 2.15 * np.abs(p[:, :2]).max() * height / width)
    for j, angle in enumerate((0, -90, 180)):
        im = stage.render(angle, width, height, spp, 5, span=span)
        out.paste(im, (j * (width + 2), 0))
    return out


def sheet(name):
    (ROOT / "out").mkdir(exist_ok=True)
    g = Stage(decode(ROOT / "models" / (name + ".glb")))
    triptych(g).save(ROOT / "out" / (name + ".jpg"), quality=93, subsampling=0)
    print(name, flush=True)


if __name__ == "__main__":
    import sys

    for key in sys.argv[1:] or styles:
        sheet(key)
