"""Read-only frame-2 collision-amplification experiment.

No new garment candidate, production patch, or altered collision gate.
The old active-count vector is intentionally used only as an arithmetic
counterfactual; it is not available to a physical solver on new inputs.
Publishes only aggregate observations and procedural material IDs.
"""

from pathlib import Path
import argparse,copy,hashlib,json,sys,time
from contextlib import ExitStack
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
import diagnose_fixed_chiton_material as q
import probe_chiton_rigid_row_bind as r
d=m.d;c=d.collide
TARGET="chiton_lower"
def compare(A,B):
    mag=np.linalg.norm(np.asarray(A,float)-np.asarray(B,float),axis=1)
    return dict(max_mm=float(mag.max()*1000),changed_gt_point1mm=int((mag>.0001).sum()),changed_gt_1mm=int((mag>.001).sum()),changed_gt_10mm=int((mag>.01).sum()),changed_exact=int(np.any(A!=B,axis=1).sum()),max_row=int(np.argmax(mag)),mean_mm=float(mag.mean()*1000))

def run_case(a,s,candidate,isolated=False):
    state=({},{});trace=[]
    for i in (0,1):
        q.evaluate(a,s,i/24,state,True,False)
    skin=d.character.skin_layer
    solve=d.character.resolve_garment_collisions
    def trans(layer,bind,joints,rots):
        before=skin(layer,bind,joints,rots)
        if candidate and layer["name"]==TARGET:
            return r.row_transport(layer,bind,joints,rots,before)[0]
        return before
    ops=("project_against_sources","project_outside","clear_triangle_interiors","project_ring_outside","settle_ring_centers","_lift_outer_over_inner","enforce_outer_shell","fit_jewelry","_clear_footwear_floor")
    capture={}
    def wrap(op,f):
        def wrapped(*args,**kwargs):
            frame=sys._getframe(1);outer=frame.f_locals.get("layer",{})
            # Direct calls from the collision stage only.
            is_target=outer.get("name")==TARGET and frame.f_code.co_name=="resolve_garment_collisions"
            if is_target:
                assert op in ("project_outside","clear_triangle_interiors"),op
                item=dict(operation=op,line=frame.f_lineno,input=args[0].copy(),surface=args[2] if op=="clear_triangle_interiors" else args[1],args=args[1:],kwargs=kwargs)
                result=f(*args,**kwargs);item["output"]=result.copy();trace.append(item)
                return result
            return f(*args,**kwargs)
        return wrapped
    def trace_solve(body,normals,skinmask,layers,joints,names):
        target=next(x for x in layers if x["name"]==TARGET)
        capture["target_input"]={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in target.items()}
        capture["joints"]=None if joints is None else joints.copy();capture["joint_names"]=names
        capture["pose_in"]=target["posed"].copy();capture["material"]=target["positions"].copy()
        capture["all_in"]={x["name"]:x["posed"].copy() for x in layers}
        capture["body"]=body.copy();capture["normals"]=normals.copy();capture["mask"]=skinmask.copy()
        capture["indices"]=target["indices"].reshape(-1,3).copy()
        with ExitStack() as e:
            for op in ops:e.enter_context(patch.object(c,op,wrap(op,getattr(c,op))))
            if isolated:
                rank=c.garment_rank(TARGET)
                assert not any(c.garment_rank(x["name"]) is not None and c.garment_rank(x["name"])<rank and c.stays_under_outer(x["name"]) for x in layers)
                one=solve(body,normals,skinmask,[target],joints,names)[0]
                output=[one if x["name"]==TARGET else x for x in layers]
            else:
                output=solve(body,normals,skinmask,layers,joints,names)
        capture["final"]=next(x["posed"].copy() for x in output if x["name"]==TARGET)
        capture["all_final"]={x["name"]:x["posed"].copy() for x in output}
        return output
    with patch.object(d.character,"skin_layer",trans),patch.object(d.character,"resolve_garment_collisions",trace_solve):
        # q.evaluate patches the resolver to current (traced) version on full target.
        result=q.evaluate(a,s,2/24,state,True,True)
    capture["trace"]=trace;capture["result"]=result
    return capture

