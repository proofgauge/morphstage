"""Tests on decoded video, then build an offline review folder and an archive."""

import json
import subprocess as sp
import sys
import zipfile
import numpy as np
from street import ROLES, MODES, ROOT, FPS
from movies import SHOW
from cards import TITLES
from audit import write

LABELS = [
    "歩く",
    "水がめ",
    "薪",
    "かご",
    "売り手",
    "買い手",
    "立ち話",
    "付き添い",
    "子ども",
    "年配の人",
    "待つ人",
    "戸口",
    "枝",
    "太鼓",
    "両手を上げる",
]
ACTIONS = {
    "brake": "立ち止まる",
    "pass": "追い越す",
    "lead": "手を引く",
    "follow": "杖をつく",
    "wait": "振り返って待つ",
}


def panel():
    gallery = []
    for k, name in zip(MODES, TITLES):
        read = json.loads((ROOT / "points" / (k + ".json")).read_text())
        with np.load(ROOT / "points" / (k + ".npz"), allow_pickle=False) as src:
            xy = np.rint(src["xyz"][:240, :, 0, :2] * 100).astype(int).tolist()
        actors = []
        focus = None
        for a in read["people"]:
            label = LABELS[ROLES.index(a["role"])]
            if a["action"]:
                label += "　" + ACTIONS[a["action"]]
            if a["lamp"]:
                label += "　油皿"
            if a["action"] == "pass":
                focus = a["id"]
            actors.append([label, int(a["lane"])])
        outline = [[round(100 * x), round(100 * y), round(100 * w)] for x, y, z, w in read["road"]["line"]]
        assert focus is not None
        gallery.append(
            dict(
                name=name, count=len(actors), src=k + ".mp4", actors=actors, pts=xy, line=outline, focus=focus
            )
        )
    html = (
        (ROOT / "src/player.html.in")
        .read_text()
        .replace("__DATA__", json.dumps(gallery, ensure_ascii=False, separators=(",", ":")))
    )
    SHOW.mkdir(exist_ok=True)
    (SHOW / "index.html").write_text(html)


def cues(k, people, samples):
    """Count only the visible part of each person in the final depth buffer."""
    area = samples[:, 2:-1] / 4
    large = area >= 1800
    flame = samples[:, -1] / 4

    def count(role):
        return large[:, [p["id"] for p in people if p["role"] == role]].sum(1)

    def pairs(role, lamp=False):
        total = np.zeros(len(area), int)
        for p in people:
            if p["role"] == role and (not lamp or p["lamp"]):
                total += large[:, p["id"]] & large[:, p["peer"]]
        return total

    # Compare the same combinations in every shot. No setting or time metadata is used here.
    signals = np.column_stack([
        count("water") >= 2,
        pairs("sell") >= 1,
        (pairs("escort", lamp=True) >= 1) & (count("wood") >= 1) & (flame >= 12),
        (count("palm") >= 1) & (count("dance") >= 1) & (count("drum") >= 1),
    ])
    expected = np.array([k == name for name in MODES])
    assert (signals == expected).all(), (k, np.where(signals != expected))
    rows = []
    for t in range(10):
        window = slice(t * FPS, (t + 1) * FPS)
        rows.append([k, t, *signals[window].sum(0), flame[window].min()])
    return rows


def verify(k):
    src = SHOW / (k + ".mp4")
    meta = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                str(src),
            ]
        )
    )
    (track,) = meta["streams"]
    ts = np.array([float(f["best_effort_timestamp_time"]) for f in meta["frames"]])
    assert track["avg_frame_rate"] == "24/1" and abs(float(track["duration"]) - 10) < 1.0e-6
    assert len(ts) == 240 and abs(ts - np.arange(240) / FPS).max() < 1.0e-6
    size = track["width"], track["height"]
    assert size == (960, 540) and track["codec_name"] == "h264"
    people = json.loads((ROOT / "points" / (k + ".json")).read_text())["people"]
    samples = np.loadtxt(SHOW / (k + ".csv"), skiprows=1, delimiter=",")
    assert samples.shape == (len(ts), len(people) + 3)
    assert np.array_equal(samples[:, 0], np.arange(len(ts)))
    cues_by_second = cues(k, people, samples)

    def seen(roles):
        visible = samples[:, 2:-1][:, [a["role"] in roles for a in people]]
        return int((visible > 150).any(1).sum())

    signals = {
        "draw": ["water"],
        "market": ["sell", "buy"],
        "home": ["escort", "child"],
        "feast": ["drum", "palm", "dance"],
    }
    frames = seen(signals[k])
    assert frames >= 120, (k, frames)
    peak = flicker = 0
    prev = diff = None
    with sp.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "2",
            "-i",
            str(src),
            "-vf",
            "format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    ) as pipe:
        for i in range(240):
            data = np.frombuffer(pipe.stdout.read(size[0] * size[1]), dtype="u1")
            assert data.size == size[0] * size[1]
            if i:
                d = np.subtract(data, prev, dtype=np.int16)
                peak = max(peak, abs(d).mean() / 255)
                if i > 1:
                    flicker = max(
                        flicker, ((np.minimum(abs(d), abs(diff)) >= 38) & (abs(diff + d) <= 10)).mean()
                    )
                diff = d
            prev = data
    assert pipe.returncode == 0 and peak < 0.06 and flicker < 0.005, (k, peak, flicker)
    return [k, len(people), *size, len(ts), frames, round(peak, 7), round(flicker, 7), src.stat().st_size], cues_by_second


def archive():
    out = ROOT / "preview/street.zip"
    out.parent.mkdir(exist_ok=True)
    rows, cues_by_clip = zip(*(verify(k) for k in MODES))
    write(
        ROOT / "results/cues.csv",
        "mode second water_carriers trade_pair family_lamp_wood procession min_visible_flame_px",
        [row for clip in cues_by_clip for row in clip],
    )
    write(
        ROOT / "results/video.csv",
        "mode n width height frames signature_frames peak_delta double_change bytes",
        rows,
    )
    print(*rows, sep="\n")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
        z.write(SHOW / "index.html", "index.html")
        for k in MODES:
            z.write(SHOW / (k + ".mp4"), k + ".mp4")
        for name in ("LICENSE", "SOURCES.md"):
            z.write(ROOT / name, name)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
    assert out.stat().st_size <= 25_000_000
    print(out.name, out.stat().st_size)


if __name__ == "__main__":
    panel()
    if "--panel" not in sys.argv:
        archive()
