"""Verify on-disk tables, media and the full walk sampling schedule."""

import csv
import io
import json
import subprocess
from itertools import product
from zipfile import ZipFile

import numpy as np
from PIL import Image

from grading import HEIGHTS, POSES, SHAPES
from materials import ROOT
from package_preview import book
from reel import CLIPS
from wardrobe import styles


def rows(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def check_tables():
    fits = rows("fit.csv")
    assert len(fits) == len(styles) * len(HEIGHTS) * len(SHAPES) * len(POSES)
    same = {
        (r["name"], r["shape"], float(r["height_m"]), (r["action"], int(r["frame"])))
        for r in fits
        if not int(r["hits"])
    }
    assert same == set(product(styles, SHAPES, HEIGHTS, POSES))
    walk = {(name, shape, f) for name, shape, h, (act, f) in same if act == "walk"}
    for r in rows("stride.csv"):
        assert not int(r["hits"])
        key = (r["name"], r["shape"], int(r["frame"]))
        assert key not in walk
        walk.add(key)
    assert walk == set(product(styles, SHAPES, range(30)))
    layers = rows("layers.csv")
    assert len(layers) == 495 and all(
        int(r["body_hits"]) == int(r["outer_hits"]) == 0 for r in layers
    )
    imports = rows("import.csv")
    assert {r["name"] for r in imports} == set(styles)
    assert all(float(r["peak_extent_error_m"]) < 1e-5 for r in imports)
    print(
        "fittings",
        len(fits),
        "walk phases",
        len(walk),
        "outer cloth",
        len(layers),
        "Blender",
        len(imports),
    )


def verify_clip(data, key):
    streams = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_streams",
                "pipe:0",
            ],
            input=data,
        )
    )["streams"]
    assert (
        len(streams) == 1
        and streams[0]["codec_type"] == "video"
        and streams[0]["r_frame_rate"] == "24/1"
    )
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            "pipe:0",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "pipe:1",
        ],
        input=data,
    )
    frames = np.frombuffer(raw, dtype="u1").reshape(-1, 768, 640)
    assert len(frames) == int(streams[0]["nb_frames"]) == CLIPS[key][2]
    log = rows(f"clip{key}.csv")
    assert len(log) == len(frames) and all(
        int(r["frame"]) == j and not int(r["hits"]) for j, r in enumerate(log)
    )
    delta = np.abs(np.diff(frames.mean((1, 2))))
    print(key, len(frames), "frames, max mean luma step", float(delta.max()))
    assert delta.max() < 8


def check_zip():
    file = ROOT / "preview/robe-fit-medieval-ot-v2.zip"
    assert file.stat().st_size <= 25000000
    with ZipFile(file) as src:
        assert src.testzip() is None
        html = src.read("index.html").decode()
        script = html.split("<script>")[1].split("</script>")[0]
        subprocess.run(["node", "--check", "-"], input=script, text=True, check=True)
        assert json.loads(script.splitlines()[1].split("const groups=")[1]) == book()
        for u in src.namelist():
            data = src.read(u)
            if u.endswith((".png", ".webp")):
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                    assert im.width == 1920 or u in ("back.png", "eras.png")
            if u.endswith(".mp4"):
                verify_clip(data, u.split("/")[-1][:2])
            if u.endswith((".md", ".csv", ".json")):
                assert data == (ROOT / u).read_bytes()
    print(file.stat().st_size, "bytes")


if __name__ == "__main__":
    check_tables()
    check_zip()
