"""Small metre-scale mesh builder. +Y up. Front faces +Z."""

import json
import struct
from collections import defaultdict
from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from materials import MATS, ROOT

rng = np.random.default_rng(747211)
R = rng.uniform
V = np.asarray
parts = defaultdict(lambda: defaultdict(list))


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-12)


def spin(a):
    return V([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1.0]])


def frame(d):
    z = unit(V(d))
    x = unit(np.cross([0, 0, 1] if abs(z[2]) < 0.98 else [0, 1, 0], z))
    return V([x, np.cross(z, x), z]).T


def add(part, mat, p, f, uv, col=1.0, n=None, rot=0, pos=0):
    p = V(p, dtype="f").reshape(-1, 3)
    f = V(f, dtype=np.int32).reshape(-1, 3)
    if n is None:
        e = p[f]
        a = unit(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]))
        n = np.zeros_like(p)
        for j in range(3):
            np.add.at(n, f[:, j], a)
        n = unit(n)
    else:
        n = np.broadcast_to(n, p.shape)
    if not np.isscalar(rot) or rot:
        m = spin(rot) if np.isscalar(rot) else rot
        p = p @ m.T
        n = n @ m.T
    uv = V(uv).reshape(-1, 2) / [MATS[mat][1], -MATS[mat][1]]
    parts[part][mat].append(
        (
            np.float32(p + pos),
            np.float32(n),
            np.float32(uv),
            np.broadcast_to(np.float32(col), p.shape),
            f,
        )
    )


@lru_cache(None)
def grid(h, w):
    i = np.arange(w * (h - 1)).reshape(h - 1, w)[:, :-1].ravel()
    return np.stack((i, i + 1, i + w + 1, i, i + w + 1, i + w), axis=1).reshape(-1, 3)


def lathe(
    part, mat, pos, profile, col=1.0, k=24, rot=0, rough=0, flute=0, stretch=(1, 1)
):
    profile = V(profile)
    a = np.linspace(0, 2 * pi, k + 1)
    r = profile[:, 0, None] * (1 + flute * np.cos(a * 14))
    if rough:
        r = r * (1 + R(-rough, rough, r.shape))
        r[:, -1] = r[:, 0]
    p = np.stack(
        (
            r * np.cos(a) * stretch[0],
            r * np.sin(a) * stretch[1],
            np.broadcast_to(profile[:, 1, None], r.shape),
        ),
        2,
    )
    h = np.r_[0, np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))]
    ds = np.roll(p, -1, axis=1) - np.roll(p, 1, axis=1)
    ds[:, 0] = ds[:, -1] = p[:, 1] - p[:, -2]
    n = unit(np.cross(ds, np.gradient(p, axis=0)))
    uv = np.stack(np.meshgrid(a * profile[:, 0].max(), h), 2)
    if mat in ("Timber", "Reed"):
        uv = uv[:, :, [1, 0]]
    add(part, mat, p, grid(len(h), k + 1), uv, col, n.reshape(-1, 3), rot, pos)


def pole(part, mat, a, b, r, col=1, k=9, r2=None):
    a, b = V(a), V(b)
    l = np.linalg.norm(b - a)
    r2 = r if r2 is None else r2
    lathe(
        part,
        mat,
        a,
        [(r * 0.01, 0), (r, 0), (r2, l), (r2 * 0.01, l)],
        col,
        k,
        frame(b - a),
    )


def tube(part, mat, path, r, col=1, k=5):
    path = V(path)
    tangent = unit(np.gradient(path, axis=0))
    x = frame(tangent[0])[:, 0]
    # Parallel transport, including on upright handles and winding cord.
    u = []
    for t in tangent:
        x = unit(x - t * np.dot(t, x))
        u.append(x)
    a = np.linspace(0, 2 * pi, k + 1)
    n = (
        V(u)[:, None, :] * np.cos(a)[None, :, None]
        + np.cross(tangent, u)[:, None, :] * np.sin(a)[None, :, None]
    )
    p = path[:, None, :] + r * n
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    uv = np.stack(np.meshgrid(a * r, s), 2)
    add(part, mat, p, grid(len(s), k + 1), uv, col, n.reshape(-1, 3))


def gltf(v):
    return np.ascontiguousarray(v, np.float32)


