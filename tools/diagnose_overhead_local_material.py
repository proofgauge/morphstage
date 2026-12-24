"""Measured local material relaxation on unchanged 135-deg C/B/D right sleeve.

Static geometric experiment only. Freeze exact body, pose, source pattern,
cuff, five existing material paths and non-sleeve rows. No constitutive
parameters, new clothes, production change or absolute contact guarantee.
"""
from pathlib import Path
import argparse, json, sys, hashlib
from copy import deepcopy
from unittest.mock import patch
from itertools import product
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_actual_overhead_reach as H
from diagnose_business_sleeve import (source_edges, shortest_track, arm_chain, arm_progress, skin_group, track_mm, widths_mm,SECTION_TARGETS,SECTION_HALF_WIDTH,ROOT_LIMIT,CUFF_LIMIT)
from lib import character,plant,collide
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm
from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals

BODY=.008
LAYER=.006
EPS=1e-5
# Predeclared geometric experiment, NOT calibrated material constants.
SCOPE=.32
ITER=24

def _point_segment2(p,a,b):
    v=b-a
    vv=np.einsum("...i,...i->...",v,v)
    u=np.clip(np.einsum("...i,...i->...",p-a,v)/np.maximum(vv,1e-30),0.,1.)
    diff=p-(a+u[...,None]*v)
    return np.einsum("...i,...i->...",diff,diff)


def _point_triangle2(p,tri):
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    ab,ac,ap=b-a,c-a,p-a
    dot=lambda u,v:np.einsum("...i,...i->...",u,v)
    aa,bb,cc=dot(ab,ab),dot(ab,ac),dot(ac,ac)
    n=np.cross(ab,ac); n2=dot(n,n)
    u=(cc*dot(ap,ab)-bb*dot(ap,ac))/np.maximum(n2,1e-30)
    v=(aa*dot(ap,ac)-bb*dot(ap,ab))/np.maximum(n2,1e-30)
    d=np.where((n2>1e-26)&(u>=0)&(v>=0)&(u+v<=1),dot(ap,n)**2/np.maximum(n2,1e-30),np.inf)
    return np.minimum.reduce([d,_point_segment2(p,a,b),_point_segment2(p,b,c),_point_segment2(p,c,a)])


def _segments2(a,b,c,d):
    dot=lambda u,v:np.einsum("...i,...i->...",u,v)
    s,t,w=b-a,d-c,a-c
    A,B,C,D,E=dot(s,s),dot(s,t),dot(t,t),dot(s,w),dot(t,w)
    det=dot(np.cross(s,t),np.cross(s,t))
    u=(B*E-C*D)/np.maximum(det,1e-30)
    v=(A*E-B*D)/np.maximum(det,1e-30)
    delta=w+u[...,None]*s-v[...,None]*t
    inside=(det>1e-26)&(u>=0)&(u<=1)&(v>=0)&(v<=1)
    return np.minimum.reduce([np.where(inside,dot(delta,delta),np.inf),
        _point_segment2(a,c,d),_point_segment2(b,c,d),_point_segment2(c,a,b),_point_segment2(d,a,b)])



def segment_hit(a,b,Q):
    a,b=np.broadcast_to(a,Q[:,0].shape),np.broadcast_to(b,Q[:,0].shape)
    e1,e2=Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]
    d=b-a
    dot=lambda x,y:np.einsum("ij,ij->i",x,y)
    cp=np.cross(d,e2);det=dot(e1,cp);ok=abs(det)>1e-12
    inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
    off=a-Q[:,0];u=dot(off,cp)*inv;q=np.cross(off,e1)
    v=dot(q,d)*inv;t=dot(e2,q)*inv
    eps=1e-6
    return ok&(u>eps)&(v>eps)&(u+v<1-eps)&(t>eps)&(t<1-eps)

