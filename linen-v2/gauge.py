"""Independent checks against stored, rounded particles and archived envelopes."""

from audit import *
from scipy.spatial import cKDTree
import json, hashlib
from models import check_models


def norm(a):
    return np.linalg.norm(a, axis=-1)


def stamp(path):
    # Digest data arrays in stable order, independent of compression toolchain.
    with np.load(path) as d:
        digest = hashlib.sha256()
        for col in sorted(d.files):
            digest.update(d[col].tobytes())
        end = d["base"].copy()
        vel = np.zeros_like(end)
        for x in d["acceleration"]:
            vel += x
            end += vel
        n = int(d["offsets"][int(d["sheets"])])
        return [
            path.stem,
            int(d["sheets"]),
            len(d["offsets"]) - 1,
            n,
            len(end),
            len(d["cloth_faces"]),
            len(d["contact_faces"]),
            *np.ptp(d["base"][:n], axis=0) / SCALE,
            *np.ptp(end[:n], axis=0) / SCALE,
            digest.hexdigest(),
        ]


FIELDS = "key sheets pieces cloth_points all_points cloth_tris support_tris start_x start_y start_z end_x end_y end_z digest"


def baseline(directory):
    write("baseline", FIELDS, [stamp(Path(directory) / "data" / (k + ".npz")) for k in KEYS])


def compare_sizes():
    with (ROOT / "baseline.csv").open() as f:
        old = [list(r.values()) for r in csv.DictReader(f)]
    assert len(old) == 8
    rows = []
    for ref, key in zip(old, KEYS):
        new = list(map(str, stamp(ROOT / "data" / (key + ".npz"))))
        assert ref[0:2] == new[0:2]
        if key != "roll":
            assert ref[3] == new[3] and ref[5] == new[5]
        if key in ("touch", "breeze"):
            assert ref == new
        rows.extend([["v1", *ref], ["v2", *new]])
    write("sizes", "version " + FIELDS, rows)


def feet(t, q):
    # Orthogonal projection of a single support vertex inside each candidate
    # triangle. Any valid witness is an upper bound on surface separation.
    a, b, c = t.transpose(1, 0, 2)
    u, v, w = b - a, c - a, q - a
    n = np.cross(u, v)
    n2 = (n * n).sum(1)
    s = (np.cross(w, v) * n).sum(1)
    r = (np.cross(u, w) * n).sum(1)
    ok = (s >= 0) & (r >= 0) & (s + r <= n2) & (n2 > 1e-18)
    d = abs((w * n).sum(1)) / np.sqrt(np.maximum(n2, 1e-24))
    return np.where(ok, d, np.inf)


def witnesses(key, v, n, f):
    # Use exactly the same support vertices and triangles through the walk.
    verts = v[n:]
    tree = cKDTree(v[f].mean(1))
    candidates = tree.query(verts, k=14)[1]
    out = []
    for h in np.array_split(np.arange(len(verts)), 2) if key == "arms" else [np.arange(len(verts))]:
        ix = np.repeat(h, 14)
        face = candidates[h].ravel()
        d = feet(v[f[face]], verts[ix])
        order = np.argsort(d)[:16]
        out.append((n + ix[order], f[face[order]]))
    return out


def measured_layers():
    records = []
    for k in ("arms", "shoulder", "fold"):
        sc = frame(k)
        for i, v in enumerate(decode(k)):
            if k == "fold" and i / HZ < 3.83:
                continue
            n = U.size * B.size
            p = v[:n].reshape(U.size, B.size, 3).astype(float)
            if i == 0:
                markers = witnesses(k, v, n, faces(sc, True))
            fit = (
                [] if k == "fold" else [round(1000 * feet(v[b], v[a]).min(), 5) for a, b in markers]
            )
            a, b = p[220] - p[219], p[221] - p[220]
            rad = 1000 * norm(a) * norm(b) * norm(a + b) / (2 * norm(np.cross(a, b)))
            # Paired material coordinates include the turn itself. Count area
            # in the rest configuration by weighting rows and columns.
            d = norm(p[:220] - p[-1:220:-1])
            uv = sc.sheet[0][1]
            w = np.gradient(uv[:, 0, 0])[:220, None] * np.gradient(uv[0, :, 1])[None, :]
            records.append(
                [
                    k,
                    i,
                    round(100 * (d <= 0.002).mean(), 4),
                    round(100 * w[d <= 0.002].sum() / w.sum(), 4),
                    round(1000 * np.median(d), 4),
                    round(rad.min(), 4),
                    round(rad.max(), 4),
                    *fit,
                    *[""] * (2 - len(fit)),
                ]
            )
    write(
        "layers",
        "clip tick close_pct close_area_pct median_mm turn_min_mm turn_max_mm support_a_mm support_b_mm",
        records,
    )
    for k in ("arms", "shoulder", "fold"):
        group = [r for r in records if r[0] == k]
        print(
            k,
            "coverage & radius & support",
            min(r[3] for r in group),
            min(r[5] for r in group),
            max(r[6] for r in group),
            max(float(i or 0) for r in group for i in r[7:]),
        )
        assert min(min(r[2:4]) for r in group) >= 80
        assert min(r[5] for r in group) >= 3 and max(r[6] for r in group) <= 10
        assert max(float(i or 0) for r in group for i in r[7:]) <= 2


