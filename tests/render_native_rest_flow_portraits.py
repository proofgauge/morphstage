"""Diagnostic 1024px side/back A/B, real GNM and actual CPU Cycles.

Run under Blender 4.3.2 from this candidate (no remote access).
blender -b -t 2 --factory-startup --python-exit-code 1 --python \\
 tests/render_native_rest_flow_portraits.py -- /private/gnm-with-facial-masks /new/out
The output directory must not exist. These are static art comparisons,
never approval to ignore the independent evaluated-curves contact veto.
"""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import character
from lib.scene import load_scene,validate_scene_dict
from lib.gnm_io import FACIAL_GROUP_SPEC,load_gnm_asset
from lib.gnm_scene import GnmScene,add_ground
from lib.lighting import setup_lighting,apply_view_grade
from lib.render import configure_render
from lib.hair_strands import prepare_scalp_binding,make_native_hair_object,update_native_hair_object
from lib.hair_rest_comb_adaptive import build_scalp_rest_comb
from lib.hair_rest_flow_isometry import style_native_rest_flow
from lib.hair_triangle_contact import correct_native_triangle_contact

def render(directory,out):
    import bpy
    from mathutils import Vector
    if out.exists():
        raise ValueError("Use a fresh output directory; never overwrite an earlier review")
    if hashlib.sha256((directory/"body.bin").read_bytes()).hexdigest()!="14c1b091200c310652e0b6f0d837099438bc54a79ee5a3043e2b2358725b47d8":
        raise ValueError("Requires the verified calibrated head with the facial group extension")
    a=load_gnm_asset(directory)
    if a["manifest"]["sourceWeightsSha256"]!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353" or set(a.get("facial_groom_groups",{}))!=set(FACIAL_GROUP_SPEC["groups"]):
        raise ValueError("Missing expected official source or optional facial semantic groups")
    character._ASSET=a
    sc=load_scene(ROOT/"presets"/"athletic_walk.json")
    sc["animation"].update(clip="idle",fps=1,duration=1.)
    sc["render"].update(engine="cycles",format="png_seq",device="CPU",width=1024,height=1024,samples=24)
    sc["character"].update(hair="short_textured",hair_detail="native_strands",hair_present=False,
        hair_density=1.,hair_length_m=.10,hair_color="#24190f",facial_groom_detail="native_strands",
        facial_brows=dict(present=True,density=1,length_m=.006,color="#38291d"),
        facial_jaw=dict(present=True,density=1,length_m=.016,color="#36241a"),
        facial_mustache=dict(present=True,density=1,length_m=.012,color="#392518"))
    sc=validate_scene_dict(sc)
    builder=GnmScene();_,_,e=builder.build(sc,0.)
    # Native scalp is placed below exactly once; do not double it with
    # renderer-default hair that has not gone through strict correction.
    b=prepare_scalp_binding(a,1.)
    rs=build_scalp_rest_comb(a,e["rest"],e["body"],binding=b,style="short_textured",length_m=.10,wind=e["wind_force"])
    if (rs.child_radius_gap_failures or rs.guide_inside_count or not .90<=rs.guide_arc_min_ratio<=rs.guide_arc_max_ratio<=1.18):
        raise ValueError("Input comb failed the original shape/radius guard")
    styled=style_native_rest_flow(a,e["body"],rs.bundle)
    old=correct_native_triangle_contact(a,e["body"],rs.bundle)
    new=correct_native_triangle_contact(a,e["body"],styled.bundle)
    if not old.accepted or not new.accepted:
        raise ValueError("Eight-control strict geometry did not pass; refusing to label comparable art outputs")
    report=dict(kind="diagnostic_static_AB_only",native_rows=len(b.strand_ids),nominal_length_m=.10,
        stored_points=8,shaft_radii_exact=bool(np.array_equal(old.bundle.radii,new.bundle.radii)),
        old_changes=old.changed_strands,new_changes=new.changed_strands,material="#24190f",
        sizes=[1024,1024],samples=24,camera_lens=58,camera_angles=[55,150],
        cast="athletic morph, idle t0, brows/jaw/mustache unchanged",evaluated_curves="see separate contact audit; no visual or physical acceptance")
    obj=make_native_hair_object("DiagnosticMatchedScalp",old.bundle,color="#24190f")
    add_ground(sc);light=sc["lighting"];setup_lighting(light,None,float(light.get("hdri_strength",.6)),"photoreal");apply_view_grade(light)
    p=e["body"][a["masks"]["head"]];lo,hi=p.min(0),p.max(0);mid=(lo+hi)/2
    target=Vector((float(mid[0]),float(-mid[2]),float(mid[1])))
    distance=max(.65,float(hi[1]-lo[1])*3.8)
    cd=bpy.data.cameras.new("MatchedPortrait");cd.lens=58;cd.sensor_fit="VERTICAL";cd.sensor_height=24
    cam=bpy.data.objects.new("MatchedPortrait",cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
    out.mkdir(parents=True,exist_ok=False);configure_render(sc,out)
    bpy.context.scene.cycles.seed=1903
    for name,bundle in (("adaptive",old.bundle),("flow_v2",new.bundle)):
        update_native_hair_object(obj,bundle)
        for view,angle in (("side",55),("back",150)):
            ang=math.radians(angle);cam.location=target+Vector((math.sin(ang)*distance,-math.cos(ang)*distance,.035))
            cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
            bpy.context.scene.render.filepath=str(out/f"diagnostic_{view}_{name}.png")
            bpy.ops.render.render(write_still=True)
    (out/"comparison.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report),flush=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=2:raise ValueError("Supply a verified extended runtime pack path and a fresh output directory")
    render(Path(args[0]),Path(args[1]))
