"""Independent hardening controls for the opt-in fast static diagnostic.

Only synthetic coordinates; no asset or solver import. Run explicitly:
    python tools/diagnose_finite_triangle_fast_hardening.py
    python tools/diagnose_finite_triangle_fast_hardening.py --stress
"""
from __future__ import annotations

import argparse
import json
import warnings
import numpy as np

import diagnose_finite_triangle_contact as F
import diagnose_finite_triangle_fast as Q


T = np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.]])
V = np.array([[.02,.02,-.03],[.02,.04,.03],[.04,.02,.03]])
IDS = np.array([[0,1,2]],dtype=np.int64)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def reject(callback, error=ValueError):
    with warnings.catch_warnings(record=True) as seen, np.errstate(over="raise",invalid="raise",divide="raise"):
        warnings.simplefilter("always")
        try:
            callback()
        except error:
            pass
        else:
            raise AssertionError("invalid input/evidence accepted")
        require(not seen, "invalid input produced a warning before rejection")


def input_controls():
    count=0
    bad_margins=(-5e-6,-1e-12,-.1,np.inf,np.nan,10**400,
                 True,".008",np.array(.008),np.complex128(.008+1j),np.ma.masked)
    for bad in bad_margins:
        for operation in (lambda:Q.audit(T,IDS,V,IDS,bad),
                          lambda:Q.batched(T[None],V[None],bad,np.array([0])),
                          lambda:Q.sweep(T[None],V[None],bad)):
            reject(operation);count+=1
    for bad in (np.array([.5]),np.array([-.5]),np.array([True]),np.array([np.nan]),
                np.array([4]),np.array([-1]),np.array([[0]]),np.array([],int),
                np.ma.array([0],mask=False),[False]):
        reject(lambda:Q.batched(T[None],V[None],.008,bad));count+=1
    masked=np.ma.array(T.copy(),mask=False)
    masked.data[0,0]=np.nan;masked.mask[0,0]=True
    mesh_bad=[masked,T+1j,T.astype(str),T.astype(bool),T.astype(object),
              [[True,0.,0.],[.1,0.,0.],[0.,.1,0.]],T[:,:2],T*np.nan,
              np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,np.inf]])]
    if np.finfo(np.longdouble).max>np.finfo(np.float64).max:
        mesh_bad.append(np.full((3,3),np.finfo(np.longdouble).max,dtype=np.longdouble))
    for bad in mesh_bad:
        reject(lambda:Q.audit(bad,IDS,V,IDS,.008));count+=1
    for invalid in (IDS+3,IDS.astype(float),IDS.astype(bool),IDS.astype(str),
                    np.ma.array(IDS,mask=True),[[True,1,2]],
                    np.array([[0,1,np.iinfo(np.uint64).max]],np.uint64)):
        reject(lambda:Q.audit(T,invalid,V,IDS,.008));count+=1
    for invalid in (np.array([0.]),np.array([True]),np.array([-1]),np.array([1]),
                    np.ma.array([0],mask=True),[False],np.array([[0]])):
        reject(lambda:Q.sweep(T[None],V[None],.008,selected=invalid));count+=1
    for invalid in ("yes",1,np.bool_(True)):
        reject(lambda:Q.audit(T,IDS,V,IDS,.008,same_mesh=invalid));count+=1
    # Positive: real concrete lists/tuples retain the ordinary result.
    a,_=F.audit(T,IDS,V,IDS,.008)
    b,_=Q.audit(T.tolist(),IDS.tolist(),V.tolist(),IDS.tolist(),.008,selected=[0])
    Q.parity(a,b)
    rows,n=Q.batched([T.tolist()],[V.tolist()],.008,[0])
    Q.parity(a,{(0,0):rows[0]})
    print(json.dumps(dict(phase="input_contract",rejected_without_warning=count,
                          ordinary_concrete_lists_retained=True)),flush=True)


def early_fallback_controls():
    pairs=[(T,V,0)]
    for factor in (1e9,1e100,1e200,1e308):
        pairs.append((T*factor,-V*factor,0))
    pairs.extend([(T,T.copy(),3),
                  (T,np.array([[0.,0.,0.],[.02,0.,0.],[.04,0.,0.]]),0),
                  (T*1e-10,V*1e-10,0),
                  (T,T+np.array([0.,0.,.008]),0),
                  (T,V+np.array([.21,0.,0.]),0)])
    A=np.array([p[0] for p in pairs]);B=np.array([p[1] for p in pairs])
    shared=np.array([p[2] for p in pairs],int)
    with warnings.catch_warnings(record=True) as seen, np.errstate(over="raise",invalid="raise",divide="raise"):
        warnings.simplefilter("always")
        old={(i,0):F.classify(a,b,.008,int(s)) for i,(a,b,s) in enumerate(pairs)}
        rows,fallback=Q.batched(A,B,.008,shared)
        result=Q.parity(old,{(i,0):r for i,r in enumerate(rows)})
        require(not seen,"early fallback performed unsafe numeric operations")
    require(all(rows[i]["contact"]=="coordinate_precision_unresolved" for i in range(1,5)),
            "coordinate-precision reconstruction changed")
    # Extreme opposite-sign obstacle extent, no cross-product/edge tests.
    # Inclusive expanded boxes remain equal to the old reference's
    # conservative result; old arithmetic emits overflow warnings here.
    a=np.array([T,V]);b=np.array([T*1e308,-T*1e308])
    with np.errstate(over="ignore"):
        expected=F.expanded_aabb(a,b,1e308)
    with warnings.catch_warnings(record=True) as seen, np.errstate(over="raise",invalid="raise",divide="raise"):
        warnings.simplefilter("always")
        require(Q.sweep(a,b,1e308)==expected,"extreme candidate set changed")
        require(not seen,"sweep overflowed on a conservative box")
    print(json.dumps(dict(phase="early_fallback",pairs=result,scalar_fallback=fallback,
                          same_extreme_boxes=True,no_warning=True)),flush=True)


