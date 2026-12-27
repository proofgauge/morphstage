"""Four deterministic silent clips and frame-by-frame checks."""

from animal import *
from birds import Bird, birds
from motion import stride
import grazers
from verify import check
import time


def collection():
    specs = {
        "sheep": (dict(weight=55, wool=0.89), 0.9),
        "fat": (dict(weight=79, wool=0.96, seed=8), 0.86),
        "lean": (dict(weight=36, wool=0.31, seed=3), 0.86),
        "old": (dict(age=9, weight=46, dirty=0.78, wool=0.43, seed=17), 0.9),
        "ram": (dict(ram=True, weight=73, dirty=0.56, wool=0.77, seed=21), 0.94),
        "lamb": (dict(age=0.4, weight=19, dirty=0.17, seed=11), 0.86),
        "donkey": (dict(kind="donkey", weight=185), 1.22),
        "pack": (dict(kind="donkey", weight=185, load="pack"), 1.22),
        "lion": (dict(kind="lion", weight=184), 1.14),
        "lioness": (dict(kind="lion", weight=125, female=True, seed=19), 1.14),
    }
    specs.update({k: (dict(kind=k, weight=w), v) for k, (_, w, v) in grazers.defaults.items()})
    return specs


def individual(label, lod=1):
    if label in birds:
        return Bird(label), birds[label][1]
    opts, speed = collection()[label]
    return Animal(**opts, lod=lod), speed


def crossing():
    # Two staggered ranks and a donkey. Ten different silhouettes.
    rows = [
        ("ram", -2.89, 0.28, 73),
        ("sheep", -1.49, 0.39, 57),
        ("old", -0.31, 0.246, 46),
        ("fat", 1.087, 0.34, 79),
        ("lamb", 2.33, 0.37, 19),
        ("lean", -2.47, -0.62, 36),
        ("lamb", -1.37, -0.53, 17),
        ("fat", -0.079, -0.51, 69),
        ("sheep", 1.366, -0.58, 54),
        ("ram", 2.747, -0.58, 64),
        ("pack", -0.99, 1.59, 185),
    ]
    for i, (name, x, y, weight) in enumerate(rows):
        opts, _ = collection()[name]
        a = Animal(**{**opts, "weight": weight, "seed": i + 9}, lod=0.255 if i < 10 else 0.316)
        yield a, V([x - 2.25, y, 0]), (0.137 + i * 0.389) % 1


def group_frames(e, dest):
    animals = list(crossing())
    metrics = [
        dict(
            name=a.s.name,
            kg=round(55 * (a.s.height / 0.65) ** (1 / 0.26), 3)
            if not a.s.young and a.s.name == "sheep"
            else None,
            height_m=round(a.s.height, 5),
            stride_m=round(a.s.height * stride(a.s, 0.9), 6),
            slide=0.0,
            bone_change=0.0,
            jumps=0,
            fur_drift=0.0,
        )
        for a, _, _ in animals
    ]
    last = {}
    times = []
    for i in range(120):
        t = i / FPS
        chunks = []
        for j, (a, pos, offset) in enumerate(animals):
            v, f, r = a.evaluate(t, "walk", 0.9, 5, offset)
            h = a.s.height
            assert len(f) <= 60000 and v[:, 2].min() >= 0 and np.isfinite(v).all()
            support = {k: r["tips"][k] for k, leg in r["legs"].items() if leg[-1]}
            joints = V(
                [p for leg in r["legs"].values() for p in leg[:-1]]
                + [r["poll"], r["center"], *a.tail_points(r, t)]
            )
            assert 2 <= len(support) <= 3
            lengths = V(
                [
                    np.linalg.norm(np.diff([*leg[1:6], r["tips"][k]], axis=0), axis=1)
                    for k, leg in r["legs"].items()
                ]
            )
            stats = metrics[j]
            b = a.pieces[0][0]
            locked = (v[: len(b) : 17, :3] / h - r["center"]) @ r["tilt"]
            stats["fur_drift"] = max(
                stats["fur_drift"], float(np.linalg.norm(locked - b[::17, :3], axis=1).max() * h)
            )
            if i:
                prev, prior, baseline = last[j]
                for key in support.keys() & prev.keys():
                    stats["slide"] = max(
                        stats["slide"], float(h * np.linalg.norm(prev[key] - support[key]))
                    )
                stats["bone_change"] = max(
                    stats["bone_change"], float(np.max(abs(lengths / baseline - 1)))
                )
                if np.linalg.norm(joints - prior, axis=1).max() * h > 6.6 * 0.9 / FPS:
                    stats["jumps"] += 1
            else:
                baseline = lengths
                stats["triangles"] = len(f)
            last[j] = (support, joints, baseline)
            assert (
                stats["slide"] < 1e-10
                and stats["jumps"] == 0
                and stats["bone_change"] < 1e-10
                and stats["fur_drift"] < 1e-5
            )
            v[:, :3] += pos
            chunks.append((v, f))
        v, f = join(chunks)
        target = V([(0.9 * t - 2.25) * 0.316, 0, 0.491])
        start = time.perf_counter()
        yield e.draw(v, f, target + [1.6, -11.6, 5.54], target, 8.742, -0.718, 1152, 648, 4)
        times.append(time.perf_counter() - start)
        if i % 15 == 14:
            print("crossing", i + 1, flush=True)
    for row in metrics:
        for key in ["bone_change", "slide", "fur_drift"]:
            row[key] = round(row[key], 11)
    Path("crossing.json").write_text(
        json.dumps(dict(frames=120, seconds=sum(times), animals=metrics), indent=2) + "\n"
    )


def reel_frames(e, name):
    if name == "lion":
        from PIL import Image

        a, _ = individual("lion")
        for i in range(96):
            frame = Image.new("RGB", (1152, 720))
            for j, g in enumerate(["walk", "sit", "lie", "headup"]):
                frame.paste(
                    e.animal(a, i / 24, "angle", g, 1.14, 4, w=576, h=360, samples=3),
                    (j % 2 * 576, j // 2 * 360),
                )
            yield frame
    else:
        from PIL import Image

        names = (
            ["goat", "camel", "horse", "chicken", "dove", "cow"]
            if name == "six"
            else ["ram", "lamb", "donkey", "pack"]
        )
        members = [individual(k, 0.31) for k in names]
        cols = len(members) // 2
        w = 416 if cols == 3 else 576
        h = w * 5 // 8
        for i in range(96):
            image = Image.new("RGB", (w * cols, h * 2))
            for j, (a, v) in enumerate(members):
                image.paste(
                    e.animal(a, i / 24, "side", "walk", v, w=w, h=h, samples=3),
                    (j % cols * w, j // cols * h),
                )
            yield image


def reels(labels):
    dest = Path("out/reels")
    dest.mkdir(parents=True, exist_ok=True)
    e = Engine()
    for label in labels:
        w, h = (1152, 648) if label == "crossing" else (1248, 520) if label == "six" else (1152, 720)
        movie(
            dest / (label + ".mp4"),
            24,
            w,
            h,
            group_frames(e, dest) if label == "crossing" else reel_frames(e, label),
            21,
        )
        print(label, "finished", flush=True)


if __name__ == "__main__":
    import sys

    reels(sys.argv[1:] or ["crossing", "lion", "six", "caravan"])