def pairs(P,T,Q,U,affected,clear,same=False):
    """Finite triangles vs all possible overlapping expanded AABBs.
    Both VF and all 9 EE distances; strict interior crossings in both
    directions. Same mesh excludes shared topology. No continuous-time,
    coplanar/containment or inside-volume guarantee.
    """
    A=np.asarray(P,float)[T];B=np.asarray(Q,float)[U]
    low,high=B.min(1),B.max(1);cell=.025
    grid={}
    def cells(lo,hi):
        return product(*(range(int(x),int(y)+1) for x,y in zip(np.floor(lo/cell),np.floor(hi/cell))))
    for j in range(len(B)):
        for k in cells(low[j],high[j]):grid.setdefault(k,[]).append(j)
    hit,short=set(),set();mn=np.inf;n=0
    for i in np.flatnonzero(affected):
        a=A[i];lo=a.min(0)-clear-1e-9;hi=a.max(0)+clear+1e-9
        I=np.array(sorted({j for k in cells(lo,hi) for j in grid.get(k,[])}),dtype=np.int64)
        if not len(I):continue
        I=I[((low[I]<=hi)&(high[I]>=lo)).all(1)]
        if same:
            I=I[~(U[I,:,None]==T[i][None,None,:]).any((1,2))]
            I=I[(I>i)|(~affected[I])] 
        if not len(I):continue
        q=B[I];p=np.broadcast_to(a,q.shape);n+=len(q)
        hits=np.zeros(len(q),bool)
        for x,y in ((0,1),(1,2),(2,0)):
            hits|=segment_hit(p[:,x],p[:,y],q)|segment_hit(q[:,x],q[:,y],p)
        if clear:
            vals=[_point_triangle2(x[:,k],y) for x,y in ((p,q),(q,p)) for k in range(3)]
            vals += [_segments2(p[:,i],p[:,(i+1)%3],q[:,j],q[:,(j+1)%3]) for i in range(3) for j in range(3)]
            d=np.sqrt(np.maximum(0,np.minimum.reduce(vals)));d[hits]=0.
            mn=min(mn,float(d.min()));deficit=d<clear-EPS
        else:
            deficit=hits
        name=lambda j:tuple(sorted((int(i),int(j)))) if same else (int(i),int(j))
        hit.update(name(j) for j in I[hits]);short.update(name(j) for j in I[deficit])
    return dict(hits=hit,short=short,min_mm=float(mn*1000) if np.isfinite(mn) else None,broadphase_pairs=n)

def contact_compare(A,B):
    return dict(old_crossings=len(A["hits"]),new_crossings=len(B["hits"]),introduced_crossings=len(B["hits"]-A["hits"]),
                old_deficit_pairs=len(A["short"]),new_deficit_pairs=len(B["short"]),introduced_deficit_pairs=len(B["short"]-A["short"]),
                old_min_mm=A["min_mm"],new_min_mm=B["min_mm"],old_broadphase_pairs=A["broadphase_pairs"],new_broadphase_pairs=B["broadphase_pairs"])

def top(ev):
    t=next(l for l in ev["layers"] if l["name"]=="top")
    return {**t,"rest":t["positions"],"final":t["posed"],"positions_by_id":{int(v):i for i,v in enumerate(t["sources"])}}

