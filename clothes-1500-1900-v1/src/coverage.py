"""Probe front, sides, back and diagonals for unintended exposed skin."""

from pose import *
from plates import *


def probe(actor, p, w=260, angles=range(0, 360, 45)):
    lib.start()
    bank.clear()
    names = ["sky"]
    white = np.full((1, 1, 3), 255, "B")
    for i in range(8):
        lib.texture(i, 1, ptr(white))
    for j, (name, k, v, f, _) in enumerate(actor.parts):
        pos = np.zeros((len(v), 15), "f")
        pos[:, :3] = p[actor.offsets[j] : actor.offsets[j + 1]]
        send(k, pos, f)
        names.append(name)
    lib.commit()
    ids = np.empty((w * 3 // 2, w), "i")
    for a in angles:
        camera = V(
            [
                5.7 * sin(a * pi / 180),
                -5.7 * cos(a * pi / 180),
                1.12,
                0,
                -0.109,
                0.935,
                14.21,
            ],
            "f",
        )
        lib.prepare(w, len(ids), 0, 1, 0, ptr(camera))
        lib.identify(ptr(ids))
        n = np.bincount(ids.ravel(), minlength=len(names))
        yield a, {k: int(c) for k, c in zip(names, n) if k.startswith("form-") and c}


def inspect(actor, action, i, w=260):
    p = actor.frame(action, i)
    errs = {}
    for a, b in probe(actor, p, w):
        for k, v in b.items():
            if k in ("form-core", "form-leg", "form-foot", "form-upper") or (
                actor.suit.key == "matron-1520"
                and a == 180
                and k in ("form-ear", "form-head")
            ):
                errs[k] = max(v, errs.get(k, 0))
    return errs


if __name__ == "__main__":
    for name in sys.argv[1:] or catalog:
        actor = player(name)
        for act in ACTIONS:
            errs = inspect(actor, act, 7)
            if errs:
                print(name, act, errs, flush=True)
