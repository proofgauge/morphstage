"""Plan pedestrian traffic and export world-space landmarks. Coordinates in metres, positive Z up."""

from src.traffic import ROOT, MODES, ROLES, Road, FPS, period, cast, tracks
from src.stride import generate
from pathlib import Path
import ctypes as C
import numpy as np
import json, weakref
from time import perf_counter

JOINTS = "hip chin leftHip leftKnee leftAnkle leftFoot leftShoulder leftElbow leftWrist leftHand rightHip rightKnee rightAnkle rightFoot rightShoulder rightElbow rightWrist rightHand loadOrigin".split()
SUN = np.array([-0.77, -0.56, 1.31])
SUN /= np.linalg.norm(SUN)


def ptr(data):
    assert data.flags["C_CONTIGUOUS"] and data.dtype in ("float32", "uint8")
    return C.c_void_p(data.ctypes.data)


def material(s):
    return [int(s[j : j + 2], 16) ** 2 / 255**2 for j in (0, 2, 4)]


def profiles(people, seed):
    cloth = (
        "a54830 236464 e3c898 9c7c58 584263 b77337 cdb6a7 455b42 415871 ab7456 843a43 6e6048 c9994d".split()
    )
    top = "ecdbc5 c58a53 944637 334e65 9aa18b 7b4532 c1a785 624654 35716d".split()
    skins = "bd8058 985c3e ca8858 ab6844 b57750 8d5036 cb8a66".split()
    rng = np.random.default_rng(seed + 1)
    rows = []
    for a in people:
        i, r = a["id"], a["role"]
        hue, edge, cut = a["cloth"]
        old = r == "elder"
        veil = r in ("water", "escort") or (i % 4 == 0 and r not in ("child", "elder", "wood"))
        hair = "b9a992" if old else rng.choice(["42281c", "2d201a", "6c442e"])
        rows.append(
            [
                ROLES.index(r),
                a["detail"],
                a["height_m"],
                a["bulk"],
                a["phase"],
                a["swing"],
                hue,
                edge,
                cut,
                a["interval"],
                a["side"],
                a["peer"],
                *material(rng.choice(skins)),
                *material(hair),
                *material(hair),
                *material(cloth[hue]),
                *material(top[edge]),
                *material(top[(edge + 4) % len(top)]),
                *rng.uniform(0.925, 1.09, 4),
                rng.uniform(-4, 7),
                0 if veil or r == "child" else int(3 if old else rng.integers(0, 4)),
                rng.integers(0, 6),
                int(veil),
                int(a["lamp"]),
            ]
        )
    table = np.array(rows, "f")
    assert table.shape == (len(people), 39)
    return table


