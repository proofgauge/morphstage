"""Research-only fixed-pose wind pulse / reversal on actual GNM. No assets written."""
from __future__ import annotations
import argparse, copy, hashlib, json, time
from pathlib import Path
import numpy as np
from unittest.mock import patch
import diagnose_knee_hem as k

ROOT=Path(__file__).resolve().parents[1]
d=k.d
FPS=24
TARGET="chiton_lower"
EXPECTED={"body.bin":"c1ec9ca8c8fe7735e3b7a1e2b68a61376e4b341823dd3e838e46b638e0cd7fc1",
          "parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}

def layer(e):
    return k.extract_layer(e,TARGET)

def exact(a,b):
    for key in ("body","rest","bind_joints","joints","rotations"):
        np.testing.assert_array_equal(a[key],b[key],err_msg=key)
    assert a["wardrobe"]==b["wardrobe"]
    assert [v["name"] for v in a["layers"]]==[v["name"] for v in b["layers"]]
    for p,q in zip(a["layers"],b["layers"],strict=True):
        for key in ("positions","indices","skin_index","skin_weight"):
            if key in p or key in q:
                np.testing.assert_array_equal(p[key],q[key],err_msg=p["name"]+" "+key)

def compare(base,other):
    v=layer(base)["posed"].astype(float)
    w=layer(other)["posed"].astype(float)
    tri=layer(base)["indices"].reshape(-1,3)
    rest=layer(base)["positions"].astype(float)
    seg=d.wardrobe.CHITON_LOWER_SPEC["segments"]
    rows=len(v)//seg
    rim=np.arange((rows-1)*seg,rows*seg)
    waist=np.arange(seg)
    edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    length=lambda x:np.linalg.norm(x[edges[:,1]]-x[edges[:,0]],axis=1)
    ar=lambda x:.5*np.linalg.norm(np.cross(x[tri[:,1]]-x[tri[:,0]],x[tri[:,2]]-x[tri[:,0]]),axis=1)
    ring=lambda x:float(np.linalg.norm(x[rim]-np.roll(x[rim],1,axis=0),axis=1).sum())
    dr=w-v; u=np.array([np.sin(np.deg2rad(40)),0,np.cos(np.deg2rad(40))])
    erl=np.abs(np.log(length(w)/length(rest)))
    era=np.abs(np.log(ar(w)/ar(rest)))
    assert np.isfinite(erl).all() and np.isfinite(era).all()
    return dict(max_displacement_mm=float(np.linalg.norm(dr,axis=1).max()*1000),
        rim_signed_projection_mm=float(dr[rim].mean(0)@u*1000),
        rim_mean_xyz_mm=(dr[rim].mean(0)*1000).tolist(),
        waist_max_displacement_mm=float(np.linalg.norm(dr[waist],axis=1).max()*1000),
        edge_abs_log_p95_max=[float(np.quantile(erl,.95)),float(erl.max())],
        area_abs_log_p95_max=[float(np.quantile(era,.95)),float(era.max())],
        rim_perimeter_mm=ring(w)*1000,
        all_layer_pose_exact=all(np.array_equal(p["posed"],q["posed"]) for p,q in zip(base["layers"],other["layers"],strict=True)))

def pair_sets(e):
    l=layer(e); tri=l["indices"].reshape(-1,3); posed=l["posed"]
    A=posed[tri]; body=e["body"]; skin=e["asset"]["parts"]["skin"].reshape(-1,3)
    result={}
    def inspect(label,B,threshold):
        mm,close,hit,count=k.contact_pairs(A,B,minimum=False,threshold=threshold)
        result[label]=(set(close),set(hit),float(mm*1000),count,threshold)
    inspect("body_all",body[skin],d.collide.BODY_CLEARANCE)
    for side,(kt,_,_) in k.knee_material(e["asset"]).items():
        inspect("knee_"+side,body[kt],d.collide.BODY_CLEARANCE)
    outer=d.collide.garment_rank(TARGET)
    for o in e["layers"]:
        if o["name"]==TARGET: continue
        rank=d.collide.garment_rank(o["name"])
        if rank is None:continue
        # Applicable layer gate only when the pair has strict rank order and
        # the inner is retained beneath the outer. Same-rank seams are merely descriptive.
        eligible=(rank>outer and d.collide.stays_under_outer(TARGET)) or (rank<outer and d.collide.stays_under_outer(o["name"]))
        if eligible or rank==outer:
            name=("layer_gate_" if eligible else "same_rank_descriptive_")+o["name"]
            inspect(name,o["posed"][o["indices"].reshape(-1,3)],d.collide.LAYER_CLEARANCE)
    allf=np.ones(len(tri),bool)
    result["self_strict"]=(set(),set(d.strict_crossing_pairs(posed,tri,allf,allf)),None,None,None)
    return result

def counts(base,new):
    assert base.keys()==new.keys()
    return {key:dict(deficits=len(a),crossings=len(b),new_deficits=len(a-base[key][0]),new_crossings=len(b-base[key][1]),min_capped_mm=mm,candidate_pairs=n,threshold_m=thr) for key,(a,b,mm,n,thr) in new.items()}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--accelerated-nearest",action="store_true")
    args=ap.parse_args();start=time.monotonic()
    for name,want in EXPECTED.items():
        h=hashlib.sha256((ROOT/"assets/gnm"/name).read_bytes()).hexdigest()
        assert h==want,(name,h,want)
    asset=d.load_gnm_asset();assert asset["joint_morphs"]
    s0=k.make_scene("athletic",asset,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    original=d.character.evaluate_animation
    freeze=lambda anim,t,**kwargs: original(anim,2/FPS,**kwargs)
    oracle=k.use_diagnostic_acceleration(4096) if args.accelerated_nearest else None
    states=({},{});cases={}
    def ev(name,n,strength,direction,st):
        s=copy.deepcopy(s0)
        s["wind"]=dict(strength=strength,direction_deg=direction,gust=0.,turbulence=0.)
        captured={}
        def trace(body,normals,skin,layers,joints,names):
            captured["incoming"]=next(l["posed"].copy() for l in layers if l["name"]==TARGET)
            return resolve(body,normals,skin,layers,joints,names)
        with patch.object(d.character,"get_asset",lambda:asset),patch.object(d.character,"evaluate_animation",freeze),patch.object(d.character,"_WIND_STATE",st[0]),patch.object(d.plant,"_STATE",st[1]),patch.object(d.character,"resolve_garment_collisions",trace):
            e=d.character.evaluate_character(s,n/FPS)
        cases[name]=(e,captured["incoming"])
        print(json.dumps({"step":name,"time":n/FPS,"wind_force":e["wind_force"].tolist(),"seconds":time.monotonic()-start}),flush=True)
        return e
    resolve=d.character.resolve_garment_collisions
    origin=ev("origin",0,0,40,states)
    z=copy.deepcopy(states);p=copy.deepcopy(states);o=copy.deepcopy(states)
    ev("zero_on",1,0,40,z);ev("pulse_on",1,.8,40,p);ev("opposite_on",1,.8,220,o)
    ev("zero_off",2,0,40,z);ev("pulse_off",2,0,40,p)
    ev("zero_late",4,0,40,z);ev("pulse_late",4,0,40,p)
    meta=dict(source_pose_frame=2,fps=FPS,scope="one pose only; actual animation evaluator called at fixed source time, production time unchanged for wind and planting; no phase offsets",
       wardrobe=origin["wardrobe"],vertices=len(layer(origin)["posed"]),triangles=len(layer(origin)["indices"])//3,
       oracle=oracle,asset_sha256=EXPECTED,body_and_all_material_exact=True)
    out=dict(meta=meta,comparisons={},instantaneous_contacts={})
    for name,(e,incoming) in cases.items():
        exact(origin,e)
        target=cases["zero_on" if name.endswith("_on") else "zero_off" if name.endswith("_off") else "zero_late" if name.endswith("_late") else "origin"]
        result=compare(target[0],e)
        diff=incoming.astype(float)-target[1].astype(float)
        result["incoming_max_displacement_mm"]=float(np.linalg.norm(diff,axis=1).max()*1000)
        result["incoming_exact"]=np.array_equal(incoming,target[1])
        result["wind_force"]=e["wind_force"].tolist()
        result["against_origin_all_layers_exact"]=all(np.array_equal(x["posed"],y["posed"]) for x,y in zip(origin["layers"],e["layers"],strict=True))
        out["comparisons"][name]=result
    base=pair_sets(cases["zero_on"][0])
    for name in ("zero_on","pulse_on","opposite_on"):
        out["instantaneous_contacts"][name]=counts(base,base if name=="zero_on" else pair_sets(cases[name][0]))
    out["seconds"]=time.monotonic()-start
    print(json.dumps(out,allow_nan=False),flush=True)
if __name__=="__main__":main()