def material_selection(source,t):
    ids=t["sources"];mapping=t["positions_by_id"];names=source["manifest"]["jointNames"]
    aw,hw,_=skin_group(source,"right")
    eligible=ids[(aw[ids]>=.5)&(hw[ids]<.5)]
    chain=arm_chain(source["joint_bind"],names,"right")
    progress=arm_progress(source["positions"][eligible],chain)
    es=set(eligible.tolist());edges=sorted((i,j) for i,j in source_edges(t) if i in es and j in es)
    roots=eligible[progress<=ROOT_LIMIT];cuffs=eligible[(progress>=CUFF_LIMIT)&(progress<=1)]
    paths={"shortest":shortest_track(edges,t,roots,cuffs)}
    arms=source["positions"][eligible].astype(float);v=np.diff(chain,axis=0);lens=np.linalg.norm(v,axis=1);uv=v/lens[:,None];pp=[];dd=[]
    for i in (0,1):
        u=np.clip((arms-chain[i])@uv[i],0,lens[i]);near=chain[i]+u[:,None]*uv[i]
        pp.append(arms-near);dd.append(np.sum((arms-near)**2,axis=1))
    seg=np.where(dd[0]<=dd[1],0,1);radial=np.where(seg[:,None]==0,pp[0],pp[1]);tangent=uv[seg]
    z=np.array([0.,0.,1.]);front=z-(tangent@z)[:,None]*tangent;front/=np.maximum(np.linalg.norm(front,axis=1,keepdims=True),1e-9)
    angle=np.arctan2(np.einsum("ij,ij->i",radial,np.cross(tangent,front)),np.einsum("ij,ij->i",radial,front))
    for k,phase in enumerate((0,np.pi/2,np.pi,3*np.pi/2)):
        ok=np.abs((angle-phase+np.pi)%(2*np.pi)-np.pi)<=np.deg2rad(65)
        rr=eligible[ok&(progress<=ROOT_LIMIT)];cc=eligible[ok&(progress>=CUFF_LIMIT)&(progress<=1)]
        pool=set(eligible[ok].tolist())
        path=shortest_track([edge for edge in edges if edge[0] in pool and edge[1] in pool],t,rr,cc)
        if path:paths[str(k)]=path
    assert len(paths)==5 and all(paths.values())
    tracks={k:np.array([mapping[i] for i in vv],int) for k,vv in paths.items()}
    es=np.array([mapping[i] for i in eligible]);E=np.asarray([[mapping[i],mapping[j]] for i,j in edges],int)
    pinned=np.unique(np.concatenate(list(tracks.values())))
    # One proximal sleeve region, no outside/cuff/other garment movement.
    free=np.zeros(len(ids),bool);free[es[progress<=SCOPE]]=True;free[pinned]=False
    return es,progress,tracks,E,free

def edges(T):
    return np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0)
def lengths(X,E):return np.linalg.norm(X[E[:,1]].astype(float)-X[E[:,0]].astype(float),axis=1)
def normals(X,T):return np.cross(X[T[:,1]].astype(float)-X[T[:,0]].astype(float),X[T[:,2]].astype(float)-X[T[:,0]].astype(float))
def ratios(X,R,E):
    l=lengths(X,E);rest=lengths(R,E)
    assert (l>0).all() and (rest>0).all()
    q=l/rest
    return dict(p95_ratio=float(np.quantile(q,.95)),max_ratio=float(q.max()),min_ratio=float(q.min()),p95_abs_log=float(np.quantile(abs(np.log(q)),.95)),max_abs_log=float(abs(np.log(q)).max()),max_absolute_edge_error_mm=float(abs(l-rest).max()*1000),rms_absolute_edge_error_mm=float(np.sqrt(np.mean((l-rest)**2))*1000))
def area_ratios(X,R,T):
    q=np.linalg.norm(normals(X,T),axis=1)/np.linalg.norm(normals(R,T),axis=1)
    assert (q>0).all()
    return dict(p95_abs_log=float(np.quantile(abs(np.log(q)),.95)),max_abs_log=float(abs(np.log(q)).max()))

def candidate(X,R,E,free,body,body_normal,source_ids,surface):
    """Equal endpoint geometric edge projection with fixed Jacobi divisor.
    Locked material paths remain exact; collisions use original source and
    nearest-vertex gates (not finite-triangle proof). 24 predeclared sweeps,
    no claimed material stiffness/real fabric/wind/temporal response.
    """
    x=X.astype(float).copy();r=lengths(R,E)
    assert np.all(r>0)
    weight=free.astype(float)
    edges_ok=(weight[E].sum(1)>0)
    E=E[edges_ok];r=r[edges_ok]
    a,b=E[:,0],E[:,1]
    denom=weight[a]+weight[b]
    divisor=np.bincount(np.concatenate((a,b)),minlength=len(X))
    f=np.flatnonzero(free)
    for _ in range(ITER):
        delta=x[b]-x[a];d=np.linalg.norm(delta,axis=1)
        assert (d>1e-12).all()
        corr=delta*((d-r)/d/denom)[:,None]
        u=np.zeros_like(x);np.add.at(u,a,corr*weight[a,None]);np.add.at(u,b,-corr*weight[b,None])
        x[f]+=u[f]/divisor[f,None]
        # Ordinary old projections, source after nearest. No shrinking
        # body, relaxing margin or assigning nearest IDs to new geometry.
        after=collide.project_outside(x[f].astype(np.float32),surface,BODY,iterations=1)
        after=collide.project_against_sources(after,body,body_normal,source_ids[f],BODY)
        x[f]=after
    out=X.copy();out[f]=x[f].astype(np.float32)
    assert np.array_equal(out[~free],X[~free])
    return out

