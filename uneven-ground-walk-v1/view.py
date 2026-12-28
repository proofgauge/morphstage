"""Offline, untextured animation studies. Real light-space shadows."""

from math import pi, sin, cos
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from examples import CASES, take
from ground import Course
from rig import X, Z, UP, V, rx, ry, rz, unit, SIDES
from studio import Scene, OAK, BRASS, CLAY
from walk import Walk, FPS


def shell(scene, rings, color):
    n = len(rings[0])
    q = np.arange(n * (len(rings) - 1))
    t = q + 1 - (q % n == n - 1) * n
    f = np.column_stack((q, t, q + n, t, t + n, q + n)).reshape(-1, 3)
    scene.add(np.vstack(rings), f, color)


def actor(scene, walk, frame, index):
    w = walk.w
    h = w.scale
    v, p, r = frame.skin, frame.p, frame.r
    if not hasattr(w, "suit"):
        y = w.v[:, 1]
        visible = ~np.isin(w.labels, [5, 6, 7])
        visible &= ~((w.labels <= 3) & (y > 0.794) & (y < 1.348))
        w.suit = w.skin[visible[w.skin].all(1)]
        w.head = w.profile.head * h
        w.glove = ((w.labels > 10) & (w.labels < 32)) | (
            (w.labels > 34) & (w.labels < 56)
        )
        w.jacket = np.logical_and(y > 0.804, ~w.glove)
        w.shoe = y < 0.085
    shades = (
        ((174, 178, 182), (132, 138, 145))
        if not index
        else ((142, 147, 151), (108, 117, 126))
    )
    col = np.where(w.jacket[:, None], shades[0], shades[1])
    col[w.glove | ((w.labels == 4) & (w.v[:, 1] > 1.36))] = CLAY
    col[w.shoe] = (93, 100, 109)
    col[w.v[:, 1] < 0.017] = (67, 76, 86)
    scene.add(v, w.suit, col)
    # Rounded neutral face mask. The raised ridge identifies facing direction.
    k = w.head
    head = p[5] + r[5] @ V([0.0, 0.048, 0.025]) * k
    lat = np.linspace(-pi / 2, pi / 2, 37)
    profile = [
        (sin(a) * 0.131 * k, cos(a) * 0.095 * k * (1 + 0.103 * sin(a))) for a in lat
    ]
    scene.revolve(head, UP, profile, CLAY, 48, stretch=(1.0, 1.0, 1.255))
    vertices, faces, col = scene.parts.pop()
    q = (vertices - head) / k
    x, y, z = q.T
    q[:, 2] += np.where(
        z > 0,
        0.023 * np.maximum(0.0, 1.0 - abs(x) / 0.036 - abs(y + 0.014) / 0.061),
        0.0,
    )
    scene.parts.append((q @ r[5].T * k + head, faces, col))
    # Separate sweater hem, belt and high collar, along the animated spine.
    t = np.arange(54) * 2 * pi / 54
    limb = np.maximum(0.0, (p[[57, 61]] - p[0]) @ r[1][:, 2])

    def ring(j, offset, width, depth, front=0.0, room=0.0, rot=None):
        rot = r[j] if rot is None else rot
        hem = (
            np.interp(np.cos(t), [-1.0, 1.0], limb) * room * np.maximum(0.0, np.sin(t))
        )
        q = np.stack(
            [
                width * np.cos(t),
                np.full(len(t), offset),
                depth * np.sin(t) + front + hem,
            ],
            axis=1,
        )
        return p[j] + h * q @ rot.T

    jacket = [
        ring(0, -0.114, 0.211, 0.177, -0.017, 0.305, r[1]),
        ring(0, -0.096, 0.208, 0.174, -0.017, 0.272, r[1]),
        ring(0, -0.026, 0.195, 0.169, -0.012, 0.103, r[1]),
        ring(0, 0.029, 0.186, 0.163, 0.0, 0.0, r[1]),
        ring(1, -0.024, 0.175, 0.154),
        ring(1, 0.027, 0.163, 0.146),
        ring(2, 0.022, 0.173, 0.149),
        ring(3, 0.005, 0.189, 0.149),
        ring(3, 0.085, 0.205, 0.132),
        ring(3, 0.142, 0.211, 0.108, -0.013),
        ring(3, 0.172, 0.184, 0.091, -0.016),
        ring(3, 0.19, 0.13, 0.081, -0.013),
        ring(3, 0.201, 0.077, 0.073, -0.013),
    ]
    shell(scene, jacket, shades[0])
    shell(
        scene, [ring(1, -0.016, 0.177, 0.156), ring(1, 0.016, 0.171, 0.153)], shades[1]
    )
    if frame.cane is not None:
        tip, grip = frame.cane
        pole = unit(grip - tip)
        scene.rod(tip, grip + 0.083 * h * pole, 0.013 * h, (180, 127, 77))
        scene.rod(
            grip - 0.093 * h * pole, grip + 0.082 * h * pole, 0.0188 * h, (136, 88, 53)
        )
        scene.rod(grip + 0.063 * h * pole, grip + 0.079 * h * pole, 0.020 * h, BRASS)
        scene.rod(tip, tip + 0.047 * h * pole, 0.016 * h, (72, 81, 90))
    if frame.pack:
        mid, rot = frame.pack
        depth = 0.127 + 0.005 * walk.person.load
        mid = mid - rot @ Z * 0.064 * h
        scene.box(mid, V([0.294, 0.351, depth]) * h, rot, (100, 105, 112))
        scene.box(
            mid + rot @ V([0.0, 0.102, -0.013]) * h,
            V([0.32, 0.12, depth]) * h,
            rot,
            (134, 137, 140),
        )
        for s in (-1, 1):
            pts = V(
                [
                    [0.101 * s, 0.133, -0.19],
                    [0.117 * s, 0.202, -0.04],
                    [0.107 * s, 0.158, 0.075],
                    [0.114 * s, 0.045, 0.142],
                    [0.131 * s, -0.095, 0.136],
                    [0.153 * s, -0.168, -0.011],
                    [0.114 * s, -0.164, -0.185],
                ]
            )
            pts = p[3] + pts @ rot.T * h
            for a, b in zip(pts, pts[1:]):
                scene.rod(a, b, 0.017 * h, (84, 88, 93))


