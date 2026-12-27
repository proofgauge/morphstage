"""Check the decoded preview and package only named review files."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

from series import SEQUENCES


def package(path):
    files = [
        Path(i)
        for i in (
            "compare.html",
            "弱点.md",
            "NOTICE.md",
            "Apache-2.0.txt",
            "static.csv",
            "motion/frames.csv",
        )
    ]
    for folder, count, size in [
        ("full", 12, (960, 1200)),
        ("knee", 12, (1260, 840)),
        ("pairs", 10, (1092, 680)),
    ]:
        for i in range(1, count + 1):
            jpg = path / folder / f"{i:02d}.jpg"
            with Image.open(jpg) as im:
                assert im.size == size and not im.getexif()
                im.load()
            files.append(jpg)
    for i, a in enumerate(SEQUENCES):
        filename = path / "video" / f"{i + 1:02}-{a[-1]}.mp4"
        info = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_streams",
                    "-of",
                    "json",
                    str(filename),
                ]
            )
        )
        (v,) = info["streams"]
        assert v["codec_type"] == "video" and int(v["nb_read_frames"]) == 48
        assert v["avg_frame_rate"] == "24/1" and float(v["duration"]) == 2.0
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(filename),
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        files.append(filename)
    dst = Path("preview/seated-cloth-v1.zip")
    dst.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as f:
        for item in files:
            f.write(item, item.relative_to(path) if path in item.parents else item)
    with zipfile.ZipFile(dst) as f:
        assert f.testzip() is None
        assert not any(i.startswith("/") or ".." in Path(i).parts for i in f.namelist())
    print(dst, dst.stat().st_size)
    assert dst.stat().st_size <= 25_000_000


if __name__ == "__main__":
    package(Path(sys.argv[1]))
