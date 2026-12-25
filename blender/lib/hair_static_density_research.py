"""One isolated static anatomical scalp root-distribution research contract.

Use verified local GNM ear and face masks, retain as many original IDs at
their source triangles as the new weighted density target permits, and
redistribute only excess/excluded roots. No production imports, root
radius or style/length/control/contact edits. Approximate neutral graph
distance; not an inferred individual human follicle map.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,heapq,inspect,json,math
from pathlib import Path
import numpy as np
from .hair_strands import ScalpBinding,prepare_scalp_binding,_random,FULL_COUNT
WEIGHTS_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
TRI_SHA="c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"
MASKS={
 "ears":(1054,"0ff04c83b305be42f51d96b41a9c8be32423928d732c7d7c0d03921045857559"),
 "hockey_mask":(4592,"e16a77688844af4560938c061fe774e55f9f93c3ee93614d7c11b9d5ce8a19b0"),
 "forehead_region":(371,"56de1dd3df6c81a802aec460c965086be1933b2dfe52d54839ba0794b8bf2f3f"),
 "head":(17821,"4cdfa3ef14feeac7bc6711b9f089763217e98fc85781785643d847fce58de427"),
 "skin":(31750,"289b2e2816b645ff4753d347ea126b17340def3ed9228dd7faaee4978d276dc2")}
TRANSITION_M=.010
FULL_RAMP_M=.030
# Chang et al. JEADV Clinical Practice 2023, normal male group, Table 2:
# use regional mean ratios to max reported normal male parietal density,
# not their absolute densities (the requested count is fixed at 120k).
FRONT_REL=(116.5+126.8+115.0)/(3*138.6)
TEMP_REL=(81.1+73.7)/(2*138.6)
REAR_REL=84.9/138.6
RETAIN_SALT=0x2914F2E1
REASSIGN_SALT=0x102CE8D5
POLICY="native-static-anatomic-scalp-density-v1"
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def _source(asset,official):
    if asset["manifest"]["sourceWeightsSha256"]!=WEIGHTS_SHA:raise ValueError("Wrong source; HOLD")
    with Path(official).open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=WEIGHTS_SHA:raise ValueError("Wrong upstream; HOLD")
    with np.load(official,allow_pickle=False) as z:
        names=z["vertex_group_names"].tolist();g=z["vertex_groups"]
        if g.shape!=(53,37105) or len(set(names))!=53:raise ValueError("Wrong source groups; HOLD")
        out={}
        for k,(n,sha) in MASKS.items():
            raw=g[names.index(k)]
            if raw.dtype!=np.float32 or not np.isin(raw,[0,1]).all() or int(raw.sum())!=n or digest(raw.astype("u1"))!=sha:
                raise ValueError("Wrong source group "+k+"; HOLD")
            out[k]=raw.astype(bool)
        if digest(z["triangles"].reshape(-1,3).astype("<u4"))!=TRI_SHA:raise ValueError("Wrong raw triangles; HOLD")
    p=np.asarray(asset["positions"])
    t=np.asarray(asset["indices"])
    if p.shape!=(37105,3) or p.dtype!=np.float32 or not np.isfinite(p).all() or t.shape!=(222000,) or t.dtype!=np.uint32 or digest(t.astype("<u4"))!=TRI_SHA:raise ValueError("Wrong neutral geometry; HOLD")
    for mask in ("head","skin"):
        if not np.array_equal(asset["masks"][mask],out[mask]):raise ValueError("Wrong exported mask; HOLD")
    key=hashlib.sha256(json.dumps(dict(p=digest(p),tri=TRI_SHA,policy=POLICY,official=WEIGHTS_SHA,mask=MASKS),sort_keys=True).encode()).hexdigest()
    return out,key

def smoothstep(t):
    t=np.clip(np.asarray(t,float),0.,1.);return t*t*(3.-2.*t)
def density_field(d,f,rear):
    d,f,rear=np.asarray(d,float),np.asarray(f,float),np.asarray(rear,float)
    if d.shape!=f.shape or d.shape!=rear.shape or np.any(d<0.) or not np.isfinite(d).all() or not np.isfinite(f).all() or not np.isfinite(rear).all() or np.any((f<0)|(f>1)|(rear<0)|(rear>1)|(f+rear>1.+1e-7)):
        raise ValueError("Invalid neutral density field; HOLD")
    q=f*FRONT_REL+rear*REAR_REL+np.maximum(0.,1.-f-rear)*TEMP_REL
    return smoothstep(d/TRANSITION_M)*(q+(1.-q)*smoothstep((d-TRANSITION_M)/(FULL_RAMP_M-TRANSITION_M)))

def graph_dist(p,faces):
    edge0=np.stack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]),axis=1).reshape(-1,2)
    edge,rev,inc=np.unique(np.sort(edge0,axis=1),axis=0,return_inverse=True,return_counts=True)
    if not np.all((inc==1)|(inc==2)):raise ValueError("Non-manifold filtered source cap; HOLD")
    boundary=np.unique(edge[inc==1]);assert len(boundary)
    adj=[{} for _ in range(len(p))]
    for i,j in edge:
        d=float(np.linalg.norm(p[i]-p[j]))
        if not math.isfinite(d) or d<=0:raise ValueError("Degenerate source edge; HOLD")
        adj[i][j]=d;adj[j][i]=d
    D=np.full(len(p),np.inf);D[boundary]=0.
    Q=[(0.,int(i)) for i in boundary];heapq.heapify(Q)
    while Q:
        d,i=heapq.heappop(Q)
        if D[i]!=d:continue
        for j,w in adj[i].items():
            if d+w<D[j]:D[j]=d+w;heapq.heappush(Q,(d+w,int(j)))
    if not np.isfinite(D).all():raise ValueError("Boundary-unreachable cap source; HOLD")
    return D,edge,inc,rev.reshape(-1,3)

def integer_counts(target,total):
    """One deterministic allocation; all admitted faces represented, <2
    error against density-weighted target (not old uniform-area target).
    """
    target=np.asarray(target,float)
    if target.ndim!=1 or not np.isfinite(target).all() or np.any(target<0) or len(target)>total or abs(float(target.sum())-total)>1e-6:raise ValueError("Invalid weighted target; HOLD")
    x=np.maximum(1,np.floor(target).astype(np.int64))
    while x.sum()<total:
        i=int(np.argmin(x-target));x[i]+=1
    while x.sum()>total:
        scores=np.where(x>1,x-target,-np.inf)
        i=int(np.argmax(scores))
        if not np.isfinite(scores[i]):raise ValueError("Density allocation infeasible; HOLD")
        x[i]-=1
    if x.sum()!=total or np.any(x<1) or np.max(np.abs(x-target))>=2.:
        raise ValueError("Weighted source-area guard failed; HOLD")
    return x
def _fraction_below(d,value):
    """Exact area fraction of a linearly interpolated scalar on triangle,
    using the two triangular similar-region formulas; no raw export."""
    t=np.sort(np.asarray(d,float),axis=1);a,b,c=t.T;v=float(value)
    out=np.zeros(len(a),float)
    out[v>c]=1.
    m=(a<v)&(v<=b)&(b>a);out[m]=(v-a[m])**2/((b[m]-a[m])*(c[m]-a[m]))
    m=(b<v)&(v<=c)&(c>b);out[m]=1.-(c[m]-v)**2/((c[m]-a[m])*(c[m]-b[m]))
    return np.clip(out,0.,1.)
def root_source(b):return b.cap[b.faces[b.root_faces]]
def binding_digest(b):
    return hashlib.sha256(json.dumps({k:digest(getattr(b,k)) for k in ("cap","faces","neighbour","front","rear","edge","strand_ids","root_faces","barycentric","radius")},sort_keys=True).encode()).hexdigest()
@dataclass(frozen=True)
class Transition:
    binding: ScalpBinding
    old_binding: ScalpBinding
    fixed_source_key: str
    content: str
    retained_mask: np.ndarray
    changed_kind: np.ndarray
    neutral_distance: np.ndarray
    targets: np.ndarray
    counts: np.ndarray

def prepare_transition(asset,official):
    masks,key=_source(asset,official);ear=masks["ears"];face=masks["hockey_mask"];forehead=masks["forehead_region"]
    old=prepare_scalp_binding(asset,1.);assert FULL_COUNT==len(old.strand_ids)==120000
    p=np.asarray(asset["positions"],dtype=np.float64);old_src=old.cap[old.faces]
    ear_touch=ear[old_src].any(1);face_touch=face[old_src].any(1)
    if np.any(ear_touch&face_touch) or not np.array_equal(face_touch,forehead[old_src].any(1)):
        raise ValueError("Unexpected ear/face source overlap; HOLD")
    keep=~(ear_touch|face_touch);source=old_src[keep];cap=np.unique(source)
    remap=np.full(len(p),-1,np.int64);remap[cap]=np.arange(len(cap));faces=remap[source]
    if len(faces)<1 or np.any(ear[cap]|face[cap]):raise ValueError("Unexpected cap admission; HOLD")
    D,edges,degree,edge_rev=graph_dist(p[cap],faces)
    survivors=np.searchsorted(old.cap,cap)
    if not np.array_equal(old.cap[survivors],cap):raise ValueError("Source cap mismatch; HOLD")
    f,rear,edge=(getattr(old,n)[survivors] for n in ("front","rear","edge"))
    tri=p[source];area=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    if np.any(area<=1e-12) or not np.isfinite(area).all():raise ValueError("Degenerate source scalp; HOLD")
    # Deterministic symmetric three-point quadrature of the nonlinear
    # density on linearly interpolated graph-distance and source channels.
    Q=np.array([[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]])
    field=density_field(D[faces]@Q.T,f[faces]@Q.T,rear[faces]@Q.T).mean(1)
    weights=area*field;target=FULL_COUNT*weights/weights.sum()
    count=integer_counts(target,FULL_COUNT)
    fmap=np.full(len(old_src),-1,np.int32);fmap[keep]=np.arange(len(source),dtype=np.int32)
    rf=fmap[old.root_faces].copy();valid=rf>=0
    prior=np.bincount(rf[valid],minlength=len(source))
    retained=valid.copy();old_dist=np.full(FULL_COUNT,np.nan);u=_random(old.strand_ids,RETAIN_SALT).astype(float)
    u=np.clip(u,1e-12,1.-1e-12)
    # Keep all valid roots on a face when it has spare target capacity.
    # Where a face exceeds its target keep the maximum possible count;
    # favor more interior roots with weighted hash sampling, no tuning.
    vr=np.flatnonzero(valid);root_face=faces[rf[vr]]
    # Normalize only the analytical interpolation weights (not the
    # stored root attachment): binary32 barycentric sums differ by
    # <1e-7 on this source; this prevents a convex field overshoot.
    wb=old.barycentric[vr].astype(float)
    sums=wb.sum(1)
    if np.any(wb<0.) or not np.isfinite(wb).all() or np.max(np.abs(sums-1.))>=1e-7:raise ValueError("Invalid stored root weights; HOLD")
    wb/=sums[:,None]
    d=np.einsum("ni,ni->n",wb,D[root_face])
    ff=np.einsum("ni,ni->n",wb,f[root_face].astype(float))
    rr=np.einsum("ni,ni->n",wb,rear[root_face].astype(float))
    if np.any((ff<-1e-14)|(rr<-1e-14)|(ff>1.+1e-14)|(rr>1.+1e-14)):raise ValueError("Convex field analysis failure; HOLD")
    ff=np.clip(ff,0.,1.);rr=np.clip(rr,0.,1.)
    old_dist[vr]=d
    priority=-np.log(u[vr])/np.maximum(density_field(d,ff,rr),1e-12)
    # Sorted within face by priority, ID ties; all original valid roots
    # retain their numerical barycentric values if kept.
    order=np.lexsort((old.strand_ids[vr],priority,rf[vr]))
    ordered=vr[order];face_sorted=rf[ordered]
    starts=np.flatnonzero(np.r_[True,face_sorted[1:]!=face_sorted[:-1]])
    for st,end in zip(starts,np.r_[starts[1:],len(ordered)]):
        k=int(face_sorted[st])
        if end-st>int(count[k]):retained[ordered[st+int(count[k]):end]]=False
    # Defensive verification maximum retention given the fixed face counts.
    want=np.minimum(prior,count);kept=np.bincount(rf[retained],minlength=len(source))
    if not np.array_equal(kept,want):raise ValueError("Retention allocation failed; HOLD")
    moved=np.flatnonzero(~retained);assign=np.repeat(np.arange(len(source),dtype=np.int32),count-kept)
    if len(assign)!=len(moved):raise ValueError("Reassignment count mismatch; HOLD")
    order=np.lexsort((old.strand_ids[moved],_random(old.strand_ids[moved],REASSIGN_SALT)))
    rf[moved[order]]=assign
    if np.any(rf<0) or not np.array_equal(np.bincount(rf,minlength=len(faces)),count):raise ValueError("Wrong target counts; HOLD")
    # Original barycentric numerical values and radius retained for every
    # ID, even when static face assignment changes.
    e2=np.concatenate((edges,edges[:,::-1]));l2=np.sum((p[cap[e2[:,0]]]-p[cap[e2[:,1]]])**2,axis=1)
    idx=np.lexsort((e2[:,1],-l2,e2[:,0]));z=e2[idx];unq,first=np.unique(z[:,0],return_index=True)
    if len(unq)!=len(cap):raise ValueError("Unconnected new scalp; HOLD")
    neigh=z[first,1]
    full=ScalpBinding(cap,faces,neigh,f,rear,edge,float(area.sum()),old.strand_ids,rf,old.barycentric,old.radius,len(p),id(asset["positions"]))
    if full.strand_ids.tobytes()!=old.strand_ids.tobytes() or full.barycentric.tobytes()!=old.barycentric.tobytes() or full.radius.tobytes()!=old.radius.tobytes():
        raise ValueError("ID/barycentric/radius changed; HOLD")
    new_source=root_source(full);old_source=root_source(old)
    same=np.all(new_source==old_source,axis=1)
    if not np.array_equal(same,retained) or np.any(ear[new_source]|face[new_source]):raise ValueError("Source reassignment mismatch; HOLD")
    kind=np.zeros(FULL_COUNT,np.int8);kind[~retained]=3;kind[ear_touch[old.root_faces]]=1;kind[face_touch[old.root_faces]]=2
    # Distance-based bands: exact triangle area under the linear graph
    # distance field, measured root counts, no centroid bin shortcuts.
    wb0=old.barycentric.astype(float);wb0/=wb0.sum(1)[:,None]
    child_d=np.einsum("ni,ni->n",wb0,D[faces[rf]])
    bins=[0.,.0025,.005,.010,.020,.030,float("inf")]
    bands=[]
    for lo,hi in zip(bins[:-1],bins[1:]):
        frac=_fraction_below(D[faces],hi)-_fraction_below(D[faces],lo)
        ca=float(np.sum(frac*area))
        if ca<=0.:raise ValueError("Zero area density band; HOLD")
        v=int(np.sum((old_dist>=lo)&(old_dist<hi)));n=int(np.sum((child_d>=lo)&(child_d<hi)))
        bands.append(dict(lo_mm=lo*1000.,hi_mm=hi*1000. if math.isfinite(hi) else None,area_cm2=ca*1e4,old_valid_roots=v,new_roots=n,old_density=v/(ca*1e4),new_density=n/(ca*1e4)))
    assert sum(x["new_roots"] for x in bands)==FULL_COUNT and sum(x["old_valid_roots"] for x in bands)==int(valid.sum())
    assert abs(sum(x["area_cm2"] for x in bands)-area.sum()*1e4)<1e-6
    # Explicitly report old uniform-area criterion separately: this new
    # authorized edge/region distribution is NOT uniform-area stratified.
    uniform=FULL_COUNT*area/area.sum()
    report=dict(policy=POLICY,source_key=key,binding_hash=binding_digest(full),count=FULL_COUNT,old_cap=len(old.cap),new_cap=len(cap),old_faces=len(old_src),new_faces=len(source),old_area_cm2=float(old.area_m2*1e4),new_area_cm2=float(area.sum()*1e4),
      old_wholly_ear_roots=int(ear[old_source].all(1).sum()),old_any_ear_roots=int((kind==1).sum()),old_face_roots=int((kind==2).sum()),additional_density_relocated=int((kind==3).sum()),retained_roots=int(retained.sum()),moved_roots=len(moved),
      new_ear_or_face_roots=0,root_ids_radius_bary_bits_preserved=True,old_source_preserved_maximal_given_target=True,boundary_edges=int((degree==1).sum()),source_graph_max_distance_mm=float(D.max()*1000.),
      desired_ratio_at_10mm=[FRONT_REL,TEMP_REL,REAR_REL],transition_mm=10.,defined_zone_mm=30.,allocation_weight_error=float(np.max(np.abs(count-target))),
      old_uniform_area_error=float(np.max(np.abs(count-uniform))),old_uniform_guard_met=bool(np.max(np.abs(count-uniform))<2.),min_count_per_face=int(count.min()),zero_requested_target_faces=int((target==0.).sum()),
      distance_bands=bands,root_map_hash=digest(np.stack((old.strand_ids,kind.astype(np.int32),old.root_faces,rf),axis=1)),old_valid_count=int(valid.sum()))
    for q in (cap,faces,neigh,f,rear,edge,rf,retained,kind,D,target,count):q.setflags(write=False)
    return Transition(full,old,key,binding_digest(full),retained,kind,D,target,count),report

def check_transition(asset,transition,official):
    _,key=_source(asset,official)
    if not isinstance(transition,Transition) or key!=transition.fixed_source_key or transition.content!=binding_digest(transition.binding) or transition.binding.source_positions_id!=id(asset["positions"]):
        raise ValueError("Stale or mismatched root attachment; HOLD")
    return transition.binding
