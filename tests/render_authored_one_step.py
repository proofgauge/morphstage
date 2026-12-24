"""Private fixed-camera 12 Hz stills of an authored two-second GNM step.

Both versions use one identical pose solve, exact same root/time/anchors.
Default dry-run evaluates actual full meshes in memory. Explicit output
writes PNGs only into an empty local directory outside this repository.
No source capture, network, raw mesh, .blend or pose export; not human video.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import diagnose_authored_one_step,FLOOR,RATE

TICKS=tuple(range(0,241,10))
CAMERA={"eye_yup":[2.8,1.25,2.5],"target_yup":[0.,.48,.125],
        "orthographic_width_m":1.30,"resolution":[840,960]}
MODES=("old_authored_proxy","localized_authored_proxy")


def prepare_comparison(old,new,ticks=TICKS):
    selected=tuple(sorted(ticks))
    if (not selected or len(set(selected))!=len(selected) or
            any(type(i) is not int or i not in TICKS for i in selected)):
        raise ValueError("choose unique ticks on the 12 Hz authored schedule")
    changed=np.any(old["correctives"]["flex_knee_l"]!=new["correctives"]["flex_knee_l"],axis=1)
    changed|=np.any(old["correctives"]["flex_knee_r"]!=new["correctives"]["flex_knee_r"],axis=1)
    meshes={};max_delta=0.;unchanged_ok=True;limits=[]
    low=old["positions"][:,1]<.9
    center=np.asarray(CAMERA["target_yup"]);direction=center-np.asarray(CAMERA["eye_yup"])
    direction/=np.linalg.norm(direction)
    right=np.cross(direction,[0.,1.,0.]);right/=np.linalg.norm(right)
    up=np.cross(right,direction)
    def callback(i,t,wp,wr,cor):
        nonlocal max_delta,unchanged_ok
        if i not in selected or abs(t-i/RATE)>1e-12:raise ValueError("unexpected pose time")
        versions={}
        for tag,asset in zip(MODES,(old,new),strict=True):
            rest=apply_morphs(asset,{},cor)
            sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                                 wp.astype(np.float32),wr.astype(np.float32))
            if not np.isfinite(sk).all():raise ValueError("nonfinite actual skinned GNM")
            xy=np.column_stack(((sk[low]-center)@right,(sk[low]-center)@up))
            limits.append(np.max(np.abs(xy),axis=0))
            versions[tag]=sk
        a,b=[versions[x] for x in MODES]
        max_delta=max(max_delta,float(np.linalg.norm(a-b,axis=1).max()))
        unchanged_ok=unchanged_ok and a[~changed].tobytes()==b[~changed].tobytes()
        meshes[i]=versions
    # The old benchmark deliberately fails floor. We still render the real
    # poses, not a success-selected subset. Both versions share this exact
    # pre-FK solution and camera; no independent planting post-processing.
    report=diagnose_authored_one_step(old,frame_callback=callback,visual_ticks=selected)
    if sorted(meshes)!=list(selected) or not unchanged_ok:raise ValueError("missing or changed non-target mesh")
    maxproj=np.max(limits,axis=0)
    width=CAMERA["orthographic_width_m"];height=width*CAMERA["resolution"][1]/CAMERA["resolution"][0]
    if maxproj[0]>=width/2 or maxproj[1]>=height/2:
        raise ValueError("lower body not entirely inside common fixed camera")
    meta={"authored_not_captured":True,"duration_s":2.,"sample_rate_hz":12,
          "ticks":list(selected),"times_s":[i/RATE for i in selected],
          "camera":CAMERA,"floor_m":FLOOR,"max_lower_fixed_projection_m":maxproj.tolist(),
          "mesh_count":len(meshes)*2,"outside_changed_corrective_rows_byte_exact":unchanged_ok,
          "max_paired_actual_mesh_delta_m":max_delta,
          "old_numeric_gate":report["partial_kinematic_gate"],
          "natural_gait_or_dynamic_balance_accepted":False,
          "upper_body_neutral":True,
          "video_timing_note":"24 frames ticks 0..230 cover [0,2) at 12Hz; tick240 is separate t=2 endpoint still"}
    return meshes,meta


def _bcoord(p):
    return (float(p[0]),float(-p[2]),float(p[1]))


def render_stills(meshes,asset,out_dir,threads):
    import bpy
    from mathutils import Vector
    from lib.gnm_scene import _clear_scene,_make_mesh,_update_mesh
    from lib.materials import principled
    out=out_dir.resolve()
    if out==ROOT or ROOT in out.parents:
        raise ValueError("choose a private output directory outside repository")
    if out.exists():
        if not out.is_dir() or any(out.iterdir()):raise ValueError("output directory must be empty")
    else:
        out.mkdir(parents=True,exist_ok=False)
    _clear_scene();scene=bpy.context.scene
    scene.render.engine="CYCLES";scene.cycles.device="CPU"
    scene.cycles.samples=16;scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED";scene.render.threads=threads
    scene.render.resolution_percentage=100
    scene.render.resolution_x,scene.render.resolution_y=CAMERA["resolution"]
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False;scene.view_settings.view_transform="AgX"
    world=scene.world or bpy.data.worlds.new("Common_Grey_World")
    scene.world=world;world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.23,.26,.29,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.38
    clay=principled("Neutral_Anatomy_Clay","#BCB6AC",.68,0.,0.)
    actor=_make_mesh("Actual_GNM_Surface",next(iter(meshes.values()))[MODES[0]],asset["indices"],clay)
    center=Vector(_bcoord(CAMERA["target_yup"]))
    bpy.ops.mesh.primitive_plane_add(size=20.,location=(center.x,center.y,FLOOR))
    bpy.context.object.data.materials.append(principled("Matte_Floor","#686E72",.88,0.,0.))
    def area(name,offset,power,size,color):
        dat=bpy.data.lights.new(name,"AREA");dat.energy=power;dat.shape="DISK";dat.size=size;dat.color=color
        obj=bpy.data.objects.new(name,dat);bpy.context.collection.objects.link(obj)
        obj.location=center+Vector(offset)
        obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
    area("Key",(2.5,-3.,3.6),680.,4.,(1.,.95,.88))
    area("Fill",(-3.,-1.5,2.4),330.,3.,(.87,.94,1.))
    area("Rim",(1.,3.,3.3),450.,3.,(1.,.97,.92))
    dat=bpy.data.cameras.new("Common_Lower_Body_Camera");dat.type="ORTHO"
    dat.sensor_fit="HORIZONTAL";dat.ortho_scale=CAMERA["orthographic_width_m"];dat.dof.use_dof=False
    cam=bpy.data.objects.new("Common_Lower_Body_Camera",dat)
    bpy.context.collection.objects.link(cam);scene.camera=cam
    cam.location=_bcoord(CAMERA["eye_yup"])
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    files=[]
    for tick,versions in meshes.items():
        for mode in MODES:
            _update_mesh(actor,versions[mode])
            path=out/f"{tick//10:03d}_{mode}.png"
            scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            with path.open("rb") as f:
                if f.read(8)!=b"\x89PNG\r\n\x1a\n":raise ValueError("invalid output PNG")
            files.append(path.name)
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("--ticks",type=int,choices=TICKS,nargs="+",default=TICKS)
    p.add_argument("--out-dir",type=Path)
    p.add_argument("--threads",type=int,choices=range(1,9),default=2)
    a=p.parse_args(argv)
    old=load_gnm_asset(a.verified_old_runtime)
    source=exporter._load_gnm(a.official_weights)
    new=prepare_candidate(old,source);del source
    meshes,meta=prepare_comparison(old,new,tuple(a.ticks))
    meta["local_pngs"]=render_stills(meshes,old,a.out_dir,a.threads) if a.out_dir else []
    print(json.dumps(meta,indent=2,allow_nan=False))

if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
