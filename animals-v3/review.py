"""Pairs, moving plates and skeletons. Only the pairs need the older checkout."""

from animal import *
from reel import crossing, individual, collection
from tracecoat import FrameCheck
from motion import stride, unit
from PIL import Image, ImageDraw
import sys

folder = Path("out/review")
subjects = ("sheep", "pack", "lion")
suns = ("day", "rim", "lamp")
views = {
    "side": [0.012, -4.71, 0.267],
    "front": [2.74, -3.81, 0.68],
    "rear": [-2.69, -3.97, 0.68],
}
close = {
    "shoulder": ([0.35, -0.105, 0.602], [0.42, -2.6, -0.023], 0.82),
    "thigh": ([-0.379, -0.116, 0.584], [-0.624, -2.49, 0.177], 0.85),
    "hoof": ([0.38, -0.112, 0.166], [2.84, -0.869, 0.485], 0.842),
}


def camera(name, view, r, h):
    z = 0.753 if name == "pack" else 0.634
    span = dict(sheep=2.525, pack=3.046, lion=3.162)[name]
    aim = V([0.096 if name != "lion" else -0.021, 0, z])
    if view in views:
        back = views[view]
    elif view == "head":
        aim = r["poll"] - V([r["travel"], 0, 0]) + r["head"] @ [0.127, 0, 0.016]
        back = [1.421, -1.782, 0.171]
        span = dict(sheep=0.872, pack=1.226, lion=1.058)[name]
        aim[2] += 0.08 if name == "pack" else 0
    else:
        point, back, span = close[view]
        aim = V(point)
        if name == "lion" and view == "thigh":
            aim = V([-0.437, -0.127, 0.365])
            back = [-0.333, -2.69, 0.19]
            span = 1.416
        if name == "lion" and view == "hoof":
            aim[0] += 0.033
            span = 0.852
    aim = aim + V([r["travel"], 0, 0])
    return ((aim + back) * h, aim * h, span * h, h)


def pairs(names, selected=None):
    # Import the baseline in its own interpreter, retaining identical lighting.
    here = Path.cwd()
    ref = here / "work/v2"
    assert (ref / "model.py").is_file()
    dest = folder / "pairs"
    dest.mkdir(parents=True, exist_ok=True)
    e = Engine()
    for name in names:
        obj, s = individual(name)
        h = obj.s.height
        for t, what in [
            (0.241, list(views) + ["head"]),
            (0.403, ["shoulder", "thigh"]),
            (0.051, ["hoof"]),
        ]:
            if selected:
                what = [item for item in what if item == selected]
                if not what:
                    continue
            v, f, r = obj.evaluate(t, "walk", s)
            script = (
                "from reel import individual, np\n"
                f"a,s=individual({name!r})\n"
                f"v,f,r=a.evaluate({t},'walk',s)\n"
                "np.savez('../ref.npz',v=v,f=f)"
            )
            subprocess.run([sys.executable, "-B", "-c", script], cwd=ref, check=True)
            with np.load(here / "work/ref.npz") as old:
                ov, of = old["v"], old["f"]
            for view in what:
                for light in range(3 if view in views else 1):
                    w, height = 896, 560
                    pair = Image.new("RGB", (2 * w, height))
                    eye, target, span, scale = camera(name, view, r, h)
                    for j, (points, tris) in enumerate([(ov, of), (v, f)]):
                        image = e.draw(
                            points, tris, eye, target, span, scale, w, height, 5, 1, light=light
                        )
                        pair.paste(image, (w * j, 0))
                        if j and light == 0 and view == "front":
                            image.save(folder / f"{name}.jpg", quality=96, subsampling=0)
                    pair.save(dest / f"{name}-{view}-{suns[light]}.jpg", quality=92, subsampling=0)
            print(name, what, flush=True)


def group_view(t):
    aim = V([(0.9 * t - 1.8) * 0.644 + 0.172, 0.348, 0.583])
    return (aim + V([1.28, -12.98, 6.46]), aim, 8.916, -0.726)


def ensemble():
    return [
        (
            a,
            pos
            + V(
                [
                    0.45
                    + [0.004, 0.006, -0.014, 0.006, 0.104, -0.043, -0.11, 0.153, 0.051, -0.014, 0.303][j],
                    [0.137, 0.22, 0.413, 0.191, 0.178, -0.068, -0.178, -0.253, -0.191, -0.087, 0.45][j],
                    0,
                ]
            ),
            phase,
        )
        for j, (a, pos, phase) in enumerate(crossing())
    ]