def landscape(scene, w):
    g = w.ground
    if g.rise:
        d = g.pitch
        rng = np.random.default_rng(154)
        for i in range(-5, int(w.line.length / d) + 7):
            mid = d * i
            rock = g.name == "rock"
            width = rng.uniform(0.583, 0.845) if rock else 0.923
            if rock:
                outline = V(
                    [
                        [-width, -0.102],
                        [-width + 0.23, -d / 2],
                        [width - 0.17, -d / 2],
                        [width, 0.103],
                        [width - 0.19, d / 2],
                        [-width + 0.16, d / 2],
                    ]
                )
            else:
                outline = V(
                    [[-width, -d / 2], [width, -d / 2], [width, d / 2], [-width, d / 2]]
                )
            n = len(outline)
            rim = np.column_stack((outline[:, 0], np.zeros(n), mid + outline[:, 1]))
            rim[:, 1] = g(rim[:, 0], rim[:, 2] - np.sign(outline[:, 1]) * 0.000001)
            inner = rim.copy()
            inner[:, 0] *= 0.987
            inner[:, 2] = mid + (rim[:, 2] - mid) * 0.982
            color = V([126, 133, 137] if rock else [129, 137, 144]) + rng.uniform(
                -13, 13
            )
            face = V([[0, k + 1, k] for k in range(1, n - 1)])
            scene.add(inner, face, color)
            shell(scene, [inner, rim - UP * 0.005], color * 1.072)
            for k in range(n):
                edge = rim[[k, (k + 1) % n]]
                side = V(
                    [
                        edge[0] - 0.005 * UP,
                        edge[1] - 0.005 * UP,
                        edge[1] - 0.303 * UP,
                        edge[0] - 0.303 * UP,
                    ]
                )
                scene.add(side, V([[0, 1, 2], [0, 2, 3]]), color * 0.86)
    else:
        x, z = np.meshgrid(
            np.linspace(-1.32, 1.32, 79), np.linspace(-1.7, w.line.length + 1.8, 236)
        )
        x, z = x.ravel(), z.ravel()
        q = np.arange(len(x) - 79)
        q = q[q % 79 < 78]
        f = np.stack([q, q + 79, q + 1, q + 1, q + 79, q + 80], axis=1).reshape(-1, 3)
        tint = dict(sand=[176, 146, 104], mud=[98, 86, 77], stone=[125, 135, 139])[
            g.material
        ]
        rng = np.random.default_rng(37)
        col = np.ones((len(x), 3)) * tint
        col *= 1 + rng.normal(0.0, 0.048, (len(x), 1))
        if not w.sink:
            col *= np.where(
                (abs(x % 1.32 - 0.66) < 0.014) | (abs(z % 0.53 - 0.265) < 0.014),
                0.75,
                1.0,
            )[:, None]
        scene.add(np.column_stack([x, g(x, z), z]), f, col)
    if w.gate:
        at, axis, high = w.gate
        for s in (-1, 1):
            scene.box(
                at + X * s * 0.838 + UP * (high - 0.82),
                [0.129, 1.74, 0.104],
                color=(132, 100, 72),
            )
        scene.box(at + UP * (high + 0.061), [1.946, 0.122, 0.115], color=(160, 123, 83))
    if w.brace:
        shelf = w.brace[0]
        x, y, z = shelf
        base = g(x, z)
        # A faceted outcrop with one level handhold and ragged strata.
        contour = V(
            [
                [-0.146, -0.086],
                [-0.097, -0.145],
                [0.07, -0.147],
                [0.146, -0.074],
                [0.147, 0.089],
                [0.061, 0.152],
                [-0.092, 0.148],
                [-0.148, 0.081],
            ]
        )

        def layer(fall, width, shift):
            q = np.column_stack(
                (
                    contour[:, 0] * width,
                    np.full(len(contour), -fall),
                    contour[:, 1] * width,
                )
            )
            return shelf + q + X * shift

        cap = layer(0.0, 1.0, 0.0)
        scene.add(cap, V([[0, k + 1, k] for k in range(1, 7)]), [154, 151, 141])
        lower = cap
        rng = np.random.default_rng(502)
        for depth, width, shift in (
            (0.057, 1.22, -0.055),
            (0.184, 1.39, -0.092),
            (0.211, 1.27, -0.102),
            (0.392, 1.45, -0.124),
            (0.63, 1.82, -0.183),
            (y - base + 0.081, 2.0, -0.21),
        ):
            upper, lower = lower, layer(depth, width, shift)
            lower[:, 1] += rng.uniform(-0.024, 0.024, len(lower))
            for i in range(8):
                v = np.vstack((upper[i - 1], upper[i], lower[i], lower[i - 1]))
                scene.add(
                    v,
                    V([[0, 1, 2], [0, 2, 3]]),
                    V([121, 120, 117]) * rng.uniform(0.85, 1.13),
                )


