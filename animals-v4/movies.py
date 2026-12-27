"""Two silent reels, sharing every animal, frame index and camera."""

from pathlib import Path
from contextlib import ExitStack
import subprocess, sys
import numpy as np
from field import *
from render import Engine


def tuftbed():
    rng = np.random.default_rng(717)
    vertices = []
    faces = []
    for patch in range(112):
        x, y = rng.uniform([-3, -4], [8, 4.5])
        if patch == 0:
            x, y = 2.735, 1.676
        for j in range(42 if patch == 0 else 13):
            center = V([x, y, 0]) + rng.normal(size=3) * [0.051, 0.064, 0]
            length = rng.uniform(0.029, 0.092)
            a = rng.uniform(0, 2 * pi)
            direction = V([cos(a), sin(a), 0])
            row = V([-sin(a), cos(a), 0]) * 0.0039
            top = center + direction * 0.61 * length + [0, 0, length]
            i = len(vertices)
            faces.append([i, i + 1, i + 2])
            for p in (center - row, center + row, top):
                vertices.append([*p, 0, -0.6, 0.8, 0.183, 0.148, 0.043, 0, *p])
    return np.array(vertices, "f"), np.array(faces, "i")


def draw(
    engine,
    label,
    t,
    close="side",
    light=0,
    gray=False,
    width=864,
    samples=3,
    quality=1,
    mesh=None,
):
    v, f = (
        mesh
        if mesh is not None
        else (pasture(t) if label == "pasture" else walking(label, t))
    )
    eye, target, span, h = pose_view(label, t, close)
    if gray:
        v = v.copy()
        v[:, 6:9] = [0.46, 0.451, 0.43]
        v[:, 9] = 0.01
    return engine.draw(
        v,
        f,
        eye,
        target,
        span,
        h,
        w=width,
        h=width * 9 // 16,
        samples=samples,
        quality=quality,
        light=light,
    )


def stream(folder, key, width):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-s",
            f"{width}x{width*9//16}",
            "-pix_fmt",
            "rgb24",
            "-r",
            "24",
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-threads",
            "2",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            "-n",
            str(folder / (key + ".mp4")),
        ],
        stdin=subprocess.PIPE,
    )


def render(folder):
    folder.mkdir(exist_ok=True)
    width = 864
    engine = Engine()
    tufts = tuftbed()
    with ExitStack() as stack:
        files = [
            stack.enter_context(stream(folder, key, width))
            for key in ["clay", "dressed"]
        ]
        # Four full strides, including close and environmental views of the
        # same positions pose-for-pose. All times exist in the measurement log.
        for name, view, light, start, stop in [
            ("sheep", "side", 0, 0, 96),
            ("sheep", "feet", 1, 0, 48),
            ("sheep", "hind", 0, 48, 96),
            ("sheep", "wool", 0, 0, 36),
            ("sheep", "wool", 1, 36, 72),
            ("sheep", "wool", 2, 48, 96),
            ("donkey", "side", 0, 0, 96),
            ("pack", "side", 0, 0, 96),
            ("pack", "bundle", 0, 24, 72),
            ("pasture", "side", 0, 0, 96),
        ]:
            for i in range(start, stop):
                t = i / FPS
                mesh = (
                    join([pasture(t), tufts]) if name == "pasture" else walking(name, t)
                )
                for j, pipe in enumerate(files):
                    shot = draw(
                        engine,
                        name,
                        t,
                        view,
                        light,
                        gray=not j,
                        width=width,
                        samples=2 if j == 0 else 3,
                        mesh=mesh,
                    )
                    pipe.stdin.write(shot.tobytes())
            print(name, view, light, stop, flush=True)
        for stream_out in files:
            stream_out.stdin.close()
            assert stream_out.wait() == 0


if __name__ == "__main__":
    render(Path(sys.argv[1]))
