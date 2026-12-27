"""Standalone local two-person comparison, randomized without names in paths."""

import json
import random
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

from movies import ACTIONS, COMPARE, SIZE


def build(root):
    rng = random.Random(2516)
    names = {k: v[0] for k, v in ACTIONS.items()}
    paths = {k: [None, None, None] for k in names}
    groups = [("cloth", list(names)), ("reference", COMPARE), ("gray", list(names))]
    ids = list(range(sum(len(x) for _, x in groups)))
    rng.shuffle(ids)
    jobs = []
    for _ in range(2):
        bits = [0, 1] * 4
        rng.shuffle(bits)
        jobs.append(list(zip(rng.sample(COMPARE, 8), bits, strict=True)))
    content = {}
    for i, (group, items) in enumerate(groups):
        for key in items:
            stem = f"show/{ids.pop():02}"
            clip = root / group / (key + ".mp4")
            check = json.loads(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-count_frames",
                        "-show_streams",
                        "-of",
                        "json",
                        str(clip),
                    ]
                )
            )
            (stream,) = check["streams"]
            assert stream["codec_type"] == "video" and float(stream["duration"]) == 5
            assert int(stream["nb_read_frames"]) == (60 if i == 1 else 120)
            assert (stream["width"], stream["height"]) == SIZE
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-xerror",
                    "-i",
                    str(clip),
                    "-vf",
                    "scale=32:24:flags=area",
                    "-pix_fmt",
                    "gray",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            import numpy as np

            frames = np.frombuffer(raw, "u1").reshape(-1, 768)
            assert np.max(abs(np.diff(frames.mean(axis=1)))) < 0.04 * 255
            paths[key][i] = stem + ".mp4"
            content[paths[key][i]] = clip
            if key in COMPARE and i != 2:
                img = clip.with_suffix(".jpg")
                with Image.open(img) as im:
                    assert im.size == (1056, 1220)
                    im.load()
                content[stem + ".jpg"] = img
    html = Path("index.html").read_text()
    for key, x in [("NAMES", names), ("PATHS", paths), ("JOBS", jobs)]:
        html = html.replace("__" + key + "__", json.dumps(x, ensure_ascii=False))
    for name in ("NOTICE.md", "弱点.md", "metrics.csv", "Apache-2.0.txt", "LICENSE"):
        content[name] = Path(name)
    path = Path("preview/hands-on-things-v2.zip")
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as f:
        f.writestr("index.html", html)
        for name, src in content.items():
            f.write(src, name)
    with zipfile.ZipFile(path) as f:
        assert f.testzip() is None and len(f.namelist()) == 58
    print(path.stat().st_size)
    assert path.stat().st_size <= 25_000_000


if __name__ == "__main__":
    build(Path(sys.argv[1]))
