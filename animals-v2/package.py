"""Collect first-generation files verbatim. Fail on missing frames or an oversize archive."""

from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from reel import collection, birds
from measure import clips
from track import track
from PIL import Image
import json


def pack():
    dest = Path("preview/animals-v2.zip")
    dest.parent.mkdir(exist_ok=True)
    files = {
        Path(s): s
        for s in [
            "judge.html",
            "見方.md",
            "SOURCES.md",
            "検査.md",
            "直し方.md",
            "弱点.md",
            "walk.json",
            "reels.json",
            "flanks.json",
            "crossing.json",
            "comparison.json",
        ]
    }
    for folder in ("gallery", "pairs", "reels"):
        for item in (Path("out") / folder).rglob("*"):
            if item.is_file():
                files[item] = str(item.relative_to("out"))
    for name in [*collection(), *birds]:
        for file in ["side.jpg", "front.jpg", "face.jpg", "shadow.png"]:
            with Image.open(Path("out/gallery") / name / file) as im:
                assert im.size == (1280, 800)
                im.verify()
    for kind in ("sheep", "donkey", "lion"):
        for setting in ("day", "sunset", "lamp"):
            with Image.open("out/pairs/" + kind + "-" + setting + ".jpg") as im:
                assert im.size == (1600, 500)
                im.verify()
    assert len([p for p in files if p.suffix == ".mp4"]) == 4
    for path in [
        "geometry",
        "variants",
        "grazers",
        "birds",
        "walk",
        "reels",
        "flanks",
        "videos",
        "crossing",
        "comparison",
        "glb/inventory",
    ]:
        assert json.loads(Path(path + ".json").read_text())
    with ZipFile(dest, "w", ZIP_STORED) as z:
        for path in sorted(files):
            z.write(path, files[path])
    with ZipFile(dest) as z:
        assert z.testzip() is None
        assert all(z.read(a) == p.read_bytes() for p, a in files.items())
    print(dest, dest.stat().st_size)
    assert dest.stat().st_size <= 25000000


if __name__ == "__main__":
    clips()
    track()
    pack()
