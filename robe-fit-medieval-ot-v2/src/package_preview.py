"""Build the offline inspection book. Only local static images and video are loaded."""

import csv
import io
import json
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from cards import label
from gallery import COMPARE
from materials import ROOT
from reel import CLIPS
from wardrobe import styles


def book():
    views = [[f"views/{k}.webp", label(k)] for k in styles]
    compare = [[f"compare/{k}.webp", label(k)] for k in COMPARE]
    movies = []
    for code, (k, act, n) in CLIPS.items():
        text = {"lower": "着座", "kneel": "ひざをつく", "walk": "歩行"}[act]
        movies.append([f"clips/{code}.mp4", f"{label(k)}　{text}　{n / 24:g} 秒"])
    trial = [
        [f"views/{k}.webp", f"服 {chr(65 + j)}"]
        for j, k in enumerate(
            [
                "regalia",
                "preacher_monk_up",
                "merchant_1350",
                "grey_monk_down",
                "bishop_1150",
                "ephod",
                "pilgrim_1350",
                "persia_soldier",
            ]
        )
    ]
    return {
        "views": [
            "左から正面、横、背面。原寸で織り、裾、頭飾りを確認できます。",
            views,
        ],
        "compare": [
            "左の二体が旧版、右の二体が改訂版。頭身、腕の角度、杖の有無も変わります。",
            compare,
        ],
        "motion": [
            "無音、毎秒24コマ。衣装を共通の試着体に重ねて描いています。",
            movies,
        ],
        "outline": [
            "側面は青緑が体、赤茶が身頃と帯。格子は10 cm。黒い輪郭は上段が1150年頃、下段が1350年頃です。",
            [["back.png", "背中から裾の落ち方"], ["eras.png", "6種類の服の丈と幅"]],
        ],
        "test": ["先にこの欄だけを見て、思ったことを自由に記入します。", trial],
    }


def export():
    groups = book()
    html = (
        (ROOT / "src/book.html")
        .read_text()
        .replace("BOOK_DATA", json.dumps(groups, ensure_ascii=False))
    )
    data = {"index.html": html.encode()}
    for name in (
        "back.png",
        "README.md",
        "直し方.md",
        "NOTICE.md",
        "LICENSE",
        "first.json",
        "shoulder.csv",
        "fit.csv",
        "plate.csv",
        "cards.csv",
        "import.csv",
        "stride.csv",
        "layers.csv",
        *["clip" + k + ".csv" for k in CLIPS],
    ):
        data[name] = (ROOT / name).read_bytes()
    data["eras.png"] = (ROOT / "out/eras.png").read_bytes()
    for k, (_name, _a, n) in CLIPS.items():
        rel = f"clips/{k}.mp4"
        data[rel] = (ROOT / "out" / rel).read_bytes()
        rows = list(csv.DictReader(io.StringIO(data[f"clip{k}.csv"].decode())))
        assert len(rows) == n and all(int(r["hits"]) == 0 for r in rows)
    folder = ROOT / "preview"
    folder.mkdir(exist_ok=True)
    path = folder / "robe-fit-medieval-ot-v2.zip"
    for q in [92, 89, 86, 82]:
        for group in ("views", "compare"):
            for rel, _ in groups[group][1]:
                with Image.open((ROOT / "out" / rel).with_suffix(".jpg")) as im:
                    assert im.width == 1920
                    buf = io.BytesIO()
                    im.save(buf, "WEBP", quality=q, method=4)
                    data[rel] = buf.getvalue()
        with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=7) as dst:
            for key, contents in data.items():
                dst.writestr(key, contents)
        if path.stat().st_size <= 25000000:
            break
    with ZipFile(path) as src:
        assert src.testzip() is None
        assert all(
            r in src.namelist() for _, entries in groups.values() for r, _ in entries
        )
        assert [len(g[1]) for g in groups.values()] == [59, 8, 4, 2, 8]
    assert path.stat().st_size <= 25000000
    print(q, path.stat().st_size)


if __name__ == "__main__":
    export()
