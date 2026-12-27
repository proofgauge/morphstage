"""GLB 2.0 snapshot mirrors the last quantized sample. No third-party assets."""

from audit import *
import json, struct

OUT = ROOT / "models"


def geometry(k):
    sc = frame(k, (N - 1) / HZ)
    for i, v in enumerate(decode(k)):
        pass
    assert i == N - 1
    assert abs(stack(sc) - v).max() < 0.0000105
    # Rotation Z-up to Y-up with a positive determinant.
    pos = np.ascontiguousarray(v[:, [0, 2, 1]] * V([1, 1, -1], "f"))
    n = count(sc)[len(sc.sheet)]
    f = faces(sc, True)
    h = faces(sc, False)
    allf = np.vstack([f, n + h])
    a, b, c = pos[allf].transpose(1, 0, 2)
    fn = unit(np.cross(b - a, c - a))
    normal = np.zeros_like(pos)
    for col in allf.T:
        np.add.at(normal, col, fn)
    normal = unit(normal)
    normal[np.linalg.norm(normal, axis=1) < 0.5] = Y
    assert abs(np.linalg.norm(normal, axis=1) - 1).max() < 2e-6
    st = np.vstack([x[1].reshape(-1, 3) for x in sc.sheet])[:, :2].astype("f")
    rgb = np.vstack(
        [
            np.tile([0.877, 0.791, 0.63] if j == 1 else [0.889, 0.826, 0.697], (p.size // 3, 1))
            for p, uv, j in sc.sheet
        ]
        + [np.tile(c, (p.size // 3, 1)) for p, c in sc.hand]
    ).astype("f")
    return pos, normal, rgb, st, f, h, n


def snapshot(k, write_file):
    pos, normal, rgb, st, f, h, n = geometry(k)
    data = bytearray()
    views = []
    access = []
    prim = []
    mats = []

    def push(v, kind):
        index = kind == "SCALAR"
        raw = np.ascontiguousarray(v, "<u4" if index else "<f4")
        a = dict(
            bufferView=len(views), componentType=5125 if index else 5126, count=len(raw), type=kind
        )
        if kind == "VEC3":
            a.update(min=raw.min(axis=0).tolist(), max=raw.max(axis=0).tolist())
        access.append(a)
        views.append(
            dict(
                buffer=0,
                byteOffset=len(data),
                byteLength=raw.nbytes,
                target=34963 if index else 34962,
            )
        )
        data.extend(raw.tobytes())
        return len(access) - 1

    for i, idx in enumerate((f, h)):
        if not len(idx):
            continue
        sl = slice(n, None) if i else slice(0, n)
        at = dict(
            POSITION=push(pos[sl], "VEC3"),
            NORMAL=push(normal[sl], "VEC3"),
            COLOR_0=push(rgb[sl], "VEC3"),
        )
        if not i:
            at["TEXCOORD_0"] = push(st, "VEC2")
        prim.append(dict(attributes=at, indices=push(idx.ravel(), "SCALAR"), material=i))
        mats.append(
            dict(
                name="support" if i else "plain weave",
                doubleSided=True,
                pbrMetallicRoughness=dict(roughnessFactor=0.76 if i else 0.93, metallicFactor=0),
            )
        )
    doc = dict(
        asset=dict(version="2.0"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0, name=k)],
        meshes=[dict(primitives=prim)],
        materials=mats,
        buffers=[dict(byteLength=len(data))],
        bufferViews=views,
        accessors=access,
    )
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    blob = (
        struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(data), len(js), 0x4E4F534A)
        + js
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
    file = OUT / (k + ".glb")
    if write_file:
        file.write_bytes(blob)
    old = file.read_bytes()
    header, version, size, length, token = struct.unpack_from("<4sIIII", old)
    assert header == b"glTF" and version == 2 and size == len(old) and token == 0x4E4F534A
    meta = json.loads(old[20 : 20 + length])

    def restore(acc):
        a = meta["accessors"][acc]
        b = meta["bufferViews"][a["bufferView"]]
        return np.frombuffer(
            old,
            "<u4" if a["componentType"] == 5125 else "<f4",
            b["byteLength"] // 4,
            28 + length + b["byteOffset"],
        ).reshape(a["count"], -1)

    pp = meta["meshes"][0]["primitives"]
    assert np.array_equal(np.vstack([restore(q["attributes"]["POSITION"]) for q in pp]), pos)
    assert np.array_equal(restore(pp[0]["attributes"]["TEXCOORD_0"]), st)
    for j, q in enumerate(pp):
        assert np.array_equal(restore(q["indices"]).ravel(), (f, h)[j].ravel())
    assert old == blob and size < 25000000
    return [k, len(pos), len(f), len(h), size]


def check_models(build=False):
    OUT.mkdir(exist_ok=True)
    rows = [snapshot(k, build) for k in KEYS]
    assert len(list(OUT.glob("*.glb"))) == len(KEYS)
    write("models", "key points fabric_triangles other_triangles bytes", rows)
    print("Last frames verified", len(rows))


if __name__ == "__main__":
    check_models("--write" in sys.argv)
