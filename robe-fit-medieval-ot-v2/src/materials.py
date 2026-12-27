"""Small periodic weave, embroidery and ring-relief recipes. Linear vertex dyes."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MATS = {
    "Wool": ("twill", 0.162, 0.94, 0.0),
    "Flax": ("plain", 0.133, 0.83, 0.0),
    "Leather": ("grain", 0.193, 0.59, 0.0),
    "Trim": ("orphrey", 0.084, 0.47, 0.41),
    "Jewel": (None, 1, 0.18, 0.24),
    "Gold": (None, 1, 0.39, 0.83),
    "Mail": ("links", 0.091, 0.51, 0.72),
    "Wood": (None, 1, 0.72, 0.0),
    "Cord": ("cord", 0.048, 0.79, 0.0),
    "Felt": ("twill", 0.246, 0.96, 0.0),
}


def build():
    out = ROOT / "maps"
    out.mkdir(exist_ok=True)
    rng = np.random.default_rng(417)
    n = 256
    y, x = np.mgrid[:n, :n] / n
    s = lambda a: np.sin(2 * np.pi * a)
    c = lambda a: np.cos(2 * np.pi * a)

    def pack(key, color, h):
        a, b = [np.roll(h, 1, i) - np.roll(h, -1, i) for i in (1, 0)]
        normal = np.stack((a, b, np.ones_like(h)), 2)
        normal = 0.5 + 0.5 * normal / np.linalg.norm(normal, axis=2, keepdims=True)
        if color.ndim == 2:
            color = np.repeat(color[:, :, None], 3, 2)
        for tag, t in (("color", color), ("normal", normal)):
            Image.fromarray(np.uint8(np.clip(t * 255 + 0.5, 0, 255))).save(
                out / (key + "_" + tag + ".jpg"), quality=94, subsampling=0
            )

    grain = rng.normal(0, 1, x.shape)
    nap = 0.02 * c(8 * x + 2 * y + 0.4 * s(4 * y)) + 0.013 * c(7 * y + 3 * x)
    twill = 0.065 * c(26 * (x - y) + 0.22 * s(4 * y)) + 0.046 * s(52 * x) * s(52 * y)
    pack(
        "twill", 0.862 + twill + nap + 0.069 * grain, 1.21 * twill + 0.053 * grain + nap
    )
    slub = rng.normal(0, 0.025, (n, 1))
    weave = 0.045 * (s(x * 63) + c(y * 69)) + 0.038 * c(x * 32) * c(y * 34)
    pack(
        "plain",
        0.905 + weave + slub + 0.018 * grain,
        weave * 0.86 + 0.021 * grain + slub,
    )
    pack(
        "grain",
        0.834 + 0.037 * grain + nap + 0.041 * s(13 * x + s(8 * y)),
        0.036 * grain + 0.025 * c(x * 36 + y * 5),
    )
    pack(
        "cord",
        0.84 + 0.128 * c(12 * x + 10 * y) + 0.035 * grain,
        0.33 * c(12 * x + 10 * y) + 0.08 * s(36 * x + 30 * y),
    )

    def rings(cx, cy):
        dx = (x * 8 + cx) % 1 - 0.5
        dy = (y * 12 + cy) % 1 - 0.5
        r = np.hypot(dx * 1.1, dy)
        return np.exp(-(((r - 0.403) / 0.099) ** 2)) * (0.84 + 0.16 * c(dy))

    links = np.maximum(rings(0, 0), rings(0.5, 0.5))
    pack("links", 0.275 + 0.71 * links + 0.026 * grain, 1.12 * links)
    diamond = abs((x * 2) % 1 - 0.5) + abs(y % 1 - 0.5)
    motif = (abs(diamond - 0.39) < 0.046) | (diamond < 0.116) | (abs(y - 0.5) > 0.444)
    pat = (
        np.where(motif[:, :, None], [0.99, 0.79, 0.362], [0.526, 0.215, 0.124])
        * (0.886 + 0.073 * c(y * 64 + x * 32) + 0.026 * grain)[:, :, None]
    )
    pack("orphrey", pat, motif * 0.48 + weave)


if __name__ == "__main__":
    build()
