"""Controlled pairs: both subjects use identical camera, light, integrator and time.
Independent speed test uses each version's own renderer including its BVH build."""

from render import *
import json, sys, subprocess
from tempfile import TemporaryDirectory


def run():
    dest = Path("out/pairs")
    dest.mkdir(parents=True, exist_ok=True)
    e = Engine()
    old = ct.CDLL(str(ROOT / "baseline.so"))
    stats = {}
    for kind, weight, speed, span, z in [
        ("sheep", 55, 0.9, 2.61, 0.65),
        ("donkey", 185, 1.22, 2.91, 0.77),
        ("lion", 184, 1.14, 3.26, 0.64),
    ]:
        with TemporaryDirectory() as tmp:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    f"""from model import *
v,f,_=Animal("{kind}",weight={weight}).evaluate(.3,"walk",{speed})
np.savez(r"{tmp}/v1.npz",v=v,f=f)""",
                ],
                cwd=ROOT.parent,
                check=True,
            )
            with np.load(tmp + "/v1.npz") as data:
                v0, f0 = data["v"], data["f"]
        obj = Animal(kind, weight=weight)
        h = obj.s.height
        v, f, r = obj.evaluate(0.3, "walk", speed)
        target = V([r["travel"] + (0.115 if kind != "lion" else 0), 0, z]) * h
        eye = target + V([1.025, -4.4, 0.257]) * h
        args = (eye, target, span * h, h)
        width, height = 800, 500
        samples = 4
        for light, label in enumerate(("day", "sunset", "lamp")):
            pair = Image.new("RGB", (width * 2, height))
            for i, (mesh, faces) in enumerate([(v0, f0), (v, f)]):
                pic = e.draw(mesh, faces, *args, width, height, samples, light=light)
                pair.paste(pic, (i * width, 0))
            pair.save(dest / (kind + "-" + label + ".jpg"), quality=93)
        forward = unit(target - eye)
        right = unit(np.cross(forward, [0, 0, 1]))
        cam = np.float32(
            np.r_[
                eye,
                forward,
                right,
                np.cross(right, forward),
                span * h / np.linalg.norm(target - eye),
                h,
                0,
            ]
        )
        out = np.empty((height, width, 3), np.uint8)
        times = [[], []]
        for j in range(6):
            for idx in [0, 1] if j % 2 else [1, 0]:
                a, b, lib = [(v0, f0, old), (v, f, e.lib)][idx]
                start = time.perf_counter()
                lib.draw(
                    len(a), ptr(a), len(b), ptr(b), ptr(cam), width, height, samples, 1, 0, ptr(out)
                )
                if j:
                    times[idx].append(round(time.perf_counter() - start, 6))
        ratio = np.median(times[1]) / np.median(times[0])
        stats[kind] = dict(triangles=[len(f0), len(f)], seconds=times, ratio=round(float(ratio), 4))
        print(kind, stats[kind], flush=True)
    Path("comparison.json").write_text(json.dumps(stats, indent=2) + "\n")
    assert max(d["ratio"] for d in stats.values()) <= 1.5


if __name__ == "__main__":
    run()
