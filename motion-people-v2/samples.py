"""Rebuild silent previews and the masked comparison from local sources."""

import argparse
from pathlib import Path
from math import pi
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from partners import Take, Profile
from studio import view, doll, Scene, V, UP
from score import FPS
from pose import pose

LABELS = "ABCDEFGHI"
BLIND = [
    ("walk", 78, "woman"),
    ("walk", 8, "adult"),
    ("walk", 27, "woman"),
    ("walk", 4, "adult"),
    ("walk", 25, "man"),
    ("walk", 80, "man"),
    ("walk", 32, "mother"),
    ("walk", 76, "woman"),
    ("walk", 12, "adult"),
]
SHOTS = {
    "L": [
        ("handshake", 3),
        ("shoulder", 3),
        ("hug", 3),
        ("water", 3),
        ("run", 3),
        ("gate", 3),
        ("kneel", 3),
    ],
    "M": [("jar", 5)],
    "N": [("lead", 4), ("lift", 4)],
    "O": [("knead", 4), ("wrap", 4)],
    "P": [("assist", 4), ("cane", 4)],
}
SIZE = (608, 672)
PANEL = (464, 592)


def boards():
    frames = [
        Profile(4),
        Profile(8),
        Profile(12),
        Profile(27, "woman"),
        Profile(32, "mother"),
        Profile(78, "woman"),
        Profile(80, "man"),
    ]
    poses = []
    for x in frames:
        take = Take("wait", 8, x)
        f = pose(take.a, take.a.clips[0], 2)
        poses.append((take.w, f))
    sheet = Image.new("RGB", (1820, 1254), (30, 36, 43))
    for j, a in enumerate((0, 1.405)):
        for i, (w, f) in enumerate(poses):
            scene = Scene()
            doll(scene, w, f)
            pic = scene.draw(
                UP * 0.884, 1.99, angle=a, pitch=0.029, size=(260, 576), scale=2
            )
            sheet.paste(pic, (260 * i, 627 * j))
            ImageDraw.Draw(sheet).text(
                (260 * i + 130, 627 * j + 602),
                f"{"CHILD" if w.age<18 else w.profile.shape.upper()}    {w.age}    {w.height:.2f} m",
                font=ImageFont.load_default(size=18),
                anchor="mm",
                fill=(237, 233, 214),
            )
    return sheet


def still(take, fs, name):
    f = fs[0]
    from studio import compose

    s = compose(take.a, f)
    angle = {"walk": 1.16, "sit": -1.06, "rise": -1.06, "write": -0.761}.get(name, 0.32)
    return s.draw(
        f.origin + UP * 0.852, 2.036, angle, 0.211 if name == "write" else 0.114, PANEL
    )


def compare(key, base, name, secs):
    first = key == "K"
    take = Take(name, secs, speed=1.2 if name == "walk" else None)
    script = """import sys
from studio import compose
from rig import Body,UP
from score import Score
s=Score(Body(1.70,25),[(sys.argv[1],int(sys.argv[2]))])
for f in s:
    angle={'walk':1.16,'sit':-1.06,'rise':-1.06,'write':-.761}.get(f.name,.32)
    image=compose(s,f).draw(f.origin+UP*.852,2.036,angle,.211 if f.name=='write' else .114,(464,592))
    sys.stdout.buffer.write(image.tobytes())
"""
    with subprocess.Popen(
        [sys.executable, "-c", script, name, str(secs)],
        cwd=base,
        env={
            **os.environ,
            "PYTHONPATH": str(base.resolve()),
            "GNM_DIR": str(Path(os.getenv("GNM_DIR", "assets/gnm")).resolve()),
        },
        stdout=subprocess.PIPE,
    ) as process:
        for fs in take:
            prev = Image.frombytes(
                "RGB", PANEL, process.stdout.read(3 * PANEL[0] * PANEL[1])
            )
            now = still(take, fs, name)
            page = Image.new("RGB", (PANEL[0] * 2 + 4, PANEL[1]), (52, 60, 71))
            for i, pic in enumerate([now, prev] if first else [prev, now]):
                page.paste(pic, (i * (PANEL[0] + 4), 0))
                ImageDraw.Draw(page).text(
                    (i * (PANEL[0] + 4) + 24, 20),
                    "AB"[i],
                    fill=(221, 225, 220),
                    font=ImageFont.load_default(size=23),
                )
            yield page
        if process.wait():
            raise RuntimeError("Baseline renderer failed")


def sequence(key, base):
    if key in LABELS:
        name, age, profile = BLIND[LABELS.index(key)]
        take = Take(name, 3, Profile(age, profile))
        for fs in take:
            scene = Scene()
            doll(scene, take.w, fs[0])
            yield scene.draw(fs[0].origin + UP * 0.843, 2.015, 1.115, 0.087, SIZE)
    elif key in ("J", "K"):
        jobs = (
            [("walk", 7)]
            if key == "J"
            else [("wait", 8), ("sit", 3), ("rise", 3), ("talk", 10), ("write", 14)]
        )
        for name, duration in jobs:
            yield from compare(key, base, name, duration)
    else:
        for name, duration in SHOTS[key]:
            take = Take(name, duration)
            for fs in take:
                yield view(take, fs, key != "L", size=SIZE)


def movie(folder, key, base):
    dest = folder / ("gray" if key <= "L" else "dressed")
    dest.mkdir(exist_ok=True, parents=True)
    frames = sequence(key, base)
    first = next(frames)
    w, h = first.size
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "1",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest / (key + ".mp4")),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        proc.stdin.write(first.tobytes())
        for frame in frames:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")


def card(folder):
    folder.mkdir(exist_ok=True, parents=True)
    boards().save(folder / "profiles.jpg", quality=95)
    (folder / "test.txt").write_text(
        "A〜I を一人ずつ見て「子・大人・高齢」の一つを記録してください。J と K はどちらの動きが自然かを左右の記号で書いてください。先に全回答を記録し、その後で別の答えを開いてください。\n",
        encoding="utf8",
    )
    (folder / "answers.txt").write_text(
        "A 高齢 / B 子 / C 大人 / D 子 / E 大人 / F 高齢 / G 大人 / H 高齢 / I 子\nJ は B が今回の歩行、K は A が今回の待機、着座、立ち上がり、話す姿、筆記。もう一方は v1。同じ体格と視点で再生。L は二人の接触、走り、振り返り、ひざ立ち。M〜P は衣装付き。\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--base", type=Path, default=Path("work/baseline"))
    p.add_argument("--keys", default="*ABCDEFGHIJKLMNOP")
    args = p.parse_args()
    for key in args.keys:
        if key == "*":
            card(args.folder)
        else:
            movie(args.folder, key, args.base)
