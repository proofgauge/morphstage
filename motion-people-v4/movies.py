"""Regenerate the matched-duration anonymous comparison. No image inputs."""

import argparse
import hashlib
import sys
from multiprocessing import Pool
from pathlib import Path
from subprocess import PIPE, Popen, run

CASES = "wait0 wait1 wait2 wait3 wait4 wait5 run lift hug shoulder assist slope stairs".split()
LABELS = "手を合わせる 帯に手 腕組み 手首を支える つえ 子ども 走行 抱き上げ 抱擁 肩に触れる 介助歩行 坂 階段".split()
SIZE = (448, 512)
DURATION = 6


def filename(name, gray, old):
    return hashlib.sha256(f"24FPS-{name}-{int(gray)}-{int(old)}".encode()).hexdigest()[:12] + ".mp4"


def encode(task):
    name, out, old, scale = task
    from human import Profile
    from partners import Take
    from wardrobe import picture

    if old:
        profile = {
            "wait3": Profile(28, "woman"),
            "wait4": Profile(80, "man"),
            "wait5": Profile(8, "man"),
            "lift": Profile(31, "mother"),
        }.get(name, Profile(25, "man", 1.70))
        if name.startswith("wait"):
            take = Take("wait", DURATION, profile, wait=int(name[-1]))
        elif name == "stairs":
            take = Take("walk", DURATION, profile, path=[(0, 0), (0, 3.4)], stair=0.15)
        elif name == "slope":
            take = Take("walk", DURATION, profile, path=[(0, 0), (0, 5.17)], slope=10)
        elif name == "shoulder":
            take = Take(name, DURATION, Profile(25, "man", 1.6), Profile(32, "man", 1.8))
        else:
            take = Take(name, DURATION, profile)
    else:
        from perform import Capture

        take = Capture(name, DURATION, 1.6, 1.8) if name == "shoulder" else Capture(name, DURATION)
    args = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "%dx%d" % SIZE,
        "-framerate",
        "24",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "1",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-movflags",
        "+faststart",
        "-an",
    ]
    paths = [out / filename(name, g, old) for g in [True, False]]
    pipes = [Popen(args + [str(p)], stdin=PIPE) for p in paths]
    try:
        for fs in take:
            for proc, gray in zip(pipes, [True, False]):
                im = picture(take, fs, name, gray=gray, old=old, size=SIZE, scale=scale)
                proc.stdin.write(im.tobytes())
    finally:
        for q in pipes:
            q.stdin.close()
        for q in pipes:
            if q.wait():
                raise RuntimeError("Encoding failed")
    for path in paths:
        result = run(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-select_streams",
                "v",
                "-show_entries",
                "stream=nb_read_frames,r_frame_rate",
                "-of",
                "csv=p=0",
                path,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if set(result.stdout.strip().split(",")) != {"24/1", str(24 * DURATION)}:
            raise ValueError(path)
    return name, old, sum(p.stat().st_size for p in paths)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--baseline", type=Path)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--only", nargs="+", choices=CASES)
    a = ap.parse_args()
    if a.baseline:
        if not (a.baseline / "pose.py").is_file():
            raise ValueError("Expected motion-people-v3 source")
        sys.path.insert(0, str(a.baseline.resolve()))
    a.dir.mkdir(parents=True, exist_ok=True)
    tasks = [(key, a.dir, bool(a.baseline), a.scale) for key in (a.only or CASES)]
    with Pool(a.jobs) as pool:
        for result in pool.imap_unordered(encode, tasks):
            print(*result, flush=True)
