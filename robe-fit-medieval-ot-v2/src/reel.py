"""Four silent 24 Hz fitting views and full-resolution triangle contact logs."""

import sys
from time import perf_counter

import numpy as np

from assemble import build
from fit import Audit
from grading import store
from mesh import pole
from studio import Stage, packed

CLIPS = {
    "01": ("grey_monk_down", "walk", 60),
    "02": ("preacher_monk_up", "kneel", 66),
    "03": ("bishop_1150", "lower", 66),
    "04": ("ephod", "walk", 60),
}


def camera(k, m, f):
    t = f / (CLIPS[k][2] - 1)
    return {
        "01": (16 + 47 * t, [0, 0, 0.879], 1.965),
        "02": (
            -19 - 45 * t,
            [0, 0.048, 0.877 - 0.221 * m.kneel],
            1.959 - 0.407 * m.kneel,
        ),
        "03": (53 + 15 * t, [0, -0.251, 0.936 - 0.148 * m.sit], 2.147 - 0.258 * m.sit),
        "04": (-32 + 60 * t, [0, 0, 0.888], 1.972),
    }[k]


def seat():
    dye = np.array([0.166, 0.084, 0.032])
    for s in (-1, 1):
        for z in (-1, 1):
            pole(
                "Seat",
                "Wood",
                [0.195 * s, 0, 0.174 * z],
                [0.172 * s, 0.419, 0.148 * z],
                0.022,
                dye,
                k=16,
            )
    pole("Seat", "Wood", [0, 0.404, 0], [0, 0.445, 0], 0.264, dye, k=40)


def prepare(k, f, a):
    key, act, _n = CLIPS[k]
    m = build(key, act, f)
    count = a.contact()
    assert count == 0, (key, act, f, count)
    if k == "03":
        seat()
    v = Stage(packed())
    return m, v, count


def write(k):
    mark = perf_counter()
    key, act, n = CLIPS[k]
    log = []
    audit = Audit()
    for f in range(n):
        m, v, hits = prepare(k, f, audit)
        angle, aim, span = camera(k, m, f)
        im = v.render(angle, 640, 768, 3, 3, aim=aim, span=span)
        sys.stdout.buffer.write(im.tobytes())
        log.append([key, act, f, f / 24, hits, len(v.f), float(np.asarray(im).mean())])
        if f % 12 == 0:
            print(k, f, perf_counter() - mark, file=sys.stderr, flush=True)
    store("clip" + k + ".csv", "name action frame seconds hits triangles mean_rgb", log)
    print(k, "done", perf_counter() - mark, file=sys.stderr, flush=True)


if __name__ == "__main__":
    write(sys.argv[1])
