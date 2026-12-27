"""Independently re-open one local garment take and its matching body mesh."""

from pathlib import Path
import csv, sys
import numpy as np
from check import Surface, triangles
from motion import ACTIONS, FRAMES, HEIGHTS, valid, summary, HEADER


def test(path):
    bodyfile = path.with_name(path.stem + "-body.npz")
    with (
        np.load(path, allow_pickle=False) as data,
        np.load(bodyfile, allow_pickle=False) as model,
    ):
        role = str(data["role"])
        act = str(data["motion"])
        height = int(round(float(data["height_m"]) * 100))
        assert act in ACTIONS and height in HEIGHTS
        assert int(data["fps"]) == int(model["fps"]) == 24 and not bool(data["loop"])
        assert [str(data[k]) for k in ["units", "up", "front"]] == ["m", "+Y", "+Z"]
        groups = [s[:-9] for s in data.files if s.endswith("_vertices")]
        assert {"robe", "sleeves", "shoes"} <= set(groups)
        v = []
        f = []
        n = 0
        for key in groups:

            def arr(s):
                return data[key + "_" + s]

            p = arr("vertices")
            q = arr("faces")
            assert (
                p.dtype == np.float32
                and p.shape == (FRAMES, p.shape[1], 3)
                and np.isfinite(p).all()
            )
            assert (
                q.dtype == np.int32
                and q.shape == (len(q), 4)
                and q.min() >= 0
                and q.max() < p.shape[1]
            )
            uv = arr("uv")
            assert (
                uv.dtype == np.float32
                and uv.shape == (len(q), 4, 2)
                and 0 <= uv.min() <= uv.max() <= 1
            )
            assert (
                arr("yarn").shape == (len(q), 4, 3) and np.isfinite(arr("yarn")).all()
            )
            assert int(arr("material")) in (1, 2, 3, 4)
            for suffix, shape in [("rgb", (3,)), ("vertex_rgb", (p.shape[1], 3))]:
                c = arr(suffix)
                assert c.shape == shape and 0 <= c.min() <= c.max() <= 1
            v.append(p)
            f.append(triangles(q) + n)
            n += p.shape[1]
        body = model["body"]
        # The contact audit includes hair on the anatomy side. Preserve this partition on readback.
        offset = 0
        skin, cloth = [], []
        for key, x in zip(groups, f):
            (skin if key in ("body_hair", "body_beard") else cloth).append(x)
        v = np.concatenate(v, axis=1)
        skin.append(model["faces"] + n)
        a, b = Surface(np.vstack(skin)), Surface(np.vstack(cloth))
        rows = []
        with path.with_suffix(".csv").open() as fh:
            table = list(csv.reader(fh))
        assert table[0] == HEADER and len(table) == FRAMES + 1
        for i in range(FRAMES):
            frame = np.concatenate([v[i], body[i]])
            hits, _ = a.update(frame).hits(b.update(v[i]))
            assert hits == data["body_cloth_pairs"][i] == 0, (i, hits)
            row = [role, act, height, i, hits, *[float(data[k][i]) for k in HEADER[5:]]]
            assert table[i + 1] == [str(u) for u in row]
            rows.append(row)
        assert valid(summary(rows))
        print(
            role,
            act,
            height,
            len(groups),
            "groups",
            FRAMES,
            "frames",
            n,
            "vertices",
            len(b.faces),
            "cloth triangles",
            len(a.faces),
            "anatomy triangles",
        )


if __name__ == "__main__":
    test(Path(sys.argv[1]))