def walk(e, name, quick=False):
    group = name == "crossing"
    if group:
        actors = ensemble()
        from trackside import verge

        land = verge()
        speed = 0.9
    else:
        a, speed = individual(name)
        actors = [(a, V([0, 0, 0]), 0)]
    checks = [FrameCheck(speed) for a, q, k in actors]
    previous = {}
    for i in [0, 49, 95] if quick else range(96):
        t = i / FPS
        pieces = []
        for j, (a, translation, offset) in enumerate(actors):
            v, f, r = a.evaluate(t, "walk", speed, 4, offset)
            assert np.isfinite(v).all() and v[:, 2].min() >= 0 and len(f) <= 60000
            if not quick:
                checks[j].visit(a, v, f)
                feet = {k: r["tips"][k] for k, leg in r["legs"].items() if leg[-1]}
                assert 2 <= len(feet) <= 3
                sizes = np.array(
                    [
                        np.linalg.norm(np.diff([*leg[1:6], r["tips"][k]], axis=0), axis=1)
                        for k, leg in r["legs"].items()
                    ]
                )
                now = np.vstack(
                    [
                        *[p for leg in r["legs"].values() for p in leg[:-1]],
                        r["poll"],
                        r["center"],
                        a.tail_points(r, t),
                    ]
                )
                if i:
                    prev, base, prior = previous[j]
                    assert all(
                        np.linalg.norm(feet[k] - prev[k]) * a.s.height < 1e-10
                        for k in feet.keys() & prev.keys()
                    )
                    assert abs(sizes / base - 1).max() < 1e-10
                    assert np.linalg.norm(now - prior, axis=1).max() * a.s.height < 6.6 * speed / FPS
                else:
                    base = sizes
                previous[j] = (feet, base, now)
            v[:, :3] += translation
            pieces.append((v, f))
        if group:
            args = group_view(t)
            eye, aim, span, _ = args
            fw = unit(aim - eye)
            rt = unit(np.cross(fw, [0, 0, 1]))
            up = np.cross(rt, fw)
            project = V([rt, up * 16 / 9, fw]).T
            for cloud, _ in pieces:
                x, y, z = ((cloud[:, :3] - eye) @ project).T
                assert np.max(np.maximum(abs(x), abs(y)) / z) * np.linalg.norm(aim - eye) < span * 0.5
            v, f = join(pieces + [land])
            w, height = 1280, 720
        else:
            h = a.s.height
            angle = 0.83 + 0.53 * np.cos(np.pi * t / 4)
            target = (
                V([0.121 if name != "lion" else 0, 0, 0.745 if name == "pack" else 0.636])
                + [r["travel"], 0, 0]
            ) * h
            span = dict(sheep=2.679, pack=3.126, lion=3.344)[name]
            args = target + [angle * h, -4.5 * h, 0.39 * h], target, span * h, h
            w, height = 1024, 576
        yield e.draw(v, f, *args, w, height, 3 if quick else 4, 1, light=int(name == "lion"))
        if i % 24 == 23:
            print(name, i + 1, flush=True)
    if not quick:
        rows = [
            dict(animal=a.s.name, speed=speed, offset=phase, **check.report())
            for (a, _, phase), check in zip(actors, checks)
        ]
        Path(f"fibres-{name}.json").write_text(json.dumps(rows, indent=2) + "\n")


def walk_movie(name):
    w, h = (1280, 720) if name == "crossing" else (1024, 576)
    movie(folder / (name + ".mp4"), FPS, w, h, walk(Engine(), name), 20)


def skeleton(label):
    a, speed = individual(label)
    h = a.s.height
    for i in range(96):
        t = i / FPS
        r = pose(a.s, t, "walk", speed)
        joints = bones(a, r, t)
        frame = Image.new("RGB", (1024, 576), (14, 27, 35))
        d = ImageDraw.Draw(frame)
        scale = 410 if label == "sheep" else 385

        def uv(coords):
            x, y, z = V(coords) / h
            return round(486 + scale * (x - r["travel"] + 0.207 * y)), round(
                525 - scale * (z + 0.106 * y)
            )

        def point(q, rad, c):
            x, y = uv(q)
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=c)

        def segment(st, en, c, width=6):
            # Taper in the middle and flare near the articular surfaces.
            st, en = V(st), V(en)
            d.line((uv(st), uv(en)), fill=c, width=width)
            for x, y in ((st, en), (en, st)):
                d.line((uv(x), uv(0.827 * x + 0.173 * y)), fill=c, width=width + 2)
                point(x, width * 0.95, c)

        def stroke(nodes, c, w):
            for x, y in zip(nodes, nodes[1:]):
                segment(x, y, c, w)

        for side in (1, -1):
            color = (47, 77, 88)
            for gx in np.arange(-2, 8, 0.1):
                u, v = uv([gx, side * a.s.span * h, 0])
                d.line((u, v, u, v + 9), color, 2)
            d.line((0, v, 1024, v), color, 1)
        for label_, leg in joints["feet"].items():
            fore = label_[1] == "F"
            col = (93, 153, 167) if label_[0] == "L" else (234, 211, 161)
            chain = list(leg.values())[:7]
            stroke(chain[:5], col, 7)
            stroke(chain[4:], col, 5)
            for elem in chain[:5]:
                point(elem, 2, (22, 44, 57))
            if leg["contact"]:
                point(leg["toe"], 5, (129, 238, 178))
        for key, pts in joints["spine"].items():
            for q in pts:
                point(q, 3 if key == "Cd" else 5, (144, 186, 193) if key != "L" else (229, 162, 91))
        poll = V(joints["poll"])
        skull = np.array(
            [
                [0, 0, 0.068],
                [0.105, 0, 0.069],
                [0.277 if label == "sheep" else 0.35, 0, 0.017],
                [0.161, 0, -0.069],
                [-0.018, 0, -0.039],
                [0, 0, 0.068],
            ]
        )
        stroke(skull @ r["head"].T * h + poll, (218, 208, 179), 5)
        point(poll, 6, (248, 167, 89))
        yield frame


def rig_movies():
    for label in subjects[:2]:
        movie(folder / f"rig-{label}.mp4", FPS, 1024, 576, skeleton(label), 17)


if __name__ == "__main__":
    folder.mkdir(parents=True, exist_ok=True)
    for key in sys.argv[1:] or ["pairs", "rig", "crossing", *subjects]:
        if key == "pairs":
            pairs(subjects)
        elif key == "rig":
            rig_movies()
        else:
            walk_movie(key)
