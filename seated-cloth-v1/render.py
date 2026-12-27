"""No imported textures or photographs. Render from the delivered cloth tracks."""

import csv
import itertools
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from actors import rx, ry
from dress import PALETTE, contacts, outfit
from pose import FITS, POSES, PROFILES, model, transform
from tracks import SEQUENCES, N, play
from view import draw

VIEWS = [
    ("seventh", "chair", "elder", "regular", 27),
    ("first", "low", "man", "lean", -25),
    ("jacket", "floor", "man", "regular", 14),
    ("seventh", "kneel", "elder", "lean", 37),
    ("first", "lunge", "man", "regular", 23),
    ("first", "recline", "woman", "regular", 13),
    ("skirt", "chair", "woman", "regular", -22),
    ("jacket", "low", "elder", "regular", 42),
    ("seventh", "floor", "man", "broad", 27),
    ("skirt", "kneel", "woman", "broad", -35),
    ("jacket", "lunge", "man", "lean", 17),
    ("seventh", "recline", "elder", "lean", -18),
]


def shot(i, pieces, m, close=False, reference=None):
    _style, pose, _, _, angle = VIEWS[i]
    if close:
        at = transform(m, (m.p[61] if pose == "lunge" else m.p[[57, 61]].mean(0)))
        at += np.array([0, 0.138 if pose == "kneel" else 0.026, 0.059])
        return draw(
            pieces,
            angle * 0.57,
            at,
            0.532 if pose != "kneel" else 0.548,
            1260,
            840,
            0.33 if pose not in ("recline", "floor") else 0.52,
            quality=2,
        )
    r = rx(0.156) @ ry(np.deg2rad(-angle))
    q = np.concatenate([x.p for x in (reference or pieces)]) @ r.T
    xyz = (q.min(0) + q.max(0)) * 0.5 @ r
    span = max(1.407 * np.ptp(q[:, 0]), 1.132 * np.ptp(q[:, 1]))
    return draw(pieces, angle, xyz, span, 960, 1200, 0.156, quality=2)


def still(args):
    i, path = args
    v = VIEWS[i]
    parts, m = outfit(*v[:-1])
    assert not any(b or s for _, b, s in contacts(parts)), v
    for close in [True, False]:
        frame = shot(i, parts, m, close)
        folder = path / ("knee" if close else "full")
        frame.save(folder / f"{i + 1:02}.jpg", quality=94, subsampling=0)
    if i < 10:
        a = frame.resize((544, 680), Image.Resampling.LANCZOS)
        other, _ = outfit(*v[:-1], old=True)
        b = shot(i, other, m, reference=parts).resize(a.size, Image.Resampling.LANCZOS)
        pair = Image.new("RGB", (1092, 680))
        order = (a, b) if i in (0, 4, 5, 7, 9) else (b, a)
        for k, y in enumerate(order):
            pair.paste(y, (548 * k, 0))
        pair.save(path / "pairs" / f"{i + 1:02}.jpg", quality=91)


def audit(test):
    pieces, _m = outfit(*test)
    h = contacts(pieces)
    return (*test, sum(b for _, b, s in h), sum(s for _, b, s in h))


def video(args):
    c, path = args
    span = [2.08, 2, 1.68, 1.5, 1.67, 1.58][c]
    at = [
        (0, 0.88, -0.116),
        (0, 0.85, -0.098),
        (0, 0.742, -0.129),
        (0, 0.582, -0.115),
        (0, 0.68, 0.01),
        (0, 0.641, -0.086),
    ][c]
    angle = [38, -31, 24, -37, 32, -25][c]
    wid = 800
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{wid}x{wid}",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "1",
        "-movflags",
        "faststart",
        str(path / "video" / f"{c + 1:02}-{SEQUENCES[c][-1]}.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(N):
            im = draw(
                play(c, i),
                angle,
                at,
                span,
                wid,
                wid,
                0.143 if c < 2 else 0.22,
                quality=2,
            )
            encoder.stdin.write(im.tobytes())
    assert encoder.returncode == 0


if __name__ == "__main__":
    path = Path(sys.argv[1])
    for sub in ["video", "knee", "full", "pairs"]:
        (path / sub).mkdir(parents=True, exist_ok=True)
    for p in PROFILES:
        model(p)
    with ProcessPoolExecutor(4) as ex:
        if "still" in sys.argv:
            list(ex.map(still, [(i, path) for i in range(len(VIEWS))]))
        if "video" in sys.argv:
            list(ex.map(video, [(i, path) for i in range(len(SEQUENCES))]))
        if "audit" in sys.argv:
            rows = list(
                ex.map(audit, itertools.product(PALETTE, POSES, PROFILES, FITS))
            )
            with open("static.csv", "w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(
                    ["style", "pose", "profile", "fit", "body_pairs", "seat_pairs"]
                )
                w.writerows(rows)
            failed = [x for x in rows if x[-1] or x[-2]]
            assert not failed, failed
