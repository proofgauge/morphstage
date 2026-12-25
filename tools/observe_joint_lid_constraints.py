"""Nine fixed key samples, exact prior contacts; certify immutable and closed-shell constraints.
One optional follow-up candidate only if this local family is not already
contradicted by an unchanged finite edge/face. No new geometry in this file.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
BLOB="50bc05b97c79e846804110d5b3b26206c94c71a2"
SHAPE_BLOB="a72dcbc661157e1ac4acee71393b01e0f26059ec"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def setup():
    # Exact pinned source. No evaluation of modified older research programs.
    b=Path(__file__).resolve().parent/"observe_gaze_two_shell.py"
    if blob(b.read_bytes())!=BLOB:raise ValueError("Unexpected two-shell source")
    from observe_gaze_two_shell import setup as prior
    a,c,S,movable,deform=prior()
    sb=a.lid_context.parent/"check_gaze_lid_follow.py"
    if blob(sb.read_bytes())!=SHAPE_BLOB:raise ValueError("Unexpected contact/shape test")
    from check_gaze_lid_follow import TIME_KEYS
    return a,c,S,movable,deform,TIME_KEYS

def newfaces(c,P,Q,P0,side,shell,sens):
    p=c["hitset"](P[side][shell][sens])
    return (p-c["hitset"](Q[side][shell][sens])) | (p-c["hitset"](P0[side][shell][sens]))

def fixed_edge_hits(skin,eye,fixed,threshold):
    # Exactly the old finite strict/sensitive edge-to-triangle predicate;
    # third skin vertex cannot affect this intersection.
    e1,e2=eye[1]-eye[0],eye[2]-eye[0]
    hits=[]
    for i,j in ((0,1),(1,2),(2,0)):
        if not (fixed[i] and fixed[j]):continue
        d=skin[j]-skin[i];q=np.cross(d,e2);det=float(e1@q)
        if abs(det)<=threshold:continue
        off=skin[i]-eye[0];u=float(off@q)/det;k=np.cross(off,e1)
        v=float(k@d)/det;s=float(e2@k)/det;eps=1e-6
        if eps<u and eps<v and u+v<1-eps and eps<s<1-eps:hits.append((i,j))
    return hits

def shell_star(c,g,outer,ctr):
    from observe_gaze_two_shell import topology,winding
    T=g[outer].astype(np.float64);top=topology(outer)
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);length=np.linalg.norm(n,axis=1)
    if np.any(length<=0):raise ValueError("Degenerate outer face")
    d=np.einsum("ij,ij->i",n,T[:,0]-ctr)/length
    wind=float(winding(ctr[None],T)[0])
    # For a closed, consistently outward oriented shell containing the
    # center, positive radial normals imply all transverse ray hits exit,
    # hence no second distinct entry/exit crossing. Exact edge tangencies
    # are not considered numerical opportunities to hide contact.
    star=not (top["non_two_face_edges"] or top["oriented_edge_imbalance"]) and abs(wind-1.)<1e-8 and np.all(d>0)
    return dict(center_winding=wind,minimum_outward_face_plane_mm=float(d.min()*1000),
        outer_closed_radially_star_shaped=bool(star))

def frame(c,S,movable,deform,full,t,P0,C0,*,details=False):
    from observe_gaze_two_shell import radial,BARY,winding
    p,j,R,jh,Rh,target=full[t];g=c["skinning"](j,R);ref=c["skinning"](jh,Rh)
    lid,_=deform(c,g,ref,S)
    assert np.array_equal(lid[~movable],g[~movable]) and np.array_equal(lid[~c["nonocular"]],g[~c["nonocular"]])
    P,clear=c["contacts"](lid);Q,qc=c["contacts"](ref)
    sk=c["sk"];rows=[];allsets={}
    for side,F in enumerate(c["subsets"]):
        ctr=c["fit_center"](g[np.unique(F[0])])
        ctr0=c["fit_center"](ref[np.unique(F[0])])
        star=shell_star(c,lid,F[0],ctr)
        s0=c["ray"](ctr0,ref[F[0]]);s1=c["ray"](ctr,g[F[0]])
        w=np.zeros(len(g));w[S[side]["ids"]]=S[side]["w"]
        for shell,faces in enumerate(F):
            strict=newfaces(c,P,Q,P0,side,shell,0);sensitive=newfaces(c,P,Q,P0,side,shell,1)
            allsets[side,shell,0]=strict;allsets[side,shell,1]=sensitive
            ids=np.array(sorted(sensitive|strict),dtype=int);f=sk[ids]
            st=np.isin(ids,list(strict));weights=w[f];fixed=~movable[f]
            # No candidate gets to move the prior support anchors or
            # source-exterior boundary. Use all prior *positive* weight
            # vertices here, a broader family than the prior 1-site test.
            fixed_faces=ids[np.all(fixed,axis=1)]
            fixed_by_sens=[]
            for sens,hitset in enumerate((strict,sensitive)):
                hit={}
                for si,oi in P[side][shell][sens]:
                    if si not in hitset:continue
                    q=sk[si];b=~movable[q]
                    for i,k in fixed_edge_hits(lid[q].astype(np.float64),lid[faces[oi]].astype(np.float64),b,1e-12 if sens==0 else 1e-15):
                        hit.setdefault(si,set()).add(tuple(sorted((int(q[i]),int(q[k])))))
                fixed_by_sens.append({str(k):sorted(v) for k,v in sorted(hit.items())})
            # Closed shell sign is an actual volume indicator, open inner
            # first-hit sign is not. Only exterior sign is topological.
            mixed=[];before_mixed=[];ref_witness=[];point_delta=None;old_outer_signed=None
            if len(ids):
                rr0=radial(s0,ctr0,ref[f]);rr1=radial(s1,ctr,lid[f])
                old_outer_signed=[float(rr0.min()*1000),float(rr0.max()*1000)]
                if shell==0:
                    wz=np.abs(winding(lid[f].reshape(-1,3),lid[F[0]])).reshape(-1,3)
                    # Strong sign evidence separated from the shell by
                    # >1um, ours only for certification, not contact gate.
                    ss=(rr1<-.000001);pp=(rr1>.000001)
                    sign_agrees=bool(np.all((wz[ss]>.5)) and np.all((wz[pp]<.5)))
                    mm=ss.any(1)&pp.any(1)
                    if sign_agrees and star["outer_closed_radially_star_shaped"]:
                        mixed=ids[mm].tolist()
                    before_mixed=ids[(rr0<-.000001).any(1)&(rr0>.000001).any(1)].tolist()
                    # Explicit actual reference presence in each fixed
                    # original face set, never infer missing geometry by name.
                    for si in mixed:
                        ref_witness.append([int(si),bool(si in c["hitset"](Q[side][shell][0])),bool(si in c["hitset"](P0[side][shell][0]))])
                else:
                    old_ray=c["ray"](ctr0,ref[faces]);cur_ray=c["ray"](ctr,g[faces])
                    p0=np.einsum("ij,fjk->fik",BARY,ref[f].astype(np.float64))
                    p1=np.einsum("ij,fjk->fik",BARY,lid[f].astype(np.float64))
                    d=radial(cur_ray,ctr,p1)-radial(old_ray,ctr0,p0)
                    point_delta=[float(d.min()*1000),float(d.max()*1000)]
            q=dict(side=side,shell=shell,strict=len(strict),sensitive=len(sensitive),
                 union=len(ids),full_weight=int((weights==1).all(1).sum()),partial=int(((weights>0).any(1)&~(weights==1).all(1)).sum()),
                 fully_fixed=fixed_faces.tolist(),fixed_edge_witnesses_strict_and_sensitive=fixed_by_sens,
                 mixed_closed_outer_sign_faces=mixed,reference_mixed_closed_face_candidates=before_mixed,
                 mixed_face_reference_strict_presence=ref_witness,old_outer_corner_range_mm=old_outer_signed,
                 inner_radial_firsthit_delta_range_mm=point_delta,**star)
            rows.append(q)
            if details:print("JOINT_LID_SHELL",t,json.dumps(q,sort_keys=True),flush=True)
    r=dict(t=t,strict_sum=sum(x["strict"] for x in rows),sensitive_sum=sum(x["sensitive"] for x in rows),
        residual_face_shell_union=sum(x["union"] for x in rows),full_weight=sum(x["full_weight"] for x in rows),
        partial=sum(x["partial"] for x in rows),fully_fixed=sum(len(x["fully_fixed"]) for x in rows),
        immutable_strict_edges=sum(len(x["fixed_edge_witnesses_strict_and_sensitive"][0]) for x in rows),
        immutable_sensitive_edges=sum(len(x["fixed_edge_witnesses_strict_and_sensitive"][1]) for x in rows),
        closed_mixed_sign_faces=sum(len(x["mixed_closed_outer_sign_faces"]) for x in rows),
        worst_inner_radial_decrease_mm=min([0.]+[x["inner_radial_firsthit_delta_range_mm"][0] for x in rows if x["inner_radial_firsthit_delta_range_mm"] is not None]))
    D=dict(key=t,p=p,j=j,R=R,jh=jh,Rh=Rh,target=target,original=g,ref=ref,passive=lid,P=P,Q=Q,P0=P0,
        clear=clear,refclear=qc,initialclear=C0,sets=allsets,rows=rows)
    return r,D

def main():
    at=time.perf_counter();args,c,S,movable,deform,keys=setup()
    full=c["full"];i0=min(full);_,j,R,_,_,_=full[i0];P0,C0=c["contacts"](c["skinning"](j,R))
    selected=[min(full,key=lambda t:abs(t-x)) for x in keys]
    assert len(set(selected))==len(keys) and max(abs(x-y) for x,y in zip(keys,selected))<1e-9
    out=[];worst=None;worstD=None
    for t in selected:
        r,D=frame(c,S,movable,deform,full,t,P0,C0,details=True)
        out.append(r)
        print("JOINT_LID_KEY",json.dumps(r,sort_keys=True),flush=True)
        score=lambda x:(x["residual_face_shell_union"],x["strict_sum"],-x["worst_inner_radial_decrease_mm"],-x["t"])
        if worst is None or score(r)>score(worst):worst=r;worstD=D
    print("JOINT_LID_WORST",json.dumps(dict(worst=worst,rank="sum distinct skin face / eye / optical shell strict+sensitive union over both prior references, then strict sum, then largest inner first-hit loss, then earliest key",
        total_samples=len(out),any_finite_immutable=sum(bool(x["fully_fixed"] or x["immutable_strict_edges"] or x["immutable_sensitive_edges"]) for x in out),
        any_outer_mixed=sum(bool(x["closed_mixed_sign_faces"]) for x in out),
        no_geometry_candidate_in_this_observer=True,full_motion_acceptance=False,elapsed_s=time.perf_counter()-at),sort_keys=True),flush=True)
    return args,c,S,movable,deform,worst,worstD
if __name__=="__main__":main()
