"""Headless review stills and silent, three-second motion studies."""

import multiprocessing
import subprocess
import sys
from pathlib import Path

from PIL import Image

from audit import Checks
from forge import soft
from parade import CAST, FRAMES, MOVES, NAMES
from stage import court, dice_table, draw, place, ridge, still


def sample(root, i):
    parts, m = place(i)
    result = Image.new("RGB", (1620, 896), "#322f28")
    for j, angle in enumerate((0, 90, 180)):
        camera_span = 2.48 if not m.w.guard else 2.15
        image = draw(
            parts,
            angle,
            at=(0, 1.147 if not m.w.guard else 0.996, 0.16),
            span=camera_span,
            width=540,
            height=896,
            tilt=0.045,
            quality=1,
        )
        result.paste(image, (j * 540, 0))
    result.save(root / f"person-{i + 1:02d}.jpg", quality=93, subsampling=0)
    if i == 0:
        p = draw(
            parts,
            12,
            at=(0, 1.249, 0.191),
            span=0.147,
            width=1200,
            height=812,
            tilt=0.04,
            quality=1,
        )
        p.save(root / "mail.jpg", quality=95, subsampling=0)
    print("PLATE", i, flush=True)


def frame(idx, f, quality, tests):
    who, move = CAST[idx], MOVES[idx]
    body, m = place(who, move, f)
    t = m.t
    if move == "march":
        items = body
        for h, (offset, j) in enumerate([(-1.11, 4), (1.08, 7)]):
            group, _ = place(j, move, f, 0.026 * h, offset, 0)
            hits = tests[h].step(group)
            if hits:
                raise ValueError((j, f, hits))
            items = items + group
        q = {
            "at": (0, 1.147, m.scale * m.z + 0.09),
            "span": 2.695,
            "angle": -55 - 6 * t,
            "tilt": 0.10,
        }
        items += ridge(True)
    elif move == "torch":
        q = {
            "at": (0, 1.117 + 0.063 * t, 0.025),
            "span": 2.665,
            "angle": -17 + 17 * t,
            "tilt": 0.097,
        }
        items = body + court()
    elif move == "dice":
        q = {
            "at": (0, 0.849 - 0.191 * soft(0.35, 0.94, t), 0.012 + 0.258 * soft(0.29, 0.91, t)),
            "span": 1.81 - 0.91 * soft(0.29, 0.91, t),
            "angle": -28 + 9 * t,
            "tilt": 0.37 + 0.29 * t,
        }
        items = body + dice_table(m) + ridge(True)
    elif move == "kneel":
        q = {
            "at": (0, 0.989 - 0.252 * m.kneel, -0.079),
            "span": 2.31 - 0.572 * m.kneel,
            "angle": 34 + 16 * t,
            "tilt": 0.098,
        }
        items = body + ridge(True)
    elif move == "lean":
        q = {"at": (0, 1.16, 0.08), "span": 2.57, "angle": -41 + 23 * t, "tilt": 0.058}
        items = body + ridge(True)
    else:
        q = {
            "at": (0, 1.12 + 0.24 * t, 0.056),
            "span": 2.55 - 1.11 * t,
            "angle": 7 + 17 * t,
            "tilt": 0.082,
        }
        items = body + ridge()
    return draw(items, **q, quality=quality, width=960, height=540, mode=2 if idx == 4 else 1)


def film(root, i):
    tests = [Checks(), Checks()]
    path = root / (MOVES[i] + ".mp4")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "960x540",
        "-framerate",
        "24",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "1",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for f in range(FRAMES):
            img = frame(i, f, 2, tests)
            p.stdin.write(img.tobytes())
            if f % 18 == 0:
                print("FRAME", MOVES[i], f, flush=True)
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg failed")
    print("VIDEO", MOVES[i], path.stat().st_size, flush=True)


def main():
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    kind = sys.argv[2]
    if kind == "sets":
        for k in ["ridge", "night"]:
            still(root, k)
        return
    if kind not in ("films", "people"):
        raise ValueError(kind)
    keys = list(map(int, sys.argv[3:])) or range(6 if kind == "films" else len(NAMES))
    with multiprocessing.Pool(3) as pool:
        pool.starmap(film if kind == "films" else sample, [(root, i) for i in keys], chunksize=1)


if __name__ == "__main__":
    main()
