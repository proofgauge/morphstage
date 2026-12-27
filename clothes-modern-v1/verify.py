"""Check the actual triangles after GLB UV splitting and binary serialization."""

from pathlib import Path
import struct
import json
import numpy as np
from check import Surface
from outfits import LOOKS


def decode(p):
    b = p.read_bytes()
    magic, version, size, header, kind = struct.unpack_from("<4s4I", b)
    if magic != b"glTF" or version != 2 or kind != 0x4E4F534A or size != len(b) or size > 20_000_000:
        raise ValueError(p)
    doc = json.loads(b[20 : 20 + header])

    def access(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        offset = 28 + header + v["byteOffset"] + a.get("byteOffset", 0)
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        k = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(b, dtype, count=k * a["count"], offset=offset).reshape(-1, k)

    result = []
    for mesh in doc["meshes"]:
        pr = mesh["primitives"][0]
        pts = access(pr["attributes"]["POSITION"])
        idx = access(pr["indices"]).reshape(-1, 3)
        result.append((mesh["name"], Surface(idx).update(pts)))
    return result


def check():
    for k in LOOKS:
        p = Path("models", k + ".glb")
        parts = decode(p)
        if parts[0][0] != "Body" or "Upper" not in dict(parts):
            raise ValueError(p)
        count = 0
        for name, mesh in parts[1:]:
            n, _ = mesh.hits(parts[0][1])
            if n:
                raise ValueError((p, name, n))
            count += len(mesh.faces)
        print(k, p.stat().st_size, len(parts), count, 0)


if __name__ == "__main__":
    check()
