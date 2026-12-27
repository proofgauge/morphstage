"""One shared pattern and posture contract for both clothing groups."""

import numpy as np

import mesh
from cut import soft
from dress import dress
from layers import headdress, mantle
from materials import ROOT
from mesh import parts, unit
from pattern import body, head, legs, limb
from pose import stance
from regalia import headwear
from wardrobe import styles


def build(name, act="stand", f=0, shape="mid", height=None):
    parts.clear()
    m = stance(name, act, f, shape)
    m.scale = (
        height / 1.7149
        if height is not None
        else (1.70 / 1.7149 if m.group != "west" else m.scale)
    )
    body(m)
    legs(m)
    head(m)
    m.armpit = []
    m.flex = {}
    m.sleeves = {}
    m.grips = {s: limb(m, s) for s in (-1, 1)}
    m.gap = 0
    if m.group == "west":
        headdress(m)
        if m.cape:
            mantle(m)
    else:
        dress(m)
        headwear(m)
    if act == "stand":
        fit_shoulders(m)
    if act == "lower":
        for group in parts.values():
            for chunks in group.values():
                for xyz, *_ in chunks:
                    xyz[:, 2] += 0.432 * (1 - m.sit)
    if m.scale != 1.0:
        for group in parts.values():
            for chunks in group.values():
                for xyz, *_ in chunks:
                    xyz *= m.scale
    return m


def fit_shoulders(m):
    # Width allowance is graded around the joint. Limit the run from the
    # shoulder tip to the outer elbow to avoid an inflated upper sleeve.
    for side in (-1, 1):
        o = m.hands[side][0]
        rim = (
            abs(o[0])
            + 0.084 * m.width**0.57
            + 0.004 * m.old
            - (0.004 if m.old and m.hood else 0)
        )
        for key in (
            "Sleeves",
            "Chasuble",
            "Mantle",
            "Cowl",
            "Pall",
            "Sling",
            "Selvage",
            "Clasp",
            "Guard",
            "Orphrey",
        ):
            for group in parts.get(key, {}).values():
                for p, n, *_ in group:
                    u = o[1] - p[:, 1]
                    transition = soft(-0.102, -0.062, u) * soft(0.445, 0.086, u)
                    radius = (
                        rim
                        + 0.001 * (key == "Cowl" and m.old)
                        + 0.257 * np.maximum(u + 0.015, 0)
                        - 14 * np.minimum(0.0, u + 0.012) ** 2
                    )
                    radius -= 0.021 * soft(-0.037, -0.089, u)
                    radius += 0.003 * (
                        key
                        in ("Mantle", "Chasuble", "Pall", "Sling", "Guard", "Orphrey")
                    )
                    q = side * p[:, 0] - radius
                    # Transform the normals by the local inverse transpose.
                    g = np.hypot(q, 0.006)
                    dt = soft(-0.102, -0.062, u + 0.0002) * soft(
                        0.445, 0.086, u + 0.0002
                    )
                    dr = (
                        rim
                        + 0.001 * (key == "Cowl" and m.old)
                        + 0.257 * np.maximum(u + 0.0152, 0)
                        - 14 * np.minimum(0.0, u + 0.0122) ** 2
                    )
                    dr -= 0.021 * soft(-0.037, -0.089, u + 0.0002)
                    dr += 0.003 * (
                        key
                        in ("Mantle", "Chasuble", "Pall", "Sling", "Guard", "Orphrey")
                    )
                    dq = side * p[:, 0] - dr
                    dx = side * transition * 0.965 * (q + g) * 0.5
                    b = (
                        side * dt * 0.965 * (dq + np.hypot(dq, 0.006)) * 0.5 - dx
                    ) / 0.0002
                    scale = 1 - 0.965 * transition * 0.5 * (1 + q / g)
                    n[:, 0] /= scale
                    n[:, 1] -= b * n[:, 0]
                    n[:] = unit(n)
                    p[:, 0] -= dx


def garment(name, act="stand", f=0, shape="mid", height=None):
    build(name, act, f, shape, height)
    for k in list(parts):
        if k.startswith("Body."):
            del parts[k]
    return {k: {m: mesh.collect(ts) for m, ts in g.items()} for k, g in parts.items()}


def export(name):
    garment(name)
    path = ROOT / "models" / (name + ".glb")
    path.parent.mkdir(exist_ok=True)
    mesh.save(path)
    assert path.stat().st_size <= 10_000_000


if __name__ == "__main__":
    import sys

    for key in sys.argv[1:] or styles:
        export(key)
