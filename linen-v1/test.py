"""Revalidate the shipped coordinates without regenerating them."""

from audit import *
import concurrent.futures
import cards


def check_one(k):
    sc = frame(k)
    with np.load(ROOT / "data" / (k + ".npz")) as d:
        assert d["ticks_per_metre"] == SCALE and d["hz"] == HZ
        assert d["sheets"] == len(sc.sheet) and np.array_equal(d["offsets"], count(sc))
        assert np.array_equal(d["cloth_faces"], faces(sc, True))
        assert np.array_equal(d["contact_faces"], faces(sc, False))
    audit(k)
    with (ROOT / "work" / (k + ".csv")).open() as fp:
        data = list(csv.DictReader(fp))
    assert [int(r["tick"]) for r in data] == list(range(N))
    return data


def run_checks():
    assert abs(MASS - 1.012) < 1.0e-10
    assert (U[-1, 0] - U[0, 0], B[0, -1] - B[0, 0]) == (4.4, 1.0)
    v = V([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0.2, 0.2, -0.5], [0.1, 0.2, 1], [0.4, 0.2, 0]])
    q = Surface([[0, 1, 2], [3, 4, 5]]).update(v)
    assert q.hits(q)[0] > 0
    v[3:] += Z
    q.update(v)
    assert q.hits(q)[0] == 0
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        rows = sum(pool.map(check_one, KEYS), [])
    with (ROOT / "intersections.csv").open() as f:
        saved = list(csv.DictReader(f))
    assert len(rows) == len(saved) == N * len(KEYS)
    for r, s in zip(rows, saved):
        assert r["name"] == s["name"]
        for key in list(r)[1:]:
            assert abs(float(r[key]) - float(s[key])) < 1e-3
    assert max(int(r["tight_samples"]) for r in rows if r["name"] == "fold") > 0
    for key in ("arms", "shoulder"):
        assert min(float(r["height_m"]) for r in rows if r["name"] == key) > 1
    cards.check()
    print(len(rows), "ticks matched,", len(KEYS), "cards passed")


if __name__ == "__main__":
    run_checks()
