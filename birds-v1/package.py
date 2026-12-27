"""Open every movie and compare one decoded frame with the current source, then zip."""

import csv
import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image

from scenes import SCENES, frame


def verify(label):
    path = Path("out") / (label + ".mp4")
    run = json.loads(path.with_suffix(".json").read_text())
    assert run["frames"] == 192 and run["fps"] == 48
    assert run["touching"] == 0 and run["max_screen_ratio"] < 1
    group = label in ("swallow", "sparrow")
    if group:
        assert run["max_s"] <= 2
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-loglevel",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    assert len(info["streams"]) == 1
    video = info["streams"][0]
    assert video["codec_type"] == "video" and float(video["duration"]) == 4
    assert int(video["nb_read_frames"]) == 192
    w, h = run["size"]
    sample = 77
    rgb = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            f"select=eq(n\\,{sample})",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ]
    )
    src = np.asarray(
        frame(
            label,
            sample / run["fps"],
            w=w,
            h=h,
            samples=run["samples"],
            q=0 if group else 1,
        )
    )
    error = abs(src.astype("f") - np.frombuffer(rgb, np.uint8).reshape(h, w, 3)).mean()
    assert error < 5, (label, error)
    run.update(sample_decode_mae=float(error))
    return run


def package():
    rows = [verify(x) for x in SCENES]
    with Path("timing.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    files = [Path("out") / (x + ".mp4") for x in SCENES]
    for name in [
        "A.png",
        "B.png",
        "C.png",
        "distant.jpg",
        "crow-detail.jpg",
        "sparrow-detail.jpg",
    ] + [f"close-{i}.jpg" for i in range(1, 7)]:
        path = Path("out") / name
        with Image.open(path) as im:
            if name.startswith("close-"):
                assert im.size == (1920, 1080)
            im.verify()
        files.append(path)
    files += [
        Path(x)
        for x in [
            "judge.html",
            "timing.csv",
            "full-hd.csv",
            "SOURCES.md",
            "結果.md",
            "直し方.md",
            "flight-checks.json",
            "rest-checks.json",
            "import-checks.json",
        ]
    ]
    dest = Path("preview/birds-v1.zip")
    dest.parent.mkdir(exist_ok=True)
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    with ZipFile(dest) as z:
        assert z.testzip() is None
    print(dest, dest.stat().st_size)
    assert dest.stat().st_size <= 25_000_000


if __name__ == "__main__":
    package()