def stage_report(A,B,asset):
    for k in ("material","body","normals","mask","indices"):
        assert q.same(A[k],B[k]),k
    for key in A["all_in"]:
        if key!=TARGET:assert q.same(A["all_in"][key],B["all_in"][key]),key
    print(json.dumps(dict(phase="full_witness",incoming=compare(A["pose_in"],B["pose_in"]),final=compare(A["final"],B["final"]),other_final_changes={k:compare(A["all_final"][k],B["all_final"][k]) for k in A["all_final"] if k!=TARGET and not q.same(A["all_final"][k],B["all_final"][k])})),flush=True)
    assert len(A["trace"])==len(B["trace"])
    tri=A["indices"];body=A["body"][asset["parts"]["skin"].reshape(-1,3)]
    old_final=q.pairs(A["final"][tri],body,.008);new_final=q.pairs(B["final"][tri],body,.008)
    final_new=new_final[2]-old_final[2]
    assert (len(old_final[2]),len(new_final[2]),len(final_new))==(80,80,20)
    print(json.dumps(dict(phase="exact_witness",old_pairs=len(old_final[2]),new_pairs=len(new_final[2]),new_crossings=len(final_new),old_deficits=len(old_final[1]),new_deficits=len(new_final[1]),introduced_deficits=len(new_final[1]-old_final[1]),old_crossing_rows=sorted(set(x for x,y in old_final[2])),introduced_faces=sorted(set(x for x,y in final_new)),all_body_unchanged=True,non_target_inputs_exact=True)),flush=True)
    first=None;maxjump=0;max_id=-1
    for i,(x,y) in enumerate(zip(A["trace"],B["trace"])):
        assert (x["operation"],x["line"],x["kwargs"])==(y["operation"],y["line"],y["kwargs"])
        assert q.same(x["surface"].points,y["surface"].points)
        assert q.same(x["surface"].normals,y["surface"].normals)
        assert q.same(x["surface"].points,A["body"][A["mask"]])
        incoming=compare(x["input"],y["input"]);outgoing=compare(x["output"],y["output"])
        # Directly measure actual full pair geometry after each existing operation.
        p=q.pairs(x["output"][tri],body,.008);z=q.pairs(y["output"][tri],body,.008)
        delta=z[2]-p[2]
        v={"phase":"stage","i":i,"op":x["operation"],"line":x["line"],"kwargs":x["kwargs"],"incoming":incoming,"output":outgoing,
           "old_cross":len(p[2]),"new_cross":len(z[2]),"introduced":len(delta),"eventual_final_introduced_already":len(delta&final_new),
           "old_deficit":len(p[1]),"new_deficit":len(z[1]),"introduced_deficit":len(z[1]-p[1])}
        print(json.dumps(v),flush=True)
        if outgoing["max_mm"]>1 and first is None:first=i
        if outgoing["max_mm"]-incoming["max_mm"]>maxjump:max_id=i;maxjump=outgoing["max_mm"]-incoming["max_mm"]
    print(json.dumps(dict(phase="localized",first_above_1mm=first,largest_stage_amplification_index=max_id,largest_stage_amplification_mm=maxjump)),flush=True)
    return first,max_id

def main():
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    s=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    A=run_case(a,s,False);B=run_case(a,s,True);stage_report(A,B,a)


def replay(stage):
    f=getattr(c,stage["operation"]);surface=stage["surface"];original=c.SurfaceHash.nearest
    # Actual implementation observed, no duplicate solver. Copies are local,
    # no data export. Pass positions immediately before first query.
    orig_signed=c._signed;events={};starts={};counts={}
    tri_ids={tuple(v):i for i,v in enumerate(np.reshape(stage["args"][0],(-1,3)))} if stage["operation"]=="clear_triangle_interiors" else None
    threshold=float(stage["args"][2] if tri_ids is not None else stage["args"][1])
    def nearest(obj,point,radius):
        frame=sys._getframe(1)
        assert frame.f_code is f.__code__
        loc=frame.f_locals
        ln=frame.f_lineno-f.__code__.co_firstlineno
        iteration=int(loc["_"])
        first=ln,iteration
        if first not in starts:starts[first]=loc["out"].copy()
        tid=tri_ids[tuple(loc["tri"])] if tri_ids is not None else int(loc["i"])
        prefix=first+(tid,)
        sample=counts.get(prefix,0);counts[prefix]=sample+1
        key=prefix+(sample,)
        hit=original(obj,point,radius)
        signed=None if hit is None else float(orig_signed(point,obj,hit[0]))
        effective=signed
        delta=None
        if hit is not None and effective<threshold:
            delta=obj.normals[hit[0]]*(threshold-effective)
        row=np.asarray(loc["tri"] if tri_ids is not None else [loc["i"]]).copy()
        events[key]=dict(point=point.copy(),id=None if hit is None else hit[0],dist=None if hit is None else hit[1],signed=signed,effective=effective,delta=delta,rows=row,current=loc["out"][row].copy())
        return hit
    with patch.object(c.SurfaceHash,"nearest",nearest):
        out=f(stage["input"],*stage["args"],**stage["kwargs"])
    assert q.same(out,stage["output"]),"Tracing changed actual output"
    return out,events,starts

