"""Produce matching camera, timing control and silent-test source frames."""

from acting import *
from PIL import Image
import subprocess as sp, sys
from concurrent.futures import ProcessPoolExecutor


def encode(a, folder, k, alt):
    w = 1344
    h = 756
    index = KINDS.index(k)
    clip = folder / (f"{index + 1:02}" + (".alt" if alt else "") + ".mp4")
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
        f"{w}x{h}",
        "-r",
        "24",
        "-i",
        "-",
        "-i",
        "examples/" + k + ".wav",
        "-map_metadata",
        "-1",
        "-filter_threads",
        "1",
        "-vf",
        "scale=960:540:flags=area,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "1",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "112k",
        "-movflags",
        "+faststart",
        str(clip),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as f:
        for i in range(240):
            f.stdin.write(a.frame(i, w, 1, threads=1).tobytes())
        f.stdin.close()
        if f.wait():
            raise RuntimeError(k)
    print(k, alt, clip.stat().st_size, flush=True)


def run(k):
    folder = ROOT / "work" / "clips"
    folder.mkdir(parents=True, exist_ok=True)
    a = make(k)
    a.export(ROOT / "points" / (k + ".npz"))
    f = round((a.marks[0]["start"] + 0.465 * a.marks[0]["span"]) * FPS)
    for name, t, full in [
        (k, f, False),
        (k + "-wide", round((a.marks[-1]["start"] + 0.456 * a.marks[-1]["span"]) * FPS), True),
    ]:
        Image.fromarray(a.frame(t, 1504, 2, full, threads=1)).save(
            folder / (name + ".jpg"), quality=94, subsampling=0
        )
    encode(a, folder, k, False)
    b = make(k, 4124 + KINDS.index(k))
    assert np.array_equal(a.state[:, :, :28], b.state[:, :, :28])
    encode(b, folder, k, True)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as jobs:
        list(jobs.map(run, sys.argv[1:] or KINDS))