def evaluate(source,D,ep,scene,state,raised,sleeve=1.):
    actor,_,_=H.actor_endpoints(source,ep,state)
    view={**D,"joint_bind":H.actor_arm_binds(source,actor)["B-shoulder"]}
    sc=deepcopy(scene)
    sc["character"].update(morphs=state,outfit="sport_set",wardrobe={"sleeve_length":sleeve},hair="none",beard="none")
    sc["animation"]["clip"]="reach"
    sc["wind"]={"direction_deg":40,"strength":0,"gust":0,"turbulence":0}
    sc["weather"]={"rain_intensity":0,"wetness":0}
    original=character.build_wardrobe;original_skin=character.skin_layer;captured={}
    def skin(layer,*args):
        x=original_skin(layer,*args)
        if layer["name"]=="top":captured["top_skinned"]=x.copy()
        return x
    def run(view,pose):return H.overhead_pose(source,view,pose) if raised else H.fixed_actor_pose(source,view,pose)
    def pattern(view,rest,wardrobe):return original(source,rest,wardrobe)
    with patch.object(character,"_ASSET",view),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}),patch.object(character,"solve_pose",run),patch.object(character,"build_wardrobe",pattern),patch.object(character,"skin_layer",skin):
        ev=character.evaluate_character(sc,H.T)
    return {**ev,"_diagnostic_top_skinned":captured["top_skinned"]}

def assert_gate(ev):
    out={}
    for k,fun in (("body",_assert_outside_body),("layer",_assert_layers)):
        try:fun(ev);out[k]="PASS"
        except AssertionError as e:out[k]="FAIL "+str(e)
    return out

