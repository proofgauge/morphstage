"""Measure the submitted geometry, including triangles that are visually very small."""

import csv, sys
from pathlib import Path
from functools import lru_cache
from itertools import combinations
import ctypes as ct
import numpy as np
from field import Walk, schedule, solo, subject, frame, DURATION, FPS, V
from render import Engine, ptr
from tracecoat import root_error
from motion import pose, stride


def rebounds(incoming, outgoing):
    # Both adjacent steps exceed 3 mm in nearly opposite directions.
    # The point must return to within 35% of the shorter step.
    u = np.einsum("ij,ij->i", incoming, incoming)
    v = np.einsum("ij,ij->i", outgoing, outgoing)
    w = np.einsum("ij,ij->i", incoming, outgoing)
    return (u > 9.0e-6) & (v > 9.0e-6) & (u + v + 2 * w < 0.35**2 * np.minimum(u, v))


@lru_cache(None)
def floor_probe():
    query = Engine().lib.contact
    query.argtypes = [
        ct.c_int,
        ct.c_void_p,
        ct.c_int,
        ct.c_void_p,
        ct.c_int,
        ct.c_void_p,
        ct.c_void_p,
    ]
    query.restype = None
    return query


def shadow(points, triangles, tips):
    # Only hoof geometry can cast this shadow, so a body shadow cannot
    # accidentally validate a hoof floating above the ground.
    q = np.ascontiguousarray(tips, dtype="f")
    z = np.zeros(len(tips), "f")
    floor_probe()(
        len(points), ptr(points), len(triangles), ptr(triangles), len(q), ptr(q), ptr(z)
    )
    return float(z.max())


def track_foot(a, v, r, anchors):
    boot, f = a.pieces[3]
    index = int(boot[:, 0].argmax())
    assert abs(boot[index, 0] - a.s.tip) < 1.0e-6
    error = slide = gap = 0
    first = sum(n for n, _ in a.chunks[:6])
    for j, (name, leg) in enumerate(r["legs"].items()):
        hoof = v[first + len(boot) * j : first + len(boot) * (j + 1)]
        if not leg[-1]:
            anchors.pop(name, None)
            continue
        tip = hoof[index, :3]
        if name not in anchors:
            anchors[name] = tip.copy()
        slide = max(slide, np.linalg.norm(tip[:2] - anchors[name][:2]) * 1000)
        error = max(error, abs(hoof[:, 2].min()) * 1000, abs(tip[2]) * 1000)
        gap = max(gap, shadow(hoof, f, [tip]))
    assert anchors
    return slide, error, gap


def girth(a, v, w):
    # Unrotate world coordinates to measure lateral thickness.
    arm = []
    for start, end in a.hide.extent.values():
        pts = v[end - 240 : end, :3].reshape(20, 12, 3)
        y = pts[:, :, 1] * np.cos(w.yaw) - pts[:, :, 0] * np.sin(w.yaw)
        wid = np.ptp(y, axis=1)
        arm.append([wid[3] / max(wid[0], wid[7]), wid[14] / max(wid[11], wid[18])])
    return min(arm[1][0], arm[3][0]), min(arm[0][0], arm[2][0]), min(k[1] for k in arm)


def tips(a, v):
    # Each wide strip has seven points. Tiny fibres have three.
    k = len(a.hide.p)
    axes = []
    for (ids, _), (mesh, *_) in zip(a.hide.locks.roots, a.hide.locks.pieces):
        m = v[k : k + len(mesh), :3].reshape(len(ids), -1, 3)
        axes.append(m[:, -1] - 0.5 * (m[:, 0] + m[:, 1]))
        k += len(mesh)
    return np.concatenate(axes)


def audit(w, tag, log, steps=96, subframes=False):
    a = subject(w)
    prev = old = None
    anchors = {}
    directions = None
    limits = []
    dt = (stride(a.s, w.speed) * a.s.height / w.speed / 48) if subframes else 1 / FPS
    for j in range(steps):
        v, f, r = frame(w, j * dt)
        assert (
            np.isfinite(v).all()
            and f.min() >= 0
            and f.max() < len(v)
            and len(f) <= 60000
        )
        p = v[:, :3]
        limits.append((p.min(0), p.max(0)))
        slide, err, shadow_gap = track_foot(a, v, r, anchors)
        wool = tips(a, v)
        drift = root_error(a, v) * 1000
        cf = jump = fast = 0
        if prev is not None:
            assert v.shape == prev.shape and np.array_equal(indices, f)
            d = p - prev[:, :3]
            fast = float(np.max(np.linalg.norm(d, axis=1)) * 1e3)
            if old is not None:
                jump = int(rebounds(old, d).sum())
            old = d
            cf = int((np.einsum("ij,ij->i", directions, wool) <= 0).sum())
        else:
            indices = f
        prev = v
        directions = wool
        ratios = girth(a, v, w) if a.s.name == "sheep" else ("", "", "")
        log.writerow(
            [
                tag,
                j,
                len(f),
                len(p),
                int(len(anchors)),
                round(float(slide), 5),
                round(float(err), 5),
                round(shadow_gap, 4),
                round(drift, 6),
                cf,
                jump,
                round(fast, 5),
                *ratios,
            ]
        )
    return np.array(limits)


FIELDS = "case frame triangles vertices contacts slide_mm floor_mm shadow_mm root_mm flips returns max_step_mm carpus hock fetlock".split()


def summarize(path):
    data = list(csv.DictReader(path.open()))
    fail = 0
    for name in dict.fromkeys(r["case"] for r in data):
        rows = [r for r in data if r["case"] == name]

        def values(key):
            return [float(r[key]) for r in rows if r[key] != ""]

        counts = [sum(values(i)) for i in ["flips", "returns"]]
        ratios = [round(min(values(i) or [2.0]), 5) for i in FIELDS[-3:]]
        error = [
            max(values(i)) for i in ["slide_mm", "floor_mm", "shadow_mm", "root_mm"]
        ]
        print(name, len(rows), counts, error, ratios, flush=True)
        fail += int(
            any(counts)
            or min(ratios) < 1.3
            or any(k > m for k, m in zip(error, [3, 3, 2, 0.01]))
        )
    assert not fail


def main(folder):
    folder.mkdir(exist_ok=True)
    path = folder / "frames.csv"
    with path.open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        for key in ["sheep", "donkey", "pack"]:
            audit(solo(key), key, writer)
            audit(solo(key), key + "_first", writer, 49, True)
            print(key, flush=True)
            f.flush()
        boxes = []
        for n, w in enumerate(schedule()):
            boxes.append(audit(w, f"group{n}", writer))
            f.flush()
            print("group", n, flush=True)
    with (folder / "clearance.csv").open("x") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["frame", "pair_count", "minimum_axis_gap_mm"])
        for j, bb in enumerate(zip(*boxes)):
            gaps = [
                np.maximum(a[0] - b[1], b[0] - a[1]).max()
                for a, b in combinations(bb, 2)
            ]
            out.writerow([j, len(gaps), round(1000 * float(min(gaps)), 4)])
            assert min(gaps) > 0, (j, min(gaps))
    summarize(path)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
