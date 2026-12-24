"""Source-only optional lip albedo study for the fixed GNM Body 4.0 topology.

No production import, geometry/texture export, photograph, network, identity
inference, or claims of a measured individual. CLI prints aggregate checks only.
"""
from collections import deque
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

WEIGHTS_SHA256 = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
TRI_SHA256 = "c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"
GROUP_SHA256 = "b20a1b9212b68b69c9cf0dd32651623dd0bdddfe1ebe354c6d8f49666912f0d4"
GROUPS = ("upper_lip", "lower_lip", "head", "skin", "skin_exterior", "mouth_sock",
          "teeth", "gums", "tongue", "eye_interiors", "eye_exteriors")
# Mean of two published paired-location population-mean differences.
# Rendering strength .65 is ours, NOT a clinical prediction or person match.
DELTA_LAB = np.array([-6.91, 4.89, -5.355], dtype=np.float64)
WHITE = np.array([.95047, 1., 1.08883])
RGB_TO_XYZ = np.array([[.4124564, .3575761, .1804375],
                       [.2126729, .7151522, .0721750],
                       [.0193339, .1191920, .9503041]])
XYZ_TO_RGB = np.linalg.inv(RGB_TO_XYZ)
D = 6 / 29
HEX = re.compile(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?\Z")


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def exact_triangles(raw):
    a = np.asarray(raw)
    if (a.size != 74000 * 3 or a.dtype.kind not in "iu" or
            np.any(a < 0) or np.any(a >= 37105)):
        raise ValueError("Not the pinned GNM triangle layout")
    t = np.ascontiguousarray(a.reshape(-1, 3), dtype="<u4")
    if digest(t) != TRI_SHA256:
        raise ValueError("Not the pinned GNM triangle order")
    return t


def opacity_for_source(path, asset=None):
    """Return a local float32 POINT attribute and aggregate audit, no files.
    Pass the actual runtime asset before rendering; reject different topology.
    """
    with Path(path).open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise ValueError("Unverified local GNM archive")
        handle.seek(0)
        with np.load(handle, allow_pickle=False) as z:
            names = z["vertex_group_names"].tolist()
            g = z["vertex_groups"]
            if (len(names) != 53 or len(set(names)) != 53 or
                    g.shape != (53, 37105) or g.dtype.kind != "f"):
                raise ValueError("Unexpected GNM group layout")
            masks = g[[names.index(n) for n in GROUPS]]
            t = exact_triangles(z["triangles"])
    if not np.all((masks == 0.) | (masks == 1.)):
        raise ValueError("Nonbinary official lip groups")
    masks = masks.astype(np.uint8)
    if digest(masks) != GROUP_SHA256:
        raise ValueError("Wrong official group membership")
    up, low, head, skin, exterior, *excluded = masks.astype(bool)
    lip = up | low
    if np.any(up & low) or np.any(lip & ~(head & skin & exterior)) or np.any(lip & np.any(excluded, axis=0)):
        raise ValueError("Lip membership overlaps unrelated anatomy")
    if asset is not None:
        if asset["manifest"].get("sourceWeightsSha256") != WEIGHTS_SHA256:
            raise ValueError("Runtime asset source mismatch")
        exact_triangles(asset["indices"])
        for n, expected in (("head", head), ("skin", skin)):
            a = np.asarray(asset["masks"][n])
            if a.dtype != bool or not np.array_equal(a, expected):
                raise ValueError("Runtime asset mask mismatch: " + n)

    full = lip[t].all(1)
    mixed = lip[t].any(1) & ~full
    rim = np.unique(t[mixed][lip[t[mixed]]])
    edges = np.unique(np.sort(np.concatenate((t[full][:,[0,1]], t[full][:,[1,2]],
                                              t[full][:,[2,0]])), axis=1), axis=0)
    neighbors = {int(i): [] for i in np.flatnonzero(lip)}
    for i,j in edges:
        neighbors[int(i)].append(int(j))
        neighbors[int(j)].append(int(i))
    rings = np.full(len(lip), -1, dtype=np.int8)
    rings[rim] = 0
    todo = deque(map(int, rim))
    while todo:
        i = todo.popleft()
        for j in neighbors[i]:
            if rings[j] == -1:
                rings[j] = rings[i] + 1
                todo.append(j)
    actual = (int(up.sum()), int(low.sum()), int(full.sum()), int(mixed.sum()),
              tuple(int(np.sum(rings == k)) for k in range(3)))
    if actual != (145, 145, 464, 232, (116, 116, 58)) or np.any(lip & (rings < 0)):
        raise ValueError("Unexpected local lip connectivity")
    # Preserve every mixed/nonlip triangle, not just nonlip vertices.
    # An intentionally conservative inward feather; physical width varies
    # with local tessellation. No new UV, painted shadow or mesh deformation.
    opacity = np.zeros(len(lip), dtype=np.float32)
    opacity[rings == 1] = .5
    opacity[rings == 2] = 1.
    if np.any(opacity[t[~full]] != 0.) or np.any(opacity[~lip] != 0.):
        raise ValueError("Color leakage outside wholly official lip faces")
    return opacity, dict(source=WEIGHTS_SHA256, narrow_lip_vertices=290,
                         full_lip_faces=464, mixed_faces=232, rings=[116,116,58],
                         colored_vertices=int(np.count_nonzero(opacity)),
                         nonlip_or_mixed_faces_with_positive_opacity=0)


def srgb_linear_hex(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("Expected #RGB or #RRGGBB skin color")
    raw = value[1:]
    if len(raw) == 3:
        raw = "".join(c*2 for c in raw)
    values = [int(raw[i:i+2], 16) / 255. for i in (0,2,4)]
    # Same scalar sRGB decoding as the existing photoreal skin path.
    return np.array([c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in values])


def linear_to_lab(rgb):
    # D65 sRGB display-space proxy, not a spectral tissue model.
    xyz = (RGB_TO_XYZ @ rgb) / WHITE
    f = np.where(xyz > D**3, np.cbrt(xyz), xyz/(3.*D*D) + 4./29.)
    return np.array([116.*f[1]-16., 500.*(f[0]-f[1]), 200.*(f[1]-f[2])])


def lab_to_linear(lab):
    l,a,b = lab
    fy = (l+16.)/116.
    f = np.array([fy+a/500., fy, fy-b/200.])
    xyz = np.where(f > D, f**3, 3.*D*D*(f-4./29.))*WHITE
    return XYZ_TO_RGB @ xyz


def relative_lip_linear(skin_hex, strength=.65):
    """Return (base_linear_rgb, lip_linear_rgb, effective_strength).
    Gamut reduction scales the entire Lab change, never hard-clips channels.
    A requested zero / unusable direction is the exact original base value.
    """
    if type(strength) not in (int, float) or not math.isfinite(strength) or not 0. <= strength <= 1.:
        raise ValueError("Lip strength must be finite in [0,1]")
    base = srgb_linear_hex(skin_hex)
    if strength == 0.:
        return base, base.copy(), 0.
    lab = linear_to_lab(base)
    def at(t):
        candidate = lab + t * DELTA_LAB
        rgb = lab_to_linear(candidate)
        return rgb if 0. <= candidate[0] <= 100. and np.all((rgb >= 0.) & (rgb <= 1.)) else None
    target = at(strength)
    if target is not None:
        return base, target, float(strength)
    lo, hi, out = 0., float(strength), base.copy()
    for _ in range(32):
        mid = (lo+hi)/2.
        rgb = at(mid)
        if rgb is None:
            hi = mid
        else:
            lo, out = mid, rgb
    return (base, out, lo) if lo > 1.e-7 else (base, base.copy(), 0.)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("official_local_npz", type=Path)
    p.add_argument("--skin", default="#c68642")
    p.add_argument("--strength", type=float, default=.65)
    a = p.parse_args()
    _, report = opacity_for_source(a.official_local_npz)
    base, lip, amount = relative_lip_linear(a.skin, a.strength)
    report.update(skin=a.skin, effective_strength=amount,
                  base_linear_rgb=base.tolist(), lip_linear_rgb=lip.tolist(),
                  actual_delta_lab=(linear_to_lab(lip)-linear_to_lab(base)).tolist())
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
