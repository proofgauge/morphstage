"""Verified fixed-reference chiton comparison. No production adoption.

This exact-source diagnostic toggles ONLY the new chiton_material_rest
argument. The unchanged production solver handles each target pose.
Existing no-regression/8/6 mm safety gates are not reduced.
"""
from pathlib import Path
import argparse,copy,hashlib,json,sys
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
from test_chiton_lower import _waist_overlap
from lib.gnm_io import apply_joint_morphs,apply_morphs
d=m.d

EPS=1e-5

def layer(e,name):
    return next(x for x in e["layers"] if x["name"]==name)

def same(x,y):
    return x.shape==y.shape and x.dtype==y.dtype and x.tobytes()==y.tobytes()

def hash_value(x):return hashlib.sha256(np.asarray(x).astype(x.dtype.newbyteorder("<"),copy=False).tobytes()).hexdigest()

def compare_arrays(a,b,keys):
    return [k for k in keys if (k in a)!=(k in b) or k in a and not same(a[k],b[k])]

def material_fields():return ("positions","indices","skin_index","skin_weight","sources")

def neutral_source(asset,s):
    identity=apply_morphs(asset,s["character"]["morphs"])
    bind=apply_joint_morphs(asset,s["character"]["morphs"])
    w=d.wardrobe.resolve_wardrobe(s["character"])
    baseline=d.wardrobe.build_wardrobe(asset,identity,w,bind_joints=bind)
    fixed=d.wardrobe.build_wardrobe(asset,identity,w,bind_joints=bind,chiton_material_rest=identity)
    for a,b in zip(baseline,fixed,strict=True):
        assert a["name"]==b["name"]
        assert not compare_arrays(a,b,material_fields()),a["name"]
    t=next(x for x in baseline if x["name"]=="chiton_lower")
    print(json.dumps(dict(neutral_source_all_layers_exact=True,lower_vertices=len(t["positions"]),
                          material_reference_sha=hash_value(t["positions"]),index_sha=hash_value(t["indices"]),
                          skin_i_sha=hash_value(t["skin_index"]),skin_w_sha=hash_value(t["skin_weight"]))),flush=True)
    return t

def evaluate(asset,s,t,states,fixed,full):
    source=d.character.build_wardrobe
    solve=d.character.resolve_garment_collisions
    called={"supplied":False}
    def wrapped(*args,**kwargs):
        called["supplied"]="chiton_material_rest" in kwargs
        if not fixed:kwargs.pop("chiton_material_rest",None)
        return source(*args,**kwargs)
    # All target frames use the complete unchanged collision solver.
    # Non-target prelude frames only advance the exact already-evaluated
    # root velocity / stance state, which are updated BEFORE collisions.
    # Cloth has no position-history input. The first 3 frames are full
    # in both paths and verify the old contact witness at frame 2.
    bypass=lambda body,normals,skin,layers,joints,names:layers
    with patch.object(d.character,"get_asset",lambda:asset),patch.object(d.character,"_WIND_STATE",states[0]),patch.object(d.plant,"_STATE",states[1]),patch.object(d.character,"build_wardrobe",wrapped),patch.object(d.character,"resolve_garment_collisions",solve if full else bypass):
        result=d.character.evaluate_character(s,t)
    assert called["supplied"]==(result["wardrobe"]["preset"]=="greek_chiton" and bool(asset.get("joint_morphs")))
    return result

def pairs(A,B,clear):
    g,near,inter,count=m.contact_pairs(A,B,False,clear)
    return g,set(near),set(inter),count

def compare_pair(old,new,tri,aa,bb,other_tri,clear):
    x=pairs(old[tri],aa[other_tri],clear);y=pairs(new[tri],bb[other_tri],clear)
    return dict(old_deficits=len(x[1]),new_deficits=len(y[1]),introduced_deficits=len(y[1]-x[1]),
                old_crossings=len(x[2]),new_crossings=len(y[2]),introduced_crossings=len(y[2]-x[2]),
                old_min_if_near_mm=x[0]*1000,new_min_if_near_mm=y[0]*1000)

