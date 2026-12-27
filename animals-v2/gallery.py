"""Full-size portraits and clean cut-outs, 1280 x 800."""

from reel import *
from PIL import Image


def pictures(labels):
    e = Engine()
    for name in labels:
        a, v = individual(name)
        dest = Path("out/gallery") / name
        dest.mkdir(parents=True, exist_ok=True)
        for view in ("side", "front", "face", "shadow"):
            params = dict(w=1280, h=800, samples=5, quality=1)
            if view == "shadow":
                pic = e.animal(a, 0.297, "side", speed=v, mask=2, **params)
                pic = pic.convert("L").point(lambda value: 0 if value < 115 else 255, mode="1")
                pixels = np.array(pic)
                assert pixels[:, [0, -1]].all() and pixels[[0, -1], :].all() and not pixels.all(), name
                pic.save(dest / "shadow.png")
            else:
                pic = e.animal(a, 0.297, view, speed=v, **params)
                pic.save(dest / (view + ".jpg"), quality=92, optimize=True)
        print(name, flush=True)


if __name__ == "__main__":
    import sys

    pictures(sys.argv[1:] or [*collection(), *birds])
