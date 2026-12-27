"""Make the eight consonants of the plate from a local, licensed font."""

from pathlib import Path
from functools import lru_cache
import sys
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

TEXT = "קדש ליהוה"
TARGET = Path(__file__).resolve().parents[1] / "fonts" / "plate.png"


def write(path):
    assert features.check("raqm"), "Pillow with Raqm required to remake the glyphs"
    font = ImageFont.truetype(str(path), 85)
    font.set_variation_by_axes([640, 100])
    d = Image.new("L", (640, 160))
    ImageDraw.Draw(d).text(
        (18, 0), TEXT, font=font, fill=255, language="he", direction="rtl"
    )
    im = d.crop(d.getbbox())
    im.save(TARGET)
    print(im.size, hashlib.sha256(path.read_bytes()).hexdigest())


@lru_cache(None)
def runs():
    mask = np.asarray(Image.open(TARGET)) > 116
    h, w = mask.shape
    result = []
    for y, a in enumerate(mask):
        x = np.flatnonzero(np.diff(np.r_[False, a, False]))
        for x0, x1 in x.reshape(-1, 2):
            result.append([x0, y, x1, y + 1])
    assert len(TEXT.replace(" ", "")) == 8
    assert np.sum(np.diff(np.r_[False, mask.any(axis=0), False])) == 16
    return np.array(result, dtype=float) / [w, h, w, h]


if __name__ == "__main__":
    write(Path(sys.argv[1]))
    print(len(runs()))
