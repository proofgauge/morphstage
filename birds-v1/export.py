"""Binary glTF 2.0 writer. Freeze arbitrary frames or store an exact, stepped cyclic beat."""

import json
import struct
from pathlib import Path

import numpy as np

from birds import BIRDS, bird
from mesh import norm


def xyz(x):
    return np.ascontiguousarray(x[:, [0, 2, 1]] * [1, 1, -1], dtype="<f4")


def glb(path, kind="dove", seconds=0.0, action="spread", keys=0):
    if keys:
        action = "loop"
        seconds = 0.0
    b = BIRDS[kind]
    v, f, regions, _state = bird(kind, seconds, action)
    pos = xyz(v[:, :3])
    normal = norm(xyz(v[:, 3:6]))
    color = v[:, 6:9].clip(0, 1)
    if np.min(np.linalg.norm(normal, axis=1)) < 0.999:
        raise ValueError("singular normal")
    data = bytearray()
    doc = {
        "asset": {"version": "2.0", "generator": "Procedural flight"},
        "scenes": [{"nodes": []}],
        "scene": 0,
        "nodes": [],
        "meshes": [],
        "bufferViews": [],
        "accessors": [],
        "materials": [
            {
                "name": "plumage",
                "doubleSided": True,
                "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.73},
            }
        ],
    }

    def block(a, target=None):
        index = len(doc["accessors"])
        offset = len(data)
        a = np.ascontiguousarray(a)
        assert np.isfinite(a).all() and not offset % 4
        data.extend(a.tobytes())
        view = {"buffer": 0, "byteOffset": offset, "byteLength": a.nbytes}
        if target:
            view.update(target=target)
        doc["bufferViews"].append(view)
        m = int(np.prod(a.shape[1:]))
        rows = a.reshape(len(a), m)
        doc["accessors"].append(
            {
                "bufferView": index,
                "count": len(a),
                "type": "SCALAR" if m == 1 else "VEC" + str(m),
                "componentType": 5125 if a.dtype == "<u4" else 5126,
                "min": rows.min(axis=0).tolist(),
                "max": rows.max(axis=0).tolist(),
            }
        )
        return index

    starts = {
        "breast": regions["body"],
        "tail": regions["rectrices"],
        "feet": regions["tarsus-1"],
        "right": regions["primaries_R"],
        "left": regions["primaries_L"],
    }
    morph = []
    for k in range(1, keys):
        other, tri, _, _s = bird(kind, k / (keys * b.hz), action)
        assert np.array_equal(tri, f)
        morph.append((xyz(other[:, :3]) - pos, norm(xyz(other[:, 3:6])) - normal))
    if keys:
        time = block((np.arange(keys + 1) / (keys * b.hz)).astype("<f4"))
        weights = np.eye(keys, dtype="<f4")[np.arange(keys + 1) % keys, 1:]
        values = block(weights.ravel())
        doc["animations"] = [
            {
                "name": "beat",
                "channels": [],
                "samplers": [
                    {"input": time, "output": values, "interpolation": "STEP"}
                ],
            }
        ]
    for i, (label, start) in enumerate(starts.items()):
        end = (
            list(starts.values())[i + 1]
            if i + 1 < len(starts)
            else (len(v), 0, len(f), 0)
        )
        cut = slice(start[0], end[0])
        ids = f[start[2] : end[2]].copy()
        a, c, d = pos[ids].transpose(1, 0, 2)
        n = np.cross(c - a, d - a)
        flip = (n * normal[ids[:, 0]]).sum(1) < 0
        ids[flip] = ids[flip, ::-1]
        assert np.min(ids) >= start[0] and np.max(ids) < end[0]
        ids = (ids - start[0]).astype("<u4")
        prim = {
            "attributes": {
                "POSITION": block(pos[cut], 34962),
                "NORMAL": block(normal[cut], 34962),
                "COLOR_0": block(color[cut].astype("<f4"), 34962),
            },
            "material": 0,
            "indices": block(ids.ravel(), 34963),
        }
        name = kind + "_" + label
        doc["nodes"].append({"name": name, "mesh": i})
        doc["scenes"][0]["nodes"].append(i)
        mesh = {"primitives": [prim], "name": name}
        if keys:
            prim["targets"] = [
                {"POSITION": block(p[cut], 34962), "NORMAL": block(q[cut], 34962)}
                for p, q in morph
            ]
            mesh["weights"] = [0.0] * (keys - 1)
            doc["animations"][0]["channels"].append(
                {"sampler": 0, "target": {"node": i, "path": "weights"}}
            )
        doc["meshes"].append(mesh)
    doc["buffers"] = [{"byteLength": len(data)}]
    raw = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    raw += b" " * (-len(raw) % 4)
    with Path(path).open("wb") as stream:
        stream.write(
            struct.pack(
                "<4s4I", b"glTF", 2, 28 + len(raw) + len(data), len(raw), 0x4E4F534A
            )
        )
        stream.write(raw)
        stream.write(struct.pack("<I4s", len(data), b"BIN\x00"))
        stream.write(data)
    return len(v), len(f), len(data)


if __name__ == "__main__":
    folder = Path("glb")
    folder.mkdir(exist_ok=True)
    for kind in BIRDS:
        print(kind, glb(folder / (kind + ".glb"), kind), flush=True)
    print("beat", glb(folder / "dove-beat.glb", keys=32))
