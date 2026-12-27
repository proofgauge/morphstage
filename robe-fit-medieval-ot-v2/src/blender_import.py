"""Batch check for clean background Blender processes only. Discards the current scene."""

import csv
import json
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def test(row):
    k = row["name"]
    card = json.loads((ROOT / "src" / (k + ".part.json")).read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(ROOT / "models" / (k + ".glb"))) == {
        "FINISHED"
    }
    objs = list(bpy.context.scene.objects)
    assert all(not o.name.startswith("Body.") and o.type == "MESH" for o in objs)
    coords = []
    faces = 0
    for o in objs:
        v = np.empty(3 * len(o.data.vertices), dtype="f")
        o.data.vertices.foreach_get("co", v)
        mat = np.array(o.matrix_world)
        coords.append(v.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3])
        assert len(o.data.color_attributes) and len(o.data.materials), o.name
        faces += len(o.data.polygons)
    bound = np.ptp(np.concatenate(coords), axis=0)
    dev = np.max(np.abs(np.asarray(card["size_m"]) - bound))
    imgs = [
        t.image
        for m in bpy.data.materials
        if m.use_nodes
        for t in m.node_tree.nodes
        if t.type == "TEX_IMAGE"
    ]
    assert imgs and all(i and min(i.size) > 0 for i in imgs)
    assert dev < 1e-5 and faces == int(row["triangles"]), (k, bound, faces, dev)
    return [k, len(objs), faces, len(imgs), float(dev)]


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run only in a new background process")
    with (ROOT / "cards.csv").open() as f:
        data = [test(row) for row in csv.DictReader(f)]
    with (ROOT / "import.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["name", "objects", "faces", "texture_nodes", "peak_extent_error_m"]
        )
        out.writerows(data)
    print(len(data), "meshes checked, max extent error", max(r[-1] for r in data))
