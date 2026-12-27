import numpy as np


def grid(n, m, start=0, closed=True):
    a = np.arange(n * m).reshape(n, m) + start
    if closed:
        a = np.c_[a, a[:, :1]]
    f = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1)
    v, u = np.meshgrid(
        np.linspace(1, 0, n), np.linspace(0, 1, a.shape[1]), indexing="ij"
    )
    uv = np.stack((u, v), -1)
    tex = np.stack((uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1]), 2)
    return a[:, :m], f, tex
