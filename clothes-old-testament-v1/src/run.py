"""Optional take exporter. Mesh format follows the 7c quad/UV convention."""

from pathlib import Path
from motion import *
from mesh import collect
from check import triangles


def quads(f):
    # Both winding orders of a rectangular cell retain the source (0,2) diagonal.
    p = f[::2]
    t = f[1::2]
    assert np.all((t == p[:, 0:1]).any(1)) and np.all((t == p[:, 2:3]).any(1))
    q = np.column_stack([p, t.sum(1) - p[:, 0] - p[:, 2]]).astype("i")
    assert np.all(q >= 0)
    assert np.array_equal(triangles(q)[::2], f[::2])
    assert any_order(triangles(q)[1::2], t)
    return q


def any_order(a, b):
    return np.logical_or.reduce(
        [(a == np.roll(b, k, axis=1)).all(1) for k in range(3)]
    ).all()


def groups():
    mapping = {
        "Tunic": "robe",
        "Neckline": "neckline",
        "Belt": "belt",
        "Shoes": "shoes",
        "Sleeves": "sleeves",
        "Stole": "stole",
        "Kerchief": "hood",
        "Shawl": "mantle",
    }
    for part, group in parts.items():
        if part.startswith("Body.") and part not in ["Body.hair", "Body.beard"]:
            continue
        key = mapping.get(part, part.replace(".", "_").lower())
        for j, (mat, pieces) in enumerate(group.items()):
            yield key if j == 0 else key + "_" + mat.lower(), mat, pieces


def write_take(folder, role, motion, height, write_body=False):
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{role}-{motion}-{height}"
    target = folder / (name + ".npz")
    bodyfile = folder / (name + "-body.npz")
    for file in [target, folder / (name + ".csv")] + ([bodyfile] if write_body else []):
        if file.exists():
            raise FileExistsError(file)
    payload = dict(
        role=role,
        motion=motion,
        fps=24,
        loop=False,
        height_m=height * 0.01,
        units="m",
        up="+Y",
        front="+Z",
    )
    body = []
    topology = {}

    def take(i, m):
        for k, mat, items in groups():
            v, n, uv, rgb, f = collect(items)
            if i == 0:
                assert k not in topology
                q = quads(f)
                topology[k] = f
                yarn = np.zeros((len(q), 4, 3), "f")
                yarn[:, :, :2] = uv[q]
                coords = (uv - uv.min(0)) / np.maximum(np.ptp(uv, 0), 1.0e-8)
                payload[k + "_uv"] = np.float32(coords[q])
                payload[k + "_faces"] = q
                payload[k + "_yarn"] = yarn
                payload[k + "_material"] = {
                    "Wool": 1,
                    "Felt": 1,
                    "Leather": 3,
                    "Gold": 4,
                    "Jewel": 4,
                    "Trim": 4,
                }.get(mat, 2)
                payload[k + "_vertex_rgb"] = np.clip(rgb, 0, 1)
                payload[k + "_rgb"] = payload[k + "_vertex_rgb"].mean(0)
                payload[k + "_vertices"] = np.empty((FRAMES, len(v), 3), "f")
            assert np.array_equal(topology[k], f)
            payload[k + "_vertices"][i] = v
        if write_body:
            raw = collect(
                [
                    p
                    for part, g in parts.items()
                    if part.startswith("Body.")
                    and part not in ["Body.hair", "Body.beard"]
                    for batch in g.values()
                    for p in batch
                ]
            )
            if i == 0:
                payload["base_topology"] = raw[-1]
            else:
                assert np.array_equal(payload["base_topology"], raw[-1])
            body.append(raw[0])

    rows = audit(role, motion, height, take)
    assert valid(summary(rows)), summary(rows)
    write(folder / (name + ".csv"), [HEADER, *rows])
    if write_body:
        with bodyfile.open("xb") as stream:
            np.savez_compressed(
                stream, body=np.stack(body), faces=payload.pop("base_topology"), fps=24
            )
    for j, k in enumerate(HEADER[4:], 4):
        payload[k] = np.asarray([r[j] for r in rows])
    with target.open("xb") as stream:
        np.savez_compressed(stream, **payload)
    with np.load(target, allow_pickle=False) as data:
        for k, v in payload.items():
            assert np.array_equal(data[k], v), k
    print(name, len(topology), "groups", target.stat().st_size, "bytes", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--role", choices=styles)
    p.add_argument("--action", choices=ACTIONS)
    p.add_argument("--height", choices=HEIGHTS, type=int)
    p.add_argument("--write-body", action="store_true")
    a = p.parse_args()
    for r, m, h in jobs([a.role] if a.role else styles):
        if (a.action is None or m == a.action) and (a.height is None or h == a.height):
            write_take(a.output, r, m, h, a.write_body)


if __name__ == "__main__":
    main()
