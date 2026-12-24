"""Independent read-only witnesses for knee/hem measurements."""
from __future__ import annotations
from contextlib import ExitStack
from pathlib import Path
import argparse, hashlib, json, sys, time
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
d=m.d

def evaluated(asset,scene,t,states,isolated):
    orig=d.character.resolve_garment_collisions
    record={}
    def trace(body,normals,skin,layers,joints,names):
        target=next(l for l in layers if l["name"]=="chiton_lower")
        record["incoming"]=target["posed"].copy()
        if not isolated:return orig(body,normals,skin,layers,joints,names)
        rank=d.collide.garment_rank(target["name"])
        assert not any(d.collide.garment_rank(l["name"]) is not None and
                       d.collide.garment_rank(l["name"])<rank and
                       d.collide.stays_under_outer(l["name"]) for l in layers)
        resolved=orig(body,normals,skin,[target],joints,names)[0]
        return [resolved if l["name"]=="chiton_lower" else l for l in layers]
    with patch.object(d.character,"get_asset",lambda:asset),patch.object(d.character,"_WIND_STATE",states[0]),patch.object(d.plant,"_STATE",states[1]),patch.object(d.character,"resolve_garment_collisions",trace):
        out=d.character.evaluate_character(scene,t)
    return out,m.extract_layer(out,"chiton_lower"),record

def scope(asset,base,counts):
    for shape in ("athletic","tall_feminine"):
        s=m.make_scene(shape,asset,base,"greek_chiton")
        for t in (0.,2/24):
            start=time.monotonic()
            _,old,_=evaluated(asset,s,t,({},{}),False)
            _,new,_=evaluated(asset,s,t,({},{}),True)
            x,y=old["posed"],new["posed"]
            np.testing.assert_array_equal(x,y)
            print(json.dumps(dict(shape=shape,time=t,exact_full_vs_isolated=True,digest=hashlib.sha256(x.astype("<f4").tobytes()).hexdigest(),nearest_calls=counts[0],oracle_queries=counts[1],elapsed_s=time.monotonic()-start)),flush=True)

def history(asset,base,force_free):
    scene=m.make_scene("athletic",asset,base,"greek_chiton")
    states=({},{});knee=m.knee_material(asset)["right"][0]
    with ExitStack() as stack:
        if force_free:
            stack.enter_context(patch.object(d.character,"wind_vector",lambda wind,t,velocity:np.zeros(3,np.float32)))
        for i in range(7):
            e,l,c=evaluated(asset,scene,i/24,states,True)
            if i not in (0,2,6):continue
            b,k,x=evaluated(asset,scene,i/24,({},{}),True)
            he,Re=m.anatomy_axes(e);hb,Rb=m.anatomy_axes(b)
            X=(l["posed"]-he)@Re;Y=(k["posed"]-hb)@Rb
            K=(c["incoming"]-he)@Re;G=(x["incoming"]-hb)@Rb
            T=l["indices"].reshape(-1,3)
            cross=d.mesh_crossings(l["posed"],T,e["body"],knee)
            _,_,q,_=m.contact_pairs(e["body"][knee],l["posed"][T])
            assert cross==set((j,i) for i,j in q)
            print(json.dumps(dict(frame=i,force_free=force_free,relative_incoming_max_mm=float(np.linalg.norm(K-G,axis=1).max()*1000),relative_resolved_max_mm=float(np.linalg.norm(X-Y,axis=1).max()*1000),right_knee_cross_pairs=len(cross),exact_strict_crossing_oracle=True,force_norm=float(np.linalg.norm(e["wind_force"])))),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("scope","history"),default="history")
    parser.add_argument("--accelerated-nearest",action="store_true")
    arg=parser.parse_args()
    a=d.load_gnm_asset();base=d.load_scene(ROOT/"presets"/"athletic_walk.json")
    if not a["joint_morphs"]:raise SystemExit("Verified morph-aware pack required")
    counts=m.use_diagnostic_acceleration(191 if arg.mode=="scope" else 0) if arg.accelerated_nearest else [0,0]
    if arg.mode=="scope":scope(a,base,counts)
    else:
        history(a,base,False)
        history(a,base,True)

if __name__=="__main__":main()
