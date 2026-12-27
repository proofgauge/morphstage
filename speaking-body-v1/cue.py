"""Speech event analysis and independent gesture timing. Times are seconds."""

import numpy as np
from pathlib import Path
import wave

KINDS = ("tell", "ask", "teach", "pray", "scold", "comfort")
JP = ("語る", "問う", "言いきかせる", "祈る", "しかる", "なぐさめる")
ROOT = Path(__file__).resolve().parent
FPS = 24
# Each motif is a sequence of genuinely different arm configurations.
MOTIFS = {
    "tell": "trace show turn frame outward offer explain raise lower gather count compare listen separate",
    "ask": "wonder spread balance open sideways offer compare trace raise gather turn upturn reach away",
    "teach": "index count explain hold compare frame gather direct trace lower show open sweep offer",
    "pray": "implore lift receive open gather hold show bless reach praise inward elevate still broad",
    "scold": "check direct down halt point insist count spread open away sweep raise hold index",
    "comfort": "heart reach soften offer embrace low gather bless still frame show open trace welcome",
}


def readvoice(filename):
    with wave.open(str(filename), "rb") as f:
        if f.getsampwidth() != 2 or f.getnchannels() not in (1, 2):
            raise ValueError("PCM16 mono/stereo WAV required")
        x = (
            np.frombuffer(f.readframes(f.getnframes()), "<i2")
            .reshape(-1, f.getnchannels())
            .astype(float)
            .mean(1)
            / 32768
        )
        rate = f.getframerate()
    if rate < 8000 or not len(x):
        raise ValueError("invalid audio")
    return x, rate


def analyze(x, fs, spec):
    mode = spec["intent"]
    if mode not in KINDS:
        raise ValueError("intent")
    end = len(x) / fs
    words = []
    last = 0
    for w in spec["words"]:
        a, b = float(w["start"]), float(w["end"])
        who = int(w.get("who", 0))
        if not (0 <= a < b <= end + 0.00001 and a + 1e-6 >= last and who in [0, 1] and w["word"].strip()):
            raise ValueError("word order, speaker or duration")
        last = b
        if not np.isfinite(w.get("stress", 0)):
            raise ValueError("stress")
        y = x[round(a * fs) : round(b * fs)]
        if len(y) < 1:
            raise ValueError("empty word")
        width = max(1, round(fs * 0.025))
        rms = np.sqrt(np.mean(y * y))
        peak = np.sqrt(np.max(np.add.reduceat(y * y, np.arange(0, len(y), width)) / width))
        d = min(0.6, b - a)
        score = (0.57 * peak + 0.43 * rms) * d**0.29
        if (
            w["word"].lower()
            in "the to a an at it on we i and was of is in with us this or can that for my".split()
        ):
            score *= 0.56
        score *= np.clip(1 + w.get("stress", 0), 0.1, 4.0)
        words.append(dict(w, start=a, end=b, who=who, power=float(rms), emphasis=float(score)))
    if not words:
        raise ValueError("no word times")
    return words


def schedule(words, kind, end, random_seed=None):
    quiet = kind in ("tell", "pray", "comfort")
    # One peak per breath group, then fill spaced gaps for emphatic speech.
    groups = []
    turns = []
    for w in words:
        change = not groups or w["who"] != groups[-1][-1]["who"]
        if change:
            turns.append((w["start"], w["who"]))
        if (
            change
            or w["start"] - groups[-1][0]["start"] >= 3.75
            or w["start"] - groups[-1][-1]["end"] > 0.52
        ):
            groups.append([])
        groups[-1].append(w)
    picked = []

    def add(w, spacing):
        q = w["start"]
        if w["emphasis"] < 1e-5 or q < 0.28 or q > end - 1.14:
            return
        if any(abs(p["start"] - q) < spacing for p in picked):
            return
        # The quiet minimum of 3.47 s between peaks enforces three in 10 s.
        picked.append(w)

    top = []
    for g in groups:
        if len(g) < 3 or g[-1]["end"] - g[0]["start"] < 1.13:
            continue
        choices = [w for w in g if 0.28 <= w["start"] <= end - 1.14]
        if choices:
            top.append(max(choices, key=lambda w: w["emphasis"]))
    for w in sorted(top, key=lambda w: -w["emphasis"]):
        add(w, 3.47 if quiet else 2.01)
    if not quiet or not picked:
        for w in sorted(words, key=lambda w: -w["emphasis"]):
            if any(w in g and g[-1]["end"] - g[0]["start"] < 1.13 for g in groups):
                continue
            add(w, 3.47 if quiet else 2.24)
    marks = []
    motifs = MOTIFS[kind].split()
    for i, w in enumerate(sorted(picked, key=lambda w: w["start"])):
        lead = [0.254, 0.214, 0.28, 0.232, 0.264][i % 5]
        q = w["start"]
        j = i % len(motifs)
        # 14 slots separated by >=2.01 s. Different phrases rotate the addressing side.
        if marks and any(p["motif"] == motifs[j] and q - p["accent"] < 30.31 for p in marks[-16:]):
            continue
        span = {"pray": 2.96, "scold": 1.93, "tell": 2.28, "comfort": 2.38}.get(kind, 1.86)
        start = q - lead
        span = min(span, end - start - 0.051)
        marks.append(
            dict(
                who=w["who"],
                word=w["word"],
                accent=q,
                start=start,
                span=span,
                motif=motifs[j],
                score=w["emphasis"],
            )
        )
    if random_seed is not None:
        r = np.random.default_rng(random_seed)
        for i, m in enumerate(marks):
            lo = marks[i - 1]["start"] + marks[i - 1]["span"] + 0.04 if i else 0.08
            hi = end - sum(v["span"] + 0.045 for v in marks[i:])
            m["start"] = r.uniform(lo, max(lo, hi))
    return marks, turns