def traces(scene, walker, f):
    # Draw impressions only at past contact locations.
    g = walker.ground
    for i, end in enumerate(walker.ends):
        if end > f:
            break
        for s in ((-1, 1) if i == 0 else (walker.moving[i - 1],)):
            foot = walker.states[i][s]
            t = np.arange(28) * 2 * pi / 28
            x = 0.039 * np.cos(t) * (1 + 0.18 * np.sin(t) - 0.25 * np.cos(t) ** 6)
            q = np.stack((x, np.zeros(28), 0.115 * np.sin(t)), axis=1) * walker.w.scale
            v = foot.aim + q @ foot.rotation.T
            v[:, 1] = g(v[:, 0], v[:, 2]) + 0.00055
            face = V([[0, k + 1, k] for k in range(1, len(q) - 1)])
            scene.add(v, face, [127, 97, 62] if g.material == "sand" else [57, 54, 55])


def follow(t):
    centers = []
    for f in range(t.count):
        q = []
        for a, d in zip(t.actors, t.offsets):
            i, k = a.index(d + f)
            q.append(a.steps[i][k][0])
        centers.append(np.mean(q, axis=0))
    kernel = np.hanning(35)
    return np.column_stack(
        [
            np.convolve(np.pad(c, 17, mode="edge"), kernel / kernel.sum(), "valid")
            for c in V(centers).T
        ]
    )


