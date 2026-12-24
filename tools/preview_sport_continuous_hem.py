"""Render the very same sport shirt before/after its optional display cut.

Run with the authorized bpy/build environment. Output is local QA only.
"""
from pathlib import Path
import argparse
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_scene import GnmScene, add_ground, _update_evaluated_surface
from lib.lighting import setup_lighting, apply_view_grade
from lib.render import configure_render
from lib.scene import load_scene
from lib.sport_continuous_hem import build_plan, apply_plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--clip",default="walk_cycle")
    parser.add_argument("--time",type=float,default=.36)
    parser.add_argument("--width",type=int,default=1200)
    parser.add_argument("--height",type=int,default=900)
    parser.add_argument("--samples",type=int,default=24)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    scene = load_scene(ROOT/"presets"/"athletic_walk.json")
    scene["animation"]["clip"] = args.clip
    scene["render"].update(width=args.width,height=args.height,samples=args.samples,format="png_seq",device="CPU")
    model = GnmScene(); _,_,evaluated = model.build(scene,args.time)
    assert evaluated["asset"]["joint_morphs"], "Use the verified morph-aware GNM runtime pack"
    top = next(l for l in evaluated["layers"] if l["name"]=="top")
    lower = next(l for l in evaluated["layers"] if l["name"]=="bottom")
    obj = model.objects[model._prefix(evaluated["id"],"top")]
    plan = build_plan(evaluated["asset"],top,lower)
    new = apply_plan(plan,top["posed"],lower["posed"])[plan["display_rows"]]
    outline = top["posed"][plan["waist"]]
    center = (outline.min(0)+outline.max(0))*.5
    anchor = Vector((float(center[0]),float(-center[2]),float(center[1]+.055)))
    add_ground(scene)
    lights = scene["lighting"]
    setup_lighting(lights,None,float(lights.get("hdri_strength",.6)),"photoreal")
    apply_view_grade(lights)
    camera_data = bpy.data.cameras.new("Matched waist QA")
    camera_data.lens=56;camera_data.sensor_fit="VERTICAL";camera_data.sensor_height=24
    camera=bpy.data.objects.new("Matched waist QA",camera_data)
    bpy.context.collection.objects.link(camera);bpy.context.scene.camera=camera
    configure_render(scene,out)
    if bpy.context.scene.render.engine=="CYCLES": bpy.context.scene.cycles.seed=1429
    for name,vs,fs in [("old",top["posed"],top["indices"]),("cut",new,plan["display_indices"])]:
        _update_evaluated_surface(obj,vs,fs)
        for view,angle in [("front",15),("side",90)]:
            r=math.radians(angle)
            camera.location=anchor+Vector((math.sin(r)*1.2,-math.cos(r)*1.2,.015))
            camera.rotation_euler=(anchor-camera.location).to_track_quat("-Z","Y").to_euler()
            bpy.context.scene.render.filepath=str(out/f"{name}-{view}.png")
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
