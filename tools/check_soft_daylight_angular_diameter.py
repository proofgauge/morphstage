"""Compare real Blender lighting rigs with the pinned main baseline.

Run from an approved Blender installation; no network or output file.
Optional tiny CPU render checks actual sun setup, not portrait art quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
BASELINE_BLOB = "1e72e0a36ac7905b57722a5bc4c7c0505cc2def2"


def module_from_source(name, source, filename):
    mod = types.ModuleType(name)
    mod.__file__ = str(filename)
    exec(compile(source, str(filename), "exec"), mod.__dict__)
    return mod


def clear_lighting(bpy):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    bpy.context.scene.world = None
    for world in list(bpy.data.worlds):
        bpy.data.worlds.remove(world)


def snapshot(bpy):
    rows = []
    for obj in sorted((x for x in bpy.data.objects if x.type == "LIGHT"), key=lambda x: x.name):
        light = obj.data
        extra = {"angle": float(light.angle)} if light.type == "SUN" else (
            {"shape": light.shape, "size": float(light.size), "size_y": float(light.size_y)}
            if light.type == "AREA" else {})
        rows.append((obj.name, light.type, tuple(obj.location), tuple(obj.rotation_euler),
                     float(light.energy), tuple(light.color), extra))
    world = bpy.context.scene.world
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    return rows, tuple(background.inputs["Color"].default_value), float(background.inputs["Strength"].default_value)


def compare(bpy, baseline, candidate, looks):
    n = 0
    for preset in baseline.PRESET_LIGHTING:
        for look in looks:
            clear_lighting(bpy)
            a = baseline.setup_lighting({"preset": preset}, look=look)
            old = snapshot(bpy)
            clear_lighting(bpy)
            b = candidate.setup_lighting({"preset": preset}, look=look)
            new = snapshot(bpy)
            if a != b or old != new:
                raise RuntimeError(f"Default rig changed: {preset}/{look}")
            n += 1
    clear_lighting(bpy)
    old = baseline.setup_lighting({"preset": "soft_daylight"}, look="photoreal")
    original = snapshot(bpy)
    clear_lighting(bpy)
    doc = {"preset": "soft_daylight", "sun": {"angular_diameter_deg": 12}}
    new = candidate.setup_lighting(doc, look="photoreal")
    changed = snapshot(bpy)
    assert math.isclose(bpy.data.objects["MS_Sun"].data.angle, math.radians(12), abs_tol=2e-8)
    orig_rows, orig_color, orig_strength = original
    new_rows, new_color, new_strength = changed
    assert orig_color == new_color and orig_strength == new_strength
    assert len(orig_rows) == len(new_rows)
    differences = 0
    for left, right in zip(orig_rows, new_rows, strict=True):
        if left[0] == "MS_Sun":
            assert left[:-1] == right[:-1]
            assert math.isclose(left[-1]["angle"], .009, abs_tol=1e-8)
            assert math.isclose(right[-1]["angle"], math.radians(12), abs_tol=2e-8)
            differences += 1
        else:
            assert left == right
    assert differences == 1
    del new["sun"]["angular_diameter_deg"]
    assert new == old
    assert doc["sun"]["angular_diameter_deg"] == 12
    print("REAL_BLENDER_DEFAULT_RIG_MATRIX", n, "exact",
          "actual angle RNA baseline/candidate",orig_rows[1 if orig_rows[0][0]!="MS_Sun" else 0][-1],
          new_rows[1 if new_rows[0][0]!="MS_Sun" else 0][-1], flush=True)
    # Verify actual Blender RNA endpoints as well as the reviewed 12-degree value.
    prop = bpy.types.SunLight.bl_rna.properties["angle"]
    assert math.isclose(prop.hard_min, 0.0, abs_tol=1e-8)
    assert math.isclose(prop.hard_max, math.pi, abs_tol=1e-6)
    for degree in (0.0, 180.0):
        clear_lighting(bpy)
        candidate.setup_lighting({"preset": "soft_daylight", "sun": {"angular_diameter_deg": degree}},
                                 look="photoreal")
        assert math.isclose(bpy.data.objects["MS_Sun"].data.angle, math.radians(degree), abs_tol=2e-7)
    print("REAL_BLENDER_RNA_ENDPOINTS", prop.hard_min, prop.hard_max, flush=True)
    # Fail before mutating an existing valid world or light rig.
    sentinel = snapshot(bpy)
    for doc, look in [
        ({"preset":"soft_daylight","sun":{"angular_diameter_deg":None}},"photoreal"),
        ({"preset":"soft_daylight","sun":{"angular_diameter_deg":float("nan")}},"photoreal"),
        ({"preset":"moonlit_night","sun":{"angular_diameter_deg":12}},"photoreal"),
        ({"preset":"soft_daylight","sun":{"angular_diameter_deg":12}},"baroque"),
    ]:
        try:
            candidate.setup_lighting(doc,look=look)
        except ValueError:
            assert snapshot(bpy)==sentinel
        else:
            raise RuntimeError("Invalid opt-in did not fail before mutation")
    print("REAL_BLENDER_INVALID_SCOPE_NO_MUTATION",4,flush=True)


def render_probe(bpy, candidate):
    from mathutils import Vector
    import numpy as np
    clear_lighting(bpy)
    bpy.ops.mesh.primitive_plane_add(size=8)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.72,
                                        location=(0,0,.72))
    camera_data=bpy.data.cameras.new("AuditCamera")
    camera=bpy.data.objects.new("AuditCamera",camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location=(3.2,-5.2,3.1)
    camera.rotation_euler=(Vector((0.,0.,.55))-camera.location).to_track_quat("-Z","Y").to_euler()
    scene=bpy.context.scene
    scene.camera=camera
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=False
    scene.cycles.seed=47
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x=96
    scene.render.resolution_y=96
    scene.render.resolution_percentage=100
    samples=[]
    for angle in (None,12):
        clear_lighting(bpy)
        doc={"preset":"soft_daylight"}
        if angle is not None:doc["sun"]={"angular_diameter_deg":angle}
        candidate.setup_lighting(doc,look="photoreal")
        candidate.apply_view_grade(doc)
        result=bpy.ops.render.render(write_still=False)
        assert "FINISHED" in result
        actual=float(bpy.data.objects["MS_Sun"].data.angle)
        assert math.isclose(actual,.009 if angle is None else math.radians(angle),abs_tol=2e-8)
        im=bpy.data.images.get("Render Result")
        pixels=np.asarray(im.pixels[:],dtype=np.float32) if im is not None else np.empty(0,np.float32)
        samples.append(pixels.copy())
        print("REAL_BLENDER_TINY_RENDER",angle,actual,tuple(im.size) if im else None,len(pixels),flush=True)
    if samples[0].size and samples[0].shape==samples[1].shape:
        assert not np.array_equal(samples[0],samples[1])
        print("REAL_BLENDER_TINY_PIXELS_DIFFER",int(np.count_nonzero(samples[0]!=samples[1])),
              "mean_abs",float(np.mean(np.abs(samples[0]-samples[1]))),flush=True)
    else:
        print("Headless Render Result pixels unavailable; no pixel-quality claim.",flush=True)


def main(argv=None,*,candidate_source=None,baseline_source=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline",type=Path,required=True,
                    help="Pinned unmodified main blender/lib/lighting.py")
    ap.add_argument("--tiny-render",action="store_true")
    args=ap.parse_args(argv)
    import bpy
    if baseline_source is None:baseline_source=args.baseline.read_bytes()
    if hashlib.sha1(b"blob "+str(len(baseline_source)).encode()+b"\0"+baseline_source).hexdigest()!=BASELINE_BLOB:
        raise ValueError("Incorrect baseline lighting source")
    baseline=module_from_source("baseline_lighting",baseline_source.decode("utf-8"),args.baseline)
    if candidate_source is None:
        sys.path.insert(0,str(ROOT/"blender"))
        from lib import lighting as candidate
    else:
        candidate=module_from_source("candidate_lighting",candidate_source,str(ROOT/"blender/lib/lighting.py"))
    looks=json.loads((ROOT/"schema/looks.json").read_text())["looks"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("REAL_BLENDER_VERSION",bpy.app.version_string,flush=True)
    compare(bpy,baseline,candidate,looks)
    if args.tiny_render:render_probe(bpy,candidate)


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
