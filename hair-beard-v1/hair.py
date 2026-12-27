"""Attach deterministic fibres to a neutral GNM head. Public length units are mm."""

from pathlib import Path
from functools import lru_cache
import ctypes as ct
import os, csv, atexit
import numpy as np
from PIL import Image
import model

ROOT = Path(__file__).resolve().parent
with (ROOT / "styles.csv").open(encoding="utf-8") as f:
    STYLES = {d["code"]: d for d in csv.DictReader(f)}
lib = ct.CDLL(str(ROOT / "liblocks.so"))
I, V, F = ct.c_int, ct.c_void_p, ct.c_float
for name, ret, types in [
    ("create", V, [V, I, V, I]),
    ("close_bind", None, [V]),
    ("groom", None, [V, V, ct.c_uint, I, V, V]),
    ("room", None, [V, V, V, I, I]),
    ("bend", None, [V, V, V, I, I, V, F, V]),
    ("check", None, [V, V, I, I, V]),
    ("image", I, [V, V, V, I, V, I, V, V, V, I, I, I, V, I, I, V]),
]:
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = ret, types


def ptr(a):
    if not a.flags.c_contiguous:
        raise ValueError("dense array required")
    return a.ctypes.data


def dense(a, kind="f"):
    return np.ascontiguousarray(a, dtype=kind)


@lru_cache(maxsize=1)
def prepare():
    a = model.load_gnm_asset(os.environ.get("GNM_DIR"))
    xyz = dense(a["positions"] * 1000)
    skin = dense(a["parts"]["skin"].reshape(-1, 3), "i")
    handle = lib.create(ptr(xyz), len(xyz), ptr(skin), len(skin))
    if not handle:
        raise RuntimeError("could not build binding")
    atexit.register(lib.close_bind, handle)
    return a, xyz, skin, handle


def plane(vertices):
    m, n = vertices.shape[:2]
    a = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1)
    return dense(vertices.reshape(-1, 3)), dense(
        np.vstack(
            [np.stack([a, a + 1, a + n], 1), np.stack([a + n, a + 1, a + n + 1], 1)]
        ),
        "i",
    )


@lru_cache(maxsize=2)
def body(veil):
    a, x, t, _ = prepare()
    select = x[t, 1].max(1) > 1280
    verts = [x]
    faces = [t[select]]
    index = [np.zeros(len(faces[0]), "i")]
    for key in ["cornea", "eye"]:
        f = a["parts"][key].reshape(-1, 3)
        faces.append(f)
        index.append(np.ones(len(f), "i"))

    def cloth(p, surface, edge=0):
        v, t = plane(p)
        faces.append(t + sum(map(len, verts)))
        verts.append(v)
        data = np.full(len(t), surface, "i")
        if edge:
            data[
                np.minimum(
                    t[:, 0] % p.shape[1], (p.shape[1] - 1) - t[:, 0] % p.shape[1]
                )
                < 4
            ] = 4
        index.append(data)

    # Light mantle on shoulders with a neckline.
    rho, az = np.meshgrid(
        np.linspace(0, 1, 67), np.linspace(0, np.pi * 2, 221), indexing="ij"
    )
    xx = (53 + rho * 265) * np.sin(az)
    z = 31 + (54 + rho * 185) * np.cos(az)
    y = (
        1475
        - 0.00078 * xx**2
        - 0.0013 * (z - 12) ** 2
        - 0.011 * np.maximum(0, np.abs(xx) - 179) ** 2
        - (0.9 + rho * 4.9) * (1 + np.sin(az * 22 + rho * 3))
    )
    cloth(np.stack((xx, y, z), 2), 2)
    if veil:
        # A shell open at the front, with the hanging part swept down in Y.
        v, ang = np.meshgrid(
            np.linspace(-1.65, 1.5707963, 153),
            np.linspace(0.74, 2 * np.pi - 0.74, 223),
            indexing="ij",
        )
        drape = np.maximum(-v, 0)
        crown = np.maximum(v, 0)
        radius = (
            1.054
            + 0.028 * np.cos(14 * ang + 2 * v)
            + 0.018 * np.sin(9 * ang - 3 * v)
            + drape**2 * 0.14
        )
        # Close the gap above the forehead.
        z_fold = np.cos(ang * 13 - v * 5)
        phi = 0.46 + 0.39 * (1 - np.clip(v / 1.04, 0, 1)) ** 1.3
        ang = phi + (2 * np.pi - 2 * phi) * (np.linspace(0, 1, ang.shape[1])[None, :])
        radius += 0.009 * z_fold
        xx = 115 * radius * np.sin(ang) * np.cos(crown)
        z = 31 + 151 * radius * np.cos(ang) * np.cos(crown)
        y = 1608 + 141 * radius * np.sin(crown) - 154 * drape
        cloth(np.stack((xx, y, z), 2), 3, 140)
    vertices = dense(np.vstack(verts))
    tri = dense(np.vstack(faces), "i")
    normals = np.zeros_like(vertices)
    p, q, r = vertices[tri].transpose(1, 0, 2)
    cross = np.cross(q - p, r - p)
    for i in range(3):
        np.add.at(normals, tri[:, i], cross)
    normals /= np.maximum(1e-8, np.linalg.norm(normals, axis=1))[:, None]
    return vertices, normals, tri, dense(np.concatenate(index), "i")