def parity_controls():
    good=F.classify(T,V,.008)
    ref={(0,0):good}
    count=0
    for bad in (np.nan,np.inf,-1.,True,np.complex128(1+1j),"0",None,1e-6):
        corrupt={(0,0):{**good,"distance_m":bad}}
        reject(lambda:Q.parity(ref,corrupt),AssertionError);count+=1
        reject(lambda:Q.parity(corrupt,ref),AssertionError);count+=1
    reject(lambda:Q.parity({(0,0):{**good,"distance_m":np.nan}},
                           {(0,0):{**good,"distance_m":np.nan}}),AssertionError);count+=1
    reject(lambda:Q.parity(ref,{(0,1):good}),AssertionError);count+=1
    reject(lambda:Q.parity(ref,{(0,0):{**good,"strict_witnesses":123}}),AssertionError);count+=1
    require(Q.parity(ref,ref)["compared_pairs"]==1,"valid equality failed")
    print(json.dumps(dict(phase="parity_contract",invalid_evidence_rejected=count)),flush=True)


def broadphase_controls():
    rng=np.random.default_rng(61)
    count=0
    for _ in range(200):
        A=rng.integers(-5,6,(12,3,3))/16.
        B=rng.integers(-5,6,(15,3,3))/16.
        A[0]=[[-1,-1,-1],[1,1,1],[0,0,0]]
        A[1]=rng.integers(-5,6,3)/16.
        selected=rng.integers(0,len(A),size=7)
        margin=float(rng.choice([0.,1/16,1/8,.008]))
        for same in (False,True):
            C=A if same else B
            expected=set()
            for i in set(selected):
                lo,hi=A[i].min(0)-margin,A[i].max(0)+margin
                for j,x in enumerate(C):
                    if same and i==j:continue
                    if np.all(x.min(0)<=hi) and np.all(x.max(0)>=lo):
                        expected.add((min(i,j),max(i,j)) if same else (i,j))
            fast=Q.sweep(A,C,margin,selected,same)
            require(fast==F.expanded_aabb(A,C,margin,selected,same),
                    "active sweep vs scalar boxes differ")
            require(expected.issubset(set(fast)),"independent box oracle missing pair")
            count+=1
    print(json.dumps(dict(phase="broadphase",scenes=count,missing=0)),flush=True)


def stress_controls():
    rng=np.random.default_rng(617);aa=[];bb=[]
    for k in range(640):
        scale=10**rng.uniform(-6,0)
        shift=rng.uniform(-1,1,3)*rng.choice([0.,.5,1e5,1e6])
        A=rng.uniform(-1,1,(3,3))*scale
        family=k%5
        if family==0:B=rng.uniform(-1,1,(3,3))*scale
        elif family==1:
            B=A.copy();B[2]=B[0]+.7*(B[1]-B[0])+rng.normal(size=3)*scale*10**rng.uniform(-5,-3)
        elif family==2:B=A+np.array([0.,0.,rng.choice([.00799,.008,.00801])+rng.normal()*1e-9])
        elif family==3:B=A[rng.permutation(3)]+rng.normal(0,10**rng.uniform(-10,-7),(3,3))
        else:B=rng.uniform(-1,1,(3,3))*scale+np.array([0.,0.,10**rng.uniform(-5,-1)])
        aa.append(A+shift);bb.append(B+shift)
    A=np.array(aa);B=np.array(bb)
    old={(i,0):F.classify(a,b,.008) for i,(a,b) in enumerate(zip(A,B))}
    rows,n=Q.batched(A,B,.008,np.zeros(len(A),int))
    result=Q.parity(old,{(i,0):v for i,v in enumerate(rows)})
    print(json.dumps(dict(phase="independent_stress",pairs=result,scalar_fallback=n)),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stress",action="store_true")
    args=p.parse_args()
    input_controls();early_fallback_controls();parity_controls();broadphase_controls()
    if args.stress:stress_controls()