def detailed(A,B):
    first=None;max_jump=0;largest=None
    for i,(x,y) in enumerate(zip(A["trace"],B["trace"])):
        inc=compare(x["input"],y["input"]);out=compare(x["output"],y["output"])
        print(json.dumps(dict(phase="fast_stage",i=i,op=x["operation"],line=x["line"],inc=inc,out=out)),flush=True)
        if first is None and out["max_mm"]>1:first=i
        diff=out["max_mm"]-inc["max_mm"]
        if diff>max_jump:largest=i;max_jump=diff
    print(json.dumps(dict(phase="fast_locality",first=first,largest=largest,max_jump=max_jump)),flush=True)
    assert first is not None
    x=A["trace"][first];y=B["trace"][first]
    _,E,S=replay(x);_,F,T=replay(y)
    common=set(E)&set(F)
    print(json.dumps(dict(phase="exact_stage_replay",keys_old=len(E),keys_new=len(F),keys_common=len(common),stage=first,actual_outputs_exact=True)),flush=True)
    keyorder=[k for k in S if k in T]
    for k in keyorder:
        print(json.dumps(dict(phase="pass_start",key=k,stats=compare(S[k],T[k]))),flush=True)
    switch=[];toggle=[];amplifiers=[];previous_max=0.
    for k in E:
        if k not in F:continue
        a,b=E[k],F[k]
        point=float(np.linalg.norm(a["point"].astype(float)-b["point"].astype(float))*1000)
        row=compare(a["current"],b["current"])["max_mm"]
        # Compare the actual correction vector, even if one active set omits the constraint.
        A0=np.zeros(3) if a["delta"] is None else a["delta"]
        B0=np.zeros(3) if b["delta"] is None else b["delta"]
        jump=float(np.linalg.norm(np.asarray(A0,float)-np.asarray(B0,float))*1000)
        sw=a["id"]!=b["id"];to=(a["delta"] is None)!=(b["delta"] is None)
        if sw:switch.append(k)
        if to:toggle.append(k)
        if (sw or to) and point<=.15:
            amplifiers.append(dict(key=k,feature_switch=sw,active_toggle=to,query_diff_mm=point,
                rows_diff_before_mm=row,correction_diff_mm=jump,
                old_id=a["id"],new_id=b["id"],old_signed_mm=None if a["signed"] is None else a["signed"]*1000,new_signed_mm=None if b["signed"] is None else b["signed"]*1000,
                old_dist_mm=None if a["dist"] is None else a["dist"]*1000,new_dist_mm=None if b["dist"] is None else b["dist"]*1000))
    amplifiers.sort(key=lambda x:x["correction_diff_mm"],reverse=True)
    print(json.dumps(dict(phase="features",changed_nearest=len(switch),active_toggles=len(toggle),subpoint15mm_branch_changes=len(amplifiers),largest_small_query_branches=amplifiers[:12])),flush=True)
    # First >1mm spatial amplification in the trajectory, restricted to
    # events in original order. These do not themselves perturb the solver.
    for k in E:
        if k not in F:continue
        a,b=E[k],F[k]
        row=compare(a["current"],b["current"])["max_mm"]
        if row>1:
            print(json.dumps(dict(phase="first_gt_1mm_query",key=k,current_mm=row,rows=a["rows"].tolist(),
                sample_difference_mm=float(np.linalg.norm(a["point"].astype(float)-b["point"].astype(float))*1000))),flush=True)
            break
    return first,E,F,S,T,amplifiers

