"""Baked samples, frame-accurate ownership, external liquid markers and visibility checks."""

from render import *
import sys, csv, argparse

NAMES = "pelvis collar head lips eyeR eyeL crown shoulderR shoulderL kneeR kneeL ankleR ankleL toeR toeL chest_axis".split()
for side in "RL":
    NAMES += [name + side for name in ["wrist", "palm", "outward", "rear", "up"]]
    NAMES += [
        name + str(i) + side for name in ("thumb", "index", "middle", "ring", "little") for i in range(4)
    ]
NAMES += ["elbowR", "elbowL"]
assert len(NAMES) == 68


def table(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header.split())
        for row in rows:
            out.writerow([round(float(x), 7) if isinstance(x, (float, np.floating)) else x for x in row])


def save(a, folder):
    folder.mkdir(exist_ok=True, parents=True)
    cameras = np.stack([camera(a, t) for t in a.t])
    np.savez_compressed(
        folder / "meal.npz",
        time=a.t,
        fps=a.fps,
        joint_names=NAMES,
        pose=a.j.astype("f"),
        objects=a.obj.astype("f"),
        object_names=list(a.prop),
        kinds=PARTS,
        ownership=a.hold.astype("i"),
        cue=a.e.astype("f"),
        places=a.places,
        mode=a.mode,
        seed=a.seed,
        camera=cameras,
    )
    with np.load(folder / "meal.npz", allow_pickle=False) as data:
        assert np.array_equal(data["ownership"], a.hold) and np.max(np.abs(data["pose"] - a.j)) < 1.0e-6
    intervals = []
    for who, side, name, i, j in a.contacts():
        intervals.append([name, who, side, i, j, a.t[i], a.t[j]])
    table(folder / "grip.csv", "item person hand first_frame last_frame first_sec last_sec", intervals)
    marks = []
    for name, start, end, emit, target in a.sockets:
        for i in np.where((a.t >= start) & (a.t <= end))[0]:
            marks.append([name, i, a.t[i], *emit[i], *target[i]])
    table(
        folder / "liquid.csv", "id frame sec source_x source_y source_z target_x target_y target_z", marks
    )

    def objects():
        for i, sec in enumerate(a.t):
            for j, (name, ref) in enumerate(a.prop.items()):
                o = ref[i]
                hands = " ".join(str(p) + "RL"[f] for p, f in zip(*np.where(a.hold[i] == j)))
                yield [i, sec, name, PARTS[int(o[0])], *o[1:], hands or "-"]

    table(folder / "objects.csv", "frame sec item kind x y z bx by bz ux uy uz contact", objects())
    return cameras


def visibility(a, cameras):
    init(a)
    both = np.where((a.hold[:, 0, 0] >= 0) & (a.hold[:, 1, 1] >= 0))[0]
    assert len(both) >= 8
    for i in both:
        for k in sorted(set([a.hold[i, 0, 0], a.hold[i, 1, 1]])):
            count = a.native.visible(
                C.byref(a.cast),
                ptr(a.xyz),
                ptr(a.human[i]),
                ptr(a.cues[i]),
                len(a.prop),
                ptr(a.things[i]),
                ptr(cameras[i]),
                C.c_int(int(k)),
            )
            assert count > 50, (i, k, count)
            yield [a.action, i, a.t[i], list(a.prop)[k], count]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scene", choices=["all", *SCENES], default="all", nargs="?")
    p.add_argument("--people", type=int, choices=range(3, 14))
    p.add_argument("--seed", type=int, default=4861)
    p.add_argument("--out", type=Path)
    v = p.parse_args()
    batch = v.scene == "all"
    folder = (
        v.out
        if v.out is not None
        else ROOT / ("points" if batch and v.people is None and v.seed == 4861 else "work/custom")
    )
    checks = []
    for k in SCENES if batch else [v.scene]:
        a = Plan(k, v.people, v.seed)
        cameras = save(a, folder / k)
        if k in ["drink", "offer"]:
            checks.extend(visibility(a, cameras))
        print(k, len(a.t), flush=True)
    if checks:
        table(folder / "visible.csv", "action frame sec item visible_pixels", checks)
        print("minimum visible pixels at transfer", min(r[-1] for r in checks))


if __name__ == "__main__":
    main()
