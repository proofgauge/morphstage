"""Package six examples, matched stills, and separate comparison footage embedded in the offline test."""

import base64, subprocess as sp, zipfile
from acting import *
from PIL import Image
from audit import save

CLIPS = ROOT / "work/clips"


def checkmovie(p):
    probe = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(p)]))
    v, a = probe["streams"]
    assert (
        v["r_frame_rate"] == "24/1"
        and int(v["nb_frames"]) == 240
        and float(v["duration"]) == 10
        and v["codec_name"] == "h264"
    )
    assert (v["width"], v["height"]) == (960, 540)
    assert (
        a["codec_type"] == "audio"
        and int(a["sample_rate"]) == 48000
        and abs(float(a["duration"]) - 10) < 0.01
    )
    data = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(p),
            "-filter_threads",
            "1",
            "-vf",
            "scale=320:180:flags=area",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    gray = np.frombuffer(data, "B").reshape(240, 180, 320).astype("f") / 255.0
    d = np.diff(gray, axis=0)
    area = np.mean(abs(d) > 0.25, axis=(1, 2))
    step = abs(d.mean(axis=(1, 2)))
    assert max(area) < 0.1 and max(step) < 0.03
    stream = sp.check_output(
        ["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:a:0", "-c", "copy", "-f", "adts", "-"]
    )
    return [p.name, p.stat().st_size, len(gray), v["duration"], step.max(), area.max()], stream


def main():
    items = {}
    alternatives = []
    rows = []
    for i, k in enumerate(KINDS):
        src = CLIPS / f"{i + 1:02}.mp4"
        dst = CLIPS / f"{i + 1:02}.alt.mp4"
        r, one = checkmovie(src)
        s, two = checkmovie(dst)
        assert one == two
        rows.extend([r, s])
        items[src.name] = src.read_bytes()
        for suffix in ["", "-wide"]:
            still = CLIPS / (k + suffix + ".jpg")
            with Image.open(still) as img:
                img.verify()
            items["stills/" + still.name] = still.read_bytes()
        alternatives.append(base64.b64encode(dst.read_bytes()).decode("ascii"))
        a = make(k)
        with np.load(ROOT / "points" / (k + ".npz"), allow_pickle=False) as z:
            assert np.array_equal(z["points"], a.points) and np.array_equal(z["state"], a.state)
    save("decoded", "file bytes frames seconds max_mean_luma_step max_area_over_quarter", rows)
    source = (ROOT / "blind.html").read_text()
    items["index.html"] = source.replace("/* DATA */[]", json.dumps(alternatives)).encode()
    items["guide.txt"] = (ROOT / "guide.txt").read_bytes()
    path = ROOT / "preview/speaking.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, data in items.items():
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        assert not z.testzip() and len([v for v in z.namelist() if v.endswith(".mp4")]) == 6
    print(path.name, path.stat().st_size)
    assert path.stat().st_size <= 25000000


if __name__ == "__main__":
    main()