def detailed_main():
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    scene=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    A=run_case(a,scene,False);B=run_case(a,scene,True)
    detailed(A,B)


GRID_NEAREST=None

def first_average(E,S):
    key=next(iter(S))
    X=S[key].copy();push=np.zeros_like(X);weight=np.zeros(len(X),np.float32)
    for k,event in E.items():
        if k[:2]!=key:continue
        delta=event["delta"]
        if delta is None:continue
        for v in event["rows"]:
            push[int(v)]+=delta;weight[int(v)]+=1.0
    out=X.copy();use=weight>0
    out[use]+=push[use]/weight[use,None]
    next_key=list(S)[1]
    assert next_key==(key[0],1)
    assert q.same(out,S[next_key]),"averaging reconstruction mismatch"
    return key,X,push,weight,out

def downstream(a,A,first_step=None):
    # Only the already-observed body-only path for this object. No
    # new cloth candidate or runtime change. The sole counterfactual
    # may set the exact first normalized update externally.
    original=c.clear_triangle_interiors;ncall=[0]
    def wrapped(cloth,indices,surface,clearance,passes=4):
        ncall[0]+=1
        if ncall[0]==1 and first_step is not None:
            assert q.same(cloth,A["trace"][2]["input"])
            assert passes==4 and float(clearance)==.008
            return original(first_step,indices,surface,clearance,passes=passes-1)
        return original(cloth,indices,surface,clearance,passes=passes)
    with patch.object(c,"clear_triangle_interiors",wrapped):
        out=c.resolve_garment_collisions(A["body"],A["normals"],A["mask"],[A["target_input"]],A["joints"],A["joint_names"])[0]["posed"].copy()
    return out

