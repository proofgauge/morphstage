"""One neutral-lip contact-band feasibility experiment.

Fixed source X/Z, exterior perimeter and all non-lip vertices. No geometry
candidate exists unless the finite projected constraints and continuous main
source crossing trace can coexist. If feasible, one smooth minimal scalar
displacement is a future possibility only. This script certifies the\nbounded family and produces no candidate geometry; no threshold changes.
"""
from __future__ import annotations
import argparse,hashlib,json,runpy,time
from pathlib import Path
from collections import Counter
from fractions import Fraction
from itertools import combinations
import numpy as np
from scipy import sparse
from scipy.optimize import linprog
from scipy.spatial import cKDTree
PRIOR="7e5d2cd0b2df861e234bf0c8b541aee76efe389b"
CAP_MM=1.
def emit(k,v):print(k,json.dumps(v,sort_keys=True),flush=True)
def digest(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def trace(h,p,t,U,L,pairs):
    u=set(U.tolist());order=[(i,j) if i in u else (j,i) for i,j in sorted(pairs)]
    g=(p.astype(np.float64)-p[t[U[0],0]])*1000
    segments=[];mid_min=[]
    for i,j in order:
        P,Q=g[t[i]],g[t[j]]
        pts=np.asarray(h["segment_points"](P,Q,h["normal"](Q))+h["segment_points"](Q,P,h["normal"](P)))
        a,b=np.unravel_index(np.linalg.norm(pts[:,None]-pts[None],axis=-1).argmax(),(len(pts),len(pts)))
        segments.append([pts[a],pts[b]])
        mid=(pts[a]+pts[b])*.5
        mid_min.append(float(min(bary(P[:,[0,2]],mid[[0,2]]).min(),bary(Q[:,[0,2]],mid[[0,2]]).min())))
    s=np.array(segments);flat=s.reshape(-1,3)
    # Endpoint matching used only for observational path connectivity,
    # not to relax the previous strict contact test (1e-5 mm = 10 nm).
    D=h["graph"](np.asarray(sorted(cKDTree(flat).query_pairs(1e-5)),np.int64).reshape(-1,2))
    for i in range(len(flat)):D.setdefault(i,set())
    cs=h["components"](D);part={i:j for j,c in enumerate(cs) for i in c}
    e=np.array([part[i] for i in range(len(flat))]).reshape(-1,2)
    assert len(np.unique(np.sort(e,axis=1),axis=0))==len(e) and np.all(e[:,0]!=e[:,1])
    G=h["graph"](e);co=h["components"](G)
    nodes=np.asarray([flat[sorted(x)].mean(0) for x in cs])
    biggest=max(co,key=lambda c:np.ptp(nodes[sorted(c),0]))
    take=np.flatnonzero(np.isin(e[:,0],list(biggest))&np.isin(e[:,1],list(biggest)))
    degree=Counter(len(G[i]) for i in biggest)
    assert degree[1]==2 and degree[2]==len(biggest)-2
    assert len(take)==len(biggest)-1
    assert min(mid_min[i] for i in take)>1e-10
    data=dict(selected_midpoint_min_projected_barycentric=float(min(mid_min[i] for i in take)),component_count=len(co),main_segments=len(take),main_nodes=len(biggest),
      degree=dict(degree),main_transverse_extent_mm=float(np.ptp(nodes[sorted(biggest),0])),
      entire_lip_transverse_extent_mm=float(np.ptp(g[np.unique(t[np.r_[U,L]])],axis=0)[0]))
    emit("NEUTRAL_SOURCE_TRACE",data)
    return {order[i] for i in take},g
def bary(v,x):
    A=(v[1:]-v[0]).T;w=np.linalg.solve(A,x-v[0]);return np.array([1-w.sum(),*w])
def constraints(h,t,g,U,L,selected,movable):
    index={int(i):j for j,i in enumerate(movable)}
    C=[];B=[];selected_rows=[];pairids=[];bad_projection=0
    lo=g[t[L]][:,:,[0,2]].min(1);hi=g[t[L]][:,:,[0,2]].max(1)
    for i in U:
        P=g[t[i]][:,[0,2]];ps=h["cross2"](P[1]-P[0],P[2]-P[0])
        if abs(ps)<1e-12:bad_projection+=1;continue
        cand=np.flatnonzero(((lo<=P.max(0))&(hi>=P.min(0))).all(1))
        for k in cand:
            j=L[k];Q=g[t[j]][:,[0,2]];qs=h["cross2"](Q[1]-Q[0],Q[2]-Q[0])
            if abs(qs)<1e-12:bad_projection+=1;continue
            r=P
            for A,Z in zip(Q,np.roll(Q,-1,axis=0)):
                r=h["clip"](r,lambda v:np.sign(qs)*h["cross2"](Z-A,v-A))
            if not len(r):continue
            # All intersection polygon vertices, including degenerate
            # boundaries when represented. Affine height order then holds
            # throughout the entire convex overlap of these finite faces.
            w=np.array([bary(P,v) for v in r]);z=np.array([bary(Q,v) for v in r])
            for a,b in zip(w,z):
                assert a.min()>-1e-8 and b.min()>-1e-8
                row=np.zeros(len(movable));gap=float(a@g[t[i],1]-b@g[t[j],1])
                for v,c in zip(np.r_[t[i],t[j]],np.r_[a,-b]):
                    if int(v) in index:row[index[int(v)]]+=c
                C.append(row);B.append(gap);pairids.append((int(i),int(j)))
                # Interior contact segment plus a nonnegative affine gap on
                # its polygon forces the two planes to coincide there. Keep
                # the connected source trace by equality over its polygons,
                # not by a sampling-based contact or a fictitious open slit.
                if (int(i),int(j)) in selected:
                    assert h['area'](r)>1e-12
                    selected_rows.append(len(C)-1)
    assert not bad_projection
    C=np.array(C);B=np.array(B);selected_rows=np.array(selected_rows)
    assert set(pairids[i] for i in selected_rows)==selected
    emit("NEUTRAL_LINEAR_SYSTEM",dict(overlapping_pairs=len(set(pairids)),rows=len(B),
        closure_pairs=len(selected),closure_rows=len(selected_rows),movable=len(movable),
        initial_negative_rows=int((B<0).sum()),initial_negative_fixed_rows=int(((B<-1e-8)&(np.linalg.norm(C,axis=1)<1e-12)).sum()),
        initial_min_gap_mm=float(B.min()),negative_shapes_not_removed=True,all_projection_conditioned=True))
    return C,B,selected_rows,pairids
def boundary(h,t,mask,rim):
    f=t[mask[t].all(1)];e,c=np.unique(np.sort(h["edge_rows"](f),axis=1),axis=0,return_counts=True)
    b=np.unique(e[c==1]);assert len(b)==64 and len(rim)==29 and np.isin(rim,b).all()
    return np.setdiff1d(b,rim),f
def det3(D):
    a,b,c=D
    return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def frac(v):return [Fraction(float(x)) for x in v]
def exact_coplanarity_witness(h,raw,t,chosen,fixed):
    # Every positive-area selected overlap has a finite interior contact
    # point. A nonnegative affine difference vanishing there must be
    # identically zero. Coincidence is transitive on the graph of paired
    # source triangles. A component with four fixed noncoplanar coordinates
    # is thus an exact contradiction for the stated fixed-XZ family.
    graph=h["graph"](np.asarray(sorted(chosen),np.int64))
    components=h["components"](graph);assert len(components)==1
    faces=np.asarray(sorted(components[0]));vertices=np.unique(t[faces])
    fixed_component=np.intersect1d(vertices,fixed)
    assert len(faces)==136 and len(vertices)==129 and len(fixed_component)==4
    P=[frac(raw[i]) for i in fixed_component]
    D=[[b-a for a,b in zip(P[0],p)] for p in P[1:]]
    value=det3(D);assert value!=0
    # Exact source dyadic determinant; numerical vertical residual
    # relative to the largest projected-area triple, not a tolerance.
    def area2(i,j,k):
        a,b,c=P[i],P[j],P[k]
        return (b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0])
    ijk=max(combinations(range(4),3),key=lambda ix:abs(area2(*ix)))
    A=abs(area2(*ijk));assert A>0
    vertical=abs(value)/A
    # Synthetic exactly coplanar and noncoplanar checks.
    assert det3([[1,0,0],[0,1,0],[1,1,0]])==0
    assert det3([[1,0,0],[0,1,0],[0,0,1]])==1
    emit("NEUTRAL_EXACT_COPLANARITY_CONTRADICTION",dict(connected_contact_triangle_faces=len(faces),
         connected_vertices=len(vertices),immutable_vertices=len(fixed_component),
         fixed_source_coordinate_bytes_sha256=hashlib.sha256(raw[fixed_component].tobytes()).hexdigest(),
         exact_dyadic_determinant_nonzero=bool(value),absolute_determinant_m3=float(abs(value)),
         determinant_numerator=str(value.numerator),determinant_denominator=str(value.denominator),
         max_projected_double_area_mm2=float(A*1000000),
         exact_absolute_off_plane_vertical_mm=float(vertical*1000),
         source_fixed_xz_and_fixed_perimeter_family_impossible=True))
