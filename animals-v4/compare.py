"""Three isolated working copies, same camera lens and projected animal height."""

import csv, sys, subprocess, random
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import minimum_filter, maximum_filter


def views(root, folder):
    sys.path.insert(0, str(root.resolve()))
    from render import Engine, Animal

    eng = Engine()
    folder.mkdir()
    for kind in ["sheep", "donkey", "pack"]:
        sheep = kind == "sheep"
        speed = 0.9 if sheep else 1.04
        a = Animal(
            "sheep" if sheep else "donkey",
            weight=55 if sheep else 185,
            age=3 if sheep else 6,
            wool=0.79,
            dirty=0.29,
            seed=5,
            load="pack" if kind == "pack" else "none",
        )
        h = a.s.height
        for number in range(3 if sheep else 1):
            t = 0.32 if sheep else 0.51
            v, f, r = a.evaluate(t, speed=speed)
            target = h * np.array([r["travel"] + 0.16, 0, 0.621 if sheep else 0.788])
            eye = target + h * np.array([0.54, -4.89, 0.31])
            span = 3.84 if sheep else 4.35

            def shot(s, mode):
                return eng.draw(
                    v,
                    f,
                    eye,
                    target,
                    s * h,
                    h,
                    640,
                    360,
                    2 if mode else 6,
                    quality=2,
                    mask=mode,
                    light=number,
                )

            for k in range(6):
                pix = np.asarray(shot(span, 1))[:, :, 0]
                rows = np.flatnonzero((pix < 128).any(1))
                height = rows[-1] - rows[0] + 1
                if abs(height - 216) <= 1:
                    break
                span *= height / 216
            assert abs(height - 216) <= 1
            im = shot(span, 0)
            im.save(folder / (kind + str(number) + ".png"))
            if sheep:
                crop = im.crop((243, 127, 350, 195))
                crop.save(folder / ("patch" + str(number) + ".png"))
            print(root.name, kind, number, height, flush=True)


def compare(old, previous, out):
    out.mkdir(exist_ok=True)
    for i, root in enumerate([old, previous, Path(".")]):
        subprocess.run(
            [sys.executable, "-I", __file__, "single", root, out / f"v{i+2}"],
            check=True,
        )
    rng = random.Random(619)
    cards = []
    with (out / "comparison.csv").open("x") as stream:
        tab = csv.writer(stream, lineterminator="\n")
        tab.writerow("revision light dark_pits mean_luma deviation".split())
        for light in range(3):
            for rev in [2, 3, 4]:
                im = np.array(Image.open(out / f"v{rev}" / f"patch{light}.png"))
                g = im @ [0.2126, 0.7152, 0.0722]
                # Dark fragments compared with their immediate 5 by 5 neighbourhood.
                pits = (maximum_filter(g, 5) - g > 45) & (
                    g < 0.71 * maximum_filter(g, 5)
                )
                tab.writerow(
                    [rev, light, int(pits.sum()), round(g.mean(), 2), round(g.std(), 2)]
                )
    for item in ["sheep0", "sheep1", "sheep2", "donkey0", "pack0"]:
        for rev in [2, 3]:
            if item != "sheep0" and rev == 2 and not item.startswith("sheep"):
                continue
            pair = [rev, 4]
            rng.shuffle(pair)
            for order in [pair, pair[::-1]]:
                cards.append((item, order))
    rng.shuffle(cards)
    folder = out / "blind"
    folder.mkdir()
    with (out / "answers.csv").open("x") as stream:
        log = csv.writer(stream)
        log.writerow(["plate", "case", "left", "right"])
        for j, (item, pair) in enumerate(cards, 1):
            both = Image.new("RGB", (1288, 360), (50, 51, 52))
            for k, rev in enumerate(pair):
                both.paste(Image.open(out / f"v{rev}" / (item + ".png")), (648 * k, 0))
            both.save(folder / f"{j:02d}.jpg", quality=87, optimize=True)
            log.writerow([j, item, *pair])


if __name__ == "__main__":
    if sys.argv[1] == "single":
        views(*map(Path, sys.argv[2:]))
    else:
        compare(*map(Path, sys.argv[1:]))
