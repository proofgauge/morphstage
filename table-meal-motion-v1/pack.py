"""Validate every decoded frame before packaging; archive files carry no local paths."""

from deliver import *
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import subprocess as sp
import json


def audit_clips(folder):
    for i, k in enumerate(SCENES):
        f = folder / f"{i + 1:02}.mp4"
        meta = json.loads(
            sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(f)])
        )["streams"]
        assert len(meta) == 1 and meta[0]["codec_name"] == "h264" and meta[0]["r_frame_rate"] == "24/1"
        assert (meta[0]["width"], meta[0]["height"]) == (960, 540)
        with np.load(ROOT / "points" / k / "meal.npz") as data:
            frames = len(data["time"])
        lum = []
        steps = []
        recent = None
        with sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(f),
                "-filter_threads",
                "1",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
                "-",
            ],
            stdout=sp.PIPE,
        ) as proc:
            while True:
                raw = proc.stdout.read(960 * 540)
                if not raw:
                    break
                assert len(raw) == 960 * 540
                x = np.frombuffer(raw, np.uint8).astype("f")
                assert x.std() > 10
                lum.append(float(x.mean()) / 255)
                if recent is not None:
                    steps.append(float(abs(x - recent).mean()) / 255)
                recent = x
            assert proc.wait() == 0
        change = abs(np.diff(lum)).max()
        assert len(lum) == frames and change < 0.045 and max(steps) < 0.16
        yield [k, frames, frames / 24, 100 * change, 100 * max(steps), f.stat().st_size]


def pack():
    folder = ROOT / "work/clips"
    table(
        ROOT / "results/playback.csv",
        "scene frames sec max_global_step_pct max_pixel_mean_step_pct bytes",
        audit_clips(folder),
    )
    path = ROOT / "preview/meal.zip"
    path.parent.mkdir(exist_ok=True)
    files = [ROOT / "index.html", ROOT / "LICENSE"] + [
        folder / f"{j + 1:02}.{ext}" for ext, count in [("jpg", 4), ("mp4", 6)] for j in range(count)
    ]
    print("Input", sum(f.stat().st_size for f in files))
    with ZipFile(path, "w") as z:
        for f in files:
            z.writestr(ZipInfo(f.name), f.read_bytes(), compress_type=ZIP_DEFLATED)
    print("Archive", path.stat().st_size)
    assert path.stat().st_size <= 25_000_000
    with ZipFile(path) as z:
        assert len(z.namelist()) == 12 and z.testzip() is None


if __name__ == "__main__":
    pack()
