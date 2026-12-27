"""Static interchange, inspections and H.264 review clips. No model data embedded."""

from pathlib import Path
import random
import subprocess
import sys
import numpy as np
from PIL import Image
from kit import make, attach, LEVELS, arms_rack, shield
from mesh import V, X, Y, Z, rz
from guard import soldier, FPS, DURATION
from yard import CONFIG, court, scene, camera
from view import pack, draw
from export import GLB


def view(angle=-0.29, h=1.19, distance=5.46, aim=(0, -0.06), pitch=0.055):
    focus = V([*aim, h])
    return focus + distance * (rz(angle) @ V([0, -1, pitch])), focus, 50.0, 0


def units():
    for rank in LEVELS:
        yield rank, soldier(rank)
    yield "bow", arms_rack()
    yield "oval", shield()


def static(root):
    root.mkdir(exist_ok=True)
    for name, g in units():
        path = root / (name + ".glb")
        GLB(g).write(path)
        assert path.stat().st_size <= 30000000
        print(path, path.stat().st_size, flush=True)


def movie(out):
    for name in CONFIG:
        with subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-f",
                "rawvideo",
                "-s",
                "768x432",
                "-pix_fmt",
                "rgb24",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-an",
                "-threads",
                "2",
                "-vcodec",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                "-preset",
                "fast",
                "-movflags",
                "+faststart",
                "-n",
                str(out / (name + ".mp4")),
            ],
            stdin=subprocess.PIPE,
        ) as ff:
            for n in range(FPS * DURATION):
                t = n / FPS
                image, _ = draw(pack(scene(name, t)), camera(name, t), "day", 768, 1, 4)
                ff.stdin.write(image.tobytes())
            ff.stdin.close()
            assert ff.wait() == 0
        print(name, flush=True)


def plate(g, shot, name):
    pic, _ = draw(pack(g), shot, "day", 1920, 2, 5)
    pic.save(name, quality=92, subsampling=0)
    print(name, flush=True)


def still(out):
    for i, rank in enumerate(LEVELS):
        s = soldier(rank)
        attach(s, court(False))
        for j, a in enumerate([-0.32, 2.89]):
            plate(s, view(a), out / f"full-{2*i+j+1:02}.jpg")
    shots = [("escort", 2.24), ("open", 3.23)]
    for j, (act, t) in enumerate(shots):
        plate(scene(act, t), camera(act, t), out / f"full-{j+7:02}.jpg")
    for j, (rank, angle, h, dist, x, y) in enumerate(
        [
            ("line", -0.42, 1.215, 1.03, 0, -0.146),
            ("palace", -0.26, 1.216, 0.84, -0.057, -0.163),
            ("command", -0.04, 1.213, 1.01, 0, -0.147),
            ("command", -0.62, 1.622, 0.951, 0, 0),
            ("line", 2.04, 1.62, 0.951, 0, 0),
            ("palace", 0.58, 1.08, 1.94, 0.356, -0.407),
            ("line", -0.27, 1.184, 0.536, -0.369, -0.299),
            ("bow", -0.46, 0.66, 2.71, 0.17, 0.0),
        ]
    ):
        s = make("review")
        attach(s, arms_rack() if rank == "bow" else soldier(rank))
        attach(s, court(False))
        plate(s, view(angle, h, dist, (x, y)), out / f"near-{j+1:02}.jpg")


def blind(out):
    randomizer = random.Random(671)
    for j in range(2):
        folder = out / ("AB"[j])
        folder.mkdir()
        order = list(range(13))
        randomizer.shuffle(order)
        for n, i in enumerate(order):
            g = soldier(LEVELS[i % 3] if i < 10 else "civil", "watch", 0.09 * (n % 4))
            attach(g, court(False))
            a = (
                3.14 + randomizer.uniform(-0.66, 0.66)
                if j == 0
                else randomizer.uniform(-0.51, 0.55) + (3.14 if i % 2 else 0)
            )
            # The distance task uses an exact 20 mm print scale for soles to finial.
            shot = view(a, 1.05, 5.8)
            pic, _ = draw(pack(g), shot, "day", 896, 2, 3)
            if j:
                mask = V(
                    [p.p[:, 2].max() for p in g.parts if p.node in ["helmet", "face"]]
                ).max()
                eye, target, fov, _ = shot
                d = target - eye
                d = d / np.linalg.norm(d)
                up = Z - d * d[2]
                up /= np.linalg.norm(up)

                def height(z):
                    p = z * Z - eye
                    return 448 * (p @ up) / ((p @ d) * np.tan(np.deg2rad(fov / 2)))

                dpi = round((height(mask) - height(0)) * 25.4 / 20)
            else:
                dpi = 96
            pic.save(folder / f"{n+1:02}.jpg", quality=93, dpi=(dpi, dpi))
            print("AB"[j], n + 1, int(i < 10), dpi, flush=True)


if __name__ == "__main__":
    name, root = sys.argv[1:]
    out = Path(root)
    out.mkdir(exist_ok=True)
    dict(glb=static, movie=movie, still=still, blind=blind)[name](out)
