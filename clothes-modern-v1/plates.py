"""Four directions, three lights, secondary poses and eight details. Use an empty output directory."""

from pathlib import Path
import argparse
import numpy as np
from PIL import Image
from wardrobe import outfit, inspect
from outfits import LOOKS
from view import draw
from cut import pattern, N


def center(items, row, col):
    v = next(it.p for it in items if it.name == "Upper")
    return v[np.searchsorted(pattern()[1], row * N + (col % N))]


def save(path, images):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.hstack(images)).save(path, quality=93, subsampling=0)


def shot(items, angle, span, mode=0, width=480, height=844, center=None):
    if center is None:
        p = np.vstack([it.p for it in items])
        center = 0.5 * (p.min(0) + p.max(0))
    return np.asarray(draw(items, angle, center, span, width, height, quality=2, mode=mode))


def posed(k, act="stand", t=0):
    items, _ = outfit(k, act, t)
    n = inspect(items)
    if n:
        raise ValueError((k, act, t, n))
    return items


def portrait(k, out):
    stand = posed(k)
    h = max(it.p[:, 1].max() for it in stand)
    sit = posed(k, "sit")
    a = [shot(stand, t, h * 1.106) for t in (0, 90, 180)]
    a.append(shot(sit, -47, h * 1.106, center=[0, h * 0.529, -0.092]))
    save(out / "views" / (k + ".jpg"), a)
    alternatives = [
        shot(posed(k, "walk", 8), -26, h * 1.12, width=450, height=712),
        shot(posed(k, "kneel"), 34, h * 1.12, width=450, height=712),
    ]
    save(out / "poses" / (k + ".jpg"), alternatives)
    c = center(stand, 21, 0)
    save(
        out / "light" / (k + ".jpg"),
        [
            shot(stand, 18, h * 0.49, mode, width=524, height=630, center=[0.0, c[1] + h * 0.044, c[2]])
            for mode in [1, 2, 3]
        ],
    )
    print(k, flush=True)


def macro(k, index, row, col, span, angle, out):
    items = posed(k)
    at = center(items, row, col)
    pic = draw(items, angle, at, span, 1280, 852, tilt=0.017, quality=1)
    save(out / "details" / f"{index}.jpg", [np.asarray(pic)])
    print(index, flush=True)


def details(out):
    # First four are cropped at the same physical scale with identical light and lens.
    for args in [
        ("pullover", 1, 17, -5, 0.073, -13),
        ("shirt", 2, 17, -5, 0.073, -13),
        ("jacket", 3, 20, -10, 0.073, -13),
        ("work", 4, 16, -6, 0.073, -13),
        ("rain", 5, 30, 9, 0.194, 24),
        ("shirt", 6, 12, 5, 0.229, 11),
        ("pastor", 7, 4, 0, 0.221, -22),
        ("winter", 8, 9, 5, 0.268, 14),
    ]:
        macro(*args, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("key", nargs="*")
    a = p.parse_args()
    if not a.key or "details" in a.key:
        details(a.path)
    for k in a.key or LOOKS:
        if k != "details":
            portrait(k, a.path)
