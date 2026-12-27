import ctypes as C

import numpy as np
from numpy import pi

from kin import ROOT, V
from kin import pitch as rx
from kin import yaw as ry

lib = C.CDLL(str(ROOT / "studio.so"))
ptr = C.c_void_p
lib.render.argtypes = (
    [C.c_int] * 2 + [C.c_float] * 3 + [C.c_int] * 2 + [ptr] * 2 + [C.c_int] + [ptr] * 4
)
lib.render.restype = None
lib.covered.argtypes = [C.c_int, C.c_int, C.c_float, ptr, C.c_int, ptr, ptr, ptr]
lib.covered.restype = None


class View:
    def __init__(self, g):
        self.g = g
        self.jobs = []
        ns = 0
        self.tags = []
        colors = []
        attrs = []
        mats = []
        faces = []
        for key in g.g:
            p, f, c, k = g.merged(key)
            self.jobs.append((key, ns, p))
            self.tags.extend([int(key == "featured")] * len(f))
            colors.append(c)
            mats.append(k)
            faces.append(f + ns)
            attrs.append(
                (p[f] @ V([[1, 0, 0], [0, 1, 0], [0.39, 0.13, 0]])).astype("f")
            )
            ns += len(p)
        self.tags = np.array(self.tags, "i")
        self.raw = np.empty((ns, 3), "f")
        self.color = np.ascontiguousarray(np.vstack(colors), "f")
        self.f = np.vstack(faces).astype("i")
        self.attrs = np.vstack(attrs).astype("f")
        self.k = np.concatenate(mats).astype("i")

    def frame(self, i, w=592, h=400, aa=0, angle=None, count=False):
        g = self.g
        for key, j, p in self.jobs:
            if key in g.dynamic:
                self.raw[j : j + len(p)] = g.dynamic[key][i]
                continue
            a, r = g.transform[key]
            q = p * g.stretch[key][i] if key in g.stretch else p
            self.raw[j : j + len(q)] = q @ r[i].T + a[i]
        arg = self.g.m.view if angle is None else angle
        deg, cy, cz, span, tilt, cx = arg
        v = ((self.raw - [cx, cy, cz]) @ ry(-deg * pi / 180).T) @ rx(tilt).T
        v = np.ascontiguousarray(v, "f")
        if count:
            area = np.zeros(2, "i")
            lib.covered(
                w,
                h,
                span,
                v.ctypes.data,
                len(self.f),
                self.f.ctypes.data,
                self.tags.ctypes.data,
                area.ctypes.data,
            )
            return area
        out = np.empty((h, w, 3), "B")
        lib.render(
            w,
            h,
            span,
            cy,
            tilt,
            aa,
            len(v),
            v.ctypes.data,
            self.color.ctypes.data,
            len(self.f),
            self.f.ctypes.data,
            self.attrs.ctypes.data,
            self.k.ctypes.data,
            out.ctypes.data,
        )
        return out
