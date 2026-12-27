"""Matte studio. Y up. Exact triangle data used for validation and motion files."""

import ctypes as ct
from pathlib import Path

import numpy as np
from PIL import Image

from actors import rx, ry, soft

lib = ct.CDLL(str(Path(__file__).with_name("light.so")))
ptr = ct.c_void_p
lib.render.argtypes = (
    [ct.c_int] * 2
    + [ct.c_float] * 3
    + [ct.c_int] * 2
    + [ptr, ptr, ct.c_int, ptr, ptr, ptr, ptr, ct.c_int]
)
lib.render.restype = None


def draw(
    items,
    angle=0,
    at=(0, 1.0, 0),
    span=2.24,
    width=500,
    height=760,
    tilt=0.043,
    quality=1,
    mode=0,
):
    p = []
    c = []
    faces = []
    attr = []
    mat = []
    off = 0
    for it in items:
        p.append(it.p)
        c.append(it.c)
        faces.append(it.f + off)
        off += len(it.p)
        data = np.empty((*it.f.shape, 3), "f")
        data[:, :, :2] = it.uv
        data[:, :, 2] = soft(0.43, 0.04, it.p[:, 1])[it.f] * 0.85
        attr.append(data)
        mat.append(np.full(len(it.f), it.mat, np.int32))
    buf = np.empty((height, width, 3), "u1")
    R = rx(tilt) @ ry(np.deg2rad(-angle))
    v = np.ascontiguousarray((np.concatenate(p) - at) @ R.T, "f")
    d, f, t, b = [
        np.ascontiguousarray(np.concatenate(j), k)
        for j, k in zip((c, faces, attr, mat), ("f", "i", "f", "i"))
    ]
    lib.render(
        width,
        height,
        span,
        at[1],
        tilt,
        quality,
        len(v),
        v.ctypes.data,
        d.ctypes.data,
        len(f),
        f.ctypes.data,
        t.ctypes.data,
        b.ctypes.data,
        buf.ctypes.data,
        mode,
    )
    return Image.fromarray(buf)
