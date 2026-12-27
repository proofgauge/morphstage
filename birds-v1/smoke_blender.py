"""Optional end-user glTF import check. Run with Blender 5.3.1's bpy module installed."""

import json
from pathlib import Path

import bpy
import numpy as np

from birds import BIRDS, bird


def inspect(path):
    kind = path.stem.split("-")[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 48
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()), merge_vertices=False)
    objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert len(objects) == 5
    action = "loop" if path.stem == "dove-beat" else "spread"
    v, tri, *_ = bird(kind, 0.0, action)
    point_count = sum(len(o.data.vertices) for o in objects)
    faces = sum(len(o.data.polygons) for o in objects)
    assert point_count == len(v) and faces == len(tri), (path.name, point_count, faces)
    xyz = np.concatenate(
        [
            np.array([(o.matrix_world @ p.co)[:] for p in o.data.vertices])
            for o in objects
        ]
    )
    delta = float(abs(np.ptp(xyz, axis=0) - np.ptp(v[:, :3], axis=0)).max())
    assert delta < 1e-5, delta
    shape_count = sum(
        len(o.data.shape_keys.key_blocks) - 1 for o in objects if o.data.shape_keys
    )
    if action == "loop":
        assert shape_count == 155
        assert len(bpy.data.actions) > 0
    return {
        "file": path.name,
        "vertices": point_count,
        "triangles": faces,
        "size_error_m": delta,
        "morphs": shape_count,
    }


if __name__ == "__main__":
    reports = []
    for path in sorted(Path("glb").glob("*.glb")):
        r = inspect(path)
        print(r, flush=True)
        reports.append(r)
    assert len(reports) == len(BIRDS) + 1
    Path("import-checks.json").write_text(json.dumps(reports, indent=2) + "\n")
