"""First prototype. Gate on measured section widths, not a bounding box of the model."""

import json

import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import find_peaks

from assemble import ROOT, build, mesh, parts
from cut import C, S, vec
from fit import Audit


def section(data, y):
    p, _, _, _, f = mesh.collect(data)
    tr = p[f]
    a, b = tr, np.roll(tr, 1, axis=1)
    cross = (a[:, :, 1] <= y) != (b[:, :, 1] <= y)
    aa, bb = a[cross], b[cross]
    return aa + (bb - aa) * ((y - aa[:, 1]) / (bb[:, 1] - aa[:, 1]))[:, None]


def pieces(query):
    return [
        t
        for name, group in parts.items()
        if query(name)
        for g in group.values()
        for t in g
    ]


def overlay(path):
    # Orthographic in metres. Draw contours on top of each other with a 10 cm grid.
    out = Image.new("RGB", (860, 1920), "#faf8f2")
    draw = ImageDraw.Draw(out)

    def uv(p):
        return np.round(425 + p[..., 2] * 1000).astype(int), np.round(
            1820 - p[..., 1] * 1000
        ).astype(int)

    for x in range(25, 860, 100):
        draw.line((x, 0, x, 1919), "#dedad2")
    for y in range(20, 1920, 100):
        draw.line((0, y, 859, y), "#dedad2")
    for test, col in [
        (lambda k: k.startswith("Body."), "#056a73"),
        (lambda k: k in ("Tunic", "Turn", "Neckline", "Belt"), "#aa4223"),
    ]:
        p, _, _, _, f = mesh.collect(pieces(test))
        x, y = uv(p)
        mask = Image.new("L", out.size)
        fill = ImageDraw.Draw(mask)
        for v in np.stack([x, y], 1)[f]:
            fill.polygon(tuple(v.ravel().tolist()), 255)
        m = np.array(mask) > 0
        boundary = m & ~(
            np.roll(m, 1, axis=0)
            & np.roll(m, -1, axis=0)
            & np.roll(m, 1, axis=1)
            & np.roll(m, -1, axis=1)
        )
        for j, i in np.argwhere(boundary):
            draw.ellipse((i - 2, j - 2, i + 2, j + 2), fill=col)
    out.save(path)


def run():
    m = build("grey_monk_down")
    actor = lambda k: k.startswith("Body.")

    def width(test):
        return float(100 * np.ptp(section(pieces(test), 1.4)[:, 0]))

    body = width(actor)
    cape = width(lambda k: not actor(k))
    arm = width(lambda k: k == "Sleeves")
    rear = -m.outer[:, :, 2].min(1)
    fullness = 100 * (rear[27:33].max() - rear[34])
    drops = 100 * np.ptp(rear[46:-2])
    stats = []
    for j in range(13, 51):
        f = np.sum((m.outer[34 + j] - m.bare[j]) * vec(S, 0, C), axis=1)
        nd = len(f)
        r, d = find_peaks(np.tile(f, 3), prominence=0.005)
        depth = 100 * d["prominences"][(r >= nd) & (r < nd * 2)]
        stats.append([len(depth), depth.min(), depth.max()])
    values = np.array(stats)
    rings = sum(np.all(np.abs(q) > 1e-8, axis=1).sum() for q in m.flex.values())
    abduction = max(
        np.degrees(np.arctan2(abs(b[0] - a[0]), a[1] - b[1]))
        for a, b, _ in m.hands.values()
    )
    hit = Audit().contact(True)
    summary = {
        "body_cm": body,
        "garment_cm": cape,
        "ease_cm": cape - body,
        "sleeve_cm": arm,
        "upper_arm_deg": abduction,
        "waist_cm": fullness,
        "back_range_cm": drops,
        "folds_min": values[:, 0].min(),
        "folds_max": values[:, 0].max(),
        "depth_min_cm": values[:, 1].min(),
        "depth_max_cm": values[:, 2].max(),
        "sleeve_rings": int(rings),
        "contact": hit,
    }
    s = json.dumps(summary, indent=2)
    print(s)
    assert 4 <= cape - body <= 6 and 4 <= arm - body <= 6 and abduction < 13
    assert 3 <= fullness <= 6 and drops < 1.8
    assert values[:, 0].min() >= 6 and values[:, 0].max() <= 14
    assert values[:, 1].min() >= 3 and values[:, 2].max() <= 8
    assert rings == 0 and hit == 0
    (ROOT / "first.json").write_text(s + "\n")
    overlay(ROOT / "back.png")


if __name__ == "__main__":
    run()
