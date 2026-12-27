"""Export tested quad motions as in the seventh-century wardrobe."""

from motion import *
from check import triangles


def quads(f):
    q = f.reshape(-1, 6)
    assert np.array_equal(q[:, 0], q[:, 3]) and np.array_equal(q[:, 2], q[:, 4])
    q = q[:, [0, 1, 2, 5]].astype(np.int32)
    assert np.array_equal(triangles(q), f)
    return q


def take(
    folder, role, action, height, write_body=False, dirt=None, patch=None, wear=None
):
    a = player(role, dirt, patch, wear)
    name = f"{role}-{action}-{height}"
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / (name + ".npz")
    bodyfile = folder / (name + "-body.npz")
    log = folder / (name + ".csv")
    for path in [file, log] + ([bodyfile] if write_body else []):
        if path.exists():
            raise FileExistsError(path)
    frames = []
    rows = audit(a, action, height, lambda i, p: frames.append(gl(p).astype("f")))
    assert valid(summary(rows)), summary(rows)
    frames = np.stack(frames)
    data = dict(
        role=role,
        motion=action,
        fps=FPS,
        units="m",
        up="+Y",
        front="+Z",
        loop=action in ("walk", "stand"),
        height_m=height * 0.01,
    )
    for j, (label, material, v, f, _) in enumerate(a.parts):
        if j < a.body:
            continue
        k = label.replace("-", "_")
        if k + "_vertices" in data:
            k += "_" + str(material)
        assert k + "_vertices" not in data
        q = quads(f)
        uv = v[:, 6:8]
        normalized = (uv - uv.min(0)) / np.maximum(np.ptp(uv, axis=0), 1.0e-7)
        assert (
            normalized.min() >= 0
            and normalized.max() <= 1
            and np.isfinite(normalized).all()
        )
        yarn = np.zeros((*q.shape, 3), "f")
        yarn[:, :, :2] = uv[q]
        if material in [FLAX, TAR]:
            yarn[:, :, 2] = a.suit.wear
        data[k + "_vertices"] = frames[:, a.offsets[j] : a.offsets[j + 1]]
        data[k + "_faces"] = q
        data[k + "_uv"] = normalized[q]
        data[k + "_material"] = {TAR: 3, GOLD: 4, BRONZE: 4, FLAX: 1}.get(material, 2)
        data[k + "_vertex_rgb"] = np.clip(v[:, 8:11], 0, 1)
        data[k + "_rgb"] = data[k + "_vertex_rgb"].mean(0)
        data[k + "_yarn"] = yarn
    for j, key in enumerate(HEADER[4:], 4):
        data[key] = np.array([r[j] for r in rows])
    write(log, [HEADER, *rows])
    if write_body:
        with bodyfile.open("xb") as stream:
            np.savez_compressed(
                stream,
                body=frames[:, : a.offsets[a.body]],
                faces=a.bounds[0].faces,
                fps=FPS,
            )
    with file.open("xb") as stream:
        np.savez_compressed(stream, **data)
    with np.load(file, allow_pickle=False) as test:
        for k, v in data.items():
            assert np.array_equal(test[k], v)
    print(name, len(data), "arrays", file.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--role", choices=catalog, required=True)
    parser.add_argument("--action", choices=ACTIONS, required=True)
    parser.add_argument("--height", type=int)
    parser.add_argument("--write-body", action="store_true")
    for k in ("dirt", "wear", "patch"):
        parser.add_argument("--" + k, type=int if k == "patch" else float)
    args = parser.parse_args()
    h = args.height or heights(args.role)[0]
    if h not in heights(args.role):
        parser.error("heights in cm: " + str(heights(args.role)))
    take(
        args.output,
        args.role,
        args.action,
        h,
        args.write_body,
        args.dirt,
        args.patch,
        args.wear,
    )
