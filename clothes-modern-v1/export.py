"""GLB or an animated set of fixed quad patterns and UVs."""

import argparse
from pathlib import Path
import re
import numpy as np
from scipy.spatial import cKDTree
from binary import Binary
from wardrobe import outfit, inspect
from outfits import LOOKS
from people import HEIGHTS
from base import Surface, settle


def save_glb(items, path):
    if path.exists():
        raise FileExistsError(path)
    g = Binary()
    for it in items:
        g.mesh(it)
    g.write(path)


def read(path):
    with np.load(path, allow_pickle=False) as z:
        b = z[next(k for k in ["body", "vertices", "points", "arr_0"] if k in z.files)]
        if "fps" in z and float(z["fps"]) != 24:
            raise ValueError("Need 24 fps")
    if (
        b.ndim != 3
        or b.shape[1:] != (37105, 3)
        or b.dtype.kind != "f"
        or not len(b)
        or not np.isfinite(b).all()
    ):
        raise ValueError("GNM 4.0 float body[T,37105,3] required")
    return b


def fit(items, target):
    # Embed each cut in the neighbourhood of its skin anchors, preserving its thickness.
    src = items[0]
    ids = np.unique(src.f)
    if np.array_equal(src.p.astype("f"), target):
        src.p = target
        return
    tree = cKDTree(src.p[ids])
    dst = Surface(src.f).update(target)
    for it in items[1:]:
        d, k = tree.query(it.p, k=18)
        q = ids[k]
        w = 1 / (0.000046 + d * d)
        w /= w.sum(1, keepdims=True)
        a, b = src.p[q], target[q]
        u = (w[..., None] * a).sum(1)
        v = (w[..., None] * b).sum(1)
        cov = np.swapaxes(a - u[:, None], -1, -2) @ ((b - v[:, None]) * w[..., None])
        U, _, V = np.linalg.svd(cov)
        V[:, 2, :] *= np.linalg.det(U @ V)[:, None]
        p = v + np.einsum("ij,ijk->ik", it.p - u, U @ V)
        it.p = settle(dst, p, it.f)
    src.p = target


def export(key, act, path, profile=None, frames=1, body=None, color=None, start=0):
    if path.exists():
        raise FileExistsError(path)
    target = read(body) if body else None
    if target is not None:
        frames = len(target)
    if frames < 1 or (path.suffix == ".glb" and frames != 1) or path.suffix not in [".npz", ".glb"]:
        raise ValueError("Use a .glb for a still or .npz for animation")
    data = dict(fps=24, look=key, profile=profile or LOOKS[key].profile, action=act)
    tracks = {}
    faces = {}
    for t in range(frames):
        items, _ = outfit(key, act, t + start, profile, color)
        if target is not None:
            fit(items, target[t])
        hits = inspect(items)
        if hits:
            raise ValueError(f"Body intersects cloth at frame {t}: {hits}")
        if path.suffix == ".glb":
            save_glb(items, path)
            return
        data.setdefault("body", []).append(items[0].p.astype("f"))
        data["body_faces"] = items[0].f
        for part in items[1:]:
            name = re.sub("[^a-z0-9]+", "_", part.name.lower()) + "_" + str(part.mat)
            f, uv = part.pattern()
            if t == 0:
                faces[name] = f
                data[name + "_faces"] = f
                data[name + "_uv"] = uv
                data[name + "_rgb"] = part.c.astype("f")
                data[name + "_material"] = part.mat
                tracks[name] = []
            if f.shape[1] != 4 or not np.array_equal(f, faces[name]) or len(tracks[name]) != t:
                raise ValueError("Pattern changed: " + name)
            tracks[name].append(part.p.astype("f"))
    data["body"] = np.stack(data["body"])
    for name, frameset in tracks.items():
        if len(frameset) != frames:
            raise ValueError(name)
        data[name + "_vertices"] = np.stack(frameset)
    with path.open("xb") as out:
        np.savez_compressed(out, **data)
    print(path, frames, len(tracks), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=[*LOOKS, "all"])
    p.add_argument("output", type=Path)
    p.add_argument("--size", choices=HEIGHTS)
    p.add_argument("--pose", default="stand", choices=["stand", "sit", "kneel", "walk"])
    p.add_argument("--frames", type=int, default=1)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--body", type=Path)
    p.add_argument("--color")
    args = p.parse_args()
    if args.key == "all":
        args.output.mkdir(exist_ok=True)
    for k in LOOKS if args.key == "all" else [args.key]:
        export(
            k,
            args.pose,
            args.output / (k + ".glb") if args.key == "all" else args.output,
            args.size,
            args.frames,
            args.body,
            args.color,
            args.start,
        )