def existing(e):
    result={}
    for label,f in [("body_vertices_and_centers",d._assert_outside_body),("layer_legacy",d._assert_layers)]:
        try:f(e);result[label]=True
        except AssertionError:result[label]=False
    try:
        _waist_overlap(e["asset"],layer(e,"chiton"),layer(e,"chiton_lower"),e["joints"],posed=True)
        result["waist_overlap"]=True
    except AssertionError:result["waist_overlap"]=False
    return result

def report(old,new,reference,tag):
    a=layer(old,"chiton_lower");b=layer(new,"chiton_lower");tri=a["indices"].reshape(-1,3)
    assert same(a["indices"],b["indices"])
    assert same(b["positions"],reference["positions"])
    assert all(same(b[k],reference[k]) for k in ("indices","skin_index","skin_weight"))
    body_fields=("body","rest","bind_joints","joints","rotations","normals","hair","hair_indices","beard","beard_indices","wind_force")
    different_body=compare_arrays(old,new,body_fields)
    non_target={}
    for x,y in zip(old["layers"],new["layers"],strict=True):
        assert x["name"]==y["name"]
        if x["name"]!=a["name"]:
            changed=compare_arrays(x,y,material_fields()+("posed",))
            if changed:non_target[x["name"]]=changed
    asset=old["asset"];skin=asset["parts"]["skin"].reshape(-1,3)
    old_gate=existing(old);new_gate=existing(new)
    E=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    leng=lambda x:np.linalg.norm(x[E[:,1]].astype(float)-x[E[:,0]],axis=1)
    rn=lambda x:np.cross(x[tri[:,1]].astype(float)-x[tri[:,0]],x[tri[:,2]].astype(float)-x[tri[:,0]])
    # Existing solver's strain is measured relative to each actual
    # source material, and fixed-neutral common reference separately.
    old_edges=leng(a["positions"]);new_edges=leng(b["positions"])
    local_correction=float(np.max(abs(old_edges-new_edges))*1000)
    old_strain=np.abs(np.log(leng(a["posed"])/old_edges))
    new_strain=np.abs(np.log(leng(b["posed"])/new_edges))
    old_common=np.abs(np.log(leng(a["posed"])/new_edges))
    p=lambda v:float(np.quantile(v,.95))
    old_areas=np.linalg.norm(rn(a["positions"]),axis=1)
    new_areas=np.linalg.norm(rn(b["positions"]),axis=1)
    osa=np.abs(np.log(np.linalg.norm(rn(a["posed"]),axis=1)/old_areas))
    nsa=np.abs(np.log(np.linalg.norm(rn(b["posed"]),axis=1)/new_areas))
    old_self={};new_self={};data={}
    allf=np.ones(len(tri),bool)
    for name,bodykey in [("positions","rest"),("posed","body")]:
        x,y=a[name],b[name]
        body0,body1=old[bodykey],new[bodykey]
        h=compare_pair(x,y,tri,body0,body1,skin,.008)
        self0=set(d.strict_crossing_pairs(x,tri,allf,allf))
        self1=set(d.strict_crossing_pairs(y,tri,allf,allf))
        reverse=int((np.einsum("ij,ij->i",rn(x),rn(y))<=0).sum())
        # Changes in upper same-rank layers and footwear cannot be
        # accepted by a total count; preserve exact pair identities.
        other={}
        for o,p1 in zip(old["layers"],new["layers"],strict=True):
            if o["name"]==a["name"]:continue
            assert same(o["indices"],p1["indices"])
            other[o["name"]]=compare_pair(x,y,tri,o[name],p1[name],o["indices"].reshape(-1,3),.006)
        data[name]=dict(body=h,other_layers=other,self_before=len(self0),self_after=len(self1),
                        introduced_self=len(self1-self0),reversed=reverse)
    # Actual signed nearest triangle at moved material samples, including
    # edge midpoints and triangle centers, in addition to exact finite pairs.
    changes=(np.linalg.norm(a["posed"]-b["posed"],axis=1)>1e-7)
    faces=changes[tri].any(1)
    if faces.any():
        x,sx=d.samples(a["posed"],tri,faces);y,sy=d.samples(b["posed"],tri,faces)
        gap=d.clearance(x,y,old["body"],skin,d.recompute_normals(old["body"],asset["indices"]),.008)
    else:gap=dict(samples=0,introduced_deficit=0,introduced_inside=0,missing=0)
    seg=d.wardrobe.CHITON_LOWER_SPEC["segments"]
    h=np.arange(len(a["positions"])-seg,len(a["positions"]))
    per=lambda v:float(np.linalg.norm(v[h].astype(float)-np.roll(v[h].astype(float),-1,axis=0),axis=1).sum()*1000)
    strain=dict(old_p95=p(old_strain),new_p95=p(new_strain),old_max=float(old_strain.max()),new_max=float(new_strain.max()),
                old_with_common_reference_p95=p(old_common),old_with_common_reference_max=float(old_common.max()),
                max_individual_increase=float((new_strain-old_strain).max()),
                old_area_p95=p(osa),new_area_p95=p(nsa),old_area_max=float(osa.max()),new_area_max=float(nsa.max()))
    # Never confuse a stricter baseline's known failures with new safety.
    no_new=True
    for item in data.values():
        allpairs=[item["body"],*item["other_layers"].values()]
        no_new &= not any(x["introduced_deficits"] or x["introduced_crossings"] for x in allpairs)
        no_new &= not item["introduced_self"] and not item["reversed"]
    safe=(not different_body and not non_target and no_new and
          not any(gap[k] for k in ("introduced_deficit","introduced_inside","missing"))
          and strain["new_p95"]<=strain["old_p95"]+EPS and strain["new_max"]<=strain["old_max"]+EPS
          and strain["new_area_p95"]<=strain["old_area_p95"]+EPS and strain["new_area_max"]<=strain["old_area_max"]+EPS
          and all(not old_gate[k] or new_gate[k] for k in old_gate)
          and abs(per(b["posed"])-per(a["posed"]))<=.005*per(a["posed"]))
    result=dict(case=tag,neutral_fixed_material_exact=True,body_arrays_changed=different_body,other_layers_changed=non_target,
                before_after_max_rest_edge_change_mm=local_correction,old_rest_sha=hash_value(a["positions"]),fixed_rest_sha=hash_value(b["positions"]),
                posed_comparison=data,signed_moved_samples=gap,existing_before=old_gate,existing_after=new_gate,
                strain=strain,rest_hem_perimeter_mm=[per(a["positions"]),per(b["positions"])],
                posed_hem_perimeter_mm=[per(a["posed"]),per(b["posed"])],no_new_safety_failures=bool(safe))
    print(json.dumps(result,allow_nan=False),flush=True)
    return bool(safe)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--accelerated-nearest",action="store_true");p.add_argument("--mode",choices=("ordered","seek","strong"),default="ordered")
    p.add_argument("--seek-frame",type=int,action="append",help="Override the two recorded seek snapshot indices")
    args=p.parse_args()
    asset=d.load_gnm_asset()
    if not asset["joint_morphs"]:raise SystemExit("Verified pack required")
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    base=d.load_scene(ROOT/"presets"/"athletic_walk.json")
    scene=m.make_scene("athletic",asset,base,"greek_chiton")
    if args.mode=="strong":scene["wind"]=dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40)
    ref=neutral_source(asset,scene)
    if args.mode=="ordered":
        A=({},{});B=({},{})
        retains=True
        for frame in range(21):
            target=frame in (0,2,13,20);full=target or frame==1
            old=evaluate(asset,scene,frame/24,A,False,full)
            new=evaluate(asset,scene,frame/24,B,True,full)
            assert same(layer(new,"chiton_lower")["positions"],ref["positions"])
            if target:retains &= report(old,new,ref,"ordered_"+str(frame))
        if not retains:raise SystemExit("HOLD: fixed rest violates one or more existing gates")
    else:
        keep=True
        for frame in (args.seek_frame or (2,20)):
            old=evaluate(asset,scene,frame/24,({},{}),False,True)
            new=evaluate(asset,scene,frame/24,({},{}),True,True)
            keep &= report(old,new,ref,args.mode+"_seek_"+str(frame))
        if not keep:raise SystemExit("HOLD: fixed rest violates one or more existing gates")

if __name__=="__main__":main()
