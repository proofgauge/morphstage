"""Make the review clips, photographic details and a decoded-frame report."""

from film import *
import json, zipfile

OUT = ROOT / "work" / "show"
OUT.mkdir(exist_ok=True, parents=True)
WID, HEI = 768, 432


def clip(k):
    out = OUT / (k + ".mp4")
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WID}x{HEI}",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(out),
    ]
    start = time.perf_counter()
    scene = layout(k)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for i, v in enumerate(decode(k)):
            if i % 2 == 0:
                im = render(k, i, v, scene, WID, HEI, aa=2, ao=5)
                p.stdin.write(im.tobytes())
        p.stdin.close()
        assert p.wait() == 0
    dt = time.perf_counter() - start
    (ROOT / "work" / (k + ".time")).write_text(f"{k},{dt:.2f},{dt / 96:.4f},{out.stat().st_size}\n")
    print(k, round(dt, 2), out.stat().st_size, flush=True)


def measure():
    rows = []
    logs = []
    for k in KEYS:
        file = str(OUT / (k + ".mp4"))
        meta = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", file]
            )
        )["streams"]
        assert (
            len(meta) == 1
            and meta[0]["r_frame_rate"] == "24/1"
            and float(meta[0]["duration"]) == 4.0
        )
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", file, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        )
        px = np.frombuffer(raw, "B").reshape(96, HEI, WID)
        assert px.std(axis=(1, 2)).min() > 9
        dy = np.abs(np.diff(px.mean(axis=(1, 2)) / 255)).max()
        j = np.diff(px.astype(np.int16), axis=0)
        flip = (((j[1:] > 60) & (j[:-1] < -60)) | ((j[1:] < -60) & (j[:-1] > 60))).mean(axis=(1, 2))
        assert dy < 0.08 and flip.max() < 0.10
        rows.append([k, 96, 24, round(100 * dy, 6), round(100 * float(flip.max()), 5)])
        logs.append((ROOT / "work" / (k + ".time")).read_text())
    write("decoded", "key frames fps peak_mean_step_pct largest_reversed_area_pct", rows)
    (ROOT / "render.csv").write_text("key,seconds,seconds_per_frame,bytes\n" + "".join(logs))


def pack():
    measure()
    for path in OUT.glob("*.jpg"):
        with Image.open(path) as im:
            assert im.size == (1280, 720)
            im.verify()
    from compare import shots, flux
    from gauge import light

    wanted = {
        label + "-" + side + ".jpg" for label, k, i, cam in shots() for side in ["before", "after"]
    }
    assert wanted == {p.name for p in OUT.glob("*.jpg")}
    flux()
    light()
    dest = ROOT / "preview" / "linen-v2.zip"
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(
            [
                *OUT.glob("*.jpg"),
                *[OUT / (k + ".mp4") for k in KEYS],
                *OUT.glob("flux-*.png"),
                *ROOT.glob("*.csv"),
                *ROOT.glob("*.md"),
                *ROOT.glob("*.part.json"),
                ROOT / "blind.html",
                ROOT / "LICENSE",
            ]
        ):
            z.write(p, p.name)
    assert dest.stat().st_size <= 25000000
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert len([name for name in z.namelist() if name.endswith(".mp4")]) == 8
        assert len(z.namelist()) == len(set(z.namelist()))
    print(dest.name, dest.stat().st_size)


if __name__ == "__main__":
    for op in sys.argv[1:] or [*KEYS, "compare", "pack"]:
        if op == "pack":
            pack()
        elif op == "compare":
            from compare import comparison

            comparison()
        elif op in KEYS:
            clip(op)
        else:
            raise ValueError(op)
