"""Measure the rendered frames, without adding copies of media to source."""

import csv
from hashlib import sha256
import json
import subprocess as sp
import numpy as np
from gallery import OUT


def measure(index):
    path = OUT / f"wind-{index}.mp4"
    meta = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_frames",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    assert len(meta["streams"]) == 1 and len(meta["frames"]) == 96
    assert meta["streams"][0]["avg_frame_rate"] == "24/1"
    assert all(
        abs(float(frame["best_effort_timestamp_time"]) - i / 24) < 0.000001
        for i, frame in enumerate(meta["frames"])
    )
    assert abs(float(meta["streams"][0]["duration"]) - 4) < 0.000001
    prev = None
    peak_area = peak_mean = 0
    hashes = set()
    lut = np.arange(256, dtype="f") / 255
    lut = np.where(lut <= 0.04045, lut / 12.92, ((lut + 0.055) / 1.055) ** 2.4)
    with sp.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    ) as proc:
        for _ in range(96):
            data = proc.stdout.read(768 * 480 * 3)
            hashes.add(sha256(data).digest())
            rgb = np.frombuffer(data, dtype=np.uint8).reshape(480, 768, 3)
            y = lut[rgb] @ np.asarray([0.2126, 0.7152, 0.0722], "f")
            if prev is not None:
                diff = abs(y - prev)
                peak_area = max(peak_area, np.mean(diff >= 0.10))
                peak_mean = max(peak_mean, diff.mean())
            prev = y
        assert not proc.stdout.read(1) and proc.wait() == 0
    print(index, len(hashes), peak_area, peak_mean, flush=True)
    assert len(hashes) == 96 and peak_area < 0.15 and peak_mean < 0.05
    return [index, 96, 24, 4, len(hashes), peak_area, peak_mean]


if __name__ == "__main__":
    with open("frames.csv", "w") as f:
        c = csv.writer(f, lineterminator="\n")
        c.writerow(
            "index frames fps seconds unique max_fraction_delta_0.1 max_mean_delta".split()
        )
        for i in range(1, 5):
            c.writerow(measure(i))
