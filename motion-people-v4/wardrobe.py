"""Motion inspection suits. All fabric, head and hair vertices have stable IDs."""

from math import pi

import numpy as np

from rig import UP, V, curve, mix, rx, ry, unit
from studio import Scene, accessories, mask, setpiece, tube


def hair(scene, at, axes, h, elder, child):
    n = 92
    angle = np.arange(n) * 2 * pi / n
    crown = -0.88 + 0.71 * np.sin(angle) + 0.067 * np.sin(5 * angle) + 0.043 * np.sin(11 * angle)
    begin = np.where(np.sin(angle) < -0.3, crown, 0.11 + (0.39 + 0.22 * elder) * np.sin(angle))
    begin = mix(begin, crown, curve(0.18, -0.4, np.sin(angle)))
    lat = mix(begin[None, :], pi * 0.5, np.linspace(0.0, 1.0, 20)[:, None])
    a = angle + 0.34 * np.sin(lat) + 0.19
    locks = np.cos(18 * a) * 0.0021 + np.sin(11 * a) * 0.0028 + 0.0018 * np.sin(6 * a)
    w = np.cos(lat) * (0.101 + 0.008 * np.sin(lat) + locks)
    v = np.stack(
        [w * np.cos(angle), 0.141 * np.sin(lat) + 0.003 * locks, w * 1.27 * np.sin(angle) - 0.004],
        -1,
    )
    color = (
        mix(V([63.0, 44.0, 35.0]), V([166.0, 159.0, 144.0]), elder)
        * (1 + 0.055 * np.cos(18 * a) + 0.03 * np.sin(11 * a))[..., None]
    )
    i = np.arange((len(lat) - 1) * n)
    j = i + 1 - (i % n == n - 1) * n
    scene.add(
        at + h * v.reshape(-1, 3) @ axes.T,
        np.c_[i, i + n, j, j, i + n, j + n].reshape(-1, 3),
        color.reshape(-1, 3),
    )


def sleeve(scene, a, b, axis, h, rows, color):
    # A fixed longitudinal seam prevents a change of reference axis on
    # near-vertical arms. The cross section is elliptical with shallow tucks.
    up = unit(b - a)
    along = unit(np.cross(up, axis))
    across = np.cross(along, up)
    n = 28
    phi = 2 * pi * np.arange(n) / n
    v = []
    for i, (u, r) in enumerate(rows):
        radius = h * r * (1 + 0.022 * np.sin(7 * phi + i * 0.3))
        v.append(
            mix(a, b, u)
            + np.outer(radius * np.cos(phi), along)
            + np.outer(radius * np.sin(phi), across)
        )
    i = np.arange(n * (len(rows) - 1))
    j = i + 1 - (i % n == n - 1) * n
    scene.add(np.concatenate(v), np.c_[i, i + n, j, j, i + n, j + n].reshape(-1, 3), color)


