"""Reproduce the rejected whole-rig slouch endpoint experiment on the old
verified, morph-aware, unmarked GNM Body 4.0 pack.

This read-only diagnostic does not accept/adopt anatomy, change runtime assets,
or write files. Run --mode body, foot, or cloth separately. A printed
improvement or successful measurement is not a physical-quality pass.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tests"), str(ROOT / "tools")]

from lib import character, plant, collide
from lib.gnm_io import load_gnm_asset, apply_joint_morphs, apply_morphs
from lib.joint_morph_contract import slouch_endpoint
from lib.lbs import linear_blend_skin, recompute_normals
from lib.motion import evaluate_animation, solve_pose
from lib.orient import apply_orient_and_plant
from lib.scene import load_scene
from test_morph_joint_bind import profiles, pose_for
from test_cloth_collision import _assert_outside_body, _assert_layers
from skin_crossing_diagnostic import strict_crossing_pairs

class SkinFitProbe:
    """Skin face IDs and checks remain fixed across shape/pose changes."""

    def __init__(self, asset):
        self.triangles = asset["parts"]["skin"].reshape(-1, 3)
        names = asset["manifest"]["jointNames"]
        weights = asset["skin_weight"]
        indices = asset["skin_index"]

        def face_weight(group):
            joints = [names.index(name) for name in group]
            vertex_weight = np.sum(np.where(np.isin(indices, joints), weights, 0.), axis=1)
            return vertex_weight[self.triangles].mean(axis=1)

        side_x = asset["positions"][self.triangles].mean(axis=1)[:, 0]
        core = face_weight(("hips", "spine_1", "spine_2", "spine_3"))
        self.scopes = {}
        for side, sign in (("left", 1), ("right", -1)):
            same_side = side_x * sign >= 0
            limb = face_weight((side+"_arm", side+"_elbow"))
            upper = face_weight((side+"_arm",))
            shoulder = face_weight((side+"_shoulder",))
            arm = (limb >= .5) & same_side
            torso = (core >= .5) & (limb < .15) & same_side
            mixed_shoulder = (upper < .99) & (shoulder > .25) & (upper > .15) & same_side
            upper_arm = (upper >= .99) & same_side
            self.scopes[(side, "arm_torso")] = arm, torso
            self.scopes[(side, "upper_arm_shoulder")] = upper_arm, mixed_shoulder
        if any(not a.any() or not b.any() for a, b in self.scopes.values()):
            raise ValueError("Skin pack does not provide the required checked regions")



def body_comparison(A, B):
    names=A['manifest']['jointNames'];parents=A['joint_parent']
    ps=profiles(A);ps['athletic']=load_scene(ROOT/'presets/athletic_walk.json')['character']['morphs'];template=load_scene(ROOT/'presets/studio_turntable.json')
    probe=SkinFitProbe(A);T=probe.triangles
    # A separate exact pivot-band witness covers the existing piecewise warp's
    # boundary at neutral y=1.05; not a whole-body validity certificate.
    pos=A['positions'];pivot=(np.abs(pos[T][:,:,1]-1.05)<.025).any(1);all_faces=np.ones(len(T),bool)
    scopes={**probe.scopes,('trunk','slouch_pivot_band'):(pivot,all_faces)}
    eye_ids=np.unique(A['parts']['eye'])
    def sphere(points):
     x=points.astype(np.float64);k=np.column_stack([2*x,np.ones(len(x))]);c,*_=np.linalg.lstsq(k,np.sum(x*x,axis=1),rcond=None)
     return c[:3],float(np.sqrt(max(0,c[3]+c[:3]@c[:3])))
    def bind_metrics(m,label):
     j0=apply_joint_morphs(A,m);j1=apply_joint_morphs(B,m);delta=j1-j0
     child=np.arange(1,len(j0));par=parents[1:].astype(int);l0=np.linalg.norm(j0[child]-j0[par],axis=1);l1=np.linalg.norm(j1[child]-j1[par],axis=1)
     good=l0>1e-6;ratio=np.divide(l1,l0,out=np.ones_like(l0),where=good)
     worst=np.argsort(-np.abs(np.log(np.maximum(ratio,1e-8))))[:5]
     rest=apply_morphs(A,m);ey={}
     for side in ('left','right'):
      index=names.index(side+'_eye');w=np.sum(np.where(A['skin_index']==index,A['skin_weight'],0),axis=1)
      ids=eye_ids[w[eye_ids]>.99];c,r=sphere(rest[ids]);ey[side]={'points':len(ids),'radius_mm':r*1000,'old_pivot_error_mm':float(np.linalg.norm(j0[index]-c)*1000),'new_pivot_error_mm':float(np.linalg.norm(j1[index]-c)*1000)}
     row={'shape':label,'slouch':m['posture_slouch'],'max_bind_delta_mm':float(np.linalg.norm(delta,axis=1).max()*1000),'worst_bone_ratios':[{ 'joint':names[child[i]],'old_mm':float(l0[i]*1000),'new_mm':float(l1[i]*1000),'ratio':float(ratio[i])} for i in worst],'eye':ey}
     print('BIND',json.dumps(row,allow_nan=False),flush=True)
     return j0,j1
    def posed(asset,m,clip):
     animation={**template['animation'],'clip':clip,**{k:template['character'].get(k) for k in ('pose','gait','posture')}}
     pose=evaluate_animation(animation,.36,motion_root=ROOT);bind=apply_joint_morphs(asset,m);j,r,local,corr=solve_pose(asset,pose,bind)
     rest=apply_morphs(asset,m,corr);body=linear_blend_skin(rest,bind,asset['skin_index'],asset['skin_weight'],j,r)
     return body,j,r,local,corr
    def check_pose(label,m,clip,full_pivot=True):
     start=time.monotonic();a,*a0=posed(A,m,clip);b,*b0=posed(B,m,clip)
     assert np.array_equal(a0[1],b0[1]) and np.array_equal(a0[2],b0[2]) and a0[3]==b0[3]
     if m['posture_slouch']==0.:
      assert np.array_equal(a,b) and np.array_equal(a0[0],b0[0]);print('ZERO_EXACT',label,clip,flush=True);return
     rows={}
     for key,(f,s) in scopes.items():
      if key[1]=='slouch_pivot_band' and not full_pivot:continue
      old=set(strict_crossing_pairs(a,T,f,s));new=set(fit.strict_crossing_pairs(b,T,f,s))
      rows['/'.join(key)]={'old':len(old),'new':len(new),'introduced':len(new-old),'removed':len(old-new),'introduced_examples':[list(x) for x in sorted(new-old)[:3]]}
     print('POSE',json.dumps({'shape':label,'slouch':m['posture_slouch'],'clip':clip,'local_rom_and_rotations_exact':True,
           'max_skin_move_mm':float(np.linalg.norm(b-a,axis=1).max()*1000),'regions':rows,'seconds':time.monotonic()-start},allow_nan=False),flush=True)
    for label in ('neutral','athletic','tall_feminine','default','short_heavy','broad_muscular'):
     for v in (0.,.04,.5,1.):
      m={**ps[label],'posture_slouch':v};bind_metrics(m,label)
      if v==0.:check_pose(label,m,'walk');continue
      clips=('idle','walk','pray_orans') if v==.04 else ('walk','pray_orans') if label in ('neutral','athletic','tall_feminine') else ('walk',)
      for clip in clips:check_pose(label,m,clip,full_pivot=True)

def foot_comparison(A, B):
    names=A["manifest"]["jointNames"]
    ps=profiles(A);ps["athletic"]=load_scene(ROOT/"presets/athletic_walk.json")["character"]["morphs"]
    masks=plant.foot_masks(A["positions"])
    empty=np.empty((0,3),np.float32)
    def measures(asset,morphs,clip):
     period={"walk":1.08,"run":.70}[clip];anchor={};rr=[];loc=[]
     bind=apply_joint_morphs(asset,morphs)
     with patch.object(plant,"_STATE",{}):
      for t in np.linspace(0,period,11):
       pose=pose_for(clip,float(t));j,r,local,corr=solve_pose(asset,pose,bind)
       rest=apply_morphs(asset,morphs,corr);body=linear_blend_skin(rest,bind,asset["skin_index"],asset["skin_weight"],j,r)
       out=apply_orient_and_plant({"asset":asset,"body":body,"normals":empty,"joints":j,"pose":pose,"layers":[],"hair":empty,"beard":empty,"time":float(t),"id":"probe"})
       interval=plant._stance_interval(clip,float(t));side=interval%2
       foot,y=plant._contact(out["body"],masks[side]);sw,sy=plant._contact(out["body"],masks[1-side])
       ref=anchor.setdefault(interval,foot.copy())
       rr.append((y,sy,float(np.linalg.norm((foot-ref)[[0,2]])),float(out["joints"][names.index("hips"),2]),float(out["body"][:,1].min())))
       loc.append(local)
     return np.array(rr),np.stack(loc)
    for label,p in ps.items():
     for v in (0,.04,.5,1):
      morphs={**p,"posture_slouch":v}
      binds=[apply_joint_morphs(a,morphs) for a in (A,B)]
      chains={}
      for side in ("left","right"):
       ids=[names.index(side+"_"+k) for k in ("shoulder","arm","elbow","hand")]
       lengths=[np.linalg.norm(np.diff(b[ids],axis=0),axis=1)*1000 for b in binds]
       chains[side]={"old_mm":lengths[0].tolist(),"new_mm":lengths[1].tolist(),"delta_mm":(lengths[1]-lengths[0]).tolist()}
      out={"profile":label,"slouch":v,"chains":chains}
      for clip in ("walk","run"):
       x,xl=measures(A,morphs,clip);y,yl=measures(B,morphs,clip)
       out[clip]={"rom_exact":bool(np.array_equal(xl,yl)),"max_stance_height_error_mm":[float(np.max(abs(z[:,0]-.012))*1000) for z in (x,y)],"max_sole_anchor_drift_mm":[float(z[:,2].max()*1000) for z in (x,y)],"min_swing_height_mm":[float(z[:,1].min()*1000) for z in (x,y)],"min_body_height_mm":[float(z[:,4].min()*1000) for z in (x,y)],"max_swing_height_delta_mm":float(abs(x[:,1]-y[:,1]).max()*1000),"root_travel_mm":[float((z[-1,3]-z[0,3])*1000) for z in (x,y)],"zero_exact":bool(np.array_equal(x,y)) if v==0 else None}
      print("FOOT "+json.dumps(out),flush=True)

def cloth_comparison(A, B):
    profiles_map=profiles(A);profiles_map["athletic"]=load_scene(ROOT/"presets/athletic_walk.json")["character"]["morphs"]
    def eval_one(s,a):
     with patch.object(character,"get_asset",lambda:a),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
      e=character.evaluate_character(s,.36)
     tests={}
     for fn in (_assert_outside_body,_assert_layers):
      try:fn(e);tests[fn.__name__]="PASS"
      except AssertionError as exc:tests[fn.__name__]=f"FAIL {exc}"
     return e,tests
    for profile,outfit,clip,slouch in (("athletic","sport_set","walk",.04),("athletic","sport_set","pray_orans",.04),("tall_feminine","sport_set","pray_orans",.04),("short_heavy","sport_set","walk",.04),("athletic","sport_set","walk",.5),("athletic","sport_set","walk",1.),("default","overcoat","run",.04),("default","roman_toga","kneel",.04)):
     t=time.monotonic();s=load_scene(ROOT/"presets/athletic_walk.json");s["character"]["morphs"]={**profiles_map[profile],"posture_slouch":slouch};s["character"]["outfit"]=outfit;s["character"]["wardrobe"]={};s["animation"]["clip"]=clip
     s["wind"]={"strength":.8,"direction_deg":40,"gust":.35,"turbulence":.25}
     e0,t0=eval_one(s,A);e1,t1=eval_one(s,B)
     l0={l["name"]:l for l in e0["layers"]};l1={l["name"]:l for l in e1["layers"]}
     print("CLOTH "+json.dumps({"profile":profile,"slouch":slouch,"outfit":outfit,"clip":clip,"gates_legacy":[t0,t1],"source_topology_exact":all(np.array_equal(l0[k][x],l1[k][x]) for k in l0 for x in ("indices","sources","skin_index","skin_weight") if x in l0[k] and x in l1[k]) and set(l0)==set(l1),"layer_sizes":[[k,len(l0[k]["posed"]),len(l1[k]["posed"])] for k in l0],"body_max_move_mm":float(np.linalg.norm(e1["body"]-e0["body"],axis=1).max()*1000),"seconds":time.monotonic()-t}),flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("body", "foot", "cloth"), required=True)
    arg = parser.parse_args()
    old = load_gnm_asset()
    if (old["manifest"].get("sourceWeightsSha256") != "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
            or not old["joint_morphs"] or "jointMorphSlouch" in old["manifest"]
            or np.count_nonzero(old["joint_morphs"]["posture_slouch"])):
        raise SystemExit("Use the unchanged verified, morph-aware old pack; do not double-apply the endpoint.")
    delta = slouch_endpoint(old["joint_bind"]) - old["joint_bind"]
    new = {**old, "joint_morphs": {**old["joint_morphs"], "posture_slouch": delta}}
    {"body": body_comparison, "foot": foot_comparison, "cloth": cloth_comparison}[arg.mode](old, new)

if __name__ == "__main__":
    main()
