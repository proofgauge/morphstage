"""Re-open finished models, count triangles and verify framing and era differences."""

from pathlib import Path
import sys, csv, struct, json

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from costume import *


def require(test, *why):
    if not test:
        raise ValueError(why)


def inspect(name):
    raw = (ROOT / "scenes" / (name + ".glb")).read_bytes()
    require(len(raw) < 20_000_000, name, len(raw))
    L = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20 : 20 + L])

    def read(i):
        a = d["accessors"][i]
        q = d["bufferViews"][a["bufferView"]]
        offset = 28 + L + q["byteOffset"]
        return np.frombuffer(
            memoryview(raw)[offset : offset + q["byteLength"]],
            dtype={5126: "f", 5125: "I", 5123: "H"}[a["componentType"]],
        ).reshape(a["count"], -1)

    points = []
    tri = 0
    names = set()
    for part in d["meshes"]:
        pr = part["primitives"][0]
        n = part["name"]
        v = read(pr["attributes"]["POSITION"])[:, [0, 2, 1]] * [1, -1, 1]
        f = read(pr["indices"]).reshape(-1, 3)
        require(np.isfinite(v).all() and f.max() < len(v), name, n)
        tri += len(f)
        names.add(n)
        points.append(v)
    require(
        {"sole", "form-hand", "form-neck", "form-head", "sleeve"}.issubset(names),
        name,
        "form",
    )
    a = np.vstack(points)
    size = np.ptp(a, axis=0)
    require(-0.001 <= a[:, 2].min() < 0.003 and 1.67 < size[2] < 1.91, name, size)
    margins = []
    for angle in [0, 90, 180]:
        u = np.deg2rad(angle)
        pos = V([5.7 * sin(u), -5.7 * cos(u), 1.118])
        d = unit(V([0.0, 0.0, 0.944]) - pos)
        right = unit(np.cross(d, Z))
        p = (a - pos) @ V([right, np.cross(right, d), d]).T
        f = np.abs(p[:, :2]) / p[:, 2:] * [1.0, 2 / 3] / np.tan(14.21 * pi / 360)
        margins.append(0.5 * (1.0 - f.max()))
    require(min(margins) > 0.016, name, "cropped", min(margins))
    return names, dict(
        name=name,
        bytes=len(raw),
        triangles=tri,
        width_m=round(size[0], 5),
        depth_m=round(size[1], 5),
        height_m=round(size[2], 5),
        min_margin=round(min(margins), 6),
    )


rows = []
for role in roles:
    a, b = [inspect(role + "-" + str(y)) for y in years]
    require(
        a[0] != b[0] or abs(a[1]["width_m"] - b[1]["width_m"]) > 0.01,
        role,
        "no cut change",
    )
    rows.extend([a[1], b[1]])
with open(ROOT / "measurements.csv", "w", newline="") as dst:
    writer = csv.DictWriter(dst, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
print(
    "GLBs",
    len(rows),
    "max bytes",
    max(q["bytes"] for q in rows),
    "min margin",
    min(q["min_margin"] for q in rows),
)
