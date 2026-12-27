"""Standalone command line, including deterministic still and movie export."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import argparse, json, subprocess
from pathlib import Path
from render import Engine, Animal, join, transform, np, V, pose
from figures import person
from birds import birds, Bird
import grazers
from rig import bones, bird_rig

FPS = 24


def movie(path, fps, width, height, images, crf=18):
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
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        str(crf),
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in images:
            assert frame.size == (width, height)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg failed")


def herd(seed, lod=0.16):
    rng = np.random.default_rng(seed)
    members = []
    for row in range(5):
        for i in range(4):
            x = -1.51 - row * 1.45 - [0.66, 0, 0.88, 0.29][i] + rng.uniform(-0.154, 0.154)
            y = (i - 1.5) * (0.674 + 0.051 * row) + rng.uniform(-0.083, 0.083)
            lamb = (row, i) in [(3, 0), (2, 1), (1, 3), (1, 1)]
            obj = Animal(
                age=0.46 if lamb else 4,
                weight=rng.uniform(16, 23) if lamb else rng.uniform(41, 67),
                seed=seed + row * 4 + i,
                wool=rng.uniform(0.41, 0.97),
                dirty=rng.uniform(0.12, 0.79),
                lod=lod,
            )
            members.append((obj, V([x, y, 0]), rng.random()))
    return members


def herd_frame(members, t, speed):
    chunks = [person(t, 0.63, speed=speed)]
    for obj, pos, offset in members:
        v, f, r = obj.evaluate(t, "walk", speed, offset=offset)
        v[:, :3] += pos
        chunks.append((v, f))
    return join(chunks)


def herd_view(engine, members, t, speed, w, h, mask=0, light=0):
    v, f = herd_frame(members, t, speed)
    target = V([speed * t - 3.98, 0, 0.591])
    return engine.draw(
        v, f, target + [4.361, -10.59, 4.227], target, 10.63, -0.735, w, h, 4, 1, mask, light
    )


def options():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["sheep", "donkey", "lion", *grazers.defaults, *birds])
    p.add_argument("out", type=Path)
    p.add_argument("--age", type=float, default=3.0)
    p.add_argument("--weight", type=float)
    p.add_argument("--ram", action="store_true")
    p.add_argument("--light", choices=["day", "sunset", "lamp"], default="day")
    p.add_argument("--female", action="store_true")
    p.add_argument("--wool", type=float, default=0.7)
    p.add_argument("--dirty", type=float, default=0.4)
    p.add_argument("--seed", type=int, default=5)
    p.add_argument("--speed", type=float)
    p.add_argument("--seconds", type=float, default=4.0)
    p.add_argument("--load", choices=["none", "rider", "pack"], default="none")
    p.add_argument(
        "--gait",
        choices="walk stop lie rise graze turn sit low roar headup idle".split(),
        default="walk",
    )
    p.add_argument("--herd", action="store_true")
    p.add_argument("--silhouette", action="store_true")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--lod", type=float)
    p.add_argument("--only", choices=["stills", "movie", "rig", "all"], default="all")
    a = p.parse_intermixed_args()
    if a.kind in (*grazers.defaults, *birds) and a.gait not in ("walk", "idle", "turn"):
        p.error("choose walk, idle or turn")
    if a.ram and (a.kind != "sheep" or a.age < 1):
        p.error("adult sheep only")
    if (
        a.kind != "lion"
        and a.gait in ("roar", "sit", "low", "headup")
        or a.kind == "lion"
        and a.gait == "graze"
    ):
        p.error("gait is not defined for this species")
    if a.herd and (a.kind != "sheep" or a.gait != "walk" or a.only in ("rig", "stills")):
        p.error("herd requires walking sheep and video output")
    if a.load != "none" and (a.kind != "donkey" or a.gait not in ("idle", "walk", "stop")):
        p.error("pack or rider requires donkey with idle, walk or stop")
    if (
        a.width < 160
        or a.width % 32
        or a.samples < 1
        or a.seconds < 1 / FPS
        or a.age <= 0
        or a.seed < 0
        or a.lod is not None
        and not 0.1 <= a.lod <= 2
    ):
        p.error("check width (multiple of 32), samples, lod, seed, seconds or age")
    if not (0 <= a.dirty <= 1 and 0 <= a.wool <= 1):
        p.error("dirty and wool must be in [0,1]")
    lamb = a.kind == "sheep" and a.age < 1
    if a.kind in grazers.defaults:
        if a.weight is None:
            a.weight = grazers.defaults[a.kind][1]
        if a.speed is None:
            a.speed = grazers.defaults[a.kind][2]
    if a.kind in birds:
        if a.weight is None:
            a.weight = 1.0
        if a.speed is None:
            a.speed = birds[a.kind][1]
    if a.weight is None:
        a.weight = dict(sheep=19 if lamb else 55, donkey=185, lion=125 if a.female else 184)[a.kind]
    if a.speed is None:
        a.speed = dict(sheep=0.86 if lamb else 0.9, donkey=1.22, lion=1.14)[a.kind]
    if a.weight <= 0 or a.speed <= 0:
        p.error("positive weight and speed required")
    return a


def main(a):
    a.out.mkdir(exist_ok=True, parents=True)
    w, h = a.width, a.width * 9 // 16
    ticks = np.arange(round(a.seconds * FPS)) / FPS
    opts = (a.gait, a.speed, a.seconds)
    mask = int(a.silhouette)
    light = ["day", "sunset", "lamp"].index(a.light)
    engine = Engine() if a.only != "rig" else None
    if a.herd:
        flock = herd(a.seed, a.lod or 0.16)
        movie(
            a.out / "herd.mp4",
            FPS,
            w,
            h,
            (herd_view(engine, flock, t, a.speed, w, h, mask, light) for t in ticks),
        )
        return

    def make(lod):
        if a.kind in birds:
            return Bird(a.kind, a.seed)
        return Animal(a.kind, a.age, a.weight, a.wool, a.dirty, a.seed, lod, a.female, a.load, a.ram)

    if a.only in ("all", "stills"):
        obj = make(a.lod or 1.0)
        for view in ("side", "front", "angle", "face"):
            engine.animal(
                obj,
                0.57 * a.seconds if a.gait != "walk" else 0.241,
                view,
                *opts,
                w=1280,
                h=800,
                samples=7,
                quality=2,
                mask=mask,
                light=light,
            ).save(a.out / (view + ".jpg"), quality=94, subsampling=0)
    if a.only in ("all", "rig", "movie"):
        obj = make(a.lod or (0.57 if a.kind == "sheep" else 0.78))
        if a.only != "movie":
            with (a.out / "rig.json").open("w") as fp:
                if a.kind in birds:
                    frames = [bird_rig(obj, obj.evaluate(t, *opts)[2], t) for t in ticks]
                else:
                    frames = [bones(obj, pose(obj.s, t, *opts), t) for t in ticks]
                json.dump(
                    dict(units="m", fps=FPS, height=obj.s.height, frames=frames),
                    fp,
                    separators=(",", ":"),
                )
        if a.only != "rig":
            view = "side" if mask else "track"
            frames = (
                engine.animal(obj, t, view, *opts, w=w, h=h, samples=a.samples, mask=mask, light=light)
                for t in ticks
            )
            movie(
                a.out / (("profile" if mask else a.gait) + ".mp4"), FPS, w, h, frames, 16 if mask else 18
            )


if __name__ == "__main__":
    main(options())
