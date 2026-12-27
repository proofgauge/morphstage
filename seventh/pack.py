"""Create a small, model-free, offline review copy. Only listed files are allowed."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image
from .players import JOBS, FRAMES

HERE = Path(__file__).resolve().parent
ROLES = dict(monk="老修道士", bishop="司教", emperor="皇帝", official="高官", soldier="兵士")
ACTIONS = dict(stand="立つ", walk="歩く", write="机で書く", lookup="座ったまま顔を上げる",
               sit="椅子に座っている", rise="椅子から立つ", receive="巻紙を受け取る")
STILLS = [r+"-views" for r in JOBS] + [
    "backs", "monk-hood-down", "monk-seat", "bishop-seat",
    "monk-weave", "monk-knees", "monk-desk", "v5-7c",
    "grey", "chair-168", "chair-185"] + [
    r+"-"+angle for r in JOBS for angle in ("front","back")]
FILMS = [r+"-"+a for r, actions in JOBS.items() for a in actions]


def film_section(role):
    videos = []
    for action in JOBS[role]:
        title = ACTIONS[action]
        if action == "walk" and role == "monk":
            title = "杖をつき、小股で歩く"
        if action == "walk" and role == "bishop":
            title = "ゆっくり歩く"
        url = f"films/{role}-{action}.mp4"
        videos.append(f'<figure><video controls playsinline preload="metadata" src="{url}"></video>'
                      f'<figcaption><a href="{url}">{title} ↗</a></figcaption></figure>')
    comparison = (plate(role+'-front',"正面　左 v1　右 v2") +
                  plate(role+'-back',"背面　左 v1　右 v2"))
    return (f'<section id="{role}"><h2>{ROLES[role]}</h2><div class="pair">'+
            comparison+'</div>'+plate(role+'-views',
            "正面　／　斜め　／　側面　／　背面")+'<div class="films">'+"".join(videos)+'</div></section>')


def plate(name, caption):
    url = f"stills/{name}.jpg"
    return (f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{caption}"></a>'
            f'<figcaption>{caption}</figcaption></figure>')


def page():
    template = (HERE/"review.html").read_text(encoding="utf-8")
    return template.replace("<!-- FILMS -->", "".join(map(film_section, JOBS)))


def verify_film(path):
    args = ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", path]
    result = subprocess.run(args, capture_output=True, check=True)
    stream, = json.loads(result.stdout)["streams"]
    fields = dict(codec_name="h264", width=1152, height=720, pix_fmt="yuv420p",
                  avg_frame_rate="24/1", r_frame_rate="24/1", nb_read_frames=str(FRAMES))
    if (any(stream.get(k) != v for k, v in fields.items()) or result.stderr
            or abs(float(stream["duration"])-FRAMES/24) > .001):
        raise ValueError(f"Bad stream in {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("stills", "films", "qa", "zip"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    data = io.BytesIO()
    with ZipFile(data, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("index.html", page())
        for name in STILLS:
            f = args.stills/(name+".jpg")
            with Image.open(f) as pic:
                if pic.format != "JPEG":
                    raise ValueError(f)
                pic.load()
            z.write(f, "stills/"+f.name)
        for name in FILMS:
            f = args.films/(name+".mp4")
            verify_film(f)
            z.write(f, "films/"+f.name)
        for name in ("SOURCES.ja.md", "LIMITS.ja.md"):
            z.write(HERE/name, name)
        for name, count in (("results.csv", 32), ("frames.csv", 32*FRAMES), ("lap.csv", 17),
                            ("framing.csv", 30), ("fit.csv", 10), ("clearance.csv", 10)):
            f = args.qa/name
            with f.open(encoding="utf-8") as src:
                rows = list(csv.DictReader(src))
            if len(rows) != count or any(int(v) for row in rows for k, v in row.items()
                                          if (k == "pairs" or k.endswith("_pairs")) and v):
                raise ValueError(f)
            if name=="fit.csv" and any(not (60<=float(r["extra_mm"])<=120 and
                    10<=float(r["right_deg"])<=15 and 10<=float(r["left_deg"])<=15) for r in rows):
                raise ValueError(f)
            if name=="clearance.csv" and any(float(r["gap_mm"])>30 or
                                              int(r["frames"])!=FRAMES for r in rows):
                raise ValueError(f)
            z.write(f, name)
    size = data.tell()
    if size > 25_000_000:
        raise ValueError(f"{size} bytes, over the 25 MB limit")
    with ZipFile(data) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP integrity failure")
    with args.zip.open("xb") as stream:
        stream.write(data.getbuffer())
    print(len(STILLS), "images,", len(FILMS), "films,", size, "bytes")


if __name__ == "__main__":
    main()
