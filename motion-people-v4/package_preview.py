"""Prepare an offline, counterbalanced comparison without labels on the clips."""

import argparse
import json
import random
import subprocess
import zipfile
from pathlib import Path

from movies import CASES, DURATION, LABELS, filename

ROOT = Path(__file__).resolve().parent


def layout(seed=237831):
    result = []
    key = ["動き,灰色の新版,衣装の新版,順番1の新版の位置,順番2の新版の位置"]
    rng = random.Random(seed)
    order = [True, False] * 6 + [rng.choice([True, False])]
    rng.shuffle(order)
    for name, title, flipped in zip(CASES, LABELS, order, strict=True):
        pairs = [[filename(name, g, old) for old in (flipped, not flipped)] for g in (True, False)]
        result.append(dict(title=title, pairs=pairs))
        key.append(
            ",".join(
                [
                    title,
                    filename(name, True, False),
                    filename(name, False, False),
                    *(["右", "左"] if flipped else ["左", "右"]),
                ]
            )
        )
    html = (
        (ROOT / "compare.html")
        .read_text()
        .replace("__ORDER__", json.dumps(result, ensure_ascii=False))
    )
    return html, "\ufeff" + "\n".join(key) + "\n"


def build(path, out):
    html, key = layout()
    folder = path / "films"
    expected = {
        filename(act, gray, old) for act in CASES for gray in (True, False) for old in (True, False)
    }
    if {x.name for x in folder.glob("*.mp4")} != expected:
        raise ValueError("Expected all gray and full-color comparisons")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.html", html)
        z.writestr("照合用.csv", key)
        for doc in (
            "SOURCES.md",
            "votes.py",
            "LICENSE",
            "recordings.json",
            "弱い所.md",
            "検査.md",
            "measurements.csv",
        ):
            z.write(ROOT / doc, doc)
        for fn in sorted(expected):
            media = folder / fn
            data = subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_entries",
                    "stream=width,height,nb_read_frames,r_frame_rate",
                    "-of",
                    "json",
                    media,
                ]
            )
            (stream,) = json.loads(data)["streams"]
            if (stream["r_frame_rate"], stream["nb_read_frames"]) != ("24/1", str(24 * DURATION)):
                raise ValueError(fn)
            z.write(media, "films/" + fn)
    with zipfile.ZipFile(out) as z:
        if z.testzip() or out.stat().st_size > 25_000_000:
            raise ValueError("Preview integrity or size")
    print(out, out.stat().st_size)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("out", type=Path)
    opt = ap.parse_args()
    build(opt.dir, opt.out)