class Traffic:
    def __init__(self, road, mode, count, seed, far_stride):
        t0 = perf_counter()
        if far_stride not in (1, 8):
            raise ValueError("far_stride")
        self.lib = C.CDLL(str(ROOT / "work/libstreet.so"))
        if self.lib.profile_size() != 39:
            raise RuntimeError("rebuild with sh compile.sh")
        self.road = road
        self.sections = road.table()
        self.mode = mode
        self.people = cast(road, mode, count, seed)
        self.n = len(self.people)
        self.t = np.arange(20 * FPS) / FPS
        path = tracks(road, self.people, self.t)
        self.x, self.s, self.speed, self.events = path
        self.keys, self.support = generate(road, self.people, path, self.t, far_stride)
        self.data = profiles(self.people, seed)
        self.points = np.zeros((len(self.t), self.n, 19, 3), "f")
        self.lib.skeleton.restype = None
        self.lib.skeleton(self.n, len(self.t), ptr(self.data), ptr(self.keys), ptr(self.points))
        self.lib.new_cache.restype = C.c_void_p
        self.lib.release_cache.restype = None
        self.lib.fills.restype = None
        self.cache = C.c_void_p(self.lib.new_cache(self.n))
        weakref.finalize(self, self.lib.release_cache, self.cache)
        self.build_time = perf_counter() - t0

    def refreshes(self):
        out = np.zeros(self.n, "i")
        self.lib.fills(self.cache, C.c_void_p(out.ctypes.data))
        return out

    def camera(self):
        r = self.road
        mid = r.mid
        x = r.center(mid)
        z = r.ground(mid)
        ex, ey, ez, lx, ly, lz, lens = [
            (-2.3, -8.86, 2.79, -0.5, -0.34, 1.04, 32),
            (-0.94, -4.5, 2.47, 4.04, -0.81, 1.14, 26),
            (-4.33, -8.12, 2.2, -0.06, -1.63, 1.03, 32),
            (1.57, -9.65, 4.05, -0.68, -0.2, 1.08, 31),
        ][MODES.index(self.mode)]
        return (
            [float(x + ex), float(mid + ey), float(z + ez)],
            [float(x + lx), float(mid + ly), float(z + lz)],
            lens,
        )

    def frame(self, index, width=960, aa=2, view=None):
        if not 0 <= index < len(self.t) or width % 16 or not 160 <= width <= 2400 or aa not in (1, 2, 3):
            raise ValueError("size, index or samples")
        eye, look, lens = view or self.camera()
        cam = np.array([*eye, *look, *SUN, lens], "f")
        if cam.shape != (10,) or not np.isfinite(cam).all() or lens <= 0:
            raise ValueError("camera")
        img = np.empty((width * 9 // 16, width, 3), "B")
        coverage = np.zeros(self.n + 1, "i")
        self.visible = coverage[:self.n]
        self.sight = np.zeros(9, "f")
        self.lib.picture.restype = None
        self.lib.picture(
            self.cache,
            self.n,
            ptr(self.data),
            ptr(self.keys),
            len(self.t),
            index,
            len(self.sections),
            ptr(self.sections),
            ptr(cam),
            width,
            len(img),
            aa,
            ptr(img),
            C.c_void_p(coverage.ctypes.data),
            ptr(self.sight),
        )
        self.flame_samples = int(coverage[-1])
        return img

    def inspect(self):
        stats = np.zeros((len(self.t), self.n, 42), "f")
        f = np.zeros((len(self.t), self.n, self.n), "B")
        self.lib.check.restype = None
        self.lib.check(
            self.n,
            len(self.t),
            ptr(self.data),
            ptr(self.keys),
            len(self.sections),
            ptr(self.sections),
            ptr(stats),
            ptr(f),
        )
        return stats, f

    def save(self, folder):
        path = Path(folder)
        path.mkdir(exist_ok=True, parents=True)
        (path / (self.mode + ".json")).write_text(
            json.dumps(
                dict(joints=JOINTS, fps=FPS, mode=self.mode, people=self.people, road=self.road.data),
                ensure_ascii=False,
                indent=1,
            )
        )
        np.savez_compressed(
            path / (self.mode + ".npz"),
            xyz=self.points,
            planted=self.support,
            world_yaw=self.keys[:, :, 3:6],
            profiles=self.data,
            overtake=self.events[:, :, 0],
            yielding=self.events[:, :, 1],
            waiting=self.events[:, :, 2],
        )


def make(when=7, road=None, count=None, seed=71, festival=False, far_stride=8):
    return Traffic(Road(road), period(when, festival), count, seed, far_stride)


def ground(x, y):
    """Height of the included road, valid between its side walls."""
    r = Road(None)
    if not r.s[0] <= y <= r.s[-1] or abs(x - r.center(y)) > r.width(y) * 0.5:
        raise ValueError("outside street")
    return float(r.ground(y))


if __name__ == "__main__":
    from argparse import ArgumentParser
    from PIL import Image

    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--hour", type=float, default=7)
    ap.add_argument("--festival", action="store_true")
    ap.add_argument("--seed", type=int, default=71)
    ap.add_argument("--people", type=int, choices=range(16, 101), metavar="16..100")
    ap.add_argument("--road", type=Path)
    ap.add_argument("--stride", type=int, default=8, choices=(1, 8))
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "example")
    args = ap.parse_args()
    from audit import audit, write

    g = make(args.hour, args.road, args.people, args.seed, args.festival, args.stride)
    rows, stats = audit(g)
    g.save(args.out)
    write(
        args.out / "seconds.csv",
        "mode n second frames pairs within10m unresolved wall_hits wall_clear_m supports slip_mm contact_mm duplicates passing slowing waiting deviation_mm",
        rows,
    )
    Image.fromarray(g.frame(94)).save(args.out / (g.mode + ".jpg"), quality=95)
    print(g.mode, g.n, g.points.shape, args.out)
