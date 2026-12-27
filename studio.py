"""Neutral clay with simple contact props, built entirely in metres."""

import ctypes as ct
from math import sin, cos, pi
from pathlib import Path

import numpy as np
from PIL import Image
from rig import V, X, UP, Z, rx, ry, rz, align

I, P = ct.c_int, ct.c_void_p
native = ct.CDLL(str(Path(__file__).with_name("libdraw.so").resolve()))
native.render.argtypes = [I, I, ct.c_float, P, P, I, P, P, I, P, P, I]
native.render.restype = None

CLAY = (214, 212, 207)
OAK = (180, 124, 74)
PAPER = (244, 211, 151)
IRON = (118, 126, 133)
BRASS = (219, 149, 60)


class Scene:
    def __init__(self):
        self.parts = []
        self.n = 0

    def add(self, v, f, col):
        self.parts.append((v, f + self.n, np.broadcast_to(col, v.shape)))
        self.n += len(v)

    def box(self, center, span, rot=np.eye(3), color=OAK):
        v = []
        for i in range(3):
            a = np.eye(3)[i]
            b, c = np.roll(a, 1), np.roll(a, 2)
            for d in [-1, 1]:
                v.extend(
                    [
                        a * d + b * k + c * j * d
                        for k, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                )
        f = (np.arange(6)[:, None, None] * 4 + V([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        self.add(center + (V(v) * span * 0.5) @ rot.T, f, color)

    def revolve(self, center, axis, profile, color=OAK, n=32, stretch=(1.0, 1.0, 1.0)):
        theta = np.arange(n) * 2 * pi / n
        ring = np.column_stack([np.cos(theta), np.zeros(n), np.sin(theta)])
        v = np.concatenate([ring * r + UP * h for h, r in profile])
        i = np.arange(n * (len(profile) - 1))
        j = i + 1 - (i % n == n - 1) * n
        f = np.stack([i, i + n, j, j, i + n, j + n], axis=1).reshape(-1, 3)
        self.add(center + v * stretch @ align(UP, axis).T, f, color)

    def rod(self, a, b, r, color=OAK):
        h = np.linalg.norm(b - a)
        self.revolve(
            a,
            b - a,
            [(0.0, 0.0), (0.0, r), (0.001, r), (h - 0.001, r), (h, r), (h, 0.0)],
            color,
            20,
        )

    def draw(
        self,
        pivot,
        span,
        angle=0.58,
        pitch=0.148,
        size=(640, 640),
        ground=True,
        scale=1,
    ):
        width, height = size
        axes = (ry(angle) @ rx(-pitch)).T
        data = [
            np.ascontiguousarray(arr, dtype)
            for arr, dtype in zip(
                [axes, pivot, *[np.concatenate(t) for t in zip(*self.parts)]],
                ("f", "f", "f", "i", "f"),
            )
        ]
        a, b, v, f, c = [t.ctypes.data for t in data]
        image = np.empty((height * scale, width * scale, 3), np.uint8)
        native.render(
            width * scale,
            height * scale,
            height * scale / span,
            a,
            b,
            self.n,
            v,
            c,
            len(data[3]),
            f,
            image.ctypes.data,
            int(ground),
        )
        pic = Image.fromarray(image)
        if scale > 1:
            pic = pic.resize((width, height), Image.Resampling.BOX)
        return pic


def compose(score, f):
    scene = Scene()
    w = score.actor
    scene.add(f.body, w.skin, CLAY)
    for at, a, y in score.furniture:
        r = ry(a)
        if score.seat == "stone":
            scene.box(
                at + r @ V([0.0, 0.5 * y, -0.495 * w.scale]),
                [0.49 * w.scale, y, 0.39 * w.scale],
                r,
                IRON,
            )
        else:
            scene.box(
                at + r @ V([0.0, y - 0.025, -0.495 * w.scale]),
                [0.49 * w.scale, 0.05, 0.39 * w.scale],
                r,
            )
            for s in [-1, 1]:
                for z in [-0.35, -0.64]:
                    scene.box(
                        at + r @ V([s * 0.201 * w.scale, (y - 0.05) / 2, z * w.scale]),
                        [0.04, y - 0.05, 0.04],
                        r,
                    )
    mask(scene, w, f)
    accessories(scene, score, f)
    return scene


def mask(scene, w, f):
    """Unmarked clay head for silhouette evaluation only."""
    p = f.joints
    front = 0.5 * (p[6] + p[7]) - p[5]
    h = w.scale
    outward = align(X, p[6] - p[7])
    direction = outward.T @ front
    frame = outward @ rx(np.arctan2(direction[2], direction[1]) - 0.854)
    mid = p[5] + frame @ V([0.0, 0.053, 0.031]) * h
    lat = np.linspace(-pi / 2, pi / 2, 45)
    profile = [
        (sin(a) * 0.131 * h, cos(a) * 0.094 * h * (1 + 0.095 * sin(a))) for a in lat
    ]
    scene.revolve(mid, UP, profile, CLAY, 60, stretch=(1.0, 1.0, 1.29))
    v, faces, col = scene.parts.pop()
    # Shallow geometric brow plane and nose ridge reveal head orientation.
    q = (v - mid) / h
    x, y, z = q.T
    ridge = np.maximum(0.0, 1.0 - abs(x) / 0.032 - abs(y + 0.019) / 0.059)
    q[:, 2] += np.where(z > 0, 0.020 * ridge, 0.0)
    scene.parts.append((q @ frame.T * h + mid, faces, col))


def accessories(scene, score, f):
    from grips import RADIUS, SIZE, BOX
    from rig import ramp
    from score import DESK

    h = score.actor.scale
    c, frame = f.object_pos, f.object_rot

    def local(x, y, z):
        return c + frame @ V([x, y, z]) * h

    def stick(z0, z1, r, col):
        scene.rod(local(0, 0, z0), local(0, 0, z1), r * h, col)

    def profile(middle, axis, rows, color):
        scene.revolve(middle, axis, [(a * h, b * h) for a, b in rows], color)

    name = f.prop
    if name == "scroll":
        stick(-0.173, 0.173, RADIUS[name], PAPER)
        for side in [-1, 1]:
            stick(side * 0.173, side * 0.196, 0.011, OAK)
            stick(side * 0.149, side * 0.155, 0.0206, BRASS)
    if name == "cane":
        stick(-0.093, 0.081, RADIUS[name], OAK)
        stick(0.067, 0.077, 0.020, BRASS)
        tip = local(0, 0, -0.093)
        end = tip.copy()
        end[1] = 0.012 * h
        if f.name == "cane":
            clip = next(x for x in score.clips if x.name == "cane")
            path = clip.walk
            t = f.time - clip.first / 24
            k = (t - 0.19) / path.dt
            end[2] = path.start[2] * h + 0.197 * h
            for i in range(1, len(path.steps), 2):
                ds = (
                    path.centers[min(i + 2, len(path.steps))]
                    - path.centers[i - 1 if i == 1 else i]
                )
                end[2] += h * ds[2] * ramp(i + 0.03, i + 0.94, k)
                end[1] += 0.068 * h * sin(pi * ramp(i + 0.03, i + 0.94, k))
            end[0] = -0.269 * h
        scene.rod(tip, end, 0.012 * h, OAK)
        scene.rod(end, end + UP * 0.037 * h, 0.014 * h, IRON)
    if name == "lamp":
        stick(-0.10, 0.094, RADIUS[name], BRASS)
        profile(
            local(0, 0, 0.09),
            frame[:, 2],
            [
                (-0.02, 0.0),
                (-0.02, 0.022),
                (0.023, 0.076),
                (0.028, 0.076),
                (0.026, 0.0),
            ],
            BRASS,
        )
        profile(
            local(0, 0, 0.125),
            UP,
            [(0.0, 0.004), (0.017, 0.013), (0.065, 0.0)],
            (255, 209, 109),
        )
    if name == "jar":
        profile(
            c,
            UP,
            [
                (-0.134, 0.0),
                (-0.134, 0.063),
                (-0.085, 0.096),
                (0.101, 0.096),
                (0.117, 0.078),
                (0.136, 0.044),
                (0.15, 0.044),
                (0.151, 0.054),
                (0.16, 0.054),
                (0.16, 0.037),
                (0.117, 0.037),
                (0.08, 0.0),
            ],
            (187, 108, 69),
        )
    if name in BOX:
        if name == "book":
            scene.box(c, BOX[name] * V([2.0, 1.8, 1.95]) * h, frame, PAPER)
            for s in [-1, 1]:
                scene.box(
                    local(0, s * 0.050, 0),
                    [0.172 * h, 0.008 * h, 0.20 * h],
                    frame,
                    (151, 76, 53),
                )
            scene.box(
                local(0, 0, 0.096),
                [0.171 * h, 0.107 * h, 0.008 * h],
                frame,
                (123, 57, 40),
            )
        else:
            scene.box(c, BOX[name] * 2 * h, frame, OAK)
            for x in [-0.079, 0.079]:
                scene.box(
                    local(x, 0, 0), V([0.017, 0.176, 0.181]) * h, frame, (90, 70, 54)
                )
    if name in SIZE:
        col = (222, 150, 65) if name == "bread" else (94, 151, 161)
        rings = [(sin(a) * h, cos(a) * h) for a in np.linspace(-pi / 2, pi / 2, 28)]
        scene.revolve(c, UP, rings, col, 48, SIZE[name])
        if name == "cloth":
            for s in [-1, 1]:
                for i in range(5):
                    scene.rod(
                        local(0.015 * (i - 2), -0.033, s * 0.036),
                        local(
                            0.020 * (i - 2),
                            -0.21 + 0.016 * cos(i),
                            s * 0.019 + 0.007 * cos(i * 3.0),
                        ),
                        0.014 * h,
                        col,
                    )
        else:
            for k in [-1, 0, 1]:
                scene.rod(
                    local(0.033 * k, 0.061 - 0.008 * k * k, -0.018),
                    local(0.033 * k + 0.009, 0.063 - 0.008 * k * k, 0.021),
                    0.009 * h,
                    (170, 98, 42),
                )
    if (
        name in DESK
        or len(score.clips) > 1
        and score.supports
        and score.clips[-1].name in DESK
    ):
        # A sliding writing board clears the approach. In the seated
        # position its height is measured from the seat, not the floor.
        at, yaw = score.supports[-1] if score.supports else (f.origin, f.yaw)
        r = ry(yaw)
        desk = next(x for x in score.clips if x.name in DESK)
        slide = (
            0.0
            if not desk.first
            else 0.46 * ramp(desk.first / 24 + 0.61, desk.first / 24 - 0.34, f.time)
        )
        depth = 0.094 if desk.name == "page" else 0.012
        top = at + UP * (score.chair + 0.291) * h + r @ Z * ((depth + slide) * h)

        def on(x, y, z):
            return top + r @ V([x, y, z]) * h

        scene.box(on(0, -0.022, 0), V([0.78, 0.043, 0.399]) * h, r, OAK)
        for s in [-1, 1]:
            for z in [-0.145, 0.145]:
                scene.box(
                    on(s * 0.339, -0.5 * (score.chair + 0.33), z),
                    V([0.043, score.chair + 0.25, 0.043]) * h,
                    r,
                    OAK,
                )
        if desk.name != "unroll":
            scene.box(on(0, 0.003, 0), V([0.505, 0.005, 0.31]) * h, r, PAPER)
        if name == "write":
            t = f.time - desk.first / 24
            joining = len(score.clips) > 1

            def nib(t):
                phase = t % 2.38
                step = ramp(1.97, 2.38, phase)
                sweep = ramp(0, 1.97, phase) - step
                x = -0.073 + 0.145 * sweep + 0.007 * sin(19 * t)
                z = -0.051 + 0.009 * sin(12 * t) - 0.014 * (t // 2.38 + step)
                return on(x, 0.0065 + 0.023 * sin(pi * step), z)

            tip = nib(t)
            amount = f.activity if joining else 1.0
            handle = tip + h * (r @ V([-0.036, 0.082, -0.005]))
            handle += (f.object_pos - handle) * amount
            scene.rod(tip, handle, 0.0032 * h, IRON)
            scene.rod(handle, handle + (handle - tip) * 1.29, 0.0043 * h, (76, 51, 32))
            duration = (desk.length - 1) / 24
            for i in range(round(t * 24) + 1):
                k = i / 24
                if (joining and (k < 0.78 or k > duration - 0.8)) or k % 2.38 > 1.97:
                    continue
                scene.box(nib(k), V([0.004, 0.0009, 0.0035]) * h, r, (57, 46, 38))
        if name == "page":
            a = ramp(0.12, 0.90, f.progress) * pi
            d = r @ rz(a)
            scene.box(
                on(0, 0.009, 0) + d @ X * 0.104 * h,
                V([0.208, 0.003, 0.275]) * h,
                d,
                PAPER,
            )
        if name == "unroll":
            wrists = f.joints[[11, 35]]
            sheet = wrists.mean(axis=0) + r @ Z * 0.084 * h
            sheet[1] = top[1] + 0.006 * h
            length = np.linalg.norm(wrists[0] - wrists[1])
            scene.box(sheet, [length, 0.002 * h, 0.234 * h], r, PAPER)
            for j in [11, 35]:
                q = f.joints[j] + r @ Z * 0.084 * h
                q[1] = top[1] + 0.042 * h
                scene.rod(
                    q - r @ Z * 0.117 * h, q + r @ Z * 0.117 * h, 0.037 * h, PAPER
                )
