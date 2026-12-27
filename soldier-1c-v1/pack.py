"""Build the offline sample book. Validate frame counts before packaging."""

import csv
import io
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from parade import HEIGHTS, MOVES, NAMES


def pack(p, checks, out):
    base = Path(__file__).resolve().parent
    data = io.BytesIO()
    with ZipFile(data, "w", compression=ZIP_DEFLATED) as z:
        labels = ["若い兵", "年上の兵", "百人隊長", "神殿の番人"] + ["隊列の兵"] * 9
        info = []
        for i, name in enumerate(NAMES):
            f = f"person-{i + 1:02d}.jpg"
            info.append({"file": f, "label": labels[i], "name": name, "h": HEIGHTS[i]})
            with Image.open(p / f) as im:
                assert im.size == (1620, 896)
                im.verify()
            z.write(p / f, f)
        for f in ["night.jpg", "ridge.jpg", "mail.jpg"]:
            with Image.open(p / f) as im:
                assert im.size == ((1200, 812) if f == "mail.jpg" else (1920, 1080))
                im.verify()
            z.write(p / f, f)
        z.writestr(
            "index.html",
            (base / "review.html")
            .read_text()
            .replace("__CAST__", json.dumps(info, ensure_ascii=False)),
        )
        for i, key in enumerate(MOVES):
            path = p / (key + ".mp4")
            result = json.loads(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-count_frames",
                        "-show_streams",
                        "-of",
                        "json",
                        str(path),
                    ]
                )
            )
            streams = result["streams"]
            assert len(streams) == 1
            v = streams[0]
            assert v["codec_name"] == "h264" and v["codec_type"] == "video"
            assert (v["width"], v["height"]) == (960, 540) and int(v["nb_read_frames"]) == 72
            assert v["r_frame_rate"] == "24/1" and float(v["duration"]) == 3.0
            z.write(path, f"clip-{i + 1:02d}.mp4")
        for f in ["notes.md", "sources.md", "NOTICE.md", "Apache-2.0.txt"]:
            z.write(base / f, f)
        z.write(base.parent / "LICENSE", "LICENSE")
        z.write(checks / "glb.csv", "glb.csv")
        whole = checks / "frames.csv"
        if whole.exists():
            rows = list(csv.DictReader(whole.open()))
        else:
            rows = []
            for part in [*MOVES, "march-2", "march-3", "cast"]:
                rows.extend(csv.DictReader((checks / (part + ".csv")).open()))
        for k in [*MOVES, "march-2", "march-3", "cast"]:
            series = [r for r in rows if r["take"] == k]
            assert len(series) == (13 if k == "cast" else 72)
            if k != "cast":
                assert sorted(int(r["frame"]) for r in series) == list(range(72))
        assert len(rows) == 589 and all(int(r["contacts"]) == int(r["jump"]) == 0 for r in rows)
        c = io.StringIO()
        table = csv.DictWriter(c, fieldnames=rows[0], lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
        z.writestr("frames.csv", c.getvalue())
    assert data.tell() <= 25_000_000
    with ZipFile(data) as z:
        assert not z.testzip()
        print(len(z.namelist()), len(data.getvalue()))
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("xb") as f:
        f.write(data.getbuffer())


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