def weights_main():
    asset=d.load_gnm_asset()
    assert asset["joint_morphs"]
    scene=m.make_scene("athletic",asset,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    A=run_case(asset,scene,False,True);B=run_case(asset,scene,True,True)
    for key in ("body","normals","mask","material","indices"):assert q.same(A[key],B[key])
    incoming=compare(A["pose_in"],B["pose_in"])["max_mm"]
    assert abs(incoming-.09855270749035941)<1e-8
    assert abs(compare(A["final"],B["final"])["max_mm"]-40.96957668920373)<1e-8
    assert abs(compare(A["trace"][2]["output"],B["trace"][2]["output"])["max_mm"]-38.14646193639435)<1e-8
    x,y=A["trace"][2],B["trace"][2]
    _,E,S=replay(x);_,F,T=replay(y)
    ka,X,P,W,Xnext=first_average(E,S)
    kb,Y,Q,Z,Ynext=first_average(F,T)
    assert ka==kb
    keys=[k for k in E if k[:2]==ka];assert len(keys)==960*7 and len(keys)==len([k for k in F if k[:2]==kb])
    switches=[k for k in keys if E[k]["id"]!=F[k]["id"]]
    toggles=[k for k in keys if (E[k]["delta"] is None)!=(F[k]["delta"] is None)]
    worst=int(np.argmax(np.linalg.norm(Xnext.astype(float)-Ynext.astype(float),axis=1)))
    nodes=np.flatnonzero(W!=Z)
    # Re-query every feature/threshold-switch event and every sample
    # contributing to the worst vertex with the ORIGINAL grid oracle,
    # not the fast KD backend. No raw data published.
    assert GRID_NEAREST is not None
    checks=set(toggles)|set(switches)|{k for k in keys if worst in E[k]["rows"]}
    grid_checks=0
    for k in checks:
        for J,stage in [(E,x),(F,y)]:
            ev=J[k];hit=GRID_NEAREST(stage["surface"],ev["point"],c.SEARCH_RADIUS)
            assert (hit[0] if hit else None)==ev["id"]
            if hit is not None: assert abs(hit[1]-ev["dist"])<1e-10
            grid_checks+=1
    mixed=Y.copy();u=W>0
    mixed[u]+=Q[u]/W[u,None] # denominator-only diagnostic, not a solver
    print(json.dumps(dict(phase="first_average_causal",pass_queries=len(keys),same_nearest_queries=len(keys)-len(switches),changed_active_events=len(toggles),
        changed_weight_rows=nodes.tolist(),max_before=compare(X,Y),max_after=compare(Xnext,Ynext),
        original_grid_checks=grid_checks,exact_original_step_old=True,exact_original_step_new=True,
        frozen_old_denominator_same_new_numerator=compare(Xnext,mixed)),allow_nan=False),flush=True)
    # Arithmetic on the worst affected row, exposing only scalar magnitudes,
    # counts, and material IDs. Absolute body coordinates/normals not exported.
    ev=[k for k in toggles if worst in E[k]["rows"]]
    ds=[]
    for k in ev:
        g,h=E[k],F[k]
        ds.append(dict(tri=k[2],sample=k[3],query_change_mm=float(np.linalg.norm(g["point"].astype(float)-h["point"].astype(float))*1000),
                       same_nearest=g["id"]==h["id"],old_active=g["delta"] is not None,new_active=h["delta"] is not None,
                       old_signed_mm=None if g["signed"] is None else g["signed"]*1000,new_signed_mm=None if h["signed"] is None else h["signed"]*1000))
    print(json.dumps(dict(phase="worst_vertex",vertex=worst,old_count=int(W[worst]),new_count=int(Z[worst]),old_push_numerator_mm=float(np.linalg.norm(P[worst].astype(float))*1000),
          new_push_numerator_mm=float(np.linalg.norm(Q[worst].astype(float))*1000),
          push_numerator_vector_difference_mm=float(np.linalg.norm(P[worst].astype(float)-Q[worst].astype(float))*1000),
          input_difference_mm=float(np.linalg.norm(X[worst].astype(float)-Y[worst].astype(float))*1000),
          output_difference_mm=float(np.linalg.norm(Xnext[worst].astype(float)-Ynext[worst].astype(float))*1000),
          count_only_counterfactual_difference_mm=float(np.linalg.norm(Xnext[worst].astype(float)-mixed[worst].astype(float))*1000),
          contributing_activated_or_deactivated=ds),allow_nan=False),flush=True)
    # The first-pass replacement must be arithmetically identical when
    # supplying the actual update, before using the one diagnostic change.
    assert q.same(downstream(asset,A,Xnext),A["final"])
    assert q.same(downstream(asset,B,Ynext),B["final"])
    counter=downstream(asset,B,mixed)
    tri=A["indices"];skin=A["body"][asset["parts"]["skin"].reshape(-1,3)]
    p=q.pairs(A["final"][tri],skin,.008);z=q.pairs(B["final"][tri],skin,.008);v=q.pairs(counter[tri],skin,.008)
    assert (len(p[2]),len(z[2]),len(z[2]-p[2]))==(80,80,20)
    print(json.dumps(dict(phase="one_step_counterfactual_not_a_fix",same_actual_suffix_exact_old_new=True,
         frozen_original_weight_first_step_only=True,otherwise_actual_solver=True,
         baseline_vs_candidate=compare(A["final"],B["final"]),baseline_vs_denominator_counterfactual=compare(A["final"],counter),
         old_crossings=len(p[2]),candidate_crossings=len(z[2]),candidate_introduced_crossings=len(z[2]-p[2]),counter_crossings=len(v[2]),counter_introduced_crossings=len(v[2]-p[2]),
         old_deficits=len(p[1]),candidate_deficits=len(z[1]),candidate_introduced_deficits=len(z[1]-p[1]),counter_deficits=len(v[1]),counter_introduced_deficits=len(v[1]-p[1]),not_production=True)),flush=True)

def cli():
    global GRID_NEAREST
    p=argparse.ArgumentParser(description="Frame-2 chiton first collision-average instability. Diagnosis only.")
    p.add_argument("--mode",choices=("stages","trace","weights"),default="weights")
    p.add_argument("--accelerated-nearest",action="store_true")
    args=p.parse_args();GRID_NEAREST=c.SurfaceHash.nearest
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    if args.mode=="stages":main()
    elif args.mode=="trace":detailed_main()
    else:weights_main()

if __name__=="__main__":cli()

