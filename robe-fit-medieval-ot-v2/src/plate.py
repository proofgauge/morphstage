"""Compare letter and breastplate geometry in the coordinate frame of the chest panel."""

import sys
from pathlib import Path

import numpy as np

from grading import store
from materials import ROOT
from readback import decode


def check(old_path):
    a, b = (decode(p)[0] for p in (old_path, ROOT / "models/ephod.glb"))

    def part(d, k):
        mesh = d[k]
        assert len(mesh) == 1
        return next(iter(mesh.values()))

    delta = part(b, "Breastpiece")[0][0, :3] - part(a, "Breastpiece")[0][0, :3]
    rows = []
    for k in ["Letters", "Plate", "Breastpiece", "Frame"] + [
        f"Gem{i:02d}" for i in range(1, 13)
    ]:
        x, u = part(a, k)
        y, v = part(b, k)
        assert np.array_equal(u, v)
        assert np.array_equal(x[:, 12:], y[:, 12:])
        if k in ("Letters", "Plate"):
            assert np.array_equal(x[:, :3], y[:, :3])
            offset = np.zeros(3)
        else:
            offset = delta
        residual = 1000 * float(np.abs(y[:, :3] - x[:, :3] - offset).max())
        assert residual < 0.001
        rows.append([k, len(x), len(v), residual, *offset.tolist()])
    store("plate.csv", "name vertices triangles peak_error_mm dx_m dy_m dz_m", rows)
    print("v1 to v2 (m)", delta, "mm", max(row[3] for row in rows))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
