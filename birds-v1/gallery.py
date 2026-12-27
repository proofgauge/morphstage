"""High resolution views, silhouettes and overview of distant alternatives."""

import sys
from pathlib import Path

import numpy as np

from birds import BIRDS, bird
from render import draw, view
from scenes import frame


def photos(folder=Path("out"), w=1920, only=None):
    folder.mkdir(exist_ok=True)
    specs = [
        ("dove", "hover", 0.045, (0.1, -0.88, -0.68), 0.84, (0.02, 0, 0.035)),
        ("dove", "hover", 0.018, (0.69, -0.57, -0.74), 0.78, (0.01, 0, 0.21)),
        ("dove", "land", 3.44, (0.37, -0.79, 0.132), 0.465, (0.157, -0.01, 0.083)),
        (
            "swallow",
            "cruise",
            0.044,
            (0.14, -0.46, -1.0),
            1.65,
            (-0.058, 0.192, -0.097),
        ),
        ("eagle", "thermal", 0.52, (0.13, 0.08, -1.22), 1.35, (0, 0, 0)),
        ("stork", "cruise", 0.3, (0.3, -1.0, -0.27), 1.19, (0.069, -0.063, 0.331)),
    ]
    for j, (n, a, t, delta, width, center) in enumerate(specs):
        if only and j + 1 not in only:
            continue
        v, f, _, s = bird(n, t, a)
        span = BIRDS[n].span
        im = draw(
            v,
            f,
            s["root"] + np.array(center) * span * 0.5,
            np.array(delta) * span * 1.68,
            width * span,
            w=w,
            h=w * 9 // 16,
            samples=9 if w > 1200 else 3,
            q=2,
        )
        im.save(folder / f"close-{j + 1}.jpg", quality=95, subsampling=0)
        print(j + 1, flush=True)


def silhouettes(folder=Path("out")):
    for n, key in zip(["swallow", "dove", "eagle"], "ABC", strict=True):
        im = view(
            n, offset=(0.07, -0.04, -1), span=1.30, w=960, h=670, samples=7, mask=1
        )
        im.save(folder / (key + ".png"))
    for n in ["sparrow", "crow"]:
        im = view(
            n,
            0.014,
            "cruise",
            offset=(0.46, -0.7, -0.47),
            span=1.49,
            w=960,
            h=540,
            samples=5,
        )
        im.save(folder / (n + "-detail.jpg"), quality=94)
    frame("distant", 1.55, w=1280, h=720, samples=8).save(
        folder / "distant.jpg", quality=96
    )


if __name__ == "__main__":
    if "--test" in sys.argv:
        photos(Path("out/draft"), 640)
    else:
        photos()
        silhouettes()
