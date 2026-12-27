"""Render the contact sheet, portraits and four reusable 24 fps wind tests."""

from pathlib import Path
import argparse, subprocess, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from hair import Hair, STYLES, drive

OUT = Path("proof")
PORTRAITS = [
    ("M05", "B05", 20, 5, 309, 1588),
    ("F01", None, -27, 5, 316, 1594),
    ("C04", None, 28, 13, 255, 1634),
    ("E02", "B13", 48, 6, 387, 1571),
    ("M29", None, -37, 16, 337, 1618),
    ("F19", None, 113, 3, 368, 1598),
    ("M08", "B06", -61, 9, 280, 1584),
    ("E04", "B03", 15, 29, 272, 1632),
]
CLIPS = [
    ("M19", "B14", "walk", "breeze", 29),
    ("M14", "B09", "turn", "wind", -17),
    ("F09", None, "rest", "breeze", 24),
    ("F19", None, "rest", "wind", 44),
]


def save(im, key, q=92):
    im.save(OUT / (key + ".jpg"), quality=q, subsampling=0)


def still():
    OUT.mkdir(exist_ok=True)
    for i, (code, b, angle, elev, span, y) in enumerate(PORTRAITS):
        h = Hair(code, b)
        assert h.depths(h.base).max() <= 3
        save(
            h.render(
                width=1080,
                height=1134,
                az=angle,
                elev=elev,
                span=span,
                center=(0, y, 50),
                aa=3,
            ),
            f"close-{i+1:02d}",
        )
        print(code, flush=True)
    sheet_only()


def sheet_only():
    OUT.mkdir(exist_ok=True)
    w, h = 250, 276
    sheet = Image.new("RGB", (10 * (w + 10) + 10, 9 * (h + 42) + 10), "#182026")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=22)
    for k in STYLES:
        offset = {"M": 0, "F": 30, "C": 50, "E": 60, "B": 70}[k[0]] + int(k[1:]) - 1
        if k.startswith("E"):
            offset += 2
        x, y = 10 + offset % 10 * (w + 10), 10 + offset // 10 * (h + 42)
        if k.startswith("B"):
            g = Hair("M08", k)
        else:
            g = Hair(k)
        assert g.depths(g.base).max() <= 3
        im = g.render(width=w, height=h, az=23, elev=5, span=348, aa=2)
        sheet.paste(im, (x, y))
        draw.text((x + 3, y + h + 5), k, font=font, fill="#f4e9d5")
        draw.text((x + w - 30, y + h + 5), STYLES[k]["era"], font=font, fill="#d6b585")
    save(sheet, "all", 94)


def pose(t, kind):
    ramp = lambda x: 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))
    if kind == "walk":
        f = ramp(2.4 * t) * ramp((2.86 - t) * 2.8)
        return 3 * np.sin(6.6 * t) * f, -6 * np.cos(13.2 * t) * f
    if kind == "turn":
        return 62 * ramp((t - 0.36) / 1.25) - 45 * ramp((t - 1.79) / 0.89), 0
    return 0, 0


def clip(index):
    OUT.mkdir(exist_ok=True)
    a, b, event, wind, az = CLIPS[index - 1]
    h = Hair(a, b)
    w, z = 768, 480
    path = OUT / f"wind-{index}.mp4"
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-s",
        f"{w}x{z}",
        "-pix_fmt",
        "rgb24",
        "-r",
        "24",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "16",
        "-preset",
        "medium",
        "-an",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    depths = []
    travel = []
    speed = []
    last = None
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(96):
            t = i / 24
            dy, offset = pose(t, event)
            v = h.frame(t, wind, secondary=event)
            assert np.array_equal(v[:, 0], h.base[:, 0])
            depths.append(h.depths(v))
            assert depths[-1].max() <= 3
            q = v[:, -1, :3]
            travel.append(float(np.linalg.norm(q - h.base[:, -1, :3], axis=1).max()))
            if last is not None:
                speed.append(float(np.linalg.norm(q - last, axis=1).max()))
            last = q
            im = h.render(
                v,
                w,
                z,
                az=az + dy,
                elev=6,
                span=508,
                center=(0, 1590 + offset, 47),
                aa=2,
            )
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("encoding error")
    assert max(travel) > 1 and travel[-1] < 0.3
    return [
        a,
        b or "-",
        event,
        wind,
        96,
        *np.max(depths, axis=0),
        max(travel),
        travel[-1],
        max(speed),
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["stills", "wind"])
    if p.parse_args().kind == "stills":
        still()
    else:
        with open("motion.csv", "w") as f:
            c = csv.writer(f, lineterminator="\n")
            c.writerow(
                "hair beard motion wind frames face_mm shoulder_mm veil_mm max_tip_mm last_tip_mm frame_step_mm".split()
            )
            for i in range(1, 5):
                row = clip(i)
                c.writerow(row)
                f.flush()
                print(row, flush=True)
