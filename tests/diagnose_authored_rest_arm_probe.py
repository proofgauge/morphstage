"""Local source-only actual GNM fixed rest-arm comparison, aggregate outputs.

No generated asset, source frame series, production pose wiring or download.
"""
from __future__ import annotations
import argparse
import heapq
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.authored_rest_arm_probe import derive_rest_arm_pose,arm_vertex_contract,unit
from lib.authored_one_step_diagnostic import diagnose_authored_one_step
from lib.hold_bvh_intake import parse_hold_reference
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin,skin_normals
from lib.motion import empty_pose
from lib.wardrobe import resolve_wardrobe,build_wardrobe,skin_layer
from lib.collide import resolve_garment_collisions
from lib.business_sleeve import _arm_progress
from arm_source_contact import strict_skin_pairs,face_categories
from test_cloth_collision import _assert_outside_body,_assert_layers

TICKS=(0,150,240)


def prepare(asset,pose=None):
    meshes={}
    def capture(i,t,wp,wr,cor):
        rest=apply_morphs(asset,{},cor)
        a=wp.astype(np.float32);b=wr.astype(np.float32)
        sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],a,b)
        if not np.isfinite(sk).all():raise ValueError("nonfinite actual mesh")
        meshes[i]={"body":sk,"joints":a,"rotations":b,"rest":rest}
    r=diagnose_authored_one_step(asset,reachable_height=True,zero_twist_branch=True,
                                visual_ticks=TICKS,visual_observer=capture,rest_arm_pose=pose)
    if set(meshes)!=set(TICKS):raise ValueError("missing original fixed comparison ticks")
    return r,meshes


def skin_audit(asset,old,new):
    tris=asset["indices"].reshape(-1,3)
    skin=tris[asset["masks"]["skin"][tris].all(1)]
    cats=face_categories(asset,skin)
    a=strict_skin_pairs(old["body"],skin);b=strict_skin_pairs(new["body"],skin)
    def arm(p):return int(sum(any(cats[i].endswith("_arm") for i in pair) for pair in p))
    return {"old_new_all_strict_crossing_pairs":[len(a),len(b)],
            "old_new_arm_related_strict_crossings":[arm(a),arm(b)],
            "new_pairs":len(b-a),"new_arm_related_pairs":arm(b-a),
            "removed_pairs":len(a-b),"excludes_tangency_shared_and_coplanar":True}


def garment(asset,frame,preset,sleeve):
    spec=resolve_wardrobe({"outfit":preset,"wardrobe":{"sleeve_length":sleeve,"accessories":[]}})
    q=frame
    n=skin_normals(asset["normals"],asset["skin_index"],asset["skin_weight"],q["rotations"])
    layers=[]
    for l in build_wardrobe(asset,q["rest"],spec):
        z=skin_layer(l,asset["joint_bind"],q["joints"],q["rotations"])
        layers.append({**l,"posed":z,"skinned":z})
    layers=resolve_garment_collisions(q["body"],n,asset["masks"]["skin"],layers,q["joints"],asset["rig"]["jointNames"])
    result={**q,"asset":asset,"layers":layers,"pose":empty_pose()}
    gates={}
    for lab,gate in (("outside_body",_assert_outside_body),("layers",_assert_layers)):
        try:gate(result);gates[lab]=True
        except AssertionError as exc:gates[lab]=False;gates[lab+"_error"]=str(exc)
    top=next(x for x in layers if x["name"]=="top")
    # Separate exact body/top strict triangle crossings, not own-source gap.
    bt=asset["indices"].reshape(-1,3)
    bt=bt[asset["masks"]["skin"][bt].all(1)]
    ct=top["indices"].reshape(-1,3).astype(np.int64)+len(q["body"])
    pairs=strict_skin_pairs(np.concatenate((q["body"],top["posed"]),axis=0),
                          np.concatenate((bt,ct),axis=0))
    nbody=len(bt)
    gates["strict_body_top_crossing_pairs"]=sum(a<nbody<=b for a,b in pairs)
    return top,gates,result


