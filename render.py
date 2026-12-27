"""Rebuild close-ups, matched controls, and three silent 4 s clips locally."""

import argparse
import subprocess
from pathlib import Path

from PIL import Image

from anatomy import Hand
from sequence import FPS, Sequence
from studio import picture
from verify import PROFILES, STUDIES

CLIPS = ("write", "lamp", "cloth")
KEYS = {
    "write": 35,
    "lamp": 70,
    "cloth": 80,
    "page": 60,
    "scroll": 52,
    "cane": 41,
    "bread": 43,
    "warm": 41,
    "pray": 58,
    "relax": 78,
}


def movie(seq, path):
    size = (896, 624)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-map_metadata",
        "-1",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as stream:
        for i in range(seq.frames):
            im = picture(seq, seq.pose(i), size, 12)
            stream.stdin.write(im.tobytes())
            if i % 24 == 0:
                print(path.name, i, flush=True)
        stream.stdin.close()
        if stream.wait() != 0:
            raise RuntimeError("Encoder failed")


def still(s, i, camera=None, size=(1080, 756)):
    # Four independent primary samples per pixel, box integration.
    return picture(s, s.pose(i), (2 * size[0], 2 * size[1]), 16, camera).reduce(2)


def save(im, path):
    with open(path, "xb") as fp:
        im.save(fp, format="JPEG", quality=95, subsampling=0)


def pair(left, right):
    w, h = left.size
    out = Image.new("RGB", (2 * w + 4, h), (24, 24, 25))
    out.paste(left)
    out.paste(right, (w + 4, 0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument(
        "--set", choices=["movies", "ages", "grips", "compare", "all"], default="all"
    )
    ap.add_argument("--pose", choices=list(STUDIES))
    args = ap.parse_args()
    root = args.folder
    root.mkdir(exist_ok=True, parents=True)
    groups = ["movies", "grips", "ages", "compare"] if args.set == "all" else [args.set]

    def selected(name):
        return not args.pose or name == args.pose

    if "movies" in groups:
        for name in CLIPS:
            if selected(name):
                movie(
                    Sequence(Hand(*PROFILES[STUDIES[name]]), name),
                    root / (name + ".mp4"),
                )
    if "grips" in groups:
        for name, i in STUDIES.items():
            if not selected(name):
                continue
            seq = Sequence(Hand(*PROFILES[i]), name)
            print(name, flush=True)
            save(still(seq, KEYS[name]), root / (name + ".jpg"))
    if "ages" in groups:
        for profile in PROFILES[:3]:
            seq = Sequence(Hand(*profile), "study")
            print("age", profile[0], flush=True)
            for side, z in [("back", -1), ("palm", 1)]:
                cam = ([0, 76, 7], [0.082, 0.16, z], [0, 1, 0], 254)
                save(still(seq, 0, cam, (696, 944)), root / f"{profile[0]}-{side}.jpg")
    if "compare" in groups:
        for name in ("cane", "write", "study"):
            if not selected(name):
                continue
            print("compare", name, flush=True)
            profile = PROFILES[2]
            s = Sequence(Hand(*profile), name)
            ref = Sequence(Hand(*profile, plain=True), name)
            ref.rest = s.rest.copy()
            i = KEYS.get(name, 0)
            size = (720, 916) if name == "study" else (838, 634)
            save(
                pair(still(ref, i, size=size), still(s, i, size=size)),
                root / ("compare-" + name + ".jpg"),
            )


if __name__ == "__main__":
    main()
