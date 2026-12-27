import csv
from proof import *
import zipfile


def pack():
    coords = np.rint(samples("terrace200", 200) * 1280).astype(int)
    assert coords.shape == (240, 200, 2)
    html = (
        (ROOT / "review.html")
        .read_text()
        .replace("__POINTS__", json.dumps(coords.tolist(), separators=(",", ":")))
    )
    archive = ROOT / "preview" / "listening.zip"
    movies = list(csv.DictReader((ROOT / "movies.csv").open()))
    assert len(movies) == 6 and all(int(row["frames"]) == 240 for row in movies)
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
        z.writestr("index.html", html)
        for k, n in CASES:
            f = SHOW / f"{k}{n}.mp4"
            z.write(f, f.name)
        sheets = sorted(SHOW.glob("*.jpg"))
        assert len(sheets) == 4
        for f in sheets:
            z.write(f, f.name)
        for name in [
            "README.md",
            "直し方.md",
            "SOURCES.md",
            "LICENSE",
            "movies.csv",
            "timing.csv",
            "boards.csv",
            "checks.csv",
            "attention.csv",
            "activity.csv",
            "placements.csv",
        ]:
            z.write(ROOT / name, name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    assert archive.stat().st_size <= 25_000_000
    print(archive.name, archive.stat().st_size, "bytes")


if __name__ == "__main__":
    pack()
