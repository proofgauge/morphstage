"""Replay the fixed earlier genuine GNM three-edge overhead witness.

This opt-in tool needs a separate, unchanged 1d97152 research checkout
and authorized official GNM weights/legacy pack. No dependencies,
source assets, or data transfer; nothing touches the current validator.
"""
from pathlib import Path
import argparse,json,sys,time
from collections import Counter
import numpy as np
# Standalone diagnostic from this branch; before research checkout sys.path.
import diagnose_finite_triangle_contact as F

WITNESSES=[([5191,5849],[11118,11776]),([5191,5192],[11118,11119]),([6770,6772],[12768,12770])]

def pair_sets(rows):
    return {k:{p for p,v in rows.items() if predicate(v)} for k,predicate in (
        ("strict",lambda v:v["contact"]=="strict_interior_cross"),
        ("deficit",lambda v:v["clearance"]=="deficit" and v["shared"]==0),
        ("unresolved",lambda v:v["shared"]==0 and v["clearance"] not in ("deficit","diagnostic_separated")),
        ("unrelated_strict",lambda v:v["shared"]==0 and v["contact"]=="strict_interior_cross"))}
def diff(old,new):
    a,b=pair_sets(old),pair_sets(new)
    return {k:dict(old=len(a[k]),new=len(b[k]),introduced=len(b[k]-a[k]),removed=len(a[k]-b[k])) for k in a}
def previous_compare(old,now):
    s=pair_sets(now)
    return dict(previous_strict=len(old["hits"]),current_strict=len(s["strict"]),previous_only=len(old["hits"]-s["strict"]),current_only=len(s["strict"]-old["hits"]),
                previous_deficit=len(old["short"]),current_deficit=len(s["deficit"]))
def run(args):
    sys.path[:0]=[str(args.research_root/"blender"),str(args.research_root/"tools"),str(args.research_root/"tests")]
    import diagnose_overhead_projection_causes as I
    import diagnose_overhead_local_material as M
    import diagnose_actual_overhead_reach as H
    from lib.gnm_io import load_gnm_asset
    from export_gnm import _load_gnm
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=H.prepare_poisson_candidate(model,old)
    D,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    raised,st,c=I.capture(source,D,ep,scene,profiles["athletic"],True)
    assert M.assert_gate(raised)=={"body":"PASS","layer":"PASS"}
    t=M.top(raised);T=t["indices"].reshape(-1,3).astype(int)
    assert all(t["sources"][np.array(e)].tolist()==ids for e,ids in WITNESSES)
    selected=np.unique(np.concatenate([np.flatnonzero((T==e[0]).any(1)&(T==e[1]).any(1)) for e,_ in WITNESSES]))
    assert all(len(np.flatnonzero((T==e[0]).any(1)&(T==e[1]).any(1))) for e,_ in WITNESSES)
    af=np.isin(np.arange(len(T)),selected)
    skin=source["parts"]["skin"].reshape(-1,3).astype(int);body=c["body"]
    outputs={"fixture":"fixed 1d97152 actual athletic overhead, three source edge incident faces",
             "skin_faces":len(skin),"top_faces":len(T),"selected_face_ids":selected.tolist(),"source_edge_ids":[ids for e,ids in WITNESSES],
             "legacy_body_layer":M.assert_gate(raised),"no_mutation":True,"source_corrective_sha256":meta["sha256_le_f32"]}
    X,Z=c["input"],c["final"]
    B={}
    for label,cloth in (("pre_projection",X),("legacy_final",Z)):
        p,report=F.audit(cloth,T,body,skin,F.BODY_CLEARANCE,selected=selected,check_brute=True)
        begin=time.perf_counter();prev=M.pairs(cloth,T,body,skin,af,F.BODY_CLEARANCE)
        comp=previous_compare(prev,p);comp["previous_probe_seconds"]=time.perf_counter()-begin
        q,sreport=F.audit(cloth,T,cloth,T,0.,selected=selected,same_mesh=True,check_brute=True)
        bottom=next(l for l in raised["layers"] if l["name"]=="bottom")
        r,lreport=F.audit(cloth,T,bottom["posed"],bottom["indices"].reshape(-1,3),F.LAYER_CLEARANCE,selected=selected,check_brute=True)
        outputs[label]={"body":report,"previous_body_comparison":comp,"self":sreport,"bottom":lreport,
                        "body_strict_witness_pairs":[list(k) for k in sorted(pair_sets(p)["strict"])]}
        B[label]=(p,q,r)
    outputs["body_delta"]=diff(B["pre_projection"][0],B["legacy_final"][0])
    outputs["self_delta"]=diff(B["pre_projection"][1],B["legacy_final"][1])
    outputs["bottom_delta"]=diff(B["pre_projection"][2],B["legacy_final"][2])
    outputs["decision"]="HOLD_DIAGNOSTIC_ONLY_NOT_PHYSICAL_PASS"
    print(json.dumps(outputs,allow_nan=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--research-root",type=Path,required=True);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True)
    run(p.parse_args())
