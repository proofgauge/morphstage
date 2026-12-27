"""Create a portable, local-only gallery. Unlabelled files during the test."""

from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import random, io, json
from details import shots, examples, ROOT, styles
from PIL import Image


def gallery():
    groups = {"egypt": 0, "priesthood": 1, "babylon": 2}
    entries = [(k, k, v.label, 0, groups.get(v.group, -1)) for k, v in styles.items()]
    entries.extend(
        (f"detail{j + 1}", r, label, 1, -1) for j, (r, *_, label) in enumerate(shots)
    )
    entries.extend(("pose-" + r, r, styles[r].label, 2, -1) for r in examples)
    idx = list(range(1, len(entries) + 1))
    random.Random(946).shuffle(idx)
    rows = []
    items = {}
    for i, (path, name, label, kind, group) in zip(idx, entries):
        url = f"plates/{i:02d}.jpg"
        rows.append(dict(key=name, label=label, group=group, k=kind, url=url))
        items[url] = (ROOT / "out" / (path + ".jpg")).read_bytes()
        with Image.open(io.BytesIO(items[url])) as im:
            assert im.size == [(1348, 792), (1280, 920), (1792, 898)][kind]
            assert not im.getexif()
            im.load()
    assert len(rows) == 32 and sum(r["group"] >= 0 for r in rows) == 8
    text = (ROOT / "src/album.html").read_text()
    items["index.html"] = text.replace(
        "__ROWS__", json.dumps(rows, ensure_ascii=False)
    ).encode("utf-8")
    for file in ["LICENSE", "fonts/OFL.txt"]:
        items[file] = (ROOT / file).read_bytes()
    target = ROOT / "preview/clothes-old-testament-v1.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w") as z:
        for k in sorted(items):
            z.writestr(ZipInfo(k), items[k], compress_type=ZIP_DEFLATED)
    assert target.stat().st_size <= 25000000
    with ZipFile(target) as z:
        assert z.testzip() is None and all(z.read(k) == v for k, v in items.items())
    print(target.name, len(rows), "images", target.stat().st_size, "bytes")


if __name__ == "__main__":
    gallery()
