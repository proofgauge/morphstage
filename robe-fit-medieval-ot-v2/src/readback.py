"""Read the actual glTF buffers, including the embedded images."""

import io
import json
import struct

import numpy as np
from PIL import Image

from materials import ROOT


def decode(path):
    data = path.read_bytes()
    magic, version, total, n, typ = struct.unpack_from("<4sIII4s", data)
    assert magic == b"glTF" and version == 2 and len(data) == total and typ == b"JSON"
    doc = json.loads(data[20 : 20 + n])
    binary = memoryview(data)[28 + n :]

    def view(i):
        v = doc["bufferViews"][i]
        a = v.get("byteOffset", 0)
        return binary[a : a + v["byteLength"]]

    def read(i):
        a = doc["accessors"][i]
        x = np.frombuffer(
            view(a["bufferView"]),
            dtype={5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[
                a["componentType"]
            ],
        )
        return x.reshape(a["count"], -1)

    textures = []
    for tex in doc["textures"]:
        img = doc["images"][tex["source"]]
        b = view(img["bufferView"])
        assert b == (ROOT / "maps" / (img["name"] + ".jpg")).read_bytes()
        textures.append(np.array(Image.open(io.BytesIO(b))))
    materials = {}
    for m in doc["materials"]:
        pbr = m["pbrMetallicRoughness"]

        def index(obj, key):
            return obj.get(key, {}).get("index", -1)

        materials[m["name"]] = (
            index(pbr, "baseColorTexture"),
            index(m, "normalTexture"),
            -2 if m["name"] == "WickLight" else index(m, "emissiveTexture"),
            pbr["roughnessFactor"],
            pbr["metallicFactor"],
        )

    def zup(p):
        return p[:, [0, 2, 1]] * [1, -1, 1]

    nodes = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        name = node["name"]
        assert name not in nodes
        nodes[name] = {}
        for item in doc["meshes"][node["mesh"]]["primitives"]:
            d = {k: read(v) for k, v in item["attributes"].items()}
            mat = doc["materials"][item["material"]]["name"]
            p = zup(d["POSITION"])
            n = zup(d["NORMAL"])
            rgb = d["COLOR_0"][:, :3] / 255.0
            uv = d.get("TEXCOORD_0", np.zeros((len(p), 2)))
            t = d.get("TANGENT", np.tile([1, 0, 0, 1], (len(p), 1)))
            v = np.float32(np.c_[p, n, zup(t), t[:, 3], uv, rgb])
            f = read(item["indices"]).astype(np.int32).reshape(-1, 3)
            nodes[name][mat] = (v, f)
    return nodes, materials, textures
