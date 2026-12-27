"""Six 4-second, high-frame-rate examples and per-frame checks."""

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from birds import bird
from mesh import norm
from render import draw
from scenes import SCENES, scene

OUTPUT = Path("out")


def bounds(v, look, offset, width):
    d = norm(-np.array(offset))
    right = norm(np.cross(d, [0, 0, 1]))
    up = np.cross(right, d)
    p = v[:, :3] - np.array(look) - offset
    screen = (
        np.stack([p @ right, p @ up * 16 / 9], axis=1)
        * (2 * np.linalg.norm(offset) / width)
        / (p @ d)[:, None]
    )
    return float(np.max(abs(screen)))


def movie(label, w=768, fps=48):
    OUTPUT.mkdir(exist_ok=True)
    h = w * 9 // 16
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-threads",
        "2",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(OUTPUT / (label + ".mp4")),
    ]
    count = 4 * fps
    group = label in ("swallow", "sparrow")
    n = len(bird()[0])
    samples = 3 if group else 4
    elapsed = []
    limits = []
    touching = 0
    frames = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        for j in range(count):
            moment = time.perf_counter()
            args = scene(label, j / fps)
            image = draw(*args, w=w, h=h, samples=samples, q=0 if group else 1)
            elapsed.append(time.perf_counter() - moment)
            v = args[0] if group else args[0][:n]
            limits.append(bounds(v, *args[2:]))
            if label in ("below", "side"):
                touching += int((v[:, 2] < 1.70).sum())
            if label == "perch":
                touching += int(
                    ((v[:, 2] < 0) & (np.linalg.norm(v[:, :2], axis=1) < 0.0401)).sum()
                )
            if j in (19, 30, 67, 108, 139):
                frames.append(image.resize((320, 180)))
            writer.stdin.write(image.tobytes())
        writer.stdin.close()
        assert not writer.wait()
    from PIL import Image

    sheet = Image.new("RGB", (320, len(frames) * 180))
    for j, a in enumerate(frames):
        sheet.paste(a, (0, j * 180))
    sheet.save(OUTPUT / (label + ".jpg"), quality=95)
    report = {
        "label": label,
        "frames": count,
        "fps": fps,
        "size": [w, h],
        "samples": samples,
        "max_s": max(elapsed),
        "mean_s": float(np.mean(elapsed)),
        "touching": touching,
        "max_screen_ratio": max(limits),
    }
    print(report, flush=True)
    (OUTPUT / (label + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    assert not touching
    assert max(limits) < 1
    if group:
        assert max(elapsed) <= 2.0


if __name__ == "__main__":
    for label in sys.argv[1:] or SCENES:
        movie(label)
