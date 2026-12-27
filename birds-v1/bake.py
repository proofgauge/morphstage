"""Optional Blender motion cache for arbitrary trajectories, keeping one indexed topology."""

import argparse
import struct
from pathlib import Path

import numpy as np

from birds import BIRDS, bird
from scenes import flock


def generate(kind, action, t):
    if action == "flock":
        return flock(kind, t)[:2]
    return bird(kind, t, action)[:2]


def bake(folder, kind="dove", action="hover", frames=192, fps=48):
    """Use from a fresh Python process. Always save the .blend and the .mdd together."""
    import bpy

    folder = Path(folder).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    label = kind + "-" + action
    target = folder / (label + ".blend")
    cache = folder / (label + ".mdd")
    if cache.exists() or target.exists():
        raise FileExistsError("choose an empty destination")
    if frames < 2 or fps <= 0:
        raise ValueError("count or fps")
    v, f = generate(kind, action, 0.0)
    index = np.array(f, copy=True)
    triangles = v[index, :3]
    a, c, d = triangles.transpose(1, 0, 2)
    flip = (np.cross(c - a, d - a) * v[index[:, 0], 3:6]).sum(-1) < 0
    index[flip] = index[flip, ::-1]
    with cache.open("xb") as stream:
        stream.write(struct.pack(">II", frames, len(v)))
        stream.write((np.arange(frames) / fps).astype(">f4").tobytes())
        for j in range(frames):
            p, tri = generate(kind, action, j / fps)
            assert np.array_equal(f, tri) and len(p) == len(v)
            stream.write(p[:, :3].astype(">f4").tobytes())

    # Do not edit the current scene. Use a new one and save just that scene.
    sc = bpy.data.scenes.new(label)
    sc.render.fps = fps
    sc.frame_start = 1
    sc.frame_end = frames
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(v[:, :3].tolist(), [], index.tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(index), np.bool_))
    rgba = np.column_stack((v[:, 6:9].clip(0, 1), np.ones(len(v), "f")))
    attr = mesh.color_attributes.new(name="plumage", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", rgba.ravel())
    obj = bpy.data.objects.new(label, mesh)
    sc.collection.objects.link(obj)
    m = bpy.data.materials.new(label)
    if m.node_tree is None:
        m.use_nodes = True
    material = m.node_tree.nodes.get("Principled BSDF")
    tint = m.node_tree.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "plumage"
    m.node_tree.links.new(tint.outputs[0], material.inputs["Base Color"])
    material.inputs["Roughness"].default_value = 0.74
    obj.data.materials.append(m)
    mod = obj.modifiers.new("Flight", "MESH_CACHE")
    mod.cache_format = "MDD"
    mod.filepath = "//" + cache.name
    mod.time_mode = "FRAME"
    mod.frame_start = 1
    mod.forward_axis = "POS_Y"
    mod.up_axis = "POS_Z"
    bpy.data.libraries.write(str(target), {sc}, fake_user=True)
    return target


def verify(path, kind, action, frames, fps):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    obj = next(o for o in scene.objects if o.type == "MESH")
    for j in {0, 1, frames // 2, frames - 1}:
        scene.frame_set(j + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(graph)
        expect = generate(kind, action, j / fps)[0][:, :3]
        actual = np.empty((len(expect), 3), "f")
        evaluated.data.vertices.foreach_get("co", actual.ravel())
        err = float(np.abs(actual - expect).max())
        print(path.name, "frame", j + 1, "max coordinate error m", err, flush=True)
        assert err < 0.00001


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--kind", choices=list(BIRDS), default="dove")
    ap.add_argument(
        "--action",
        choices=[
            "hover",
            "spiral",
            "land",
            "launch",
            "perch",
            "thermal",
            "cruise",
            "flock",
            "loop",
        ],
        default="hover",
    )
    ap.add_argument("--frames", type=int, default=192)
    ap.add_argument("--fps", type=int, default=48)
    opt = ap.parse_args()
    args = opt.kind, opt.action, opt.frames, opt.fps
    verify(bake(opt.folder, *args), *args)