def dress(scene, w, f, b, gray=False):
    v, p, h = f.body, f.joints, w.scale
    labels = w.labels
    if not hasattr(w, "inspection"):
        keep = ~np.isin(labels, [5, 6, 7])
        w.inspection = w.skin[keep[w.skin].all(1)]
        w.uncovered = (
            (labels == 4) | ((labels >= 11) & (labels < 32)) | ((labels >= 35) & (labels < 56))
        )
    tone = V([61.0, 112.0, 124.0]) if b else V([167.0, 78.0, 47.0])
    thread = V([212.0, 161.0, 91.0]) if b else V([232.0, 184.0, 116.0])
    clay = V([174.0, 182.0, 187.0]) if not b else V([132.0, 149.0, 161.0])
    skin = V([168.0, 116.0, 84.0]) if b else V([194.0, 138.0, 98.0])
    x, y, z = w.v.T
    color = np.where(w.uncovered[:, None], skin, tone)
    legs = labels >= 56
    color[legs] = tone * 0.53
    color[(y < 0.165) & legs] = V([61.0, 43.0, 33.0])
    color[(y < 0.18) & (y >= 0.165) & legs] = V([122.0, 81.0, 47.0])
    # Under a floor-length outer layer the hidden leggings remain part
    # of the measured Body cache. Use an opaque lining up to the waist.
    faces = w.inspection
    if f.name != "lift":
        cutoff = 0.72 if f.name == "run" else 0.55
        lining = ((labels <= 1) | legs) & (y < 0.963) & (y > (0.22 if f.name == "hug" else cutoff))
        faces = faces[~lining[faces].all(1)]
    else:
        color[legs & (y > 0.57)] = tone * 0.82
    for side, j in ((-1, 11), (1, 35)):
        arm = labels == j - 1
        length = np.linalg.norm(w.v[arm] - w.b[j], axis=1)
        color[np.flatnonzero(arm)[(length < 0.074) & (length > 0.048)]] = thread
    scene.add(v, faces, color)
    mid, axes = mask(scene, w, f)
    vv, ff, _ = scene.parts[-1]
    scene.parts[-1] = vv, ff, np.broadcast_to(skin, vv.shape)
    hair(scene, mid, axes, w.profile.head * h, w.old, w.young)
    # Sweep the tunic separately from its fitted sleeves. Avoid hanging an
    # adult-sized skirt between the flexed thighs of the carried figure.
    axis = ry(f.yaw)
    hips = p[0]
    knee = p[[57, 61]].mean(0)
    waist = p[1] + UP * 0.016 * h
    lifted = f.name == "lift"
    long = f.name == "hug"
    length = 0.36 if lifted else 0.72 if f.name == "run" else 1.13
    n = 13
    centres = []
    xx = []
    zz = []
    for a in np.linspace(1, 0, n):
        C = mix(hips, knee, a * length) + axis[:, 2] * h * 0.01
        rw = (0.197 + 0.036 * a) * h
        rd = (0.165 + 0.018 * a) * h + 0.51 * a * length * np.hypot(
            p[57, 2] - p[61, 2], 0.19 if f.name == "run" else 0.052
        )
        if f.name in ("run", "walk"):
            # The higher thigh presses the front of the tunic out above
            # its hem. Match that height continuously as the lead changes.
            level = np.hypot(p[57, 1] - p[61, 1], 0.045 * h)
            support = (0.019 * h + (0.31 if f.name == "run" else 0.43) * level) * np.sin(
                pi * (0.25 + 0.75 * a)
            )
            C += axis[:, 2] * support * 0.50
            rd += support * 0.50
            rw += support * 0.42
        if long:
            start = f.origin + axis @ V([0, 0.016, -0.034]) * h
            C = mix(hips, start, a)
            rd = (0.135 + 0.058 * a) * h
        if lifted:
            C -= axis[:, 2] * (0.013 * h)
            rd = 0.126 * h
            rw = (0.157 + 0.041 * a) * h
        centres.append(C)
        xx.append(rw)
        zz.append(rd)
    centres.extend([waist - 0.036 * h * UP, waist])
    xx.extend([0.164 * h, 0.152 * h])
    zz.extend([0.133 * h, 0.126 * h])
    if not lifted:
        tube(scene, centres, xx, zz, tone, 0.033, f.yaw)
        tube(scene, centres[:2], V(xx[:2]) * 1.012, V(zz[:2]) * 1.012, thread, 0.033, f.yaw)
    for a, d, col in ((0.0, 0.041, (84, 52, 37)), (0.013, 0.021, thread)):
        tube(
            scene,
            [waist - h * d * UP, waist - h * a * UP],
            [0.174 * h, 0.17 * h],
            [0.148 * h, 0.145 * h],
            col,
            0.006,
            f.yaw,
        )
    for j in (9, 33):
        shoulder, elbow, wrist = p[j : j + 3]
        # Track the same landmarks instead of using an arbitrary Euler twist.
        axis = unit(np.cross(elbow - shoulder, wrist - elbow))
        if (
            f.name not in ("shoulder", "assist")
            or (f.name == "shoulder" and not b)
            or (f.name == "assist" and b)
        ):
            sleeve(
                scene,
                shoulder,
                elbow,
                axis,
                h,
                [
                    (-0.28, 0.0),
                    (-0.21, 0.051),
                    (-0.082, 0.073),
                    (0.09, 0.076),
                    (0.62, 0.063),
                    (0.98, 0.057),
                    (1.13, 0.045),
                    (1.18, 0),
                ],
                tone,
            )
        sleeve(
            scene,
            elbow,
            wrist,
            axis,
            h,
            [
                (-0.145, 0.0),
                (-0.085, 0.046),
                (0.1, 0.056),
                (0.34, 0.055),
                (0.69, 0.042),
                (0.86, 0.034),
                (0.90, 0.028),
                (0.923, 0.012),
            ],
            tone,
        )
        sleeve(scene, elbow, wrist, axis, h, [(0.705, 0.043), (0.77, 0.04)], thread)
    if gray:
        scene.parts = [
            (
                v,
                f,
                np.broadcast_to(clay * (0.44 if i == 2 else 0.92 if i in (3, 4) else 1.0), v.shape),
            )
            for i, (v, f, c) in enumerate(scene.parts)
        ]


