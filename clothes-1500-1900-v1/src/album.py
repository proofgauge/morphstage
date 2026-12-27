"""Offline blind sorting and full-resolution plates. No remote dependencies."""

from actions import *
import random, zipfile

groups = [
    ["faculty-1520", "trader-1600", "preacher-1760", "mission-1870"],
    ["matron-1520", "coif-1630", "lady-1760", "nurse-1880"],
    ["noble-1520", "puritan-1630", "sailor-1780", "settler-1860"],
    ["child-1520", "child-1630", "child-1780", "child-1880"],
]
archive = ROOT / "preview/clothes-1500-1900-v1.zip"


def main():
    archive.parent.mkdir(exist_ok=True)
    titles = ["1520年頃", "1550〜1650年頃", "1740〜1800年頃", "1850〜1900年頃"]
    names = sorted(catalog, key=lambda k: int(k.split("-")[1]))
    records = []

    def label(k):
        return k.split("-")[1] + "年頃　" + catalog[k]

    for k in names:
        y = int(k.split("-")[1])
        records.append([k, label(k), titles[sum(y >= x for x in [1550, 1740, 1850])]])
    for i, (name, *_, what) in enumerate(details):
        records.append(["detail-%02d" % (i + 1), label(name) + "　" + what, "拡大図"])
    for k in demos:
        records.append(["act-" + k, label(k), "立つ、歩く、座る、書く"])
    for k in [
        "faculty-1600",
        "trader-1600",
        "puritan-1630",
        "coif-1630",
        "preacher-1760",
    ]:
        records.append(["night-" + k, label(k), "暗い室内"])
    assert len(records) == 52
    numbers = random.Random(6561).sample(range(100, 999), len(records))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as dst:
        for num, item in zip(numbers, records):
            path = out / (item[0] + ".jpg")
            with Image.open(path) as im:
                im.verify()
            item[0] = f"views/{num}.jpg"
            dst.write(path, item[0])
        template = (ROOT / "src/gallery.html").read_text()
        sets = [[names.index(k) for k in g] for g in groups]
        dst.writestr(
            "index.html",
            template.replace("__SETS__", json.dumps(sets)).replace(
                "__ALBUM__", json.dumps(records, ensure_ascii=False)
            ),
        )
    with zipfile.ZipFile(archive) as z:
        assert (
            z.testzip() is None
            and len(z.namelist()) == 53
            and archive.stat().st_size < 25000000
        )
    print(archive.name, archive.stat().st_size)


if __name__ == "__main__":
    main()