def tangents(p, n, uv, f):
    p0, p1, p2 = p[f].transpose(1, 0, 2)
    a, b, c = uv[f].transpose(1, 0, 2)
    u, v = b - a, c - a
    s = np.where(u[:, 0] * v[:, 1] > u[:, 1] * v[:, 0], 1.0, -1.0)[:, None]
    t = unit(((p1 - p0) * v[:, 1, None] - (p2 - p0) * u[:, 1, None]) * s)
    b = unit(((p2 - p0) * u[:, 0, None] - (p1 - p0) * v[:, 0, None]) * s)
    ts, bs = np.zeros_like(p), np.zeros_like(p)
    for j in range(3):
        np.add.at(ts, f[:, j], t)
        np.add.at(bs, f[:, j], b)
    t = unit(ts - (ts * n).sum(1, keepdims=True) * n)
    bad = np.linalg.norm(t, axis=1) < 0.99
    if bad.any():
        t[bad] = unit(np.cross(n[bad], np.eye(3)[np.argmin(abs(n[bad]), axis=1)]))
    w = np.where((np.cross(n, t) * bs).sum(1) < 0, -1.0, 1.0)
    return np.float32(np.c_[t, w])


def collect(items):
    verts, ns, uv, colors, indices = zip(*items)
    offsets = np.cumsum([0] + [len(p) for p in verts])
    return (
        *[np.concatenate(x) for x in (verts, ns, uv, colors)],
        np.concatenate([f + i for f, i in zip(indices, offsets)]),
    )


def save(path):
    binfile = bytearray()
    doc = {
        "asset": {"version": "2.0", "generator": "Vestures"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "meshes": [],
        "nodes": [],
        "materials": [],
        "accessors": [],
        "bufferViews": [],
        "textures": [],
        "images": [],
    }

    def put(k, v):
        doc[k].append(v)
        return len(doc[k]) - 1

    def blob(data, target=None):
        b = {"buffer": 0, "byteOffset": len(binfile), "byteLength": len(data)}
        if target:
            b["target"] = target
        binfile.extend(data)
        binfile.extend(b"\0" * (-len(binfile) % 4))
        return put("bufferViews", b)

    def accessor(x, pos=False):
        t = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[x.shape[1]]
        a = {
            "bufferView": blob(x.tobytes(), 34963 if t == "SCALAR" else 34962),
            "componentType": {"f": 5126, "H": 5123, "I": 5125, "B": 5121}[x.dtype.char],
            "count": len(x),
            "type": t,
        }
        if x.dtype.char == "B":
            a["normalized"] = True
        if pos:
            a.update(min=x.min(0).tolist(), max=x.max(0).tolist())
        return put("accessors", a)

    @lru_cache(None)
    def texture(name):
        data = (ROOT / "maps" / (name + ".jpg")).read_bytes()
        img = put(
            "images", {"name": name, "mimeType": "image/jpeg", "bufferView": blob(data)}
        )
        return put("textures", {"source": img})

    @lru_cache(None)
    def mat(name):
        base, _, rough, metal = MATS[name]
        m = {
            "name": name,
            "pbrMetallicRoughness": {"metallicFactor": metal, "roughnessFactor": rough},
            "doubleSided": True,
        }
        if base:
            m["pbrMetallicRoughness"]["baseColorTexture"] = {
                "index": texture(base + "_color")
            }
            m["normalTexture"] = {"index": texture(base + "_normal")}
        return put("materials", m)

    nv = nf = 0
    for name, mats in parts.items():
        primitives = []
        for key, data in mats.items():
            p, n, uv, rgb, f = collect(data)
            p, n = gltf(p), unit(gltf(n))
            nv += len(p)
            nf += len(f)
            assert np.min(np.linalg.norm(n, axis=1)) > 0.99, (name, key)
            a = {
                "POSITION": accessor(p, True),
                "NORMAL": accessor(n),
                "COLOR_0": accessor(
                    np.uint8(np.clip(np.c_[rgb, np.ones(len(rgb))] * 255 + 0.5, 0, 255))
                ),
            }
            if MATS[key][0]:
                a.update(
                    TEXCOORD_0=accessor(uv), TANGENT=accessor(tangents(p, n, uv, f))
                )
            idx = accessor(f.reshape(-1, 1).astype("H" if len(p) < 65535 else "I"))
            primitives.append({"attributes": a, "material": mat(key), "indices": idx})
        mesh = put("meshes", {"name": name, "primitives": primitives})
        doc["scenes"][0]["nodes"].append(put("nodes", {"name": name, "mesh": mesh}))
    doc["buffers"] = [{"byteLength": len(binfile)}]
    raw = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    raw += b" " * (-len(raw) % 4)
    length = 28 + len(raw) + len(binfile)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, length, len(raw), b"JSON")
        + raw
        + struct.pack("<I4s", len(binfile), b"BIN\0")
        + binfile
    )
    print(
        path.name, len(parts), "nodes", nv, "vertices", nf, "triangles", length, "bytes"
    )
