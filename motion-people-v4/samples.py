"""Reproduce silent clay and dressed movies, timing sheets and blind A/B cards."""

from pathlib import Path
from argparse import ArgumentParser
import random
import sys
import subprocess
from PIL import Image, ImageDraw

# Each entry fixes the camera, profile and duration before permutation.
CLIPS = [
    ("walk", "man", 1.32),
    ("run", "man", 1.34),
    ("run", "6", 1.28),
    ("run", "woman", 1.11),
    ("gate", "12", 1.85),
    ("jar", "man", 0.88),
    ("lead", "woman", 0.71),
    ("lead", "80", 0.56),
    ("wait0", "man", 0.53),
    ("sit", "80", 1.39),
    ("rise", "woman", 1.48),
    ("knead", "woman", 0.62),
    ("wrap", "man", 0.92),
    ("lift", "woman", 1.21),
    ("assist", "man", -0.42),
    ("hug", "man", 1.26),
    ("shoulder", "man", 1.34),
    ("wait1", "woman", 0.6),
    ("wait2", "man", 0.38),
    ("wait3", "12", 0.71),
    ("wait4", "80", -0.56),
    ("wait5", "6", 0.16),
    ("v0.3", "man", 1.4),
    ("v1.4", "man", 1.4),
    ("jar_rest", "woman", 0.78),
    ("bend", "man", 1.9),
    ("up", "12", 1.56),
    ("down", "12", 1.56),
    ("ascent", "man", 1.61),
    ("descent", "man", 1.61),
]
N = 17
BG = (27, 33, 37)
SIZE = (480, 544)


def create(act, role, old):
    from partners import Take, Profile

    if old:
        p = {
            "man": Profile(25, "man", 1.70),
            "woman": Profile(28, "woman"),
            "6": Profile(6),
            "12": Profile(12),
            "80": Profile(80),
        }[role]
        peer = (
            Profile(6)
            if act in ("lead", "lift")
            else Profile(80) if act == "assist" else None
        )
        return Take("wait" if act.startswith("wait") else act, 3, p, second=peer)
    from matrix import take_case

    return take_case(act, role, 3)


def cache(root, old, start, stop):
    from pose import pose
    from studio import view

    for k, (act, role, camera) in enumerate(CLIPS[:N] if old else CLIPS):
        if not start <= k < stop:
            continue
        folder = root / ("old" if old else "new") / str(k)
        folder.mkdir(parents=True, exist_ok=True)
        take = create(act, role, old)
        print(k, act, role, flush=True)
        for j in range(0, 72, 2 if old else 1):
            fs = tuple(pose(s, s.clips[0], j) for s in take.tracks)
            if len(fs) == 2:
                take.connect(fs)
            cloth = view(take, fs, True, camera, SIZE, scale=2)
            cloth.save(folder / f"c{j}.png", compress_level=1)
            if not old:
                view(take, fs, False, camera, SIZE, scale=2).save(
                    folder / f"g{j}.png", compress_level=1
                )


def reels(root, out, crf):
    for prefix, name in (("c", "cloth"), ("g", "clay")):
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "480x544",
            "-framerate",
            "24",
            "-i",
            "-",
            "-an",
            "-map_metadata",
            "-1",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "medium",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out / (name + ".mp4")),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for k in range(len(CLIPS)):
                for j in range(72):
                    with Image.open(root / "new" / str(k) / f"{prefix}{j}.png") as im:
                        im = im.convert("RGB")
                        ImageDraw.Draw(im).text(
                            (14, 14), f"{k+1:02d}   {j:02d}", fill=(234, 211, 174)
                        )
                        proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Encoder failed")
    (out / "clips.csv").write_text(
        "clip,start_s,action,profile\n"
        + "".join(f"{k+1:02d},{3*k},{a},{p}\n" for k, (a, p, _) in enumerate(CLIPS)),
        encoding="utf8",
    )


def blind(root, out, seed=31907):
    rng = random.Random(seed)
    order = list(range(N))
    rng.shuffle(order)
    key = ["card,v3,clip"]
    ball = ["card,A_B_equal,reason"]
    target = out / "cards"
    target.mkdir()
    for i, k in enumerate(order):
        layers = ["old", "new"]
        rng.shuffle(layers)
        key.append(f"{i+1:02d},{'AB'[layers.index('new')]},{k+1:02d}")
        ball.append(f"{i+1:02d},,")
        sheet = Image.new("RGB", (6 * 320, 6 * 196), BG)
        draw = ImageDraw.Draw(sheet)
        for j in range(36):
            x, y = j % 6 * 320, j // 6 * 196
            draw.text(
                (x + 2, y),
                f"{j:02d}",
                fill=(233, 218, 175),
            )
            for m, layer in enumerate(layers):
                draw.text((x + 73 + 156 * m, y), "AB"[m], fill=(233, 218, 175))
                with Image.open(root / layer / str(k) / f"c{j*2}.png") as im:
                    sheet.paste(
                        im.resize((154, 174), Image.Resampling.BOX),
                        (x + 156 * m, y + 15),
                    )
        sheet.save(target / f"{i+1:02d}.jpg", quality=90, subsampling=0)
    for name in ["judge-1", "judge-2"]:
        (out / (name + ".csv")).write_text("\n".join(ball) + "\n", encoding="utf8")
    (out / "key.csv").write_text("\n".join(key) + "\n", encoding="utf8")


if __name__ == "__main__":
    ap = ArgumentParser()
    ap.add_argument("mode", choices=["old", "new", "pack"])
    ap.add_argument("cache", type=Path)
    ap.add_argument("--reference", type=Path)
    ap.add_argument("--output", type=Path, default=Path("preview"))
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--stop", type=int, default=len(CLIPS))
    ap.add_argument("--crf", type=int, default=21)
    options = ap.parse_args()
    if options.mode == "pack":
        options.output.mkdir(parents=True)
        blind(options.cache, options.output)
        reels(options.cache, options.output, options.crf)
    else:
        if options.mode == "old":
            if (
                options.reference is None
                or not (options.reference / "pose.py").is_file()
            ):
                ap.error("Specify the built v2 directory")
            sys.path.insert(0, str(options.reference.resolve()))
        cache(options.cache, options.mode == "old", options.first, options.stop)
