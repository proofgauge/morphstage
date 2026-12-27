"""Render the study set. Only procedural meshes and GNM skin are drawn."""

import argparse
from pathlib import Path
import subprocess
from math import pi
from PIL import Image
from cases import cases
from rig import V, UP, ry, ramp, Body
from score import Score, PROPS
from pose import pose
from studio import compose, Scene

SIZE = (768, 576)
RECIPES = {k: (p, a) for k, p, a in cases()}
GROUPS = [
    [("wait", 25), ("stand", 75)],
    [("walk", 25), ("cane", 75), ("load", 25), ("hurry", 25), ("turn", 25)],
    [("chair", 25), ("stone", 75), ("ground", 25)],
    [("kneel", 75)],
    [("write", 25), ("page", 25), ("unroll", 25)],
    [
        ("hold-cane", 75),
        ("give-scroll", 25),
        ("receive-book", 75),
        ("hold-lamp", 25),
        ("give-jar", 25),
        ("receive-cloth", 75),
        ("give-bread", 25),
    ],
    [("talk", 25), ("listen", 75)],
    [("lookback", 25), ("distance", 75), ("lookup", 25)],
    [("joined", 75)],
]
NAMES = [
    "still",
    "travel",
    "seats",
    "kneel",
    "desk",
    "grasp",
    "dialogue",
    "sight",
    "joined",
]


def shot(key, age):
    plan, kw = RECIPES[key]
    w = Body(1.70, age)
    return Score(w, plan, **kw)


def camera(key, f):
    root = f.origin
    pivot = root + 0.85 * UP
    span = 2.04
    angle = -0.68
    pitch = 0.164
    if key in ("walk", "cane", "load", "hurry", "turn"):
        angle = -1.23 if key != "turn" else -0.385
        if key == "cane":
            angle = -1.17
        if key == "load":
            angle = -0.56
    elif key in ("chair", "stone", "ground", "kneel"):
        angle = {"chair": 1.18, "ground": -0.98, "stone": -0.76, "kneel": -1.04}[key]
        if key == "kneel":
            amount = ramp(0.6, 3.5, f.time) * ramp(13.4, 10.6, f.time)
            pivot = pivot - UP * 0.235 * amount
            span -= 0.409 * amount
            angle += 0.61 * amount
    elif key in ("write", "page", "unroll"):
        pivot = f.origin + UP * 0.92
        span = 1.19
        angle = {"write": -0.83, "page": 0.53, "unroll": 0.1}[key]
        pitch = 0.396
    elif key == "joined":
        shift = ramp(5.33, 8.75, f.time)
        angle = -0.89 + 1.59 * shift
        sit = ramp(9.0, 12.5, f.time)
        pivot = pivot - UP * 0.16 * sit
        span -= 0.34 * sit
        detail = ramp(12.6, 17.5, f.time)
        span -= 0.77 * detail
        pivot = pivot + UP * 0.24 * detail
        pitch += 0.24 * detail
    elif key.startswith(("give-", "receive-", "hold-")):
        angle = -0.71
        pitch = 0.29
        span = 1.31 if f.prop != "cane" else 2.04
        if f.prop != "cane":
            pivot = f.origin + UP * 1.1
    elif key in ("lookback", "distance", "lookup"):
        angle = {"lookback": 0.77, "distance": 1.25, "lookup": -1.186}[key]
        pivot = root + UP * 1.17
        span = 1.36
    return pivot, span, angle, pitch


def combine(scene, other, theta, origin):
    r = ry(theta)
    base = 0
    for v, f, col in other.parts:
        scene.add(v @ r.T + origin, f - base, col)
        base += len(v)


def duet():
    # Alternate the active speaker. The direction of gaze is defined
    # before the local-to-stage transform of each performer.
    a = Score(Body(1.70, 25), [("talk", 4), ("listen", 4)], target=(0, 1.52, 1.60))
    b = Score(Body(1.70, 75), [("listen", 4), ("talk", 4)], target=(0, 1.59, 1.60))
    for x, y in zip(a, b):
        stage = Scene()
        combine(stage, compose(a, x), pi / 2, V([-0.80, 0.0, 0.0]))
        combine(stage, compose(b, y), -pi / 2, V([0.80, 0.0, 0.0]))
        yield stage.draw(UP * 0.846, 2.06, 0.253, 0.148, SIZE)


def pictures(group):
    if group == 7:
        yield from duet()
        return
    for key, age in GROUPS[group - 1]:
        score = shot(key, age)
        for f in score:
            sc = compose(score, f)
            yield sc.draw(*camera(key, f), size=SIZE)


def movie(folder, group):
    out = folder / f"{group:02d}-{NAMES[group - 1]}.mp4"
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        "%dx%d" % SIZE,
        "-framerate",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for pic in pictures(group):
            proc.stdin.write(pic.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(out)
    print(out, out.stat().st_size, flush=True)


def hands(folder):
    for prop in PROPS:
        score = shot("hold-" + prop, 25)
        f = pose(score, score.clips[0], 30)
        sc = compose(score, f)
        span = 0.254 if prop in ("cane", "lamp", "scroll") else 0.345
        pivot = f.object_pos
        pair = Image.new("RGB", (1664, 716))
        for j, angle in enumerate((-0.92, 0.87)):
            if prop == "cane" and j == 0:
                angle = -1.48
            pic = sc.draw(
                pivot,
                span,
                angle,
                0.254 if not j else 0.36,
                (832, 716),
                ground=False,
                scale=2,
            )
            pair.paste(pic, (832 * j, 0))
        pair.save(folder / f"hand-{prop}.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("groups", nargs="*", type=int)
    a = parser.parse_args()
    a.folder.mkdir(parents=True, exist_ok=True)
    for k in a.groups or range(10):
        if k == 0:
            hands(a.folder)
        else:
            movie(a.folder, k)
