"""Read exported files back into the CPU studio. All comparison IDs have a v1 counterpart."""

import sys
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

from assemble import build
from fit import Audit
from materials import ROOT
from readback import decode
from studio import Stage, packed
from wardrobe import styles

COMPARE = [
    "grey_monk_down",
    "preacher_monk_up",
    "bishop_1150",
    "pilgrim_1350",
    "merchant_1350",
    "regalia",
    "ephod",
    "persia_soldier",
]
TOWN = ["worker", "merchant", "elder", "spinner", "child", "beggar"]


def save(im, dir, name):
    p = ROOT / "out" / dir / (name + ".jpg")
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, quality=89, subsampling=0, optimize=True)
    print(p.name, p.stat().st_size, flush=True)


def trip(name):
    stage = Stage(decode(ROOT / "models" / (name + ".glb")))
    im = Image.new("RGB", (1920, 1080))
    h = stage.v[:, 2].max()
    span = max(h * 1.103, abs(stage.v[:, :2]).max() * 3.62)
    for i, a in enumerate([0, -90, 180]):
        im.paste(stage.render(a, 640, 1080, 4, 4, span=span), (i * 640, 0))
    save(im, "views", name)


def both(old, name):
    im = Image.new("RGB", (1920, 880))
    build(name)
    assert not Audit().contact(True)
    data = packed()
    for j, d in enumerate([decode(old / (name + ".glb")), data]):
        stage = Stage(d)
        for i, angle in enumerate([0, -90]):
            im.paste(
                stage.render(angle, 480, 880, 4, 4, span=stage.v[:, 2].max() * 1.17),
                (j * 960 + i * 480, 0),
            )
    draw = ImageDraw.Draw(im)
    draw.line([958, 0, 958, 879], "#ebe7df", 4)
    for i, k in enumerate(["V1", "V2"]):
        draw.text((28 + 960 * i, 28), k, "#353d46", font_size=28)
    save(im, "compare", name)


def dark(name):
    build(name)
    stage = Stage(packed())
    p = stage.v[:, :3]
    p = p[:, [0, 2]] / p[:, 2].max()
    # The same perspective as the front camera, centred at eye height 0.5.
    x, z = p.T
    scale = 584 * 3.7 / (3.7 * 1.16 + stage.v[:, 1] / stage.v[:, 2].max())
    pts = np.rint(np.stack([177 + x * scale, 290 - (z - 0.5) * scale], 1)).astype(int)
    im = Image.new("L", (354, 584), 240)
    draw = ImageDraw.Draw(im)
    for tri in pts[stage.f[:, :3]]:
        draw.polygon(tuple(tri.ravel().tolist()), fill=10)
    return im


def silhouette():
    rows = Image.new("L", (6 * 354, 2 * 584), 240)
    for y, era in enumerate([1150, 1350]):
        for x, k in enumerate(TOWN):
            rows.paste(dark(k + "_" + str(era)), (x * 354, y * 584))
    rows.save(ROOT / "out" / "eras.png")


if __name__ == "__main__":
    mark = perf_counter()
    op, *args = sys.argv[1:]
    if op == "views":
        for name in args or styles:
            trip(name)
    elif op == "compare":
        west, ancient = map(Path, args)
        for name in COMPARE:
            both(west if styles[name].group == "west" else ancient, name)
        silhouette()
    else:
        raise ValueError("expected views or compare")
    print("seconds", perf_counter() - mark)
