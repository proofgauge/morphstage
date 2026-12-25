"""One non-production passive lid-follow candidate on pinned prior gaze.
Exact old finite contact/radial/aperture/target checks, plus skin self-contact
and shape. Staged key rejection cannot be called a 129-phase pass.
"""
from __future__ import annotations
import json,time
from unittest.mock import patch
import numpy as np
from gaze_lid_fixture_context import arguments,load_fixture
from diagnose_gaze_lid_follow import support,deform

TIME_KEYS=(0.,.1,.12,.141,.147,.1471,.2,.52,.65)
VIS_KEYS=(0.,.12,.1471,.2,.52,.65)

def radial_summary(cc,refs):
    worst=0;deep=0
    for v,old in zip(cc,refs):
        delta=v-old;worst=min(worst,float(delta.min()))
        deep=max(deep,int(np.sum((v<-.0002)&(delta<-.0002))))
    return worst*1000,deep

def summarize(c,P,Q,P0,clear,ref_clear,initial_clear):
    m=c["tally"](P,Q)+c["tally"](P,P0)
    ra=[radial_summary(clear,ref_clear),radial_summary(clear,initial_clear)]
    return dict(new_ext=max(x["new_exterior_faces"] for x in m),
       new_ext_non_socket=max(x["new_outer_without_socket"] for x in m),
       new_iris=max(x.get("new_iris_exterior_faces",0) for x in m),
       new_pupil=max(x.get("new_pupil_exterior_faces",0) for x in m),
       deepest_new=max(x[1] for x in ra),worst_radial_delta_mm=min(x[0] for x in ra),
       metrics=m)

def selfpairs(c,g,affected):
    sk=c["sk"];p=c["xyz"][sk,0].mean(1);result=[set(),set()]
    for sign in (1,-1):
        # All active skin faces, even cross-midline ones, are tested against
        # ALL skin; orientation is a work partition, not candidate exclusion.
        ids=np.flatnonzero(affected&(p>=0 if sign==1 else p<0))
        if not len(ids):continue
        for i,pairs in enumerate(c["exact_pairs"](g,sk,sk[ids])):
            for a,b in pairs:
                b=int(ids[b])
                if a==b or np.any(sk[a,:,None]==sk[b,None,:]):continue
                result[i].add((min(a,b),max(a,b)))
    return result

def shape(c,g,new,movable):
    sk=c["sk"];f=sk[movable[sk].any(1)]
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=0),axis=1),axis=0)
    gg=g.astype(np.float64);ng=new.astype(np.float64)
    length0=np.linalg.norm(gg[e[:,0]]-gg[e[:,1]],axis=1);length1=np.linalg.norm(ng[e[:,0]]-ng[e[:,1]],axis=1)
    a=np.cross(gg[f[:,1]]-gg[f[:,0]],gg[f[:,2]]-gg[f[:,0]]);b=np.cross(ng[f[:,1]]-ng[f[:,0]],ng[f[:,2]]-ng[f[:,0]])
    area0=np.linalg.norm(a,axis=1);area1=np.linalg.norm(b,axis=1)
    if np.any(length0<=0) or np.any(area0<=0):raise ValueError("Original source degeneracy in affected region; HOLD")
    er=length1/length0;ar=area1/area0;flips=int(np.sum(np.sum(a*b,axis=1)<=0))
    # Historical fixed blink shell broad bounds, plus stricter ours for the
    # small horizontal gaze motion. Nothing is tuned based on output.
    old=int(np.sum((er<.25)|(er>2)))+int(np.sum((ar<.15)|(ar>3)))
    small=int(np.sum((er<.8)|(er>1.25)))+int(np.sum((ar<.7)|(ar>1.4)))
    return dict(edges=len(e),triangles=len(f),edge_range=[float(er.min()),float(er.max())],
       area_range=[float(ar.min()),float(ar.max())],edge_delta_p95=float(np.quantile(np.abs(er-1),.95)),
       area_delta_p95=float(np.quantile(np.abs(ar-1),.95)),flips=flips,old_shape_violations=old,small_motion_violations=small)

