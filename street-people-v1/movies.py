"""Draw the first 240 frames of each density preset and record render times."""

import csv
import subprocess as sp
import sys
from time import perf_counter
from street import ROOT, MODES, FPS, make

SHOW = ROOT / "work" / "walks2"


def clip(k, width=960):
    g = make(k)
    SHOW.mkdir(exist_ok=True)
    args = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-s",
        f"{width}x{width * 9 // 16}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(SHOW / (k + ".mp4")),
    ]
    rows = []
    with sp.Popen(args, stdin=sp.PIPE) as enc:
        for i in range(10 * FPS):
            start = perf_counter()
            pixels = g.frame(i, width, 2)
            rows.append([i, round(perf_counter() - start, 6), *g.visible, g.flame_samples])
            enc.stdin.write(pixels)
            if i % 60 == 59:
                print(k, i + 1, flush=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("encoding failed")
    fills = g.refreshes()
    assert (fills[g.data[:, 1] == 0] <= 31).all()
    with (SHOW / (k + ".csv")).open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["frame", "seconds"] + [str(i) for i in range(g.n)] + ["flame_samples"])
        writer.writerows(rows)
    print(k, g.n, (SHOW / (k + ".mp4")).stat().st_size, flush=True)


if __name__ == "__main__":
    for mode in sys.argv[1:] or MODES:
        clip(mode)