def dressed(tr, f, index, gray=False):
    scene = Scene()
    dress(scene, tr.actor, f, index, gray)
    return scene


def stage(take, frames, gray=False, old=False):
    # Both versions keep an opaque outfit. The original wardrobe is used
    # verbatim for the old movement, with only a palette change for gray.
    from studio import doll

    scene = Scene()
    for i, (tr, f) in enumerate(zip(take.tracks, frames)):
        actor = Scene()
        if old:
            doll(actor, tr.actor, f, True, i)
            if gray:
                clay = V([174.0, 182.0, 187.0]) if not i else V([132.0, 149.0, 161.0])
                actor.parts = [
                    (v, tri, np.broadcast_to(clay, v.shape)) for v, tri, c in actor.parts
                ]
        else:
            dress(actor, tr.actor, f, i, gray)
        scene.parts.extend((v, tri + scene.n, c) for v, tri, c in actor.parts)
        scene.n += actor.n
        accessories(scene, tr, f)
    setpiece(scene, take, frames)
    return scene


def picture(
    take, frames, case, gray=False, old=False, size=(448, 512), scale=1, angle=None, crop=None
):
    scene = stage(take, frames, gray, old)
    tr = take.a.clips[0].walk
    p = frames[0].origin.copy()
    h = max(t.actor.height for t in take.tracks)
    if len(frames) > 1 and case != "lift":
        p = mix(p, frames[1].origin, 0.5)
    if case == "lift":
        p[2] += 0.16
    p[1] = h * 0.515
    grade = hasattr(tr, "terrain")
    if grade:
        if tr.riser:
            k0 = round((p[2] - tr.z0) / tr.pitch)
            p[1] += tr.riser * (p[2] - tr.z0) / tr.pitch
            for k in range(k0 - 5, k0 + 6):
                floor = k * tr.riser if not old else np.clip(k, 0, tr.count) * tr.riser
                c = V([0.0, floor, tr.z0 + k * tr.pitch])
                scene.box(c - 0.715 * UP, [1.28, 1.42, tr.pitch], color=[80, 86, 88])
                scene.box(c - 0.005 * UP, [1.28, 0.01, tr.pitch], color=[158, 160, 152])
        else:
            y = tr.terrain(p[None, :])[0]
            p[1] += y
            scene.box(
                V([0.0, y, p[2]]) - rx(tr.roll) @ UP * 0.05,
                [1.64, 0.1, 11.0],
                rx(tr.roll),
                [137, 144, 141],
            )
    if angle is None:
        angle = {
            "run": 1.22,
            "lift": 1.16,
            "hug": 2.25,
            "shoulder": 1.27,
            "assist": -0.47,
            "slope": 1.37,
            "stairs": 1.41,
            "wait2": -0.33,
            "wait5": 0.49,
        }.get(case, 0.42)
    span = h * (1.22 if case in ("lift", "run") else 1.17)
    span = max(
        span, (1.59 if case == "assist" else 1.36 if len(frames) > 1 else 0.96) * size[1] / size[0]
    )
    if crop:
        p, span = crop
    return scene.draw(p, span, angle, 0.14, size, not grade, scale=scale)
