from src.direct import *
import ctypes as C
import subprocess as sp
import time, sys
from PIL import Image


def ptr(a):
    assert a.flags["C_CONTIGUOUS"]
    return C.c_void_p(a.ctypes.data)


def folds(data):
    angle = np.arange(64) * np.pi / 32
    z = np.linspace(0, 1, 17)[:, None]
    phase = data[:, 9:10, None] * 2.399
    return (
        (0.012 * np.sin(13 * angle + 3.35 * z + phase) + 0.006 * np.sin(19 * angle - 5 * z + 0.72 * phase))
        * (0.563 + 0.433 * np.cos(2 * angle + z))
    ).astype("f")


def camera(key, n, view="all"):
    cols = SIZES[n]
    rows = n // cols
    if view == "near":
        return [1.18, -4.85, 1.611], [0.0, 0.48, 1.27 if key != "ground" else 0.656], 0.903, 0
    if key == "gate":
        return [0.32, -5.3, 1.68], [0.0, 0.2, 1.186], 0.986 if n == 8 else (cols + 1.02) / 5.3, 0
    if key == "terrace":
        z = 0.44 * rows * 0.5 + 0.654
        center = [0.0, (rows - 1) * 0.544, z]
        return (
            [0.0, center[1] - 28.0, z + 8.98],
            center,
            max(cols * 1.09 + 0.47, (0.76 * rows + 1.133) * 1.81),
            1,
        )
    if key == "hall":
        center = [0.0, (rows - 1) * 0.632, 0.627]
        return (
            [1.0, center[1] - 32.0, 16.87],
            center,
            max(cols * 1.112 + 0.47, (0.588 * rows + 1.31) * 1.87),
            1,
        )
    if key == "ground" and n == 8:
        return [1.217, -5.042, 1.853], [0.0, 0.572, 0.561], 0.951, 0
    center = [0.0, (rows - 1) * (0.56 if key == "ground" else 0.505), 0.564 if key == "ground" else 0.85]
    return (
        [0.23, center[1] - 31.0, center[2] + 16.131],
        center,
        max(1.12 * cols + 0.23, ((0.534 * rows + (0.873 if key == "ground" else 1.621)) * 1.94)),
        1,
    )


class Group:
    def __init__(self, key, n, seed=137, mood="sequence"):
        self.lib = C.CDLL(str(ROOT / "work" / "liblisten.so"))
        self.n = n
        self.key = key
        self.kind = PLACES.index(key)
        self.seed = seed
        self.mood = mood
        self.data, self.roster = layout(key, n, seed)
        self.table = folds(self.data)
        self.keys = score(self.data, self.kind, np.arange(TICKS) / FPS, mood)
        assert (
            self.data.shape == (n, 46)
            and self.keys.shape == (TICKS, n, 28)
            and self.table.shape == (n, 17, 64)
        )

    def frame(self, i=82, w=896, aa=2, view="all"):
        h = w * 9 // 16
        assert w % 32 == 0 and aa >= 1
        e, l, f, o = camera(self.key, self.n, view)
        lens = np.array([*e, *l, f, o], "f")
        out = np.empty((h, w, 3), "B")
        self.faces = np.zeros(self.n, "i")
        self.visible = np.zeros((self.n, 2), "i")
        self.lib.render(
            self.n,
            self.kind,
            ptr(self.data),
            ptr(self.keys[i]),
            ptr(self.table),
            ptr(lens),
            w,
            h,
            aa,
            4,
            ptr(out),
            ptr(self.faces),
            ptr(self.visible),
        )
        return out

    def points(self, keys=None):
        if keys is None:
            keys = self.keys
        a = np.empty((len(keys), self.n, 18, 3), "f")
        self.lib.extract(self.n, self.kind, ptr(self.data), ptr(keys), ptr(self.table), len(keys), ptr(a))
        return a


def make(layout="terrace", count=200, seed=137, mood="sequence"):
    return Group(layout, count, seed, mood)


if __name__ == "__main__":
    for k, n in CASES:
        t = time.perf_counter()
        g = make(k, n)
        a = g.frame(91, w=1088)
        print(
            k,
            n,
            round(time.perf_counter() - t, 4),
            g.faces.sum(),
            g.visible.min(axis=0),
            np.sum(g.visible[:, 1] == 0),
            flush=True,
        )
        Image.fromarray(a).save(ROOT / "work" / f"{k}{n}.jpg", quality=93)


def ground(layout, x, y):
    if layout == "terrace":
        return float(max(0, int(np.floor((y + 0.246) / 1.087))) * 0.44)
    return 0.0
