"""Neutral clay with simple contact props, built entirely in metres."""

import ctypes as ct
from math import sin, cos, pi
from pathlib import Path

import numpy as np
from PIL import Image
from rig import mix, V, X, UP, Z, rx, ry, rz, align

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


def compose(score, f, dressed=False, index=0):
    scene = Scene()
    w = score.actor
    doll(scene, w, f, dressed, index)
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
    accessories(scene, score, f)
    return scene


def mask(scene, w, f):
    """Unmarked clay head for silhouette evaluation only."""
    p = f.joints
    front = 0.5 * (p[6] + p[7]) - p[5]
    h = w.scale * (w.profile.head if getattr(w, "profile", None) else 1.0)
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
    return mid, frame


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
        if f.name == "cane" and hasattr(score.clips[0].walk, "step"):
            path = score.clips[0].walk
            q = f.time / path.dt
            j = int((q + 0.38) // 2)
            u = ramp(0.735, 1.62, q - 2 * j)
            end[0] = -0.296 * h
            end[2] = h * (0.394 + 2 * path.step * (j + u))
            end[1] += 0.052 * h * sin(pi * u)
        elif f.name == "cane":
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
        elif f.name == "wait" and hasattr(score,"driver"):
            end = h * V([-.296, .0005, .318])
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
            from cues import ink

            joining = len(score.clips) > 1

            def nib(t):
                from cues import ink

                (x, y, z), _ = ink(t)
                return on(x, 0.0065 + y, z)

            scene.revolve(
                on(-0.298, 0.001, 0.061),
                UP,
                [
                    (a * h, b * h)
                    for a, b in [
                        (0, 0.001),
                        (0, 0.037),
                        (0.037, 0.029),
                        (0.037, 0.025),
                        (0.031, 0.025),
                        (0.031, 0.0),
                    ]
                ],
                (54, 48, 44),
            )
            tip = nib(t)
            amount = f.activity if joining else 1.0
            handle = tip + h * (r @ V([-0.036, 0.082, -0.005]))
            handle += (f.object_pos - handle) * amount
            scene.rod(tip, handle, 0.0032 * h, IRON)
            scene.rod(handle, handle + (handle - tip) * 1.29, 0.0043 * h, (76, 51, 32))
            duration = (desk.length - 1) / 24
            for i in range(round(t * 24) + 1):
                k = i / 24
                if (joining and (k < 0.78 or k > duration - 0.8)) or not ink(k)[1]:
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


def tube(scene, centres, rxs, rzs, colour, fold=0.0, angle=0.0, n=52, gather=None):
    phi = np.arange(n) * 2 * pi / n
    rings = []
    for i, (center, a, b) in enumerate(zip(centres, rxs, rzs)):
        dr = 1 + fold * (np.cos(12 * phi + 0.096 * i) + 0.54 * np.cos(7 * phi + 0.37))
        rings.append(
            center
            + np.c_[dr * a * np.cos(phi), 0 * phi, dr * b * np.sin(phi)] @ ry(angle).T
        )
        if gather is not None and i < 7:
            # A raised edge pinched in the palm. Intermediate rows bunch
            # below the fingers, with the trim and face sharing the fold.
            bend = phi - 0.61
            influence = np.exp((np.cos(bend) - 1) * (5.8 + i * 0.54))[:, None]
            fold_point = gather + (0.006 * (-1) ** i - 0.016 * i) * UP
            rings[-1] = mix(rings[-1], fold_point, influence * (1 - (i / 7) ** 2))
    i = np.arange((len(rings) - 1) * n)
    j = i + 1 - n * (i % n == n - 1)
    faces = np.c_[i, i + n, j, j, i + n, j + n].reshape(-1, 3)
    scene.add(np.concatenate(rings), faces, colour)


def doll(scene, w, f, dressed=False, index=0):
    """A blank clay mannequin. A fitted colour layer and overshirt are optional."""
    p = f.joints
    v = f.body
    h = w.scale
    if not hasattr(w, "faceless"):
        y = w.v[:, 1]
        keep = (w.labels != 5) & (w.labels != 6) & (w.labels != 7)
        w.faceless = w.skin[keep[w.skin].all(1)]
        hidden = (w.labels < 4) & (y < 1.348) & (y > 0.779)
        w.shell = w.faceless[~hidden[w.faceless].all(1)]
        w.garment = (
            (w.labels != 4)
            & (y > 0.348)
            & ~((w.labels >= 11) & (w.labels <= 31))
            & ~((w.labels >= 35) & (w.labels <= 55))
        )
    col = CLAY
    outfit = (68, 106, 118) if index else (166, 89, 53)
    trim = (203, 151, 83) if index else (219, 179, 111)
    if dressed:
        col = np.where(w.garment[:, None], V(outfit), V([175, 121, 88]))
    scene.add(v, w.shell if dressed else w.faceless, col)
    mid, frame = mask(scene, w, f)
    if not dressed:
        return
    head, faces, col = scene.parts[-1]
    scene.parts[-1] = head, faces, np.broadcast_to([175, 121, 88], head.shape)
    cap = mid + frame @ UP * h * 0.042
    k = w.profile.head * h

    def hat(profile, colour):
        scene.revolve(
            cap, UP, [(a * k, b * k) for a, b in profile], colour, 56, (1.0, 1.0, 1.27)
        )
        pos, faces, cols = scene.parts.pop()
        scene.parts.append(((pos - cap) @ frame.T + cap, faces, cols))

    hat(
        [
            (-0.029, 0.099),
            (-0.014, 0.107),
            (0.012, 0.105),
            (0.046, 0.089),
            (0.075, 0.072),
            (0.093, 0.043),
            (0.099, 0),
        ],
        trim,
    )
    hat(
        [
            (-0.026, 0.087),
            (-0.026, 0.111),
            (-0.021, 0.113),
            (-0.009, 0.112),
            (-0.006, 0.109),
            (-0.006, 0.099),
        ],
        outfit,
    )
    # Sweep the skirt along the two thighs. A moving elliptical section
    # encloses their separation in the forward direction during travel.
    c = p[0]
    knees = p[[57, 61]]
    rad = abs(knees[0, 2] - knees[1, 2]) * 0.5
    z = ry(f.yaw) @ Z
    rows = [
        (
            mix(c, knees.mean(0), a) + z * h * 0.009,
            h * (0.183 + a * 0.061),
            h * (0.146 + a * 0.046) + a * rad,
        )
        for a in (1.12, 1.06, 0.996, 0.864, 0.60, 0.27, 0.11, 0)
    ]
    mid = p[1] + 0.032 * h * UP
    high = p[4] + 0.032 * h * UP
    upper = [
        (mid, 0.166 * h, 0.158 * h),
        (mix(mid, p[3], 0.59), 0.183 * h, 0.163 * h),
        (mix(p[3], high, 0.216), 0.201 * h, 0.159 * h),
        (mix(p[3], high, 0.546), 0.226 * h, 0.143 * h),
        (mix(p[3], high, 0.762), 0.222 * h, 0.129 * h),
        (mix(p[3], high, 0.922), 0.148 * h, 0.12 * h),
        (high, 0.071 * h, 0.079 * h),
    ]
    rows += upper
    centres, xx, zz = zip(*rows)
    pinch = (
        v[w.hands[1].dst[(w.hands[1].s > 0.065) & (w.hands[1].s < 0.115)]].mean(0)
        if getattr(f, "hem", False)
        else None
    )
    tube(scene, centres, xx, zz, outfit, 0.037, f.yaw, gather=pinch)
    tube(scene, centres[-3:], V(xx[-3:]) * 1.041, V(zz[-3:]) * 1.056, trim, 0.02, f.yaw)
    tube(
        scene,
        centres[:2],
        V(xx[:2]) * 1.012,
        V(zz[:2]) * 1.012,
        trim,
        0.037,
        f.yaw,
        gather=pinch,
    )
    tube(
        scene,
        [mid - 0.026 * h * UP, mid + 0.023 * h * UP],
        [h * 0.181, h * 0.179],
        [h * 0.169, h * 0.174],
        (83, 54, 43),
        0.013,
        f.yaw,
    )
    tube(
        scene,
        [mid - 0.008 * h * UP, mid + 0.001 * h * UP],
        [h * 0.182] * 2,
        [h * 0.176] * 2,
        trim,
        0.01,
        f.yaw,
    )
    for a in [9, 33]:
        shoulder, elbow, wrist = p[a : a + 3]
        d = elbow - shoulder
        scene.revolve(
            shoulder,
            d,
            [
                (r, b * h)
                for r, b in [
                    (-0.085 * h, 0),
                    (-0.078 * h, 0.04),
                    (-0.056 * h, 0.069),
                    (-0.02 * h, 0.085),
                    (0.009 * h, 0.09),
                    (0.082 * h, 0.079),
                    (np.linalg.norm(d), 0.064),
                    (np.linalg.norm(d) + 0.03 * h, 0.056),
                    (np.linalg.norm(d) + 0.051 * h, 0),
                ]
            ],
            outfit,
        )
        d = wrist - elbow
        if f.name in ("wait", "lift", "shoulder", "assist", "hug"):
            # Ease the cuff onto the wrist when the hand turns sharply.
            L = np.linalg.norm(d)
            scene.revolve(
                elbow,
                d,
                [
                    (0.74 * L, 0.041 * h),
                    (0.915 * L, 0.031 * h),
                    (0.96 * L, 0.027 * h),
                    (0.97 * L, 0.016 * h),
                ],
                outfit,
            )
            scene.revolve(
                elbow, d, [(0.908 * L, 0.033 * h), (0.95 * L, 0.03 * h)], trim
            )
        scene.revolve(
            elbow,
            d,
            [
                (r, b * h)
                for r, b in [
                    (-0.047 * h, 0.0),
                    (-0.034 * h, 0.059),
                    (0.015 * h, 0.067),
                    (0.8 * np.linalg.norm(d), 0.038),
                    (0.803 * np.linalg.norm(d), 0),
                ]
            ],
            outfit,
        )
        scene.revolve(
            elbow,
            d,
            [
                (0.73 * np.linalg.norm(d), 0.045 * h),
                (0.82 * np.linalg.norm(d), 0.041 * h),
            ],
            trim,
        )
        ankle = 58 if a == 9 else 62
        foot = p[ankle]
        axis = p[ankle - 1] - foot if f.name == "lift" else UP
        scene.revolve(
            foot, axis, [(-h * 0.027, 0.042 * h), (0.084 * h, 0.052 * h)], (89, 61, 42)
        )


def setpiece(scene, take, frames):
    from partners import attachment

    name = take.name
    f = frames[0]
    p = f.joints
    h = take.w.scale
    t = f.time
    if name in ("jar", "jar_rest"):
        center = attachment(take, frames)[1]
        shape = [
            (0, 0),
            (0, 0.063),
            (0.028, 0.084),
            (0.133, 0.122),
            (0.196, 0.125),
            (0.263, 0.096),
            (0.294, 0.057),
            (0.311, 0.06),
            (0.319, 0.067),
            (0.334, 0.067),
            (0.334, 0.052),
            (0.286, 0.039),
            (0.279, 0.0),
        ]
        scene.revolve(center, UP, [(y * h, r * h) for y, r in shape], (172, 83, 51), 60)
        for y in (0.139, 0.166):
            scene.revolve(
                center,
                UP,
                [(y * h, 0.126 * h), ((y + 0.009) * h, 0.126 * h)],
                (227, 172, 98),
                56,
            )
    if name in ("knead", "wrap"):
        at = V([0, 0.783, 0.391]) * h
        scene.box(at, V([0.81, 0.062, 0.435]) * h, color=OAK)
        for s in (-1, 1):
            for d in (-1, 1):
                scene.box(
                    at + V([s * 0.317, -0.405, d * 0.142]) * h,
                    V([0.065, 0.79, 0.065]) * h,
                )
        if name == "knead":
            squash = 0.074 + 0.017 * cos(t * (4.28 + 0.17 * sin(t)))
            scene.revolve(
                at + 0.034 * h * UP,
                UP,
                [
                    (squash * h * sin(a), 0.179 * h * cos(a))
                    for a in np.linspace(0, pi / 2, 18)
                ],
                PAPER,
                48,
                (1.0, 1.0, 0.83),
            )
        else:
            a, b = p[[11, 35]] + Z * 0.088 * h
            scene.rod(a, b, 0.049 * h, (102, 142, 133))
            scene.rod(mix(a, b, 0.48), mix(a, b, 0.545), 0.054 * h, BRASS)
            v = np.linspace(0, 1, 42)
            points = mix(a, b, v[:, None])
            hem = points - np.outer(0.135 + 0.04 * np.sin(v * 2 * pi + 3 * t), UP) * h
            hem[:, 2] += 0.057 * h
            i = np.arange(len(v) - 1) * 2
            scene.add(
                np.stack([points, hem], 1).reshape(-1, 3),
                np.c_[i, i + 2, i + 1, i + 1, i + 2, i + 3].reshape(-1, 3),
                (118, 167, 147),
            )
    if name == "water":
        center = attachment(take, frames)[1]
        shape = [
            (0, 0),
            (0, 0.051),
            (0.015, 0.057),
            (0.122, 0.069),
            (0.126, 0.065),
            (0.118, 0.063),
            (0.01, 0.047),
        ]
        scene.revolve(center, UP, shape, (142, 78, 51), 48)
        scene.revolve(center, UP, [(0.111, 0.062), (0.111, 0)], (87, 139, 154), 48)


def view(take, frames, dressed=False, angle=None, size=(576, 640), scale=1):
    f = frames[0]
    scene = compose(take.a, f, dressed)
    if len(frames) > 1:
        doll(scene, take.b.actor, frames[1], dressed, 1)
    setpiece(scene, take, frames)
    h = take.w.height
    route = take.a.clips[0].walk
    grade = hasattr(route, "terrain") and bool(route.riser or route.grade)
    center = f.origin.copy()
    if len(frames) > 1:
        h = max(h, take.b.actor.height)
        center = 0.5 * (f.origin + frames[1].origin)
    center[1] = h * 0.501
    if grade:
        center[1] += route.level * take.w.scale - 0.88 * take.w.scale
        if route.riser:
            if angle is None:
                angle = 1.612
            for i in range(-3, route.count + 4):
                floor = np.clip(i, 0, route.count) * route.riser
                p = V([route.nodes[0, 0], floor - 0.85, route.z0 + i * route.pitch])
                scene.box(p, V([1.1, 1.7, route.pitch]), color=(95, 105, 109))
                scene.box(
                    p + UP * 0.846,
                    V([1.105, 0.009, route.pitch - 0.002]),
                    color=(145, 149, 145),
                )
        else:
            p = V([route.nodes[0, 0], 0, route.z0])
            scene.box(
                p - ry(0) @ rx(route.roll) @ UP * 0.035,
                V([1.38, 0.07, 13]),
                rx(route.roll),
                (121, 125, 119),
            )
    width, height = size
    span = max(1.181 * h, (1.0 if len(frames) == 1 else 1.85) * height / width)
    if angle is None:
        angle = {
            "jar": 0.68,
            "gate": 1.91,
            "run": 1.04,
            "walk": 1.23,
            "write": -0.71,
            "wait": 0.28,
            "talk": -0.34,
            "sit": -1.07,
            "kneel": 1.1,
            "knead": 0.594,
            "cane": -0.923,
            "hug": 0.965,
            "lift": 1.313,
            "shoulder": 1.446,
            "handshake": 1.226,
            "water": 1.36,
            "lead": 0.535,
            "assist": -0.175,
        }.get(take.name, 0.54)
    return scene.draw(
        center,
        span,
        angle,
        0.224 if take.name in ("write", "knead") else 0.112,
        size,
        ground=not grade,
        scale=scale,
    )
