"""Uncompressed glTF 2.0, m, Y up. The same function can freeze any simulation time."""

from reel import collection, individual, birds
from pathlib import Path
import numpy as np
import json, struct
from shapes import unit


def save_glb(obj, v, f, path):
    root = dict(
        asset=dict(version="2.0", generator="Procedural fauna 3"),
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        accessors=[],
        bufferViews=[],
        materials=[
            dict(
                name="coat",
                doubleSided=True,
                pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.821),
            )
        ],
    )
    binary = bytearray()

    def put(a, kind):
        n = len(root["accessors"])
        a = np.ascontiguousarray(a)
        view = dict(
            buffer=0, byteOffset=len(binary), byteLength=a.nbytes, target=34963 if a.ndim == 1 else 34962
        )
        info = dict(
            bufferView=n,
            componentType={"f": 5126, "I": 5125, "B": 5121}[a.dtype.char],
            count=len(a),
            type=kind,
        )
        if a.dtype.char == "B":
            info["normalized"] = True
        if a.dtype.char == "f":
            assert np.isfinite(a).all()
            info.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        binary.extend(a.tobytes())
        binary.extend(bytes(-len(binary) % 4))
        root["bufferViews"].append(view)
        root["accessors"].append(info)
        return n

    def y_up(a):
        return np.float32(a[:, [0, 2, 1]] * [1, 1, -1])

    names = ["body", "neck", "head"]
    if obj.s.name in birds:
        names += ["leg.R", "leg.L"]
    else:
        names += ["ear.R", "ear.L", "tail"] + [
            name + "." + label
            for label in ["LH", "LF", "RH", "RF"]
            for name in (("foot",) if hasattr(obj, "hide") else ("leg", "foot"))
        ]
        if obj.s.name == "lion":
            names += ["teeth", "jaw"]
        if obj.load != "none":
            names += ["load"]
        if obj.load == "rider":
            names += ["reins", "rider"]
    start = first = total = 0
    for i, (name, (nv, nf)) in enumerate(zip(names, obj.chunks, strict=True)):
        part = v[start : start + nv]
        points = y_up(part[:, :3])
        normals = y_up(part[:, 3:6])
        faces = f[first : first + nf] - start
        abc = points[faces]
        surface = np.cross(abc[:, 1] - abc[:, 0], abc[:, 2] - abc[:, 0])
        valid = np.linalg.norm(surface, axis=1) > 1.0e-15
        faces = faces[valid]
        inverted = np.sum(surface[valid] * normals[faces].mean(axis=1), axis=1) < 0
        faces[inverted] = faces[inverted, ::-1]
        used, tri = np.unique(faces.ravel(), return_inverse=True)
        n = normals[used]
        n[np.linalg.norm(n, axis=1) < 1.0e-6] = [0, 1, 0]
        color = np.uint8(np.clip(np.c_[part[used, 6:9], np.ones(len(used))] * 255 + 0.5, 0, 255))
        attrs = dict(
            POSITION=put(points[used], "VEC3"),
            NORMAL=put(unit(n).astype("f"), "VEC3"),
            COLOR_0=put(color, "VEC4"),
        )
        prim = dict(attributes=attrs, indices=put(tri.astype("I"), "SCALAR"), material=0)
        root["meshes"].append(dict(name=name, primitives=[prim]))
        root["nodes"].append(dict(name=name, mesh=i))
        root["scenes"][0]["nodes"].append(i)
        start += nv
        first += nf
        total += len(faces)
    assert start == len(v) and first == len(f) <= 60000
    root["buffers"] = [dict(byteLength=len(binary))]
    meta = json.dumps(root, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    data = (
        struct.pack("<4s4I", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), 0x4E4F534A)
        + meta
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )
    path.write_bytes(data)
    return dict(metres=obj.s.height, source_triangles=len(f), triangles=total, size=len(data))


if __name__ == "__main__":
    dest = Path("glb")
    dest.mkdir(exist_ok=True)
    inventory = {}
    for key in [*collection(), *birds]:
        a, speed = individual(key)
        v, f, r = a.evaluate(0, "idle", speed)
        inventory[key] = save_glb(a, v, f, dest / (key + ".glb"))
        print(key, inventory[key], flush=True)
    (dest / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