def input_force(t, motion):
    rise = lambda x: 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))
    env = rise(t * 2.4) * rise((2.86 - t) * 2.8)
    z = np.zeros_like(t)
    if motion == "walk":
        return (
            np.stack(
                [8 * np.sin(6.6 * t), -9 * np.sin(13.2 * t), 3 * np.cos(6.6 * t)], 1
            )
            * env[:, None]
        )
    if motion == "turn":
        return (
            np.stack(
                [
                    -39 * np.sin(2 * np.pi * np.clip((t - 0.36) / 1.25, 0, 1))
                    + 31 * np.sin(2 * np.pi * np.clip((t - 1.79) / 0.89, 0, 1)),
                    z,
                    z,
                ],
                1,
            )
            * env[:, None]
        )
    amp = {"rest": 0, "breeze": 12, "wind": 46}[motion]
    return np.stack(
        [
            1 + 0.31 * np.sin(t * 6) + 0.16 * np.sin(t * 14),
            0.11 * np.cos(6 * t),
            -0.13 + 0.17 * np.sin(4 * t),
        ],
        1,
    ) * (amp * env[:, None])


def drive(seconds, motion):
    if not np.isfinite(seconds) or seconds < 0:
        raise ValueError("nonnegative seconds")
    # Impulse response of x'' + 12 x' + 180 x = 180 F. Fixed history permits seeking.
    tau = np.arange(1, 217) / 144
    weights = np.exp(-6 * tau) * np.sin(12 * tau) * 15 / 144
    delays = seconds - np.linspace(0, 0.137, 19)[:, None] - tau
    return dense(
        (
            input_force(delays.ravel(), motion).reshape(19, -1, 3)
            * weights[None, :, None]
        ).sum(1)
    )


class Hair:
    def __init__(self, code, beard=None, seed=17, **params):
        self.codes = [code] + ([beard] if beard else [])
        if beard and (not beard.startswith("B") or code.startswith("B")):
            raise ValueError("beard slot")
        self.veil = int(STYLES[code]["veil"])
        fields = "flow mm fill kink grey line loft shade veil beard age".split()
        allowed = {
            "mm": (4, 235),
            "fill": (0.1, 1.35),
            "kink": (0, 1),
            "grey": (0, 1),
            "line": (-9, 30),
        }
        self.bind = prepare()[-1]
        points = []
        colors = []
        for item in self.codes:
            row = STYLES[item].copy()
            if item == code:
                for k, v in params.items():
                    if k not in allowed or not allowed[k][0] <= v <= allowed[k][1]:
                        raise ValueError(k)
                    row[k] = v
            row["beard"] = int(item.startswith("B"))
            r = dense([row[s] for s in fields])
            n = round(float(row["fill"]) * (4970 if row["beard"] else 13200))
            p = np.empty((n, 19, 4), "f")
            c = np.empty((n, 3), "f")
            lib.groom(
                self.bind, ptr(r), seed + STYLES_INDEX[item] * 17011, n, ptr(p), ptr(c)
            )
            points.append(p)
            colors.append(c)
        self.base = np.vstack(points)
        self.rgb = np.vstack(colors)
        self.room = np.empty(self.base.shape[:2], "f")
        lib.room(self.bind, ptr(self.base), ptr(self.room), len(self.base), self.veil)

    def frame(self, t=0, motion="rest", secondary="rest"):
        if motion == secondary == "rest":
            return self.base
        force = drive(t, motion)
        if secondary != "rest":
            force += drive(t, secondary)
        out = np.empty_like(self.base)
        lib.bend(
            self.bind,
            ptr(self.base),
            ptr(out),
            len(out),
            self.veil,
            ptr(force),
            t,
            ptr(self.room),
        )
        return out

    def validate(self, v):
        if (
            v.shape != self.base.shape
            or v.dtype != np.float32
            or not np.isfinite(v).all()
        ):
            raise ValueError("curve data")

    def depths(self, v):
        self.validate(v)
        stats = np.zeros(3, "f")
        lib.check(self.bind, ptr(v), len(v), self.veil, ptr(stats))
        return stats

    def render(
        self,
        v=None,
        width=640,
        height=680,
        az=22,
        elev=4,
        span=362,
        center=(0, 1594, 48),
        aa=2,
        mode=0,
    ):
        v = self.base if v is None else v
        self.validate(v)
        p, n, f, m = body(self.veil)
        args = dense([az, elev, span, *center])
        if (
            args.shape != (6,)
            or not np.isfinite(args).all()
            or min(width, height, aa, span) <= 0
            or aa > 16
            or max(width, height) > 16384
        ):
            raise ValueError("camera")
        out = np.empty((height, width, 3), "B")
        status = lib.image(
            self.bind,
            ptr(p),
            ptr(n),
            len(p),
            ptr(f),
            len(f),
            ptr(m),
            ptr(v),
            ptr(self.rgb),
            len(v),
            width,
            height,
            ptr(args),
            aa,
            mode,
            ptr(out),
        )
        if status:
            raise RuntimeError("ray tracing failed")
        return Image.fromarray(out)


STYLES_INDEX = {k: i for i, k in enumerate(STYLES)}
