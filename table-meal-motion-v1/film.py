"""Re-render the six silent demonstrations and assemble four sequence sheets."""

from render import Plan, ROOT, SCENES, frame, Image, np
import sys, subprocess as sp, time
from concurrent.futures import ProcessPoolExecutor


def paint(k):
    a = Plan(k)
    start = time.time()
    out = ROOT / "work/clips"
    out.mkdir(exist_ok=True, parents=True)
    n = list(SCENES).index(k) + 1
    clip = out / f"{n:02}.mp4"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1344x756",
        "-r",
        str(a.fps),
        "-i",
        "-",
        "-filter_threads",
        "1",
        "-an",
        "-vf",
        "scale=960:540:flags=area,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "1",
        "-g",
        "24",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        str(clip),
    ]
    ids = [round(t * a.fps) for t in a.keys]
    with sp.Popen(args, stdin=sp.PIPE) as stream:
        for i in range(len(a.t)):
            im = frame(a, i, 1344, threads=1)
            stream.stdin.write(im.tobytes())
            if i in ids:
                Image.fromarray(im).save(out / f"{k}-{ids.index(i)}.png", compress_level=1)
        stream.stdin.close()
        if stream.wait():
            raise ValueError(k)
    wide = frame(a, ids[2], 1344, 2, True, threads=1)
    Image.fromarray(wide).save(out / f"{k}-wide.png", compress_level=1)
    print(k, len(a.t), round(time.time() - start, 2), clip.stat().st_size, flush=True)


def sheets():
    out = ROOT / "work/clips"
    for n, keys in enumerate(
        [
            ["dip", "split"],
            ["offer", "drink"],
            ["decant", "wash"],
            ["dip", "split", "offer", "decant", "drink", "wash"],
        ]
    ):
        seq = [(k, "wide") for k in keys] if n == 3 else [(k, j) for k in keys for j in range(4)]
        grid = Image.new(
            "RGB", (896 * 2 + 42, 504 * (len(seq) // 2) + 14 * (len(seq) // 2 + 1)), (241, 230, 210)
        )
        for i, (k, j) in enumerate(seq):
            with Image.open(out / f"{k}-{j}.png") as im:
                grid.paste(
                    im.resize((896, 504), Image.Resampling.LANCZOS), (14 + i % 2 * 910, 14 + i // 2 * 518)
                )
        grid.save(out / f"{n + 1:02}.jpg", quality=83, subsampling=2)


if __name__ == "__main__":
    if sys.argv[1:] != ["sheets"]:
        with ProcessPoolExecutor(3) as jobs:
            list(jobs.map(paint, sys.argv[1:] or SCENES))
    if not sys.argv[1:] or "sheets" in sys.argv:
        sheets()
