"""Private actual GNM authored comparisons at exact 12 Hz sample ticks.

Compare the same authored clock/anchors, either constant height vs reach
height with fixed zero twist, or grid vs zero twist at identical height.
Actual in-process skinned meshes, common camera/floor, silent PNG only.
Neither variant is an observed human capture or accepted natural walk.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import diagnose_authored_one_step,FLOOR,RATE,IK_RESIDUAL

TICKS=tuple(range(0,241,10))
MODES=("old","new")
CAMERAS={
    "lower":{"eye_yup":[2.8,1.25,2.5],"target_yup":[0.,.48,.125],
             "orthographic_width_m":1.30,"resolution":[840,960]},
    "full":{"eye_yup":[2.8,1.55,2.5],"target_yup":[0.,.88,.125],
            "orthographic_width_m":1.82,"resolution":[840,960]}}
VERSIONS={"constant_height":(False,False),
          "reach_height_grid":(True,False),
          "reach_height_zero":(True,True)}
COMPARISONS={"height":("constant_height","reach_height_zero"),
             "twist":("reach_height_grid","reach_height_zero")}


def prepare_versions(asset,versions,ticks=TICKS):
    selected=tuple(sorted(ticks))
    if (not selected or len(set(selected))!=len(selected) or
            any(type(i) is not int or i not in TICKS for i in selected)
            or not versions or len(set(versions))!=len(versions) or any(x not in VERSIONS for x in versions)):
        raise ValueError("invalid unique version/tick selection")
    results={}
    for version in versions:
        meshes={};joints={}
        def capture(i,t,wp,wr,cor):
            if i not in selected or abs(t-i/RATE)>1e-12:
                raise ValueError("unexpected authored comparison time")
            rest=apply_morphs(asset,{},cor)
            sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                                wp.astype(np.float32),wr.astype(np.float32))
            if not np.isfinite(sk).all():
                raise ValueError("nonfinite actual posed GNM")
            meshes[i]=sk;joints[i]=wp
        h,z=VERSIONS[version]
        numeric=diagnose_authored_one_step(asset,reachable_height=h,zero_twist_branch=z,
                                          visual_observer=capture,visual_ticks=selected)
        if sorted(meshes)!=list(selected):
            raise ValueError("actual full-mesh samples missing")
        results[version]={"meshes":meshes,"joints":joints,"numeric":numeric}
    return results


def comparison_geometry(asset,results,comparison,view):
    if comparison not in COMPARISONS or view not in CAMERAS:
        raise ValueError("invalid authored comparison choice")
    camera=CAMERAS[view];v=[results[k] for k in COMPARISONS[comparison]]
    ticks=sorted(v[0]["meshes"])
    if sorted(v[1]["meshes"])!=ticks:raise ValueError("authored time mismatch")
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    feet=[tn[s+"_foot"] for s in ("left","right")];hip=tn["hips"]
    points=asset["positions"][:,1]<.9 if view=="lower" else np.ones(len(asset["positions"]),bool)
    center=np.asarray(camera["target_yup"]);direction=center-np.asarray(camera["eye_yup"]);direction/=np.linalg.norm(direction)
    right=np.cross(direction,[0.,1.,0.]);right/=np.linalg.norm(right);up=np.cross(right,direction)
    proj=[];root_xz_error=0.;ankle_error=0.;max_diff=0.;root_ydiff=[];meshes={}
    for i in ticks:
        old,new=[q["joints"][i] for q in v]
        root_xz_error=max(root_xz_error,float(np.linalg.norm(old[hip,[0,2]]-new[hip,[0,2]])))
        root_ydiff.append(float(new[hip,1]-old[hip,1]))
        ankle_error=max(ankle_error,float(np.linalg.norm(old[feet]-new[feet],axis=1).max()))
        a,b=[q["meshes"][i] for q in v]
        max_diff=max(max_diff,float(np.linalg.norm(a-b,axis=1).max()))
        for sk in (a,b):
            xy=np.column_stack(((sk[points]-center)@right,(sk[points]-center)@up))
            proj.append(np.max(np.abs(xy),axis=0))
        meshes[i]={"old":a,"new":b}
    if root_xz_error!=0. or ankle_error>IK_RESIDUAL:
        raise ValueError("changed fixed authored route XZ or world ankle goal")
    if comparison=="twist" and any(x!=0. for x in root_ydiff):
        raise ValueError("twist-only comparison changed pelvis height")
    maxproj=np.max(proj,axis=0)
    width=camera["orthographic_width_m"];height=width*camera["resolution"][1]/camera["resolution"][0]
    if maxproj[0]>=width/2 or maxproj[1]>=height/2:
        raise ValueError("actual compared body region not fully inside fixed common view")
    return meshes,{"comparison":comparison,"old_version":COMPARISONS[comparison][0],
        "new_version":COMPARISONS[comparison][1],"camera":camera,
        "duration_s":2.,"sample_rate_hz":12,"ticks":ticks,"times_s":[i/RATE for i in ticks],
        "lower_region_or_full_projection_max_m":maxproj.tolist(),"pair_count":len(ticks),
        "mesh_count":2*len(ticks),"root_xz_difference_max_m":root_xz_error,"root_Y_difference_m":
        [min(root_ydiff),max(root_ydiff)],"world_ankle_difference_max_m":ankle_error,
        "actual_paired_mesh_max_difference_m":max_diff,
        "both_existing_numerical_gates":[q["numeric"]["partial_kinematic_gate"] for q in v],
        "both_original_clock_anchors":True,"authored_not_captured":True,
        "natural_gait_accepted":False,"upper_body_still_neutral":True,"floor_m":FLOOR,
        "video_timing_note":"24 frames ticks 0..230 cover [0,2) at 12Hz; tick240 is separate t=2 still"}


def prepare_comparison(asset,comparison,view,ticks=TICKS):
    if comparison not in COMPARISONS:raise ValueError("unknown comparison")
    return comparison_geometry(asset,prepare_versions(asset,COMPARISONS[comparison],ticks),comparison,view)

def _bcoord(p):
    return (float(p[0]),float(-p[2]),float(p[1]))


def render_stills(meshes,asset,camera,out_dir,threads):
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
    scene.render.resolution_x,scene.render.resolution_y=camera["resolution"]
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False;scene.view_settings.view_transform="AgX"
    world=scene.world or bpy.data.worlds.new("Common_Grey_World")
    scene.world=world;world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.23,.26,.29,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.38
    clay=principled("Neutral_Anatomy_Clay","#BCB6AC",.68,0.,0.)
    actor=_make_mesh("Actual_GNM_Surface",next(iter(meshes.values()))[MODES[0]],asset["indices"],clay)
    center=Vector(_bcoord(camera["target_yup"]))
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
    dat.sensor_fit="HORIZONTAL";dat.ortho_scale=camera["orthographic_width_m"];dat.dof.use_dof=False
    cam=bpy.data.objects.new("Common_Lower_Body_Camera",dat)
    bpy.context.collection.objects.link(cam);scene.camera=cam
    cam.location=_bcoord(camera["eye_yup"])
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
    p.add_argument("--comparison",choices=COMPARISONS,default="height")
    p.add_argument("--view",choices=CAMERAS,default="lower")
    p.add_argument("--ticks",type=int,choices=TICKS,nargs="+",default=TICKS)
    p.add_argument("--out-dir",type=Path)
    p.add_argument("--threads",type=int,choices=range(1,9),default=2)
    a=p.parse_args(argv)
    old=load_gnm_asset(a.verified_old_runtime)
    source=exporter._load_gnm(a.official_weights)
    asset=prepare_candidate(old,source);del source
    meshes,meta=prepare_comparison(asset,a.comparison,a.view,tuple(a.ticks))
    meta["local_pngs"]=render_stills(meshes,asset,meta["camera"],a.out_dir,a.threads) if a.out_dir else []
    print(json.dumps(meta,indent=2,allow_nan=False))

if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