def picture(t, f, centers, size=(896, 504), scale=2, frames=None):
    scene = Scene()
    w = t.actors[0]
    landscape(scene, w)
    if w.sink:
        traces(scene, w, t.offsets[0] + f)
    if frames is None:
        frames = t.sample(f, True)
    for i, (a, frame) in enumerate(zip(t.actors, frames)):
        actor(scene, a, frame, i)
    return scene.draw(centers[f], 2.247, t.angle, t.pitch, size, False, scale)


def retarget(w):
    """Control: retain level-ground weight shifts and add per-foot vertical IK."""
    from rig import smooth

    baseline = Walk(
        Course("level"),
        [(0.0, 0.0), (0.0, w.line.length)],
        w.person,
        gate=w.gate,
        marks=w.marks,
        schedule=w.schedule,
    )
    for i, swing in enumerate(baseline.moving):
        for f, (root, pelvis, feet, contacts, yaw, u) in enumerate(baseline.steps[i]):
            rise = {}
            for s, j, arm in SIDES:
                a = w.states[i][s].aim[1]
                b = w.states[i + 1][s].aim[1]
                rise[s] = a + smooth(u) * (b - a)
                ankle, rot = feet[s]
                ankle = ankle.copy()
                ankle[1] += rise[s]
                feet[s] = (ankle, rot)
            root[1] = min(
                w.level(s, j, feet[s][0], root, pelvis, 10.0) for s, j, _ in SIDES
            )
    return baseline


def render(name, directory, scale=2):
    target = Path(directory)
    target.mkdir(exist_ok=True, parents=True)
    t = take(name)
    centers = follow(t)
    pair = name == "climb"
    if pair:
        control = retarget(t.actors[0])
    w, h = (592, 560) if pair else (960, 540)
    full = (w * 2, h) if pair else (w, h)
    number = CASES.index(name) + 1
    path = target / f"{number:02d}_{name}.mp4"
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{full[0]}x{h}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-map_metadata",
        "-1",
        "-an",
        "-vcodec",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "medium",
        "-crf",
        "16",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for f in range(t.count):
            pic = picture(t, f, centers, (w, h), scale)
            if pair:
                other = picture(t, f, centers, (w, h), scale, [control.sample(f, True)])
                sheet = Image.new("RGB", full)
                sheet.paste(other, (0, 0))
                sheet.paste(pic, (w, 0))
                pen = ImageDraw.Draw(sheet)
                pen.line([(w, 0), (w, h)], fill=(24, 29, 32), width=2)
                for letter, x in [("A", 21), ("B", w + 21)]:
                    pen.text(
                        (x, 15),
                        letter,
                        fill=(210, 217, 220),
                        font=ImageFont.load_default(size=23),
                    )
                pic = sheet
            pipe.stdin.write(pic.tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("encode failed")
    print(path.name, t.count, path.stat().st_size, flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--scale", type=int, choices=[1, 2, 3], default=2)
    args = parser.parse_args()
    for name in ((args.case,) if args.case else CASES):
        render(name, args.output, args.scale)