def measure_coil():
    rows = []
    for i, v in enumerate(decode("roll")):
        p = v[: len(ROLL_U) * B.size].reshape(len(ROLL_U), B.size, 3).astype(float)
        laid = 0.169 + 2.147 * sweep(0.24, 3.61, i / 48)
        q = p[np.searchsorted(ROLL_U[:, 0], laid) :]
        extent = np.ptp(q, axis=0)
        inner = np.ptp(q[-PER_TURN:], axis=0)
        # Same material angle one turn later, including lateral shifts.
        distance = norm(q[:-PER_TURN] - q[PER_TURN:]).mean()
        rows.append(
            [
                i,
                round(laid, 6),
                *np.round(
                    1000
                    * V(
                        [
                            extent[:, 0].max(),
                            extent[:, 2].max(),
                            inner[:, 0].max(),
                            inner[:, 2].max(),
                            distance,
                        ]
                    ),
                    5,
                ),
            ]
        )
    write("coil", "tick laid_m major_mm minor_mm bore_x_mm bore_z_mm pitch_3d_mean_mm", rows)
    assert min(rows[0][2:4]) >= 60 and max(rows[0][2:4]) <= 80
    assert all(max(r[4:6]) <= 20 and r[6] <= 1 and r[3] < r[2] for r in rows)
    print("start, end", rows[0], rows[-1])


def head():
    for v in decode("dawn"):
        p = v[U.size * B.size :]
        xyz = np.ptp(p, axis=0)
        assert np.abs(xyz - [0.15, 0.25, 0.06]).max() < 0.01
    print("secondary sheet", xyz)
    write("small", "width_m length_m height_m", [np.round(xyz, 6)])


def pad_witness(k, j, sc, v):
    cut = count(sc)
    base = 1 + j * (len(sc.hand) // 2)
    parts = (9, 12) if k == "roll" else (7, 10)
    p = v[: cut[1]].reshape(sc.sheet[0][0].shape)
    side = j * 2 - 1
    # The nearest triangles under the two central pads in a 6 cm strip.
    if k == "roll":
        y = sc.reference["grips"][side][0][1]
        first = max(0, np.searchsorted(ROLL_U[:, 0], sc.reference["roll"][0]) - 1)
        sel = p[first : first + PER_TURN + 2, abs(B[0] - y) < 0.045, :]
    else:
        sel = p[-13:, :6, :] if j == 0 else p[-13:, -6:, :]
    if min(sel.shape[:2]) < 2:
        return np.inf
    tri = sel.reshape(-1, 3)[grid(*sel.shape[:2])]
    tree = cKDTree(tri.mean(1))
    pts = np.vstack([v[cut[base + l] : cut[base + l + 1]] for l in parts])
    d = tree.query(pts, k=10)[1]
    return float(feet(tri[d.ravel()], np.repeat(pts, 10, axis=0)).min()) * 1000


def controls():
    rows = []
    begin = []
    for k in ("roll", "fold", "spread"):
        close, start, stop, release, leave = TIMING[k]
        move = [None, None, None]
        contact = []
        for i, v in enumerate(decode(k)):
            t = i / HZ
            sc = frame(k, t)
            assert abs(stack(sc) - v).max() < 0.0000105
            n = count(sc)[1]
            a, b = sc.reference["grips"][-1], sc.reference["grips"][1]
            state = (
                "approach"
                if t < close
                else ("hold" if t <= release else "open" if t < leave else "free")
            )
            track = [a[0], b[0], v[:n]]
            if i == 0:
                origin = track
            for j, q in enumerate(track):
                if move[j] is None and abs(q - origin[j]).max() > 0.000021:
                    move[j] = i
            for j, (pos, aim, normal) in enumerate((a, b)):
                assert (
                    abs(norm(aim) - 1) < 1e-6
                    and abs(norm(normal) - 1) < 1e-6
                    and abs(np.dot(aim, normal)) < 1e-6
                )
                w = ""
                if state == "hold":
                    w = round(pad_witness(k, j, sc, v), 4)
                    contact.append(w)
                rows.append(
                    [
                        k,
                        i,
                        round(t, 7),
                        j * 2 - 1,
                        *np.round(np.concatenate([pos, aim, normal]), 8),
                        round(sc.reference["close"], 6),
                        state,
                        close,
                        release,
                        leave,
                        w,
                    ]
                )
        print(k, move, np.percentile(contact, [0, 50, 90, 100]), flush=True)
        begin.append([k, *move, close, start, release, leave])
        assert max(move[:2]) < move[2] and close <= move[2] / HZ
        assert max(contact) <= 2 and min(contact) > 0.325
    write(
        "grips",
        "key tick seconds side x_m y_m z_m aim_x aim_y aim_z up_x up_y up_z pinch state closed_s opening_s free_s pad_witness_mm",
        rows,
    )
    write(
        "lead",
        "key minus_hand_tick plus_hand_tick cloth_tick closed_s start_s opening_s free_s",
        begin,
    )


def light():
    with (ROOT / "frequency.csv").open() as f:
        a, b = list(csv.DictReader(f))
    for key in ("peak_pair_pct", "band_pct"):
        assert float(b[key]) < float(a[key])
    assert float(b["peak_pair_pct"]) < 4.0 and float(b["band_pct"]) < 12


def run():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    compare_sizes()
    measure_coil()
    head()
    measured_layers()
    controls()
    light()
    check_models()


if __name__ == "__main__":
    run()
