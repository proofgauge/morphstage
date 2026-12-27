import ctypes as ct
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from mesh import norm


@lru_cache(None)
def engine():
    dll = ct.CDLL(str(Path(__file__).resolve().parent / "raster.so"))
    dll.draw.restype = None
    return dll


def draw(v, f, look, offset, width, w=960, h=540, samples=4, q=1, mask=0, light=0):
    eye = np.asarray(look) + offset
    direction = norm(np.asarray(look) - eye)
    right = norm(np.cross(direction, [0.0, 0.0, 1.0]))
    up = np.cross(right, direction)
    data = np.float32(
        np.r_[eye, direction, right, up, width / np.linalg.norm(offset), 0.385, light]
    )
    ptr = lambda a: ct.c_void_p(a.ctypes.data)
    assert v.shape[1] == 13 and v.dtype == "f" and v.flags.c_contiguous
    assert f.shape[1] == 3 and f.dtype == "i" and f.flags.c_contiguous
    out = np.empty((h, w, 3), np.uint8)
    engine().draw(
        len(v), ptr(v), len(f), ptr(f), ptr(data), w, h, samples, q, mask, ptr(out)
    )
    return Image.fromarray(out)


def view(
    kind="dove",
    seconds=0.0,
    action="spread",
    offset=(0.42, -0.65, 0.77),
    span=1.37,
    **kwargs,
):
    from birds import bird

    v, f, _, s = bird(kind, seconds, action)
    return draw(
        v,
        f,
        s["root"],
        np.array(offset) * s["unit"] * 4,
        span * s["unit"] * 2,
        **kwargs,
    )
