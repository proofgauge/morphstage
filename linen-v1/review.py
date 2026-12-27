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


def details(selected=range(8)):
    for num, (k, i) in enumerate(
        [
            ("breeze", 10),
            ("roll", 100),
            ("touch", 72),
            ("fold", 116),
            ("arms", 64),
            ("shoulder", 114),
            ("breeze", 80),
            ("dawn", 154),
        ]
    ):
        if num not in selected:
            continue
        v = next(x for j, x in enumerate(decode(k)) if j == i)
        t = i / HZ
        y = 1.03 * t
        c = frame(k, t).reference
        if num == 0:
            a = v[: U.size * B.size].reshape(U.size, B.size, 3)[76, 2]
            cam = (a + [0.025, -0.04, 0.079], a, 38)
        elif k == "roll":
            x = c["roll"][0]
            cam = ([x + 0.329, -0.895, 0.217], [x - 0.018, -0.477, 0.073], 38)
        elif k == "touch":
            x = c["stroke"][0]
            cam = ([x + 0.278, -0.54, 0.181], [x - 0.027, -0.447, 0.122], 42)
        elif k == "fold":
            x = c["start"]
            cam = ([x + 0.345, -0.938, 0.245], [x - 0.11, -0.416, 0.144], 47)
        elif k == "arms":
            cam = ([0.208, y - 1.329, 1.216], [0.015, y - 0.427, 1.133], 50)
        elif k == "shoulder":
            cam = ([-0.523, y - 1.126, 1.514], [0, y - 0.245, 1.29], 54)
        elif k == "breeze":
            cam = ([1.678, -0.966, 0.31], [1.662, -0.344, 0.074], 65)
        else:
            cam = ([-0.752, -0.582, 0.395], [-0.131, -0.041, 0.056], 59)
        im = render(k, i, v, layout(k), 1280, 720, aa=4, ao=10, cam=cam)
        save(OUT / f"{1 + num:02}-{k}.jpg", im)
        print("detail", num + 1, flush=True)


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
        rows.append([k, 96, 24, round(100 * dy, 6)])
        logs.append((ROOT / "work" / (k + ".time")).read_text())
    write("decoded", "key frames fps peak_mean_step_pct", rows)
    (ROOT / "render.csv").write_text("key,seconds,seconds_per_frame,bytes\n" + "".join(logs))


def pack():
    measure()
    for path in OUT.glob("*.jpg"):
        with Image.open(path) as im:
            assert im.size == (1280, 720)
            im.verify()
    assert len(list(OUT.glob("*.jpg"))) == 8
    dest = ROOT / "preview" / "linen.zip"
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(
            [
                *OUT.glob("*.jpg"),
                *[OUT / (k + ".mp4") for k in KEYS],
                ROOT / "data" / "reference.mp4",
                *ROOT.glob("*.csv"),
                *ROOT.glob("*.md"),
                *ROOT.glob("*.part.json"),
                ROOT / "blind.html",
                ROOT / "LICENSE",
            ]
        ):
            z.write(p, p.name)
    assert dest.stat().st_size <= 25000000
    print(dest.name, dest.stat().st_size)


if __name__ == "__main__":
    for op in sys.argv[1:] or [*KEYS, "details", "pack"]:
        if op == "pack":
            pack()
        elif op == "details":
            details()
        elif op in KEYS:
            clip(op)
        else:
            raise ValueError(op)
