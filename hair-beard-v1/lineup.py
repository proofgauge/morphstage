"""Ten masked queries and fifteen candidates. Match silhouettes alone."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from hair import Hair
import csv, argparse
from gallery import OUT

ROSTER = [
    ("M29", None),
    ("M27", "B01"),
    ("F03", None),
    ("F19", None),
    ("E01", "B13"),
    ("C07", None),
    ("M14", "B05"),
    ("M25", None),
    ("F15", None),
    ("M26", "B17"),
    ("C02", None),
    ("E05", "B18"),
    ("M19", "B11"),
    ("M10", None),
    ("M28", "B08"),
]


def head(code, b, angle, t=0):
    h = Hair(code, b)
    v = h.frame(t, "breeze")
    mask = np.array(
        h.render(
            v,
            width=172,
            height=196,
            span=374,
            az=angle,
            elev=3,
            center=(0, 1593, 43),
            aa=2,
            mode=1,
        )
    )[:, :, 0]
    # Standardized crop from top of hair to bottom of chin. No shoulders.
    top = np.where((mask < 128).sum(axis=1) > 1)[0][0]
    rect = Image.fromarray(mask[top:149])
    reduced = rect.resize(
        (max(1, round(118 * rect.width / rect.height)), 118), Image.Resampling.BOX
    )
    a = Image.new("L", (174, 118), 255)
    a.paste(reduced, ((174 - reduced.width) // 2, 0))
    return np.asarray(a) < 128


def lineup(seed):
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(ROSTER))
    q = rng.choice(len(order), 10, replace=False)
    candidates = [head(*ROSTER[k], 20) for k in order]
    queries = [
        head(*ROSTER[order[k]], 25 if i % 2 else 16, 0.79 + i * 0.12)
        for i, k in enumerate(q)
    ]
    ref = Image.new("L", (15 * 186 + 34, 492), 255)
    draw = ImageDraw.Draw(ref)
    font = ImageFont.load_default(size=31)
    for r, (arr, ids) in enumerate(
        [(candidates, list(map(str, range(1, 16)))), (queries, list("ABCDEFGHIJ"))]
    ):
        for j, p in enumerate(arr):
            x, y = 23 + j * 186 + r * 461, 35 + r * 241
            ref.paste(Image.fromarray((~p).astype("uint8") * 255), (x, y))
            draw.text((x + 76, y + 128), ids[j], font=font, fill=0)
    draw.rectangle((10, 222, ref.width - 11, 224), fill=150)
    draw.rectangle((45, 276, 50, 393), fill=0)
    OUT.mkdir(exist_ok=True)
    ref.save(OUT / "lineup.png", dpi=(300, 300))
    with open("matching.csv", "w") as f:
        c = csv.writer(f, lineterminator="\n")
        c.writerow("item answer predicted IoU runner_up".split())
        for i, p in enumerate(queries):
            scores = [np.sum(p & r) / np.sum(p | r) for r in candidates]
            c.writerow(
                [
                    chr(65 + i),
                    1 + q[i],
                    np.argmax(scores) + 1,
                    max(scores),
                    sorted(scores)[-2],
                ]
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=918)
    lineup(ap.parse_args().seed)
