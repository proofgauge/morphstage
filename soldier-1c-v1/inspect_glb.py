"""Check the serialized meshes, including the actual UV and index splits."""

import csv
import json
import struct
from pathlib import Path

import numpy as np

from audit import Checks
from forge import Piece
from parade import NAMES


def read(path):
    data = path.read_bytes()
    magic, version, total, n, tag = struct.unpack_from("<4s4I", data)
    assert (magic, version, total, tag) == (b"glTF", 2, len(data), 0x4E4F534A)
    assert total <= 12000000
    doc = json.loads(data[20 : 20 + n])
    length, chunk = struct.unpack_from("<II", data, 20 + n)
    assert chunk == 0x004E4942 and length == len(data) - 28 - n
    blob = memoryview(data)[28 + n :]

    def load(i):
        a = doc["accessors"][i]
        b = doc["bufferViews"][a["bufferView"]]
        d = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        arr = np.frombuffer(
            blob, dtype=d, count=b["byteLength"] // np.dtype(d).itemsize, offset=b["byteOffset"]
        )
        assert np.isfinite(arr).all()
        return arr.reshape(a["count"], -1)

    items = []
    for node in doc["nodes"]:
        m = doc["meshes"][node["mesh"]]["primitives"][0]
        a = m["attributes"]
        p, c = load(a["POSITION"]), load(a["COLOR_0"])
        norm = load(a["NORMAL"])
        assert np.max(abs(np.linalg.norm(norm, axis=1) - 1.0)) < 0.00001
        assert np.all((c >= 0) & (c <= 1))
        f = load(m["indices"]).reshape(-1, 3)
        assert f.max() < len(p)
        if "TANGENT" in a:
            t = load(a["TANGENT"])
            assert np.max(abs((norm * t[:, :3]).sum(1))) < 0.0001
        items.append(Piece(node["name"], node["extras"]["part"], m["material"], p, f, c, None))
    return items


def audit(root, report):
    rows = []
    for name in NAMES:
        path = Path(root) / (name + ".glb")
        items = read(path)
        hits = Checks().step(items)
        if hits:
            raise ValueError((path, hits))
        keys = {p.name for p in items}
        required = {"Body", "Wool tunic", "Sole", "Hobnail", "Caliga straps"}
        if name == "watchman":
            required.update(["Lamp flame", "Wood staff"])
        else:
            required.update(
                ["Oval board", "Hamata", "Gladius blade", "Gladius scabbard", "Pugio blade"]
            )
        assert required.issubset(keys)
        body = next(p for p in items if p.name == "Body")
        rows.append(
            {
                "actor": name,
                "bytes": path.stat().st_size,
                "height_m": round(float(np.ptp(body.p[:, 1])), 4),
                "nodes": len(items),
                "triangles": sum(len(p.f) for p in items),
                "intersections": sum(hits.values()),
            }
        )
    with Path(report).open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "GLBs reloaded and checked")


if __name__ == "__main__":
    import sys

    audit(*sys.argv[1:])