def inspect(source,D,ep,scene,state,label):
    n=evaluate(source,D,ep,scene,state,False);u=evaluate(source,D,ep,scene,state,True)
    lo,hi=top(n),top(u)
    for k in ("sources","indices","positions","skin_index","skin_weight"):
        assert np.array_equal(lo[k],hi[k])
    selection,progress,tracks,Er,free=material_selection(source,hi)
    T=hi["indices"].reshape(-1,3).astype(int);E=edges(T);X=hi["posed"];R=hi["positions"]
    assert len(free)==len(R) and free.any()
    af=free[T].any(1);ae=free[E].any(1)
    cn=_collision_normals(u);surface=collide.body_surface(u["body"],cn,u["asset"]["masks"]["skin"])
    Z=candidate(X,R,E,free,u["body"],cn,hi["sources"],surface)
    ev={**u,"layers":[{**x,"posed":Z} if x["name"]=="top" else x for x in u["layers"]]}
    assert all(ev[k] is u[k] for k in ("body","joints","rotations","rest"))
    assert all(a is b for a,b in zip(u["layers"],ev["layers"]) if a["name"]!="top")
    assert np.array_equal(X[~free],Z[~free])
    results={"profile":label,"top_rows":len(R),"scope_rows":int(free.sum()),"affected_faces":int(af.sum()),"affected_edges":int(ae.sum()),
             "source_region_limit":SCOPE,"pinned_tracks":len(tracks),"material_hash":hashlib.sha256(R.astype("<f4").tobytes()).hexdigest(),"unchanged_exterior":True,
             "max_displacement_mm":float(np.linalg.norm(Z.astype(float)-X.astype(float),axis=1).max()*1000),
             "old_stage_arm_edge":{k:ratios(points,R,Er) for k,points in (("lower",lo["posed"]),("skinned",u["_diagnostic_top_skinned"]),("raised",X),("candidate",Z))},
             "affected_edge_old":ratios(X,R,E[ae]),"affected_edge_candidate":ratios(Z,R,E[ae]),
             "affected_area_old":area_ratios(X,R,T[af]),"affected_area_candidate":area_ratios(Z,R,T[af]),
             "affected_reversed_from_old":int((np.einsum("ij,ij->i",normals(X,T[af]),normals(Z,T[af]))<=0).sum()),
             "old_legacy":assert_gate(u),"candidate_legacy":assert_gate(ev),
             "candidate_source_min_mm":float(collide.source_gaps(Z,u["body"],cn,hi["sources"]).min()*1000),
             "track_mm":{k:[track_mm(x[ii]) for x in (R,lo["posed"],X,Z)] for k,ii in tracks.items()}}
    names=source["manifest"]["jointNames"]
    results["width_mm"]={}
    for k,points,pose in (("lower",lo["posed"],n),("raised",X,u),("candidate",Z,u)):
        chain=arm_chain(pose["joints"],names,"right")
        results["width_mm"][k]={str(f):widths_mm(points[selection[np.abs(progress-f)<=SECTION_HALF_WIDTH]],chain,f) for f in SECTION_TARGETS}
    print(json.dumps({"phase":"material","results":results},allow_nan=False),flush=True)
    B=u["body"];skin=source["parts"]["skin"].reshape(-1,3).astype(int)
    results["body8_finite"]=contact_compare(pairs(X,T,B,skin,af,BODY),pairs(Z,T,B,skin,af,BODY))
    results["self_finite"]=contact_compare(pairs(X,T,X,T,af,0.,True),pairs(Z,T,Z,T,af,0.,True))
    results["other_layer6_finite"]={}
    for l in u["layers"]:
        if l["name"]=="top":continue
        L=l["indices"].reshape(-1,3).astype(int);Y=l["posed"]
        results["other_layer6_finite"][l["name"]]=contact_compare(pairs(X,T,Y,L,af,LAYER),pairs(Z,T,Y,L,af,LAYER))
    results["all_material_tracks_byte_exact"]=all(np.array_equal(X[ii],Z[ii]) for ii in tracks.values())
    results["decision"]="HOLD"
    print(json.dumps({"phase":"finite_result","results":results},allow_nan=False),flush=True)

def controls():
    X=np.array([[0,0,.02],[.03,0,.02],[0,.03,.02]],np.float32)
    Y=np.array([[-.01,-.01,0],[.05,-.01,0],[-.01,.05,0]],np.float32);T=np.array([[0,1,2]])
    a=pairs(X,T,Y,T,np.array([True]),BODY)
    cross=X.copy();cross[0]=[.004,.004,-.02];cross[1]=[.004,.004,.02];cross[2]=[.03,.01,.02]
    b=pairs(cross,T,Y,T,np.array([True]),BODY)
    assert len(a["hits"])==len(a["short"])==0 and len(b["hits"])==len(b["short"])==1
    print(json.dumps({"phase":"controls","separated_positive":True,"interior_cross_negative":True}),flush=True)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--weights",type=Path,required=True);a.add_argument("--asset-dir",type=Path,required=True);a.add_argument("--profile",choices=("athletic","neutral","tall","heavy","all"),default="athletic")
    args=a.parse_args();controls()
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=H.prepare_poisson_candidate(model,old)
    D,_,meta=H.prepare_raise_arm_candidate(model,source)
    print(json.dumps({"phase":"source","D_sha256":meta["sha256_le_f32"]}),flush=True)
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    for p,state in profiles.items():
        if args.profile in (p,"all"):inspect(source,D,ep,scene,state,p)

if __name__=="__main__":main()
