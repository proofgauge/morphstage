"""Metre-scale clothing on a non-portrait procedural figure. +Y up, front +Z."""

from pattern import *
from materials import ROOT
from mesh import collect
from dress import dress
from regalia import headwear
import sys


def build(name, act="stand", f=0, height=1.7):
    assert act in ("stand", "walk", "sit") and 0.1 < height < 3
    parts.clear()
    styles[name].scale = height / 1.7149
    m = stance(name, act, f)
    body(m)
    legs(m)
    head(m)
    m.armpit = []
    m.sleeves = {}
    m.grips = {s: limb(m, s) for s in (-1, 1)}
    dress(m)
    headwear(m)
    for group in parts.values():
        for chunks in group.values():
            for xyz, *_ in chunks:
                xyz += m.travel * Z
                xyz *= m.scale
    return m


def export(name):
    build(name)
    target = ROOT / "models" / (name + ".glb")
    target.parent.mkdir(exist_ok=True)
    mesh.save(target)
    assert target.stat().st_size <= 20000000


if __name__ == "__main__":
    for key in sys.argv[1:] or styles:
        export(key)
