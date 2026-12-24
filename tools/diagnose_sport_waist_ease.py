"""Actual official GNM sport waist-ease comparison, opt-in and read-only.

Run this with the verified morph-aware pack. No rendering or downloads.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tests"), str(ROOT / "tools")]

from lib import character, collide, plant, wardrobe
from lib.gnm_io import load_gnm_asset
from lib.lbs import recompute_normals
from lib.scene import load_scene
from lib.sport_folded_collar import _distances, _edges_and_loops
from lib.sport_waist_ease import fit_sport_waist_ease
from skin_crossing_diagnostic import strict_crossing_pairs
from skin_face_grid_diagnostic import SkinFaceGrid
from test_cloth_collision import (
    _assert_layers, _assert_outside_body, _collision_normals, _front_poke_pixels,
)
from test_morph_joint_bind import profiles


def evaluate(scene, asset, use_ease):
    recorded = []
    enforce = collide.enforce_outer_shell

    def capture(*args, **kwargs):
        old = np.asarray(args[0])
        result = enforce(*args, **kwargs)
        # Sport top has 4121 sources at the fixed .22 sleeve setting.
        if len(old) == 4121:
            recorded.append(float(np.linalg.norm(result-old,axis=1).max()*1000))
        return result

    def old_fit(_a, _r, top, _bottom):
        return top["positions"], {}

    with patch.object(character,"get_asset",lambda:asset), patch.object(character,"_WIND_STATE",{}), patch.object(plant,"_STATE",{}), patch.object(collide,"enforce_outer_shell",capture), patch.object(wardrobe,"fit_sport_waist_ease",fit_sport_waist_ease if use_ease else old_fit):
        result = character.evaluate_character(scene,.36)
    return result, max(recorded,default=0.)


def mesh_crossings(a,ta,b,tb):
    vertices=np.concatenate([a,b])
    tri=np.concatenate([ta,tb+len(a)])
    mask=np.arange(len(tri))<len(ta)
    return set((x,y-len(ta)) for x,y in strict_crossing_pairs(vertices,tri,mask,~mask))


def samples(points,tri,faces):
    t=tri[faces];v=np.unique(t)
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    return np.concatenate([points[v],points[e].mean(1),points[t].mean(1)]),np.concatenate([np.repeat(v[:,None],3,axis=1),np.column_stack([e,e[:,0]]),t])


def clearance(old,new,other,tri,normals,threshold,support=None):
    grid=SkinFaceGrid(other,tri.reshape(-1),normals)
    a=np.asarray(old,np.float64);b=np.asarray(new,np.float64)
    # The radius also bounds the entire point displacement, so a no-hit
    # endpoint pair cannot introduce a skin/cloth crossing on that path.
    delta=np.linalg.norm(b-a,axis=1)
    r=np.maximum(threshold,delta)+1e-7
    vertices=np.flatnonzero(grid.used);seed=int(vertices[0])
    def bounded(points):
        out=np.full((len(points),2),np.nan)
        for i,(p,rad) in enumerate(zip(points,r)):
            hit=grid.nearest(p,seed,float(rad))
            if hit is not None: out[i]=hit.distance,np.nan if hit.signed is None else hit.signed
        return out
    x,y=bounded(a),bounded(b)
    near=np.isfinite(x[:,0])|np.isfinite(y[:,0])
    def exact(points,z):
        for i in np.flatnonzero(near):
            choices=support[i] if support is not None else vertices
            assert np.all(grid.used[choices])
            d=np.linalg.norm(other[choices].astype(np.float64)-points[i],axis=1)
            j=int(d.argmin());v=grid.nearest(points[i],int(choices[j]),float(d[j]))
            z[i]=(np.nan,np.nan) if v is None else (v.distance,np.nan if v.signed is None else v.signed)
        return z
    x,y=exact(a,x),exact(b,y)
    d0=x[:,0]<threshold-1e-5;d1=y[:,0]<threshold-1e-5
    i0=x[:,1]<-1e-5;i1=y[:,1]<-1e-5
    return {"samples":len(a),"near":int(near.sum()),"far_certified":int((~near).sum()),
            "old_deficit":int(d0.sum()),"new_deficit_total":int(d1.sum()),
            "introduced_deficit":int((d1&~d0).sum()),"introduced_inside":int((i1&~i0).sum()),
            "missing":int((near&(np.isnan(x[:,0])|np.isnan(y[:,0]))).sum()),
            "old_min_exact_subset_mm":float(np.nanmin(x[near,0])*1000) if np.isfinite(x[near,0]).any() else None,
            "new_min_exact_subset_mm":float(np.nanmin(y[near,0])*1000) if np.isfinite(y[near,0]).any() else None}


def strain(pos,rest,tri,mask):
    t=tri[mask]
    edges=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
    a=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
    b=np.linalg.norm(pos[edges[:,1]]-pos[edges[:,0]],axis=1)
    ratio=b/np.maximum(a,1e-10);log=np.abs(np.log(np.maximum(ratio,1e-10)))
    return {"p05_ratio":float(np.quantile(ratio,.05)),"p95_ratio":float(np.quantile(ratio,.95)),
            "min_ratio":float(ratio.min()),"max_ratio":float(ratio.max()),
            "p95_abs_log":float(np.quantile(log,.95)),"max_abs_log":float(log.max()),
            "max_abs_mm":float(np.max(np.abs(a-b))*1000)}


def check_case(asset,template,morphs,label,clip):
    now=time.monotonic()
    scene=copy.deepcopy(template);scene["character"]["morphs"]=morphs
    scene["animation"]["clip"]=clip
    old,push0=evaluate(scene,asset,False)
    new,push1=evaluate(scene,asset,True)
    p=next(l for l in old["layers"] if l["name"]=="top")
    q=next(l for l in new["layers"] if l["name"]=="top")
    lower=next(l for l in old["layers"] if l["name"]=="bottom")
    lower_new=next(l for l in new["layers"] if l["name"]=="bottom")
    tri=p["indices"].reshape(-1,3);bt=lower["indices"].reshape(-1,3)
    s=p["sources"];skin=asset["parts"]["skin"].reshape(-1,3)
    expected,report=fit_sport_waist_ease(asset,old["rest"],p,lower)
    assert np.array_equal(expected,q["positions"])
    for name in ("indices","sources","skin_index","skin_weight"):
        np.testing.assert_array_equal(p[name],q[name]);np.testing.assert_array_equal(lower[name],lower_new[name])
    for name in ("positions","posed"):np.testing.assert_array_equal(lower[name],lower_new[name])
    np.testing.assert_array_equal(old["body"],new["body"])
    changed=np.linalg.norm(q["positions"]-p["positions"],axis=1)>1e-7
    faces=changed[tri].any(1)
    _,edges,loops=_edges_and_loops(tri,len(s))
    neutral=asset["positions"][s].astype(np.float64)
    waist=min(loops,key=lambda l:float(neutral[l,1].mean()))
    hem_mask=(_distances(neutral,edges,waist,np.inf)[tri]<.022).any(1)
    for loop in loops:
        if loop is not waist:
            patch_rows=_distances(neutral,edges,loop,np.inf)<.041
            np.testing.assert_array_equal(p["positions"][patch_rows],q["positions"][patch_rows])
            np.testing.assert_array_equal(p["posed"][patch_rows],q["posed"][patch_rows])

    def paired(a,b,body,below):
        all_faces=np.ones(len(tri),bool)
        self0=set(strict_crossing_pairs(a,tri,faces,all_faces));self1=set(strict_crossing_pairs(b,tri,faces,all_faces))
        body0=mesh_crossings(a,tri[faces],body,skin);body1=mesh_crossings(b,tri[faces],body,skin)
        layer0=mesh_crossings(a,tri[faces],below,bt);layer1=mesh_crossings(b,tri[faces],below,bt)
        n0=np.cross(a[tri[:,1]]-a[tri[:,0]],a[tri[:,2]]-a[tri[:,0]])
        n1=np.cross(b[tri[:,1]]-b[tri[:,0]],b[tri[:,2]]-b[tri[:,0]])
        return {"self_intro":len(self1-self0),"body_intro":len(body1-body0),"layer_intro":len(layer1-layer0),
                "old_self":len(self0),"new_self":len(self1),"old_body":len(body0),"new_body":len(body1),
                "old_layer":len(layer0),"new_layer":len(layer1),
                "reversed":int((np.einsum("ij,ij->i",n0,n1)[faces]<0).sum())}

    rest_pairs=paired(p["positions"],q["positions"],old["rest"],lower["positions"])
    posed_pairs=paired(p["posed"],q["posed"],old["body"],lower["posed"])
    for evaluated in (old,new):_assert_outside_body(evaluated);_assert_layers(evaluated)
    front_old=_front_poke_pixels(p["posed"],p["indices"],old["body"],skin.reshape(-1),old["body"],_collision_normals(old))
    front_new=_front_poke_pixels(q["posed"],q["indices"],new["body"],skin.reshape(-1),new["body"],_collision_normals(new))
    a,b=samples(p["posed"],tri,faces),samples(q["posed"],tri,faces)
    ar,br=samples(p["positions"],tri,faces),samples(q["positions"],tri,faces)
    body_gap=clearance(a[0],b[0],old["body"],skin,recompute_normals(old["body"],asset["indices"]),collide.BODY_CLEARANCE,s[a[1]])
    rest_gap=clearance(ar[0],br[0],old["rest"],skin,recompute_normals(old["rest"],asset["indices"]),collide.BODY_CLEARANCE,s[ar[1]])
    layer_gap=clearance(a[0],b[0],lower["posed"],bt,recompute_normals(lower["posed"],lower["indices"]),collide.LAYER_CLEARANCE)
    strain_old=strain(p["posed"],p["positions"],tri,hem_mask);strain_new=strain(q["posed"],q["positions"],tri,hem_mask)
    perimeter=lambda l:float(np.linalg.norm(np.roll(l["posed"][waist],-1,axis=0)-l["posed"][waist],axis=1).sum()*1000)
    per0,per1=perimeter(p),perimeter(q)
    result={"shape":label,"clip":clip,"fit":report,"affected_faces":int(faces.sum()),"rest_pairs":rest_pairs,
            "posed_pairs":posed_pairs,"body_gap":body_gap,"rest_gap":rest_gap,"layer_gap":layer_gap,
            "strain_old":strain_old,"strain_new":strain_new,"front_old":front_old,"front_new":front_new,
            "perimeter_mm":[per0,per1],"post_pose_layer_push_mm":[push0,push1],"seconds":time.monotonic()-now}
    print(json.dumps(result,allow_nan=False),flush=True)
    return (
        not any(row[key] for row in (rest_pairs,posed_pairs) for key in ("self_intro","body_intro","layer_intro","reversed"))
        and not any(row[key] for row in (body_gap,rest_gap,layer_gap) for key in ("introduced_deficit","introduced_inside","missing"))
        and all(strain_new[k] <= strain_old[k]+1e-5 for k in ("p95_abs_log","max_abs_log","max_abs_mm"))
        and abs(per1-per0)<=.005*per0 and front_new<=front_old
    )


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shape",action="append")
    parser.add_argument("--clip",default="walk")
    args=parser.parse_args()
    asset=load_gnm_asset()
    if not asset["joint_morphs"]:raise SystemExit("Use the verified morph-aware GNM runtime pack")
    template=load_scene(ROOT/"presets/athletic_walk.json")
    template["character"]["outfit"]="sport_set";template["character"]["wardrobe"]={}
    template["wind"]={"strength":0,"gust":0,"turbulence":0,"direction_deg":40}
    template["weather"]={"rain_intensity":0,"wetness":0}
    ps=profiles(asset)
    ps["athletic"]=template["character"]["morphs"]
    ps["weight_only_heavy"]={**ps["short_heavy"],"belly":0.}
    ps["belly_only_low_weight"]={**ps["short_heavy"],"weight":.15}
    cases=([(label,args.clip) for label in args.shape] if args.shape else
           [(label,"walk") for label in ("neutral","default","athletic","tall_feminine","weight_only_heavy","belly_only_low_weight")]
           + [("athletic","pray_orans"),("tall_feminine","pray_orans")])
    for label,clip in cases:
        if not check_case(asset,template,ps[label],label,clip):
            print("STOP_FIRST_GATE_FAILURE",label,clip,flush=True)
            return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
