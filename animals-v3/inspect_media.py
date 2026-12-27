"""Validate delivered files after H.264 compression. No sampling of frames."""

from review import *
from PIL import Image
import zipfile


def region(img, point, camera, rad):
    eye, aim, span, _ = camera
    forward = unit(aim - eye)
    right = unit(np.cross(forward, [0, 0, 1]))
    up = np.cross(right, forward)
    h, w = img.shape
    v = point - eye
    k = w * np.linalg.norm(eye - aim) / (span * np.dot(v, forward))
    x = round(0.5 * w + k * np.dot(v, right))
    y = round(0.5 * h - k * np.dot(v, up))
    patch = img[y - rad : y + rad, x - rad : x + rad]
    assert patch.shape == (rad * 2, rad * 2)
    return float(patch.mean())


def flanks(name, images):
    if name == "crossing":
        actors = ensemble()
        speed = 0.9
        rad = 7
    else:
        a, speed = individual(name)
        actors = [(a, np.zeros(3), 0)]
        rad = 17
    results = []
    for a, pos, offset in actors:
        h = a.s.height
        ref = {
            "sheep": [-0.041, -0.214, 0.865],
            "donkey": [-0.363, -0.142, 0.834],
            "lion": [-0.058, -0.173, 0.743],
        }[a.s.name]
        values = []
        for i, img in enumerate(images):
            t = i / 24
            r = pose(a.s, t, "walk", speed, 4, offset)
            pt = (r["center"] + r["tilt"] @ ref) * h + pos
            if name == "crossing":
                view = group_view(t)
            else:
                target = (
                    V([0.121 if name != "lion" else 0, 0, 0.745 if name == "pack" else 0.636])
                    + [r["travel"], 0, 0]
                ) * h
                span = dict(sheep=2.679, pack=3.126, lion=3.344)[name]
                view = (
                    target + [(0.83 + 0.53 * np.cos(np.pi * t / 4)) * h, -4.5 * h, 0.39 * h],
                    target,
                    span * h,
                    h,
                )
            values.append(region(img, pt, view, rad))
        step = abs(np.diff(values)).max()
        assert step < 16, (name, len(results), step)
        results.append(round(float(step), 4))
    return results


def check_clip(name):
    path = folder / (name + ".mp4")
    info = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    )
    assert len(info["streams"]) == 1
    stream = info["streams"][0]
    w, h = stream["width"], stream["height"]
    assert (w, h) == ((1280, 720) if name == "crossing" else (1024, 576))
    assert stream["codec_name"] == "h264" and stream["r_frame_rate"] == "24/1"
    assert float(stream["duration"]) == 4 and int(stream["nb_frames"]) == 96
    raw = subprocess.check_output(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    )
    imgs = np.frombuffer(raw, np.uint8).reshape(96, h, w)
    mean = imgs.mean(axis=(1, 2))
    delta = float(abs(np.diff(mean)).max())
    repeat = sum(np.array_equal(a, b) for a, b in zip(imgs, imgs[1:]))
    isolated = []
    for i in range(1, 95):
        q = imgs[i].astype("i2")
        a, b = q - imgs[i - 1], q - imgs[i + 1]
        isolated.append(float(np.mean(((a > 40) & (b > 40)) | ((a < -40) & (b < -40)))))
    flashes = sum(x > 0.05 for x in isolated)
    assert flashes == 0 and repeat == 0 and delta < 6
    if name.startswith("rig"):
        assert imgs[:, [0, -1], :].max() < 80
        assert imgs[:, :490, [0, -1]].max() < 80
        tracked = []
    else:
        tracked = flanks(name, imgs)
        rows = json.loads(Path("fibres-" + name + ".json").read_text())
        assert len(rows) == len(tracked)
        for row in rows:
            assert row["frames"] == 96 and row["jumping_vertices"] == 0 and row["triangles"] <= 60000
    data = dict(
        width=w,
        height=h,
        frames=96,
        seconds=4,
        bytes=path.stat().st_size,
        flashes=flashes,
        peak_isolated_area_percent=round(max(isolated) * 100, 5),
        repeat=repeat,
        max_luma_step=round(delta, 4),
        flank_delta=tracked,
    )
    print(name, data, flush=True)
    return data


def check_stills():
    keys = set(folder.rglob("*.jpg"))
    for subject in subjects:
        entries = [(v, sun) for v in views for sun in suns] + [(v, "day") for v in [*close, "head"]]
        for key, sun in entries:
            path = folder / "pairs" / f"{subject}-{key}-{sun}.jpg"
            keys.remove(path)
            with Image.open(path) as pair:
                assert pair.size == (1792, 560)
                pixels = np.asarray(pair)
                assert abs(pixels[:, :896].astype("i2") - pixels[:, 896:]).mean() > 1
        keys.remove(folder / f"{subject}.jpg")
        with Image.open(folder / f"{subject}.jpg") as pic:
            assert pic.size == (896, 560)
            pic.verify()
    assert not keys


def pack():
    import json

    check_stills()
    check = ["crossing", *subjects, "rig-sheep", "rig-pack"]
    table = {name: check_clip(name) for name in check}
    Path("review.json").write_text(json.dumps(table, indent=2) + "\n")
    artifact = Path("preview/animals-v3.zip")
    with zipfile.ZipFile(artifact, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                assert path.suffix in (".jpg", ".mp4")
                z.write(path, str(path.relative_to(folder)))
        for path in (
            "judge.html",
            "見方.md",
            "弱点.md",
            "検査.md",
            "LICENSE.md",
            "SOURCES.md",
            "review.json",
            "weight.json",
        ):
            z.write(path)
    with zipfile.ZipFile(artifact) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == 56
    print(artifact.stat().st_size)
    assert artifact.stat().st_size <= 25_000_000


if __name__ == "__main__":
    pack()
