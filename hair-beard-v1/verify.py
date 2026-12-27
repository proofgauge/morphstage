"""Regenerate cards, check every style, exercise the strand cache."""

import argparse, ast, csv, json, hashlib
from time import perf_counter
from collections import Counter
import importlib
from pathlib import Path
import os
import numpy as np
from hair import Hair, STYLES, prepare, drive, ROOT, body

WORLDS = {"J": "bible", "R": "bible", "S": "7c", "H": "medieval", "N": "modern"}
NAMES = {"J": "1世紀のユダヤ", "R": "ローマ", "S": "7世紀", "H": "中世", "N": "現代"}
KINDS = {
    "M": "髪 hair",
    "F": "髪 hair",
    "C": "子どもの髪 hair",
    "E": "薄毛 hair",
    "B": "ひげ beard",
}


def card(code, hair):
    r = STYLES[code]
    low = np.min(hair.base[:, :, :3] - hair.base[:, :, 3:4], axis=(0, 1))
    high = np.max(hair.base[:, :, :3] + hair.base[:, :, 3:4], axis=(0, 1))
    return dict(
        name=code,
        kind="prop",
        ja=r["ja"],
        words=KINDS[code[0]].split() + [r["ja"], NAMES[r["era"]]],
        module="hair.py",
        call=f"Hair(code='{code}', beard=None, seed=17)",
        world=WORLDS[r["era"]],
        hours=["day", "dusk", "night"],
        size_m=((high - low) / 1000).tolist(),
        never=["未調整の別頭部への直接装着", "史実の断定"],
        **{
            "from": "Procedural fibres, MIT. Binding requires GNM Body 4.0, Apache-2.0. See SOURCES.md."
        },
    )


def load_card(path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    assert spec["module"] == "hair.py" and spec["name"] == path.name.split(".")[0]
    assert not any(k in spec for k in ("stand", "seat", "views"))
    args = ast.parse(spec["call"], mode="eval").body
    assert (
        isinstance(args, ast.Call)
        and isinstance(args.func, ast.Name)
        and args.func.id == "Hair"
        and not args.args
    )
    start = perf_counter()
    h = getattr(importlib.import_module("hair"), args.func.id)(
        **{k.arg: ast.literal_eval(k.value) for k in args.keywords}
    )
    elapsed = perf_counter() - start
    generated = card(spec["name"], h)
    assert np.allclose(
        generated.pop("size_m"), spec.pop("size_m"), atol=0.000005, rtol=0
    )
    assert spec == generated
    return h, elapsed


def check_weights():
    base = Path(os.environ.get("GNM_DIR", "assets/gnm"))
    for line in (ROOT / "runtime.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((base / name).read_bytes()).hexdigest() == digest


def test(write=False):
    assert Counter(k[0] for k in STYLES) == dict(M=30, F=20, C=10, E=6, B=20)
    assert sum(int(r["veil"]) for r in STYLES.values()) == 13
    check_weights()
    t = perf_counter()
    prepare()
    print("shared input and distance tables, seconds", perf_counter() - t, flush=True)
    folder = Path("cards")
    if write:
        folder.mkdir(exist_ok=True)
    with open("checks.csv", "w", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "code strands build_ms next_ms face_mm shoulder_mm veil_mm rest_mm change_mm".split()
        )
        for k in STYLES:
            path = folder / (k + ".part.json")
            if write:
                path.write_text(
                    json.dumps(card(k, Hair(k)), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            h, duration = load_card(path)
            depths = [h.depths(h.base)]
            d = []
            updates = []
            for motion, t in [
                ("walk", 0.78),
                ("turn", 0.92),
                ("breeze", 1.28),
                ("wind", 1.32),
                ("wind", 4.0),
            ]:
                start = perf_counter()
                p = h.frame(t, motion)
                updates.append(perf_counter() - start)
                assert np.array_equal(h.base[:, 0], p[:, 0]) and np.all(p[:, :, 3] > 0)
                depths.append(h.depths(p))
                d.append(
                    float(
                        np.max(np.linalg.norm(p[:, -1, :3] - h.base[:, -1, :3], axis=1))
                    )
                )
            measured = np.max(depths, axis=0)
            out.writerow(
                [
                    k,
                    len(p),
                    round(duration * 1000, 4),
                    round(np.median(updates) * 1000, 4),
                    *measured,
                    d[-1],
                    max(d),
                ]
            )
            if max(measured) > 3 or duration > 0.3 or d[-1] > 0.25:
                print("failure", k, measured, duration, d[-1], flush=True)
        assert len(list(folder.glob("*.part.json"))) == len(STYLES)
    with open("checks.csv") as f:
        table = list(csv.DictReader(f))
    for c in [
        "build_ms",
        "next_ms",
        "face_mm",
        "shoulder_mm",
        "veil_mm",
        "rest_mm",
        "change_mm",
    ]:
        print(c, max((float(r[c]), r["code"]) for r in table))
    assert all(
        float(r["build_ms"]) <= 300
        and float(r["rest_mm"]) <= 0.25
        and max(float(r[v + "_mm"]) for v in ("face", "shoulder", "veil")) <= 3
        for r in table
    )
    assert np.array_equal(Hair("M05", "B03").base, Hair("M05", "B03").base)
    assert abs(drive(5, "wind")).max() < 0.001
    assert np.allclose(Hair("E01").frame(5, "wind"), Hair("E01").base)
    for key, val in [("grey", -1), ("line", 31), ("fill", 2), ("kink", 1.1), ("mm", 0)]:
        try:
            Hair("M01", **{key: val})
        except ValueError:
            pass
        else:
            raise AssertionError(key)
    for mode in [0, 1]:
        p, n, f, m = body(mode)
        assert (
            np.isfinite(p).all()
            and np.isfinite(n).all()
            and f.min() >= 0
            and f.max() < len(p)
        )
    for motion in ["walk", "turn", "breeze", "wind"]:
        assert np.linalg.norm(drive(1, motion)) > 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    test(p.parse_args().write)
