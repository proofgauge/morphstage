"""Fixed GNM eyelid rim apposition sensitivity, source-only research.

Uses the exact offline athletic/gaze-zero WINK138 peak and original gate.
The two source mask boundaries are geometric proxies, not proven clinical
lid-wiper/lash/mucocutaneous landmarks. No production or cache mutation.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import hashlib
import heapq
import json
import numpy as np

ADAPTER="aa35e889cf85a4a3a00c770306fcd630a235c6da"
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
# Ours: one small geometric sensitivity only, not a measured tissue target.
MAX_SEED_M=.00025
HARMONIC_RADIUS_M=.002
THRESHOLD_NEAR_M=.00005

def blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def file_sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def edges(f):
    return np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)

def boundary(f,mask):
    t=f[mask[f].all(1)]
    e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    u,c=np.unique(e,axis=0,return_counts=True);return u[c==1]

def paths(e,p,side):
    adj={}
    for i,j in e:adj.setdefault(int(i),[]).append(int(j));adj.setdefault(int(j),[]).append(int(i))
    if not all(len(v)==2 for v in adj.values()):raise ValueError("Not closed source loops")
    ids=np.array([i for i in adj if p[i,0]*side>0])
    x=p[ids,0]*side;start,end=int(ids[x.argmin()]),int(ids[x.argmax()])
    result=[]
    for n in adj[start]:
        path=[start,n]
        while path[-1]!=end:
            if len(path)>len(ids):raise ValueError("Invalid source loop")
            nbr=adj[path[-1]];path.append(nbr[0] if nbr[1]==path[-2] else nbr[1])
        result.append(np.array(path))
    result.sort(key=lambda q:p[q,1].mean())
    return result[1],result[0]

def sample_path(p,ids,side):
    x=p[ids,0]*side;order=np.argsort(x);ids=ids[order];x=x[order]
    t=x[0]+(x[-1]-x[0])*np.linspace(.15,.85,7)
    hi=np.minimum(np.searchsorted(x,t),len(ids)-1);lo=hi-1
    w=(t-x[lo])/(x[hi]-x[lo]);return ids[lo],ids[hi],w

def sampled(g,interp):
    lo,hi,w=interp;return g[lo]*(1-w[:,None])+g[hi]*w[:,None]

def closest_path(x,v):
    edge=np.diff(v,axis=0);q=x[:,None,:]-v[None,:-1,:]
    u=np.clip(np.sum(q*edge,axis=-1)/np.sum(edge*edge,axis=-1),0,1)
    proj=v[None,:-1]+u[...,None]*edge
    d=np.linalg.norm(x[:,None]-proj,axis=-1);k=d.argmin(1);i=np.arange(len(x))
    return d[i,k],proj[i,k]

def closest_triangle(x,t):
    """All point/triangle features: interior projection and 3 edge segments."""
    a,b,c=t[:,0],t[:,1],t[:,2];ab=b-a;ac=c-a
    n=np.cross(ab,ac);nn=np.sum(n*n,1);v=x[:,None]-a
    proj=x[:,None]-np.sum(v*n,axis=-1)[...,None]*n/np.maximum(nn,1e-30)[None,:,None]
    v0=proj-a;d00=np.sum(ab*ab,1);d01=np.sum(ab*ac,1);d11=np.sum(ac*ac,1)
    d20=np.sum(v0*ab,axis=-1);d21=np.sum(v0*ac,axis=-1);den=d00*d11-d01*d01
    vv=(d11*d20-d01*d21)/np.maximum(den,1e-30);ww=(d00*d21-d01*d20)/np.maximum(den,1e-30)
    ok=(vv>=0)&(ww>=0)&(vv+ww<=1)&(nn>1e-30)
    ds=np.where(ok,np.linalg.norm(x[:,None]-proj,axis=-1),np.inf)
    for q0,q1 in ((a,b),(b,c),(c,a)):
        e=q1-q0;u=np.clip(np.sum((x[:,None]-q0)*e,axis=-1)/np.maximum(np.sum(e*e,1),1e-30),0,1)
        pp=q0+u[...,None]*e;de=np.linalg.norm(x[:,None]-pp,axis=-1);take=de<ds
        ds=np.minimum(ds,de);proj=np.where(take[...,None],pp,proj)
    k=ds.argmin(1);i=np.arange(len(x));return ds[i,k],proj[i,k]

def segment_segment_min(a,b,c,d):
    """All edge/edge closest features including skew interior witnesses."""
    u=b-a;v=d-c;w=a[:,None,:]-c[None,:,:]
    uu=np.sum(u*u,1)[:,None];vv=np.sum(v*v,1)[None,:]
    uv=u@v.T;uw=np.sum(u[:,None,:]*w,axis=-1);vw=np.sum(v[None,:,:]*w,axis=-1)
    den=uu*vv-uv*uv
    s=(uv*vw-vv*uw)/np.maximum(den,1e-30);t=(uu*vw-uv*uw)/np.maximum(den,1e-30)
    ok=(den>1e-30)&(s>=0)&(s<=1)&(t>=0)&(t<=1)
    interior=np.linalg.norm(w+s[...,None]*u[:,None]-t[...,None]*v[None,:],axis=-1)
    best=float(np.min(np.where(ok,interior,np.inf)))
    for x,q,e in ((a,c,v),(b,c,v),(c,a,u),(d,a,u)):
        rel=x[:,None]-q[None,:];z=np.clip(np.sum(rel*e[None,:],axis=-1)/np.maximum(np.sum(e*e,1),1e-30),0,1)
        best=min(best,float(np.min(np.linalg.norm(rel-z[...,None]*e[None,:],axis=-1))))
    return best

def rim_faces(p,annf,side,up,low,start=.25,end=.75):
    cent=p[annf].mean(1);x=cent[:,0]*side;lo,hi=(p[up,0]*side).min(),(p[up,0]*side).max()
    ii=np.flatnonzero((x>lo+start*(hi-lo))&(x<lo+end*(hi-lo)))
    du=closest_path(cent[ii],p[up])[0];dl=closest_path(cent[ii],p[low])[0]
    uf,lf=annf[ii[du<dl]],annf[ii[dl<du]]
    if not len(uf) or not len(lf) or np.intersect1d(uf,lf).size:raise ValueError("Opposing source strips not disjoint")
    return uf,lf

def metrics(g,p,outer,inner,uf,lf,side):
    U,L=(sampled(g,sample_path(p,path,side))[2:5] for path in outer)
    Ui,Li=(sampled(g,sample_path(p,path,side))[2:5] for path in inner)
    ud,uq=closest_triangle(U,g[lf]);ld,lq=closest_triangle(L,g[uf])
    uid,uiq=closest_triangle(Ui,g[lf]);lid,liq=closest_triangle(Li,g[uf])
    ue,le=np.unique(uf),np.unique(lf)
    vd1,_=closest_triangle(g[ue],g[lf]);vd2,_=closest_triangle(g[le],g[uf]);vd=np.r_[vd1,vd2]
    E,F=edges(uf),edges(lf)
    ed=segment_segment_min(g[E[:,0]],g[E[:,1]],g[F[:,0]],g[F[:,1]])
    return dict(outer_xyz_mean_mm=((U-L).mean(0)*1000).tolist(),
        inner_xyz_mean_mm=((Ui-Li).mean(0)*1000).tolist(),
        upper_outer_to_opposing_strip_mm=(ud*1000).tolist(),lower_outer_to_opposing_strip_mm=(ld*1000).tolist(),
        upper_inner_to_opposing_strip_mm=(uid*1000).tolist(),lower_inner_to_opposing_strip_mm=(lid*1000).tolist(),
        central_outer_combined_mean_mm=float(np.mean(np.r_[ud,ld])*1000),
        central_strip_vertex_distance_min_median_max_mm=(np.quantile(vd,[0,.5,1])*1000).tolist(),
        central_strip_min_triangle_feature_separation_mm=min(float(vd.min()),ed)*1000,
        central_strip_vertex_near_count=int((vd<=THRESHOLD_NEAR_M).sum()),central_strip_vertex_count=len(vd))

def smooth(t):
    x=np.clip(t,0.,1.);return x*x*(3-2*x)

def graph(p,f):
    o={}
    for a,b in edges(f):
        a,b=int(a),int(b);d=float(np.linalg.norm(p[a]-p[b]))
        if d<=0.:raise ValueError("Degenerate source graph")
        o.setdefault(a,[]).append((b,d));o.setdefault(b,[]).append((a,d))
    return o

def deformation(p,g,base,movable,outside,orb,outer,inner,lf,side,adj,ctr):
    """Only upper anterior-rim seeds. Preserve Z and posterior/lower exactly.

    Move toward actual closest opposing strip by at most half in-plane
    distance and MAX_SEED_M. Remove any inward component in the XY radial
    direction, leaving the actual old radial/sensitivity/shape gates intact.
    Harmonic extension has exact zero Dirichlet values outside a 2mm source
    graph neighborhood and on the posterior/lower rim. No global repair.
    """
    up,low=outer;iu,il=inner
    lo,hi=(p[up,0]*side).min(),(p[up,0]*side).max()
    x=(p[:,0]*side-lo)/(hi-lo)
    eligible=movable&outside&orb&(p[:,0]*side>0)&(x>.15)&(x<.85)
    eids=np.flatnonzero(eligible)
    du=closest_path(p[eids],p[up])[0];dl=closest_path(p[eids],p[low])[0]
    eligible[eids[du>=dl]]=False
    eligible[np.r_[iu,il,low,up[0],up[-1]]]=False
    seeds=up[eligible[up]&(x[up]>.20)&(x[up]<.80)]
    if not len(seeds):raise ValueError("No bounded anterior seed")
    d,target=closest_triangle(g[seeds],g[lf]);v=target-g[seeds];v[:,2]=0
    lens=np.linalg.norm(v,axis=1)
    v*=np.minimum(.5,MAX_SEED_M/np.maximum(lens,1e-30))[:,None]
    # No inward component in the unchanged-Z transverse plane.
    n=g[seeds]-ctr;n[:,2]=0;n/=np.maximum(np.linalg.norm(n,axis=1),1e-30)[:,None]
    v-=np.minimum(0.,np.sum(v*n,axis=1))[:,None]*n
    v*= (smooth((x[seeds]-.20)/.10)*smooth((.80-x[seeds])/.10))[:,None]
    v[d<=THRESHOLD_NEAR_M]=0
    assert np.max(np.linalg.norm(v,axis=1))<=MAX_SEED_M+1e-12 and not np.any(v[:,2])
    # Limited geodesic support, zero Dirichlet rest unaffected; all neighbors
    # outside this set, including the posterior rim, are immutable anchors.
    dist={int(i):0. for i in seeds};queue=[(0.,int(i)) for i in seeds];heapq.heapify(queue)
    while queue:
        dl,i=heapq.heappop(queue)
        if dl!=dist[i]:continue
        for j,w in adj[i]:
            q=dl+w
            if eligible[j] and q<HARMONIC_RADIUS_M and q<dist.get(j,float("inf")):
                dist[j]=q;heapq.heappush(queue,(q,j))
    free=sorted(set(dist)-set(seeds));ix={i:k for k,i in enumerate(free)};fixed=dict(zip(seeds,v))
    A=np.zeros((len(free),len(free)));B=np.zeros((len(free),2))
    for i,k in ix.items():
        for j,w in adj[i]:
            wt=1./w;A[k,k]+=wt
            if j in ix:A[k,ix[j]]-=wt
            elif j in fixed:B[k]+=wt*fixed[j][:2]
    V=np.zeros_like(g,dtype=np.float64)
    V[seeds]=v
    if free:V[free,:2]=np.linalg.solve(A,B)
    assert not np.any(V[~eligible]) and not np.any(V[:,2])
    assert not np.any(V[np.r_[iu,il,low,up[0],up[-1]]])
    return V,dict(seeds=len(seeds),free_vertices=len(free),max_displacement_mm=float(np.linalg.norm(V,axis=1).max()*1000),
        max_seed_mm=float(np.linalg.norm(v,axis=1).max()*1000))

def main(argv=None,*,verified_margin_bytes=None):
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("adapter","runtime","research","weights","decoder","asset-dir","render-base"):
        ap.add_argument("--"+n,type=Path,required=True)
    args=ap.parse_args(argv)
    b=args.adapter.read_bytes()
    if blob(b)!=ADAPTER or file_sha(args.weights)!=WEIGHTS:raise ValueError("Use the exact prior validated source")
    ns={"__name__":"apposition_fixture_adapter","__file__":str(args.adapter)}
    exec(compile(b,str(args.adapter),"exec"),ns)
    opts=[]
    for k in ("runtime","research","weights","decoder","asset_dir"):
        opts.extend(["--"+k.replace("_","-"),str(getattr(args,k))])
    r=ns["main"](opts,verified_margin_bytes=verified_margin_bytes)
    if not r["margin_peak_gate"] or not r["margin_dense_gate"] or len(r["new_positions"])!=61:
        raise RuntimeError("Original 61-phase numerical proof not complete")
    source=r["ns"]["source"];a=source["a"];p=source["p"].astype(np.float64);f=source["f"].astype(np.int64)
    s=source["s"];outside=source["outside"];orb=source["orbital"];m=source["movable"]
    assert m.sum()==3652
    base=np.ascontiguousarray(r["preview_base"],dtype="<f4")
    ids=np.asarray(r["ns"]["active_ids"],dtype=np.int64)
    peak=base.copy();peak[ids]=np.asarray(r["new_positions"][-1],dtype="<f4")
    prior_frames=np.asarray(r["new_positions"],dtype="<f4")
    old_hash=hashlib.sha256(prior_frames.tobytes()).digest()
    with np.load(args.render_base,allow_pickle=False) as z:
        assert base.tobytes()==z["base"].tobytes() and peak.tobytes()==z["phase_1.0"].tobytes()
    g=peak.astype(np.float64)
    # Two exact identified topology loops comprise the entire geometric strip.
    outer=boundary(f,s);inner=boundary(f,outside)
    inner=inner[s[inner].all(1)&orb[inner].all(1)]
    ann=s&outside;annf=f[ann[f].all(1)]
    assert len(outer)==80 and len(inner)==80 and len(annf)==160 and ann.sum()==160
    assert np.array_equal(np.sort(np.r_[np.unique(outer),np.unique(inner)]),np.flatnonzero(ann))
    print("RIM_SOURCE",dict(groups=len(source["m"].vertex_group_names),socket=int(s.sum()),annulus_vertices=int(ann.sum()),
        strip_triangles=len(annf),outer_loop_vertices=len(np.unique(outer)),inner_loop_vertices=len(np.unique(inner))),flush=True)
    V=np.zeros_like(g);adj=graph(p,f);sides={}
    for side in (1,-1):
        o=paths(outer,p,side);i=paths(inner,p,side)
        old=source["ring_paths"](side)
        assert all(np.array_equal(a1,b1) for a1,b1 in zip(o,old))
        uf,lf=rim_faces(p,annf,side,*o);_,lfwide=rim_faces(p,annf,side,*o,start=.10,end=.90)
        ctr,_=source["cornea_center_shell"](base,side)
        v,desc=deformation(p,g,base,m,outside,orb,o,i,lfwide,side,adj,ctr)
        assert not np.any((np.linalg.norm(V,axis=1)>0)&(np.linalg.norm(v,axis=1)>0))
        V+=v;sides[side]=(o,i,uf,lf,desc)
    candidate=peak.copy();support=np.any(V!=0,axis=1);candidate[support]=np.asarray(g[support]+V[support],dtype="<f4")
    assert candidate[~support].tobytes()==peak[~support].tobytes()
    assert candidate[:,2].tobytes()==peak[:,2].tobytes()
    assert np.all(m[support]&outside[support]&orb[support]) and not np.any(support&(a["masks"]["eye"]|a["masks"]["cornea"]|a["masks"]["teeth"]|a["masks"]["tongue"]))
    assert candidate[np.unique(inner)].tobytes()==peak[np.unique(inner)].tobytes()
    for side,(o,i,uf,lf,desc) in sides.items():
        assert candidate[o[1]].tobytes()==peak[o[1]].tobytes()
        assert candidate[o[0][[0,-1]]].tobytes()==peak[o[0][[0,-1]]].tobytes()
        print("RIM_OPEN",side,json.dumps(metrics(base.astype(np.float64),p,o,i,uf,lf,side),sort_keys=True),flush=True)
        print("RIM_OLD_PEAK",side,json.dumps(metrics(g,p,o,i,uf,lf,side),sort_keys=True),flush=True)
        print("RIM_SINGLE_SENSITIVITY",side,json.dumps(dict(support=desc,**metrics(candidate.astype(np.float64),p,o,i,uf,lf,side)),sort_keys=True),flush=True)
    check=r["margin_check_render_coordinates"](candidate)
    flips=r["normal_flips"](candidate.astype(np.float64),g)
    vis=r["count_all"](r["all_residuals"](candidate.astype(np.float64))).tolist()
    gate=(not check["strict_pairs"] and not check["sensitivity_pairs"] and not any(check["shape"][4:]) and
          not check["contact"][1] and check["contact"][0]<=1e-7 and check["outside_eye_max_m"]==0 and not flips[0] and not any(vis))
    assert old_hash==hashlib.sha256(prior_frames.tobytes()).digest()
    print("RIM_SENSITIVITY_ORIGINAL_GATE",dict(gate=bool(gate),strict=len(check["strict_pairs"]),sensitivity=len(check["sensitivity_pairs"]),
        shape=check["shape"],radial=check["contact"],outside=check["outside_eye_max_m"],normal_flips=flips,
        full_peak_visibility=vis,unchanged_original_61_rows=True,changed_vertices=int(np.any(candidate!=peak,axis=1).sum()),
        z_exact=True,posterior_lower_canthi_and_all_non_target_exact=True,
        numerical_candidate_only=True),flush=True)
    print("HOLD: geometric rim sensitivity; do not replace the verified peak, alter duration, claim physical lid contact, or generalize.",flush=True)

if __name__=="__main__":
    main()