def main():
    p=arguments();p.add_argument("--all-samples",action="store_true")
    args=p.parse_args();st=time.perf_counter();c=load_fixture(args)
    S,movable,regions=support(c)
    print("LID_CANDIDATE_SUPPORT",json.dumps(regions,sort_keys=True),flush=True)
    full=c["full"];skim=c["skinning"];contacts=c["contacts"];vis=c["vis"];a=c["a"];sk=c["sk"]
    selected=sorted(full) if args.all_samples else [min(full,key=lambda t:abs(t-x)) for x in TIME_KEYS]
    assert len(selected)==(len(full) if args.all_samples else len(TIME_KEYS))
    i0=min(full);p,j,R,jh,Rh,target=full[i0];g0=skim(j,R);P0,C0=contacts(g0)
    affected=movable[sk].any(1)
    results=[];positions=[];ts=[];strict_frames=0;rad_fail=0;shape_fail=0;self_fail=0;pass_count=0
    full_runtime=0;vis_count=0
    for t in selected:
        p,j,R,jh,Rh,target=full[t];g=skim(j,R);ref=skim(jh,Rh)
        assert np.array_equal(g[c["nonocular"]],ref[c["nonocular"]])
        new,detail=deform(c,g,ref,S)
        assert np.array_equal(new[~movable],g[~movable]) and np.array_equal(new[~c["nonocular"]],g[~c["nonocular"]])
        # Actual same pose world target and ocular geometry, including
        # iris/pupil/cornea; no hidden eye move or gaze target shift.
        C,cc=contacts(new);O,oc=contacts(g);Q,qc=contacts(ref)
        old=summarize(c,O,Q,P0,oc,qc,C0);trial=summarize(c,C,Q,P0,cc,qc,C0)
        # Same historical skin nonadjacent segment/triangle strict & sensitive.
        old_self=selfpairs(c,g,affected);new_self=selfpairs(c,new,affected)
        selfnew=[len(x-y) for x,y in zip(new_self,old_self)]
        metrics=shape(c,g,new,movable)
        ap=True;pupmin=1.;irmin=1.;sclera=None
        if any(abs(t-x)<1e-9 for x in VIS_KEYS):
            character=c["character"];plant=c["plant"];s=c["s"];a0=c["a0"]
            with patch.object(character,"get_asset",lambda:a0),patch.object(character,"evaluate_animation",lambda *aa,**kk:c["clone_pose"](p)),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
                e=character.evaluate_character(s,t)
            assert np.array_equal(e["body"],g) and np.array_equal(e["joints"],j);full_runtime+=1
            for yaw in (0.,-15.,15.):
                v=vis["projected_aperture"](a,new,yaw,new);pp=c["pupil_visibility"](new,yaw);vis_count+=1
                irmin=min(irmin,v["left_fraction"],v["right_fraction"]);pupmin=min(pupmin,*pp)
                sclera=v["sclera"] if sclera is None else min(sclera,v["sclera"])
                ap=ap and min(v["left_fraction"],v["right_fraction"])>.45 and v["sclera"]>100 and min(pp)>.5
        bad_contact=bool(trial["new_ext"] or trial["deepest_new"])
        bad_shape=bool(metrics["flips"] or metrics["old_shape_violations"] or metrics["small_motion_violations"])
        bad_self=bool(any(selfnew))
        strict_frames+=bool(bad_contact);rad_fail+=bool(trial["deepest_new"])
        shape_fail+=bad_shape;self_fail+=bad_self
        passed=not (bad_contact or bad_shape or bad_self or not ap)
        pass_count+=passed;ts.append(t);positions.append((new[movable].astype(np.float64)-g[movable].astype(np.float64)))
        simple=lambda x:{k:v for k,v in x.items() if k!="metrics"}
        result=dict(t=t,original=simple(old),candidate=simple(trial),deform=detail,shape=metrics,
          original_self=[len(x) for x in old_self],candidate_self=[len(x) for x in new_self],
          new_self_pairs_strict_sensitive=selfnew,old_aperture_gate=ap,min_iris_fraction=irmin,min_pupil_fraction=pupmin,min_sclera=sclera,passed=passed)
        results.append(result)
        print("LID_CANDIDATE_FRAME",json.dumps(result,sort_keys=True),flush=True)
    pp=np.array(positions);d=np.diff(np.array(ts));v=np.linalg.norm(np.diff(pp,axis=0),axis=2)/d[:,None]
    report=dict(sample_count=len(selected),all_prior_mesh_samples=len(full),actual_runtime_readbacks=full_runtime,
        aperture_cases=vis_count,contact_fail_samples=strict_frames,radial_fail_samples=rad_fail,
        shape_fail_samples=shape_fail,self_contact_fail_samples=self_fail,pass_count=int(pass_count),
        max_new_ext_before=max(x["original"]["new_ext"] for x in results),max_new_ext_after=max(x["candidate"]["new_ext"] for x in results),
        max_new_iris_before=max(x["original"]["new_iris"] for x in results),max_new_iris_after=max(x["candidate"]["new_iris"] for x in results),
        max_deep_before=max(x["original"]["deepest_new"] for x in results),max_deep_after=max(x["candidate"]["deepest_new"] for x in results),
        worst_radial_delta_before_mm=min(x["original"]["worst_radial_delta_mm"] for x in results),
        worst_radial_delta_after_mm=min(x["candidate"]["worst_radial_delta_mm"] for x in results),
        max_new_skin_self_strict=max(x["new_self_pairs_strict_sensitive"][0] for x in results),
        max_new_skin_self_sensitive=max(x["new_self_pairs_strict_sensitive"][1] for x in results),
        max_source_displacement_mm=max(d["actual_abs_max_mm"] for x in results for d in x["deform"]),
        max_full_weight_standoff_error_mm=max(d["full_weight_standoff_error_mm"] for x in results for d in x["deform"]),
        max_sampled_delta_velocity_mm_s=float(v.max()*1000),outside_source_and_all_eye_bytes_exact=True,
        acceptance=(len(selected)==len(full) and pass_count==len(full)),elapsed_s=time.perf_counter()-st)
    print("LID_CANDIDATE_DONE",json.dumps(report,sort_keys=True),flush=True)
if __name__=="__main__":main()
