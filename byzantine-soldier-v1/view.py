"""CPU lighting for generated architecture. Requires OpenMP and Embree 4."""

import argparse
import ctypes as C
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image

from mesh import V, Z, rz, unit
from stone import METAL, SURF, WOOD, Site


def pack(*models):
    v = []
    f = []
    ix = 0
    keys = list(SURF)
    mats = []
    for name, (c, r, _) in SURF.items():
        mode = 1 if name in WOOD else 2 if name == "soil" else 3 if r < 0.42 else 0
        if name in {
            "ashlar",
            "wallrock",
            "cream",
            "curtain",
            "coping",
            "stone",
            "arch",
            "fieldstone",
            "chalk",
        }:
            mode = 4
        if name in {"skin", "shade", "hair", "brow", "seam", "pearl", "lip", "beard"}:
            mode = 6
        if name in {"road", "worn", "cobble"}:
            mode = 5
        mats.append(
            [
                *(V(tuple(bytes.fromhex(c))) / 255.0) ** 2,
                r,
                METAL.get(name, 0),
                mode,
                int(name == "lamp"),
            ]
        )
    for m in models:
        for part in m.parts:
            a = np.empty((len(part.p), 8), "f")
            a[:, :3] = part.p
            a[:, 3:6] = part.n
            a[:, 6] = keys.index(part.mat)
            a[:, 7] = int(part.node.split("-")[-1]) if part.mat == "lamp" else part.tint
            v.append(a)
            f.append(part.f + ix)
            ix += len(a)
    return np.concatenate(v), np.ascontiguousarray(np.concatenate(f), "i"), V(mats, "f")


# Altitude and azimuth of the cool fill outside the openings.
TIMES = {
    "start": (9, 203, 1, (0.735, 0.367, 0.181), (0.151, 0.181, 0.26)),
    "late": (33, 130, 2, (0.093, 0.159, 0.293), (0.052, 0.089, 0.163)),
    "last": (3, 72, 2, (0.175, 0.251, 0.392), (0.071, 0.106, 0.192)),
    "day": (38, 198, 0, (1.68, 1.44, 1.12), (0.453, 0.527, 0.62)),
}


def direction(key):
    alt, az = np.deg2rad(TIMES[key][:2])
    angle = az + np.deg2rad(24)
    return V([np.cos(alt) * np.sin(angle), np.cos(alt) * np.cos(angle), np.sin(alt)])


POWER = {"start": 0.91, "late": 0.68, "last": 0.235, "day": 0.0}


def number(n, time):
    return (
        {
            "start": n,
            "late": max(1, (n * 2 + 2) // 3) if n > 3 else n,
            "last": max(1, n // 4),
            "day": 0,
        }[time]
        if n
        else 0
    )


def draw(geo, shot, time="day", width=1920, aa=2, rays=5, lights=(), lit=None):
    _, _, light, source, sky = TIMES[time]
    if lit is None:
        lit = number(len(lights), time)
    if not 0 <= lit <= len(lights):
        raise ValueError("lamp count out of bounds")
    if width < 16 or aa < 1 or rays < 1:
        raise ValueError("invalid sample size")
    v, f, m = geo
    # Remove the flame geometry on extinguished wicks.
    if lit < len(lights):
        ids = f[:, 0]
        f = f[(v[ids, 6] != list(SURF).index("lamp")) | (v[ids, 7] <= lit)]
    eye, target, fov, lamp = shot
    eye = V(eye)
    d = unit(target - eye)
    right = unit(np.cross(d, Z))
    pitch = 2 * np.tan(np.deg2rad(fov * 0.5)) / width
    cfg = V(
        [
            eye,
            d,
            right * pitch,
            np.cross(right, d) * pitch,
            [POWER[time], lamp if lamp else 0.0025, float(lit)],
            direction(time),
            source,
            sky,
            *lights,
        ],
        "f",
    )
    h = round(width * 9 / 16)
    image = np.empty((h, width, 3), "u1")
    renderer = C.CDLL(str(Path(__file__).with_name("libsun.so").resolve())).render
    p = C.c_void_p
    i = C.c_int
    renderer.argtypes = [p, i, p, i, p, p, i, i, i, i, i, p]
    start = perf_counter()
    code = renderer(
        v.ctypes.data,
        len(v),
        f.ctypes.data,
        len(f),
        m.ctypes.data,
        cfg.ctypes.data,
        light,
        width,
        h,
        aa,
        rays,
        image.ctypes.data,
    )
    if code:
        raise RuntimeError("Rendering failure " + str(code))
    return Image.fromarray(image), perf_counter() - start


def trace(geo, segments):
    v, f, _ = geo
    ray = np.ascontiguousarray(segments, dtype="f").reshape(-1, 2, 3)
    assert np.isfinite(ray).all()
    out = np.zeros((len(ray), 2), "f")
    query = C.CDLL(str(Path(__file__).with_name("libsun.so").resolve())).query
    p = C.c_void_p
    i = C.c_int
    query.argtypes = [p, i, p, i, p, i, p]
    if query(
        v.ctypes.data,
        len(v),
        f.ctypes.data,
        len(f),
        ray.ctypes.data,
        len(ray),
        out.ctypes.data,
    ):
        raise RuntimeError("ray query failed")
    return out