def main():
    st=time.perf_counter();p=argparse.ArgumentParser()
    for k in ("weights","asset-dir","pair-source","oral-probe","neutral-probe"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();assert digest(a.neutral_probe.read_bytes())==PRIOR
    h=runpy.run_path(str(a.neutral_probe),run_name="pinned_neutral")
    assert h["sha"](a.weights)==h["WEIGHTS"] and all(h["sha"](a.asset_dir/k)==v for k,v in h["SHA"].items())
    with np.load(a.weights,allow_pickle=False) as z:
        raw=z["template_vertex_positions"];t=z["triangles"];G=z["vertex_groups"];names=z["vertex_group_names"].tolist()
    assert hashlib.sha256(t.tobytes()).hexdigest()==h["TRI"]
    M=lambda k:G[names.index(k)]>0
    upper,lower,ms=M("upper_lip"),M("lower_lip"),M("mouth_sock")
    mask=upper|lower
    m=json.loads((a.asset_dir/"body.json").read_text());c=m["chunks"]["positions"];blob=(a.asset_dir/"body.bin").read_bytes()
    base=np.frombuffer(blob[c["offset"]:c["offset"]+c["bytes"]],dtype="<f4").reshape(c["shape"])
    assert np.array_equal(raw[mask],base[mask])
    U=np.flatnonzero(upper[t].all(1));L=np.flatnonzero(lower[t].all(1));hit=h["fn"](a.pair_source,"triangles_hit",h["PREDICATE"]);ps=h["fn"](a.oral_probe,"pairsets",h["HELPER"])
    prior=ps(raw,t,U,L,hit);assert prior[0]==prior[1] and len(prior[0])==143
    # One fixed closed-contact path determined by the actual source
    # crossings, largest transverse connected component. No target gap fit.
    chosen,g=trace(h,raw,t,U,L,prior[0])
    f=[];ff=[]
    for region in (upper,lower):
        hops,_=h["hops"](t,region,ms);rim=np.flatnonzero(hops==0);b,F=boundary(h,t,region,rim);f.extend(b);ff.append(F)
    movable=np.setdiff1d(np.flatnonzero(mask),f);assert len(f)==70 and len(movable)==220
    C,B,eq,ids=constraints(h,t,g,U,L,chosen,movable);E=C[eq];b=-B[eq]
    exact_coplanarity_witness(h,raw,t,chosen,np.array(f))
    # Exact feasibility requires the closure equality system itself to be
    # consistent. Report its numerical rank and LS residual independently.
    x,_,rank,_=np.linalg.lstsq(E,b,rcond=None);r=E@x-b
    emit("NEUTRAL_EQUALITY_NECESSARY",dict(rank=int(rank),unknowns=len(movable),rows=len(b),
        ls_residual_max_mm=float(np.abs(r).max()),ls_residual_rms_mm=float(np.sqrt(np.mean(r*r))),
        rank_is_numerical_only=True))
    # Necessary minimum L-infinity displacement with ALL finite height
    # inequalities and contact-band equalities. No arbitrary offsets.
    n=len(movable);Caug=sparse.hstack((sparse.csr_matrix(-C),sparse.csr_matrix((len(C),1)))).tocsr()
    Q=sparse.eye(n,format="csr");one=-np.ones((n,1))
    ub=sparse.vstack((Caug,sparse.hstack((Q,one)),sparse.hstack((-Q,one)))).tocsr()
    eqA=sparse.hstack((sparse.csr_matrix(E),sparse.csr_matrix((len(E),1)))).tocsr()
    goal=np.r_[np.zeros(n),1.]
    res=linprog(goal,A_ub=ub,b_ub=np.r_[B,np.zeros(2*n)],A_eq=eqA,b_eq=b,
        bounds=[(None,None)]*n+[(0,None)],method="highs",
        options={"primal_feasibility_tolerance":1e-9,"dual_feasibility_tolerance":1e-9})
    emit("NEUTRAL_MINIMAX_NECESSARY",dict(status=int(res.status),message=str(res.message),success=bool(res.success),
         min_max_displacement_mm=float(res.x[-1]) if res.success else None,conservative_source_cap_mm=CAP_MM))
    assert not res.success and res.status==2
    emit("NEUTRAL_SINGLE_FAMILY_HOLD",dict(no_candidate_no_render=True,source_and_runtime_untouched=True,
            unbounded_displacement_infeasible=True,exact_fixed_coplanarity_contradiction=True,
            reason="connected original seal plus all finite projected constraints incompatible with fixed perimeter",
            elapsed_s=time.perf_counter()-st))
if __name__=="__main__":main()
