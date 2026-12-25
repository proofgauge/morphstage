"""Source neutral and same old mouth poses, extra contact classification only.
No candidate, no render, no geometry/material edits. Reuse prior exact paired predicates.
"""
from __future__ import annotations
import argparse,hashlib,json,runpy,sys
from pathlib import Path
from unittest.mock import patch
import numpy as np
HELPER="96920ba888245ef27cb00f1a8ab5fa840de749b4"
def blob(p):
    b=p.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("runtime","weights","asset-dir","render-base","fixture-probe","pair-source","oral-probe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--lighting-source",type=Path);p.add_argument("--scene-source",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    assert blob(a.oral_probe)==HELPER
    old=runpy.run_path(str(a.oral_probe),run_name="pinned_old_oral_dependency")
    assert blob(a.fixture_probe)==old["FIXTURE"]
    f=runpy.run_path(str(a.fixture_probe),run_name="pinned_portrait_dependency");f["load_runtime"](a.runtime.resolve(),a)
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene
    for k,v in f["ASSET"].items():assert f["sha"](a.asset_dir/k)==v
    assert f["sha"](a.weights)==old["WEIGHTS"]
    asset=load_gnm_asset(a.asset_dir);s=load_scene(a.runtime/"presets/athletic_walk.json");s["animation"]["clip"]="idle"
    orig=character.evaluate_animation
    def pose(value):
        def fn(*aa,**kk):
            p=orig(*aa,**kk)
            for n in ("left_eye","right_eye"):p.joint(n).yaw=0;p.joint(n).flex=0
            assert p.expression.get("blink",0)==0;p.expression["smile"]=value;p.expression["jaw_open"]=0.;return p
        return fn
    poses=[]
    for v in (0.,.2):
        with patch.object(character,"get_asset",lambda:asset),patch.object(character,"evaluate_animation",pose(v)),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
            poses.append(character.evaluate_character(s,0.))
    g,h=(e["body"] for e in poses)
    with np.load(a.render_base,allow_pickle=False) as z:assert np.array_equal(g,z["base"])
    assert np.array_equal(poses[0]["joints"],poses[1]["joints"]) and poses[0]["colors"]==poses[1]["colors"]
    with np.load(a.weights,allow_pickle=False) as z:
        raw=z["template_vertex_positions"];G=z["vertex_groups"];names=z["vertex_group_names"].tolist();t=z["triangles"].astype(np.int64).reshape(-1,3)
    assert np.array_equal(t,asset["indices"].reshape(-1,3))
    m=lambda k:G[names.index(k)]>0
    ids=lambda mask:np.flatnonzero(mask[t].all(1))
    assert np.array_equal(g[m("eyes")|m("eye_sockets")],h[m("eyes")|m("eye_sockets")])
    hit=old["exact_hit_function"](a.pair_source);pairs=old["pairsets"]
    p=asset["positions"]
    print("RAW_SOURCE_REGION_DIFFERENCE",json.dumps(dict(groups={k:dict(exact=bool(np.array_equal(raw[m(k)],p[m(k)])),max_mm=float(np.linalg.norm(raw[m(k)].astype(np.float64)-p[m(k)],axis=1).max()*1000)) for k in ("head","upper_lip","lower_lip","mouth_sock","upper_teeth_and_gums","lower_teeth_and_gums","tongue")}),sort_keys=True),flush=True)
    U,L=ids(m("upper_lip")),ids(m("lower_lip"));u,l=ids(m("upper_teeth_and_gums")),ids(m("lower_teeth_and_gums"));ms=ids(m("mouth_sock"));to=ids(m("tongue"))
    for name,A,B in (("upper_lower_lips",U,L),("upper_lower_dental",u,l),("mouth_sock_dental",ms,np.r_[u,l]),("tongue_dental",to,np.r_[u,l])):
        r=[pairs(v,t,A,B,hit) for v in (raw,p,g)]
        print("RAW_ORAL_CONTACT",name,json.dumps(dict(raw=[len(x) for x in r[0]],export_neutral=[len(x) for x in r[1]],actor_neutral=[len(x) for x in r[2]],
            raw_to_export_new=[len(r[1][i]-r[0][i]) for i in (0,1)],raw_to_actor_new=[len(r[2][i]-r[0][i]) for i in (0,1)],
            raw_to_actor_resolved=[len(r[0][i]-r[2][i]) for i in (0,1)]),sort_keys=True),flush=True)
    # Hard 'teeth' subset of the official composite dental groups.
    # Composite crossings can include gum or mixed-boundary triangles;
    # distinguish only faces whose all corners are hard-teeth flagged.
    uh=ids(m("upper_teeth_and_gums")&m("teeth"));lh=ids(m("lower_teeth_and_gums")&m("teeth"))
    p0=pairs(g,t,uh,lh,hit);p1=pairs(h,t,uh,lh,hit)
    print("ORAL_HARD_TEETH_CONTACT",json.dumps(dict(source_faces=[len(uh),len(lh)],neutral=[len(x) for x in p0],
        old_smile=[len(x) for x in p1],new=[len(x-y) for x,y in zip(p1,p0)],anatomical_group_proxies_not_clinical_volume=True,
        same_exact_old_actual_runtime_pose=True,no_render_or_candidate=True),sort_keys=True),flush=True)
if __name__=="__main__":main()
