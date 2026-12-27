"""Draw paired views using a compiled, local v1 and the current release."""

from pathlib import Path
import sys, subprocess
import numpy as np
from PIL import Image
import csv

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "work" / "show"
BASE = ROOT / "work" / "before"


def shots():
    from film import camera

    # The same eye, target, tick, exposure and output dimensions on both sides.
    return [
        ("01-bolt", "roll", 0, ([0.44, -0.98, 0.231], [0.158, -0.448, 0.095], 44)),
        ("02-arms", "arms", 64, ([0.208, 0.02, 1.216], [0.015, 0.946, 1.133], 49)),
        ("02-shoulder", "shoulder", 114, ([-0.523, 1.32, 1.514], [0, 2.20, 1.29], 54)),
        ("02-edge", "fold", 190, ([2.424, -0.921, 0.154], [2.075, -0.388, 0.024], 39)),
        ("03-end", "dawn", 0, ([-0.487, -0.578, 0.283], [-0.22, -0.016, 0.047], 53)),
        ("04-sun", "dawn", 190, ([0.86, -1.56, 1.79], [0.975, 0, 0.04], 51)),
        ("05-hands-roll", "roll", 74, camera("roll", 74 / 48)),
        ("05-hands-fold", "fold", 78, camera("fold", 78 / 48)),
        ("05-hands-spread", "spread", 58, camera("spread", 58 / 48)),
    ]


def draw(version, chosen):
    if version == "before":
        sys.path.insert(0, str(BASE))
    from film import decode, render, layout, save

    OUT.mkdir(exist_ok=True, parents=True)
    for label, k, i, cam in shots():
        # For tight hand views the v2 camera is recorded below for both releases.
        if chosen and label not in chosen:
            continue
        if label.startswith("05-"):
            import json

            cam = json.loads((ROOT / "work" / (label + ".json")).read_text())
        v = next(x for j, x in enumerate(decode(k)) if j == i)
        im = render(k, i, v, layout(k), 1280, 720, 4, 10, cam)
        save(OUT / (label + "-" + version + ".jpg"), im)
        print(label, version, flush=True)
    if chosen and "flux" not in chosen:
        return
    cam = ([0.98, -0.00005, 15], [0.98, 0, 0], np.rad2deg(2 * np.arctan(0.9 / 15)))
    v = next(x for j, x in enumerate(decode("dawn")) if j == 190)
    px = render("dawn", 190, v, layout("dawn"), 1152, 512, 6, 10, cam)
    Image.fromarray(px).save(OUT / ("flux-" + version + ".png"))


def flux():
    rows = []
    for version in ["before", "after"]:
        im = np.array(Image.open(OUT / ("flux-" + version + ".png")).convert("L"), float)
        a, b = im.shape
        win = np.hanning(a)[:, None] * np.hanning(b)[None, :]
        p = abs(np.fft.fft2(win * (im - (win * im).sum() / win.sum()))) ** 2
        u = np.fft.fftfreq(b, 1 / 640)[None, :]
        v = np.fft.fftfreq(a, 1 / 640)[:, None]
        r = np.hypot(u, v)
        p[(r < 2) | (r >= 24)] = 0
        p *= 100 / p.sum()
        # Include the conjugate component in the score.
        ii, jj = np.unravel_index(np.argmax(p), p.shape)
        band = np.histogram(r, bins=np.arange(2, 25, 1), weights=p)[0]
        row = [
            version,
            round(u[0, jj], 5),
            round(v[ii, 0], 5),
            round(p.max() * 2, 4),
            np.argmax(band) + 2,
            round(band.max(), 4),
        ]
        print(row)
        rows.append(row)
    with (ROOT / "frequency.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "version fx_cpm fy_cpm peak_pair_pct strongest_band_lower_cpm band_pct".split()
        )
        writer.writerows(rows)


def comparison(chosen=()):
    import json

    for label, k, i, c in shots():
        if label.startswith("05-"):
            (ROOT / "work" / (label + ".json")).write_text(json.dumps(c))
    for side in ["before", "after"]:
        subprocess.run([sys.executable, __file__, side, *chosen], check=True)
    flux()


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] in ["before", "after"]:
        draw(sys.argv[1], sys.argv[2:])
    else:
        comparison(sys.argv[1:])
