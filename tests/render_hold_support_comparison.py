"""Local diagnostic stills: exact source-direct and corrected GNM meshes.

Dry-run (default): python -B tests/render_hold_support_comparison.py BVH GNM
Render (explicit local output): blender -b --factory-startup --python
    tests/render_hold_support_comparison.py -- BVH GNM --out-dir /local/stills

No .blend, raw pose array, mesh export, video or network. Never writes into
the repository; use a separate empty local directory.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_support_comparison import prepare_comparison, STILL_FRAMES


def _bcoord(p):
    return (float(p[0]),float(-p[2]),float(p[1]))


def _render_stills(meshes,report,asset,out_dir):
    import bpy
    from mathutils import Vector
    from lib.gnm_scene import _clear_scene, _make_mesh, _update_mesh
    from lib.materials import principled

    out=out_dir.resolve()
    if out==ROOT or ROOT in out.parents:
        raise ValueError("choose a private output directory outside this repository")
    if out.exists():
        if not out.is_dir() or any(out.iterdir()):
            raise ValueError("local PNG destination must be empty")
    else:
        out.mkdir(parents=True,exist_ok=False)
    _clear_scene()
    scene=bpy.context.scene
    scene.render.engine="CYCLES";scene.cycles.device="CPU"
    scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB";scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX"
    world=scene.world or bpy.data.worlds.new("Fixed_Grey_World")
    scene.world=world;world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.23,.26,.29,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.38
    first=next(iter(meshes.values()))["source_direct"]
    clay=principled("Neutral_Anatomy_Clay","#BCB6AC",.68,0.,0.)
    actor=_make_mesh("Actual_GNM_Surface",first,asset["indices"],clay)
    center=Vector(_bcoord(report["camera"]["full"]["target_yup"]))
    bpy.ops.mesh.primitive_plane_add(size=20.,location=(center.x,center.y,report["floor_m"]))
    floor=bpy.context.object;floor.name="Measured_Staging_Floor"
    floor.data.materials.append(principled("Matte_Grey_Floor","#686E72",.88,0.,0.))
    # Lighting is common and creates real shadows. Never paint a shadow into
    # a body, use depth-of-field to hide feet or modify a mesh for framing.
    def area(name,offset,power,size,color):
        dat=bpy.data.lights.new(name,"AREA");dat.energy=power;dat.shape="DISK";dat.size=size;dat.color=color
        obj=bpy.data.objects.new(name,dat);bpy.context.collection.objects.link(obj)
        obj.location=center+Vector(offset)
        obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
    area("Key",(2.5,-3.,3.6),680.,4.,(1.,.95,.88))
    area("Fill",(-3.,-1.5,2.4),330.,3.,(.87,.94,1.))
    area("Rim",(1.,3.,3.3),450.,3.,(1.,.97,.92))
    camdata=bpy.data.cameras.new("Fixed_Metric_Orthographic")
    camdata.type="ORTHO";camdata.sensor_fit="HORIZONTAL";camdata.dof.use_dof=False
    camera=bpy.data.objects.new("Fixed_Metric_Orthographic",camdata)
    bpy.context.collection.objects.link(camera);scene.camera=camera
    made=[]
    for view,setup in report["camera"].items():
        camera.location=_bcoord(setup["eye_yup"])
        target=Vector(_bcoord(setup["target_yup"]))
        camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
        camdata.ortho_scale=setup["orthographic_width_m"]
        scene.render.resolution_x,scene.render.resolution_y=setup["resolution"]
        for i,versions in meshes.items():
            for mode,points in versions.items():
                _update_mesh(actor,points)
                filename=f"{i:04d}_{view}_{mode}.png"
                scene.render.filepath=str(out/filename)
                bpy.ops.render.render(write_still=True)
                path=out/filename
                if not path.is_file() or path.stat().st_size<100:
                    raise RuntimeError("Blender did not produce expected PNG")
                with path.open("rb") as fd:
                    if fd.read(8)!=b"\x89PNG\r\n\x1a\n":raise RuntimeError("invalid PNG")
                made.append(filename)
    return made


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("verified_gnm",type=Path)
    parser.add_argument("--frames",nargs="+",type=int,choices=STILL_FRAMES,default=STILL_FRAMES)
    parser.add_argument("--out-dir",type=Path,help="explicit private EMPTY output dir outside repository")
    args=parser.parse_args(argv)
    if args.reference.stat().st_size!=HOLD_REFERENCES["004"][0]:
        parser.error("expected original pinned HOLD Take 004")
    with args.reference.open("rb") as f:
        clip=parse_hold_reference(f.read(HOLD_REFERENCES["004"][0]+1),"004")
    asset=load_gnm_asset(args.verified_gnm)
    meshes,report=prepare_comparison(clip,asset,tuple(args.frames))
    report["local_stills"]=[]
    if args.out_dir:
        report["local_stills"]=_render_stills(meshes,report,asset,args.out_dir)
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
