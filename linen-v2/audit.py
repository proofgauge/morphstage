from pathlib import Path
import sys, csv, time, os

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from support import *
from check import Surface

SCALE = 50000


def pieces(sc):
    for p, uv, mat in sc.sheet:
        yield p
    for p, color in sc.hand:
        yield p


def frame(key="roll", time_s=0.0):
    if key not in KEYS or not (0 <= time_s <= 4):
        raise ValueError((key, time_s))
    return supports(motion(key, time_s))


def stack(sc):
    return np.vstack([a.reshape(-1, 3) for a in pieces(sc)])


def count(s):
    out = [0]
    for p in pieces(s):
        out.append(out[-1] + p.size // 3)
    return np.asarray(out)


def faces(sc, cloth):
    parts = list(pieces(sc))
    n = len(sc.sheet)
    part = parts[:n] if cloth else parts[n:]
    cur = 0
    payload = []
    for p in part:
        payload.append((cloth_grid(sc.key, *p.shape[:2]) if cloth else grid(*p.shape[:2])) + cur)
        cur += p.size // 3
    return np.vstack(payload) if payload else np.empty((0, 3), "i")


def decode(key):
    with np.load(ROOT / "data" / (key + ".npz")) as d:
        p = d["base"].copy()
        yield (p / SCALE).astype("f")
        dp = np.zeros_like(p)
        for change in d["acceleration"]:
            dp += change
            p += dp
            yield (p / SCALE).astype("f")


def write(name, header, rows, folder=""):
    with (ROOT / folder / (name + ".csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def generate(key):
    data = []
    tm = 0.0
    for i in range(N):
        start = time.perf_counter()
        sc = frame(key, i / HZ)
        v = stack(sc)
        tm += time.perf_counter() - start
        if i == 0:
            cut = count(sc)
            cloth = faces(sc, True)
            hand = faces(sc, False)
        assert np.all(count(sc) == cut)
        data.append(np.rint(v * SCALE).astype("i"))
    D = np.diff(np.array(data), axis=0)
    dd = np.diff(D, axis=0, prepend=np.zeros_like(D[:1]))
    assert np.max(np.abs(dd)) < 32768
    file = ROOT / "data" / (key + ".npz")
    np.savez_compressed(
        file,
        base=data[0],
        acceleration=dd.astype("h"),
        ticks_per_metre=SCALE,
        hz=HZ,
        offsets=cut,
        sheets=len(sc.sheet),
        cloth_faces=cloth,
        contact_faces=hand,
    )
    assert file.stat().st_size < 49000000
    return tm, file.stat().st_size


def audit(key):
    sc = frame(key)
    n = count(sc)[len(sc.sheet)]
    cf = faces(sc, True)
    hf = faces(sc, False)
    cloth = Surface(cf)
    hands = Surface(hf) if len(hf) else None
    rows = []
    delta = None
    last = None
    repeat = None
    start = time.perf_counter()
    for i, v in enumerate(decode(key)):
        p = v[:n]
        assert np.max(np.abs(stack(frame(key, i / HZ)) - v)) < 0.0000105
        q = p[: sc.sheet[0][0].size // 3].reshape(sc.sheet[0][0].shape)
        cloth.update(p)
        self_hits, sp = cloth.hits(cloth, 1)
        hits, hp = cloth.hits(hands.update(v[n:]), 1) if hands else (0, None)
        if hits or self_hits:
            if hits:
                print("arm", key, i, p[cf[hp[0, 0], 0]], hf[hp[0, 1], 0], flush=True)
            if self_hits:
                print("cloth", key, i, cf[sp[0]] // B.size, flush=True)
        floor = np.count_nonzero(p[:, 2] < THICK / 2)
        low = float(p[:, 2].min()) - THICK / 2
        norm = lambda u: np.linalg.norm(u, axis=-1)
        travel = bow = rev = quake = 0.0
        if last is not None:
            d = v - last
            travel = norm(d).max()
            if delta is not None:
                bow = 0.5 * norm(d - delta).max()
                rev = 0.5 * np.max(norm(delta) + norm(d) - norm(delta + d))
                flipped = ((d * delta).sum(axis=-1) < 0) & (
                    np.minimum(norm(delta), norm(d)) > 0.0004
                )
                if repeat is not None:
                    quake = np.sum(repeat & flipped)
                repeat = flipped
            delta = d
        last = v
        jump = int(bow > 0.065 or rev > 0.03 or travel > 0.107)
        du = np.diff(q, axis=0)
        dv = np.diff(q, axis=1)
        a, b = du[:-1], du[1:]
        rad = norm(a) * norm(b) * norm(a + b) / np.maximum(2 * norm(np.cross(a, b)), 1.0e-13)
        tight = np.count_nonzero((rad >= 0.01) & (rad <= 0.03))
        rows.append(
            [
                key,
                i,
                round(i / HZ, 7),
                self_hits,
                hits,
                floor,
                round(low * 1000, 4),
                round(1000 * float(travel), 4),
                round(1000 * float(rev), 4),
                round(1000 * float(bow), 4),
                jump,
                int(quake),
                tight,
                round(float(np.ptp(q[:, :, 2])), 6),
                round(float(norm(du).sum(0).mean()), 6),
                round(float(norm(dv).sum(1).mean()), 6),
            ]
        )
    assert len(rows) == N
    write(
        key,
        "name tick seconds cloth_pairs hand_pairs below_support min_gap_mm step_mm reversal_mm midpoint_mm jumps tremor_points tight_samples height_m length_m width_m",
        rows,
        "work",
    )
    worst = np.max(V([row[3:] for row in rows]), axis=0)
    print(key, "max", worst.round(4), flush=True)
    if worst[[0, 1, 2, 7, 8]].any():
        raise ValueError((key, worst))
    return time.perf_counter() - start


def run(key):
    t, s = generate(key)
    print(key, "cache", s, round(t, 3), flush=True)
    a = audit(key)
    (ROOT / "work" / (key + ".cost")).write_text(
        f"{key},{N},{t:.5f},{1000 * t / N:.5f},{a:.5f},{s}\n"
    )


def combine():
    dest = ROOT / "intersections.csv"
    out = []
    cost = []
    for k in KEYS:
        cost.append((ROOT / "work" / (k + ".cost")).read_text())
        lines = (ROOT / "work" / (k + ".csv")).read_text().splitlines(keepends=True)
        assert len(lines) == N + 1
        out.extend(lines if not out else lines[1:])
    dest.write_text("".join(out))
    (ROOT / "cost.csv").write_text(
        "clip,ticks,solve_s,solve_ms_per_tick,verify_s,bytes\n" + "".join(cost)
    )


if __name__ == "__main__":
    import concurrent.futures

    if sys.argv[1:] == ["combine"]:
        combine()
    else:
        with concurrent.futures.ProcessPoolExecutor(3) as pool:
            list(pool.map(run, sys.argv[1:] or KEYS))
        if not sys.argv[1:]:
            combine()
