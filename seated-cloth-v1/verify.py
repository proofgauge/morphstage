"""Reload actual delivery arrays and compare the posed surfaces and all CSV rows."""

import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from dress import PALETTE, contacts, outfit
from pose import FITS, POSES, PROFILES, pose, transform
from series import CLOTH
from tracks import SEQUENCES, N, stats


def audit(c):
    prefix = Path("motion")
    a = SEQUENCES[c]
    with open(prefix / "frames.csv") as f:
        rows = {
            (int(row[1]), row[2]): [float(x) for x in row[3:]]
            for row in list(csv.reader(f))[1:]
            if int(row[0]) == c + 1
        }
    template, _ = outfit(*a)
    body = template[0]
    seat = [p for p in template if p.group == "seat"]
    with np.load(prefix / f"{c + 1:02}-{a[-1]}.npz", allow_pickle=False) as z:
        np.testing.assert_array_equal(z["settings"], a)
        np.testing.assert_allclose(z["time"], np.linspace(0, 1, N))
        assert int(z["fps"]) == 24
        x = {it.group: z[it.group + "_p"] for it in template if it.group in CLOTH}
        assert set(x) == {k[:-2] for k in z.files if k.endswith("_p")}
        assert len(rows) == N * len(x)
        measurements = stats(x)
        for h in template:
            k = h.group
            if k not in x:
                continue
            np.testing.assert_array_equal(z[k + "_f"], h.f)
            assert np.isfinite(x[k]).all() and x[k].shape == (N, len(h.p), 3)
            for i, t in enumerate(z["time"]):
                m = pose(*a[1:], float(t))
                body.p = transform(m, m.body)
                h.p = x[k][i]
                _, n, s = contacts([body, h] + seat)[0]
                speed, acc, rev, jump, jitter = measurements[k][i]
                assert not (n or s or jump or jitter) and speed < 50 and acc < 12, (
                    a,
                    i,
                )
                np.testing.assert_allclose(
                    [n, s, speed, acc, rev, jump, jitter],
                    rows[i, k],
                    rtol=0,
                    atol=0.000051,
                )
    return len(rows)


if __name__ == "__main__":
    with open("static.csv") as f:
        rows = list(csv.reader(f))[1:]
    assert len(rows) == 216
    assert {tuple(row[:4]) for row in rows} == set(
        itertools.product(PALETTE, POSES, PROFILES, FITS)
    )
    assert all(row[4:] == ["0", "0"] for row in rows)
    with ProcessPoolExecutor(3) as ex:
        counts = list(ex.map(audit, range(len(SEQUENCES))))
    print(
        len(rows),
        "static poses in table;",
        N * len(counts),
        "recomputed frames,",
        sum(counts),
        "cloth parts",
    )
