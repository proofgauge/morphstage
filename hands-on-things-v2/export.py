"""Frame data including the actual animated textile positions. No pickled objects."""

import json
from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path

import numpy as np

from kin import apply, names, parents, yaw
from move import Motion
from props import furnished
from timeline import ACTIONS, PEOPLE, Action, Place


def scene(key="rise", profile="man", seconds=5.0, desk=0.766, seat=0.441, bones=None):
    p = PEOPLE[profile]
    actor = p if bones is None else replace(p, bones=tuple(bones))
    return Motion(Action(key, actor, place=Place(desk, seat), seconds=seconds))


def values(body):
    """64 positions and global-from-rest rotations. Scene placement is applied once."""
    m = body.m
    q = m.place
    R = yaw(np.deg2rad(q.heading))

    def world(v):
        return (apply(R, v) * m.scale + [q.x, q.y, q.z]).astype("f")

    data = {
        "p": world(body.p),
        "r": (R @ body.r).astype("f"),
        "rest": (m.b * m.scale).astype("f"),
        "names": names,
        "parents": parents,
        "fps": m.fps,
        "time": m.sec,
    }
    g = furnished(body)
    for k, (p, w) in g.transform.items():
        if isinstance(k, int):
            continue
        data[k + "_p"] = world(p)
        data[k + "_r"] = (R @ w).astype("f")
        if k in g.stretch:
            data[k + "_stretch"] = g.stretch[k].astype("f")
    for k, v in m.fabric.items():
        data[k + "_points"] = world(v)
    if "cloak" in m.fabric:
        u, v = np.meshgrid(
            np.linspace(-0.7, 0.7, 53), np.linspace(-0.7, 0.7, 47), indexing="ij"
        )
        data["cloak_cut_m"] = np.stack([u, v], -1)
    if hasattr(body, "pen_tip"):
        data["tip"] = world(body.pen_tip)
    if hasattr(m, "needle"):
        data["shuttle"] = world(m.needle)
    if hasattr(body, "pad_height"):
        data["pillow_height"] = body.pad_height * m.scale
    for s, _, h in body.grasps:
        data["grip_" + ("right" if s == -1 else "left")] = h
    return data


def export(m, path):
    body = Motion(m) if isinstance(m, Action) else m
    data = values(body)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **data)
    with np.load(path, allow_pickle=False) as z:
        for k, v in data.items():
            np.testing.assert_array_equal(z[k], v)
    return body


if __name__ == "__main__":
    arg = ArgumentParser()
    arg.add_argument("key", choices=["all", *ACTIONS])
    arg.add_argument("--profile", choices=PEOPLE, default="man")
    arg.add_argument("--bones", type=Path)
    arg.add_argument("--desk", type=float, default=0.766)
    arg.add_argument("--seat", type=float, default=0.441)
    arg.add_argument("--seconds", type=float, default=5.0)
    arg.add_argument("--out", type=Path, default=Path("motion"))
    a = arg.parse_args()
    b = json.loads(a.bones.read_text()) if a.bones else None
    for key in ACTIONS if a.key == "all" else [a.key]:
        actor = scene(key, a.profile, a.seconds, a.desk, a.seat, b)
        export(actor, a.out / (key + ".npz"))
        print(key, len(actor.p), flush=True)
