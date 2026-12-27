"""Build and encode the six ten-second demonstrations, retaining uncompressed frames locally."""

from assembly import *

SHOW = ROOT / "work" / "demo"


def encode(tag, width, crf=19):
    file = SHOW / (tag + ".mp4")
    raw = ROOT / "work" / (tag + ".rgb")
    h = width * 9 // 16
    assert raw.stat().st_size == width * h * 3 * TICKS
    sp.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-r",
            str(FPS),
            "-s",
            f"{width}x{h}",
            "-pixel_format",
            "rgb24",
            "-i",
            str(raw),
            "-an",
            "-vcodec",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "fast",
            "-threads",
            "4",
            "-crf",
            str(crf),
            "-movflags",
            "+faststart",
            str(file),
        ],
        check=True,
    )
    return file.stat().st_size


def video(key, count):
    SHOW.mkdir(parents=True, exist_ok=True)
    tag = key + str(count)
    g = make(key, count)
    width = 1280 if key == "terrace" else 960 if count >= 80 else 896
    frames = []
    t = time.perf_counter()
    with (ROOT / "work" / (tag + ".rgb")).open("wb") as f:
        for i in range(TICKS):
            start = time.perf_counter()
            image = g.frame(i, width, 2)
            seconds = time.perf_counter() - start
            image.tofile(f)
            frames.append([seconds, *g.visible[:, 1]])
            if i % 48 == 47:
                print(tag, i + 1, round(time.perf_counter() - t, 2), flush=True)
    np.savetxt(ROOT / "work" / (tag + ".csv"), np.array(frames), fmt="%.6f", delimiter=",")
    print(tag, "bytes", encode(tag, width), flush=True)


if __name__ == "__main__":
    for k, n in CASES:
        if len(sys.argv) == 1 or k + str(n) in sys.argv:
            video(k, n)