def sleeve_material_geometry(asset,oldtop,newtop,oldj,newj,side):
    if not np.array_equal(oldtop["sources"],newtop["sources"]) or not np.array_equal(oldtop["indices"],newtop["indices"]):
        return {"fixed_source_topology":False}
    ids=oldtop["sources"];tri=oldtop["indices"].reshape(-1,3)
    e=np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]),axis=0),axis=1)
    edges,count=np.unique(e,axis=0,return_counts=True)
    names=asset["rig"]["jointNames"];tn={n:i for i,n in enumerate(names)}
    ji=[tn[side+"_"+k] for k in ("arm","elbow","hand")]
    progress=_arm_progress(asset["positions"][ids],asset["joint_bind"][ji])
    family=np.sum(np.where(np.isin(asset["skin_index"][ids],ji),asset["skin_weight"][ids],0.),axis=1)>=.5
    if not family.any():return {"fixed_source_topology":True,"finite_material_cuff":False}
    peak=float(progress[family].max())
    cuff_edges=edges[(count==1)&family[edges].all(1)&(progress[edges]>=peak-.04).all(1)]
    cuff=np.unique(cuff_edges)
    proximal=np.flatnonzero(family&(progress<=.08))
    if len(cuff)<3 or not len(proximal):
        return {"fixed_source_topology":True,"finite_material_cuff":False,
                "cuff_vertices":len(cuff),"proximal_vertices":len(proximal)}
    # One immutable shortest material-graph path to each cuff point on
    # baseline unposed top. Compare lengths of the same path on both skins.
    p=oldtop["positions"].astype(np.float64)
    adj={}
    for a,b in edges[family[edges].all(1)]:
        d=float(np.linalg.norm(p[a]-p[b]));adj.setdefault(int(a),[]).append((int(b),d));adj.setdefault(int(b),[]).append((int(a),d))
    dist={int(i):0. for i in proximal};prev={};heap=[(0.,int(i)) for i in proximal];heapq.heapify(heap)
    while heap:
        d,i=heapq.heappop(heap)
        if d!=dist[i]:continue
        for j,w in adj.get(i,()):
            z=d+w
            if z<dist.get(j,float("inf")):
                dist[j]=z;prev[j]=i;heapq.heappush(heap,(z,j))
    paths=[]
    for i in cuff:
        j=int(i);path=[j]
        if j not in dist:continue
        while j in prev:
            j=prev[j];path.append(j)
        if len(path)>=2:paths.append(path)
    if len(paths)!=len(cuff):
        return {"fixed_source_topology":True,"finite_material_cuff":False,
                "cuff_vertices":len(cuff),"connected_material_paths":len(paths)}
    def lengths(top,joints):
        v=top["posed"].astype(np.float64)
        path=np.array([np.linalg.norm(np.diff(v[p],axis=0),axis=1).sum() for p in paths])
        j=joints[ji].astype(np.float64)
        frac=np.linalg.norm(j[1]-j[0])/(np.linalg.norm(j[1]-j[0])+np.linalg.norm(j[2]-j[1]))
        axis=unit(j[2]-j[1] if peak>frac else j[1]-j[0])
        xyz=v[cuff]-v[cuff].mean(0);cross=xyz-(xyz@axis)[:,None]*axis
        width=float(np.linalg.norm(cross[:,None]-cross[None,:],axis=2).max())
        perimeter=float(np.linalg.norm(v[cuff_edges[:,0]]-v[cuff_edges[:,1]],axis=1).sum())
        return path,width,perimeter
    a,aw,ap=lengths(oldtop,oldj);b,bw,bp=lengths(newtop,newj)
    return {"fixed_source_topology":True,"finite_material_cuff":True,"cuff_vertices":len(cuff),
            "proximal_vertices":len(proximal),"matched_material_path_count":len(paths),
            "source_progress_distal_band_ours":.04,"source_proximal_progress_ours":.08,
            "old_new_path_length_median_m":[float(np.median(a)),float(np.median(b))],
            "max_matched_path_length_change_m":float(np.max(np.abs(a-b))),
            "old_new_cuff_projected_width_m":[aw,bw],
            "cuff_width_change_m":bw-aw,
            "old_new_selected_boundary_edge_sum_m":[ap,bp],
            "selected_boundary_edge_sum_change_m":bp-ap,
            "not_sewing_pattern_circumference_or_cloth_constitutive_test":True}


def audit(asset,clip,*,cloth=True,skin=True):
    pose,reference=derive_rest_arm_pose(clip,asset)
    old,a=prepare(asset);new,b=prepare(asset,pose)
    changed,lower,scope=arm_vertex_contract(asset,pose)
    outside=np.ones(len(asset["joint_bind"]),bool);outside[list(changed)]=False
    out={"reference":reference,"scope":scope,"old_numeric":old,"new_numeric":new,
         "original_lower_sides_gate_reports_exact":old["sides"]==new["sides"],
         "original_root_height_exact":old["root_height_range_m"]==new["root_height_range_m"],
         "original_non_arm_joint_positions_exact":all(np.array_equal(a[i]["joints"][outside],b[i]["joints"][outside]) for i in TICKS),
         "original_non_arm_rotations_exact":all(np.array_equal(a[i]["rotations"][outside],b[i]["rotations"][outside]) for i in TICKS),
         "sampled_lower_skin_exact":all(np.array_equal(a[i]["body"][lower],b[i]["body"][lower]) for i in TICKS),
         "sampled_lower_skin_max_abs_delta_m":max(float(np.abs(a[i]["body"][lower]-b[i]["body"][lower]).max()) for i in TICKS),
         "strict_skin":{},"cloth":{},"full_dynamic_gait_accepted":False}
    print("NUMERIC "+json.dumps(out,allow_nan=False),flush=True)
    if skin:
        for i in (0,150):
            out["strict_skin"][str(i)]=skin_audit(asset,a[i],b[i])
            print("SKIN "+str(i)+" "+json.dumps(out["strict_skin"][str(i)]),flush=True)
    if cloth:
        for pname,sleeve in (("sport_set",.35),("business_suit",1.)):
            top0,g0,r0=garment(asset,a[0],pname,sleeve)
            top1,g1,r1=garment(asset,b[0],pname,sleeve)
            x={"old_gates":g0,"new_gates":g1,"old_new_top_vertex_count":[len(top0["sources"]),len(top1["sources"])],
               "sleeves":{s:sleeve_material_geometry(asset,top0,top1,a[0]["joints"],b[0]["joints"],s) for s in ("left","right")}}
            out["cloth"][pname]=x
            print("CLOTH "+pname+" "+json.dumps(x,allow_nan=False),flush=True)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("verified_004",type=Path)
    p.add_argument("--skip-cloth",action="store_true")
    p.add_argument("--skip-skin",action="store_true")
    x=p.parse_args()
    old=load_gnm_asset(x.verified_old_runtime)
    asset=prepare_candidate(old,exporter._load_gnm(x.official_weights))
    clip=parse_hold_reference(x.verified_004.read_bytes(),"004")
    print("FINAL "+json.dumps(audit(asset,clip,cloth=not x.skip_cloth,skin=not x.skip_skin),allow_nan=False),flush=True)


if __name__=="__main__":main()
