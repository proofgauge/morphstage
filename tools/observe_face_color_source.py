"""Actual pinned GnmScene facial color structure readback, no rendered candidate.
No photographs or textures, no source identity inference, no graph edits.
"""
from __future__ import annotations
import argparse,hashlib,json,math,runpy,sys
from pathlib import Path
from unittest.mock import patch
import numpy as np
import bpy
FIXTURE="d2b1bac4e45d9381275fdd1eff74f400bf797244"
MASK="28462a688cc2a5436fe4a5ce1970f3755eda7588"
def checked(p,want):
    b=p.read_bytes();h=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    if h!=want:raise ValueError("Unexpected pinned character fixture")
    return runpy.run_path(str(p),run_name="private_diagnostic_dependency")
def lab_d65(rgb):
    # Actual controlled sRGB/linear conversion, not a physical skin measurement.
    m=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
    xx=m@rgb/np.array([.95047,1.,1.08883]);d=6/29
    v=np.where(xx>d**3,np.cbrt(xx),xx/(3*d*d)+4/29)
    return [float(116*v[1]-16),float(500*(v[0]-v[1])),float(200*(v[1]-v[2]))]
def main():
    p=argparse.ArgumentParser()
    for k in ("runtime","weights","asset-dir","render-base","fixture-probe","mask-probe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    f=checked(a.fixture_probe,FIXTURE);mask=checked(a.mask_probe,MASK)
    rt=a.runtime.resolve();f["load_runtime"](rt,a)
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene
    from lib.gnm_scene import GnmScene
    for name,h in f["ASSET"].items():
        if f["sha"](a.asset_dir/name)!=h:raise ValueError("Unexpected exact authorized pack")
    asset=load_gnm_asset(a.asset_dir)
    w,report=mask["facial_weight"](a.weights,asset)
    with np.load(a.weights,allow_pickle=False) as z:
        names=z["vertex_group_names"].tolist();G=z["vertex_groups"];tri=z["triangles"].astype(np.int64).reshape(-1,3)
        keys=list(z.files)
    base_src_keys=[k for k in keys if any(t in k.lower() for t in ("albedo","texture","color","colour","melanin","hemoglobin"))]
    print("FACE_COLOR_SOURCE",json.dumps(dict(numeric_source_keys=len(keys),uv_keys=[k for k in keys if "uv" in k],
        albedo_color_texture_chromophore_named_source_keys=base_src_keys,
        runtime_manifest_color_keys=[k for k in asset["manifest"] if any(t in k.lower() for t in ("albedo","color","colour","texture"))],
        avatar_core_mask=report),sort_keys=True),flush=True)
    with np.load(a.render_base,allow_pickle=False) as x:base=x["base"].copy()
    s=load_scene(rt/"presets/athletic_walk.json");s["animation"]["clip"]="idle"
    origin=character.evaluate_animation
    def gaze(*aa,**kk):
        q=origin(*aa,**kk)
        for n in ("left_eye","right_eye"):q.joint(n).yaw=0;q.joint(n).flex=0
        return q
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",gaze),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        sc=GnmScene();_,_,e=sc.build(s,0.)
    assert e["body"].tobytes()==base.tobytes()
    o=sc.objects["skin"];mesh=o.data;mat=mesh.materials[0];b=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    rgb=np.asarray(b.inputs["Base Color"].default_value[:3],np.float64)
    # In this photoreal graph no per-point Base Color link, so every
    # covered face vertex sees the identical base input. Other attributes
    # feed specular roughness/normal, not a chromophore albedo map.
    if b.inputs["Base Color"].is_linked or mesh.color_attributes:raise ValueError("Unexpected actual base-color structure")
    group=lambda k:(G[names.index(k)]>0)
    outer=group("head")&group("skin")&group("skin_exterior")
    regions={"nose":group("nose_region"),"both_cheeks":group("left_cheek_region")|group("right_cheek_region"),
        "both_zygomatic":group("left_zygomatic_region")|group("right_zygomatic_region"),"forehead":group("forehead_region"),"chin":group("chin_region")}
    report={}
    def area(f):
        p=base[f].astype(np.float64);return float(np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1).sum()*.5*1e4)
    for name,g in regions.items():
        q=g&outer;valid=q&(w>0);f0=tri[q[tri].all(1)];f1=tri[valid[tri].all(1)]
        report[name]=dict(raw_outer_vertices=int(q.sum()),eligible_positive_core_vertices=int(valid.sum()),
            raw_outer_triangles=len(f0),positive_core_triangles=len(f1),raw_area_cm2=area(f0),positive_core_area_cm2=area(f1),
            effective_unique_albedo_rgb_values=1,effective_site_delta_from_actual_cheek_input=[0.,0.,0.])
    print("FACE_COLOR_ACTUAL",json.dumps(dict(actual_character_skin_hex=e["colors"]["skin"],actual_material_name=mat.name,
        vertex_count=len(mesh.vertices),skin_mesh_color_attribute_names=[x.name for x in mesh.color_attributes],skin_mesh_uv_layer_names=[x.name for x in mesh.uv_layers],
        ordinary_mesh_attribute_names=[x.name for x in mesh.attributes],base_color_linked=False,baseline_linear_rgb=rgb.tolist(),
        baseline_d65_lab_proxy=lab_d65(rgb),regional_input_stats=report,skin_texture_image_nodes=[n.name for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"],
        geometry_exact_readback=True,no_material_edits_or_render=True,no_identified_human_classification=True),sort_keys=True),flush=True)
if __name__=="__main__":main()
