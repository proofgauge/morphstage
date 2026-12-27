import ctypes as C, sys, time, subprocess, io, os
from PIL import Image
from form import *

from math import radians

lib = C.CDLL(str(ROOT / "work/light.so"))


def ptr(a):
    return C.c_void_p(a.ctypes.data)


bank = []
labels = []


def send(k, v, f):
    v = np.ascontiguousarray(v, dtype="f")
    f = np.ascontiguousarray(f, dtype="i")
    bank.extend((v, f))
    lib.geometry(len(v), len(f), k, ptr(v), ptr(f))


def load(file, pose=0):
    raw = (ROOT / "scenes" / (file + ".glb")).read_bytes()
    L = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20 : 20 + L])

    def view(i):
        b = d["bufferViews"][i]
        off = 28 + L + b["byteOffset"]
        return memoryview(raw)[off : off + b["byteLength"]]

    def read(i):
        a = d["accessors"][i]
        b = np.frombuffer(
            view(a["bufferView"]),
            dtype={5126: "f", 5123: "H", 5125: "I", 5121: "B"}[a["componentType"]],
        )
        return b.reshape(a["count"], -1)

    for im in d.get("images", []):
        a = np.asarray(Image.open(io.BytesIO(view(im["bufferView"]))))
        bank.append(a)
        typ, end = im["name"].split("_")
        lib.texture(MAPS.index(typ) * 2 + (end == "normal"), len(a), ptr(a))
    allnodes = defaultdict(list)
    for n in d["nodes"]:
        allnodes[n["mesh"]].append(n)
    for i, m in enumerate(d["meshes"]):
        pr = m["primitives"][0]
        a = pr["attributes"]
        k = NAMES.index(d["materials"][pr["material"]]["name"])
        p = read(a["POSITION"])
        nv = len(p)
        v = np.zeros((nv, 15), "f")

        def ungl(q):
            return q[:, [0, 2, 1]] * [1, -1, 1]

        v[:, :3] = ungl(p)
        v[:, 3:6] = ungl(read(a["NORMAL"]))
        v[:, 8:11] = read(a["COLOR_0"])[:, :3] / 255.0
        if k < 4:
            v[:, 6:8] = read(a["TEXCOORD_0"])
            t = read(a["TANGENT"])
            v[:, 11:14] = ungl(t)
            v[:, 14] = t[:, 3]
        f = read(pr["indices"]).reshape(-1, 3)
        vv = []
        for n in allnodes[i]:
            b = v.copy()
            from scipy.spatial.transform import Rotation

            x, z, ny, q = n["rotation"]
            R = Rotation.from_quat([x, -ny, z, q]).as_matrix().T
            scale = V(n["scale"])[[0, 2, 1]]
            b[:, :3] = (v[:, :3] * scale) @ R + ungl(V([n["translation"]]))
            b[:, 3:6] = unit(v[:, 3:6] / scale) @ R
            b[:, 11:14] = v[:, 11:14] @ R
            vv.append(b)
        faces = (
            f.astype("i")[None, :, :]
            + nv * np.arange(len(vv), dtype="i")[:, None, None]
        ).reshape(-1, 3)
        labels.append(m["name"])
        send(k, np.vstack(vv), faces)
