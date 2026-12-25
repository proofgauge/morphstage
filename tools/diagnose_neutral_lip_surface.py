"""Read-only neutral GNM oral surface classification, no deformer or new pose.

Original strict/sensitive finite triangle pair identities are reused in meters.
Additional geometry in millimeters, local translation only, quantifies finite
intersection segments and opposed upper/lower face height gaps. Open source
patches are not separate tissue solids. No clinical volumes are inferred.
"""
from __future__ import annotations
import argparse,ast,hashlib,json,time
from collections import Counter,defaultdict,deque
from pathlib import Path
import numpy as np
SHA={
 "body.bin":"5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7",
 "body.json":"f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b"}
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
BASE="23af18dfc4d1536fd2f43637fc98df574e78aebf4305c34652d208ac157345a0"
TRI="c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"
HELPER="96920ba888245ef27cb00f1a8ab5fa840de749b4"
PREDICATE="c1e3941bc632f4545b1fef5c296e2fa396403e77"

def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def fn(p,name,want):
    b=p.read_bytes();assert blob(b)==want
    node=next(n for n in ast.parse(b).body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={"np":np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),"exec"),ns);return ns[name]
def emit(name,data):print(name,json.dumps(data,sort_keys=True),flush=True)
def q(v):
    a=np.asarray(v,np.float64)
    return np.quantile(a,[0,.5,.95,1]).tolist() if len(a) else []
def edge_rows(f):return np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
def graph(edges):
    D=defaultdict(set)
    for a,b in edges:D[int(a)].add(int(b));D[int(b)].add(int(a))
    return D
def components(D):
    left=set(D);out=[]
    while left:
        s=left.pop();seen={s};todo=[s]
        while todo:
            for j in D[todo.pop()]:
                if j in left:left.remove(j);seen.add(j);todo.append(j)
        out.append(seen)
    return out
def topology(t,ids):
    f=t[ids];direct=edge_rows(f);sorted_e=np.sort(direct,axis=1)
    e,inv,c=np.unique(sorted_e,axis=0,return_inverse=True,return_counts=True)
    b=e[c==1];D=graph(b);g=graph(e)
    d=np.bincount(inv,weights=np.where(direct[:,0]<direct[:,1],1.,-1.))
    return dict(vertices=len(np.unique(f)),faces=len(f),edges=len(e),boundary_edges=len(b),
                boundary_components=len(components(D)),boundary_degrees=dict(Counter(map(len,D.values()))),
                components=len(components(g)),nonmanifold_edges=int((c>2).sum()),
                inconsistent_interior_orientation_edges=int(((c==2)&(d!=0)).sum()),
                euler=len(np.unique(f))-len(e)+len(f))
def hops(t,region,other):
    e=np.unique(np.sort(edge_rows(t),axis=1),axis=0)
    bridge=e[region[e].any(1)&other[e].any(1)]
    seeds=np.unique(bridge[region[bridge]])
    D=graph(e[region[e].all(1)]);h={int(i):0 for i in seeds};todo=deque(h)
    while todo:
        i=todo.popleft()
        for j in D[i]:
            if j not in h:h[j]=h[i]+1;todo.append(j)
    assert len(h)==region.sum()
    return np.array([h.get(i,-1) for i in range(len(region))]),len(seeds)
def normal(p):
    n=np.cross(p[1]-p[0],p[2]-p[0]);L=np.linalg.norm(n);assert L>0
    return n/L
def segment_points(p,Q,n):
    # Intersect each finite edge with the other plane and validate that
    # the point lies in the other finite triangle (inclusive barycentrics).
    out=[];d=(p-Q[0])@n
    A=np.stack((Q[1]-Q[0],Q[2]-Q[0]),axis=1)
    pinv=np.linalg.solve(A.T@A,A.T)
    for i,j in ((0,1),(1,2),(2,0)):
        den=d[i]-d[j]
        if den==0:continue
        s=d[i]/den
        if not -1e-10<=s<=1+1e-10:continue
        v=p[i]+s*(p[j]-p[i]);u,w=pinv@(v-Q[0])
        if u>=-1e-10 and w>=-1e-10 and u+w<=1+1e-10:out.append(v)
    return out
def crossing(P,Q):
    p,q=normal(P),normal(Q)
    x=segment_points(P,Q,q)+segment_points(Q,P,p)
    if len(x)<2:return 0.,float(np.dot(p,q)),0.
    x=np.asarray(x)
    # For noncoplanar triangles the farthest two valid points define the
    # intersection segment. This is observation only, no pair removed.
    L=float(np.max(np.linalg.norm(x[:,None]-x[None],axis=-1)))
    # Positive and negative plane sides; finite intersection already known.
    a=(P-Q[0])@q;b=(Q-P[0])@p
    margin=float(min(-a.min(),a.max(),-b.min(),b.max()))
    return L,float(np.clip(p@q,-1,1)),margin
def clip(poly,fn):
    out=[]
    if not len(poly):return np.empty((0,2))
    for A,B in zip(poly,np.roll(poly,-1,axis=0)):
        a,b=fn(A),fn(B)
        if a>=0:out.append(A)
        if (a>=0)!=(b>=0):out.append(A+a/(a-b)*(B-A))
    return np.array(out,dtype=float).reshape(-1,2)
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def area(p):
    return abs(float(sum(cross2(a,b) for a,b in zip(p,np.roll(p,-1,axis=0)))))*.5
def vertical_gap(P,Q):
    # Only upper-bottom and lower-top surfaces, with a predeclared
    # projection conditioning guard |n_y| >= .25. No tangent pair
    # is reclassified or dropped from strict contact identities.
    a,b=normal(P),normal(Q)
    if not(a[1]<=-.25 and b[1]>=.25):return None
    p=P[:,[0,2]];q=Q[:,[0,2]]
    sign=np.sign(cross2(q[1]-q[0],q[2]-q[0]));assert sign
    r=p
    for A,B in zip(q,np.roll(q,-1,axis=0)):r=clip(r,lambda v:sign*cross2(B-A,v-A))
    if len(r)<3 or area(r)<=1e-12:return None
    def y(V,n,v):return V[0,1]-(n[[0,2]]@(v-V[0,[0,2]]))/n[1]
    def gap(v):return y(P,a,v)-y(Q,b,v)
    vals=np.array([gap(v) for v in r])
    # Affine gap reaches extrema at projected polygon vertices.
    neg=clip(r,lambda v:-gap(v))
    return float(vals.min()),float(vals.max()),area(r),area(neg)

def summarize(p,t,A,B,hit,pairsets,hop=None):
    p0,p1=pairsets(p,t,A,B,hit);assert p0==p1
    # Retain original strict identity and the exact A/B order.
    aa=set(A.tolist());bb=set(B.tolist());assert not aa&bb
    ids=[(a,b) if a in aa else (b,a) for a,b in sorted(p0)]
    assert all(a in aa and b in bb for a,b in ids)
    # Translate to local mm for stable segment and area calculation.
    g=(p.astype(np.float64)-p[t[A[0],0]].astype(np.float64))*1000
    L=[];dot=[];strong=[];gaps=[];rim=[]
    for a,b in ids:
        U,V=g[t[a]],g[t[b]]
        l,d,s=crossing(U,V);L.append(l);dot.append(d);strong.append(s)
        if hop is not None:
            gaps.append(vertical_gap(U,V))
            rim.append((min(hop[0][t[a]]),min(hop[1][t[b]])))
    ang=np.degrees(np.arccos(np.abs(dot))) if len(dot) else np.array([])
    rec=dict(source_faces=[len(A),len(B)],pairs=[len(p0),len(p1)],
             segment_length_mm_min_median_p95_max=q(L),segment_sum_mm=float(sum(L)),
             nonzero_segment_count=int((np.array(L)>1e-6).sum()),
             both_plane_sides_beyond_1nm_count=int((np.array(strong)>1e-6).sum()),
             both_plane_sides_beyond_1um_count=int((np.array(strong)>.001).sum()),
             both_plane_sides_beyond_10um_count=int((np.array(strong)>.01).sum()),
             plane_side_margin_mm_min_median_p95_max=q(strong),
             plane_angle_deg_min_median_p95_max=q(ang),opposing_oriented_normal_count=int((np.array(dot)<0).sum()),
             angle_over_15_deg_count=int((ang>15).sum()))
    if hop is not None:
        a=np.asarray([x for x in gaps if x is not None]).reshape(-1,4)
        C=Counter((int(u),int(v)) for u,v in rim)
        rec.update(rim_hop_pair_counts={f"{u}/{v}":n for (u,v),n in C.items()},
          projected_opposed_face_pairs=len(a),
          opposed_local_gap_min_mm_min_median_p95_max=q(a[:,0]),
          opposed_local_gap_max_mm_min_median_p95_max=q(a[:,1]),
          strict_negative_and_positive_affine_gap_pairs=int(((a[:,0]<-1e-6)&(a[:,1]>1e-6)).sum()),
          projected_overlap_pair_area_sum_mm2=float(a[:,2].sum()),
          projected_negative_gap_pair_area_sum_mm2=float(a[:,3].sum()))
    return rec,p0

def hard_boundary(t,F):
    e,c=np.unique(np.sort(edge_rows(t[F]),axis=1),axis=0,return_counts=True)
    b=e[c==1];D=graph(e);h={int(i):0 for i in np.unique(b)};todo=deque(h)
    while todo:
        i=todo.popleft()
        for j in D[i]:
            if j not in h:h[j]=h[i]+1;todo.append(j)
    assert set(h)==set(np.unique(t[F]))
    return b,h
def hard_crossing_boundary_distances(p,t,A,F,b,h,pairs,gum):
    aset=set(A.tolist());fset=set(F.tolist());ids=[(i,j) if i in aset else (j,i) for i,j in sorted(pairs) if i in fset or j in fset]
    assert all(i in aset and j in fset for i,j in ids)
    g=(p.astype(np.float64)-p[t[A[0],0]])*1000
    a,c=g[b[:,0]],g[b[:,1]];e=c-a;length=(e*e).sum(1);assert np.all(length>0)
    distances=[];mid_distances=[];depth=[];counts=Counter()
    def dist(x):
        u=np.clip(((x-a)*e).sum(1)/length,0.,1.)
        return float(np.linalg.norm(x-(a+u[:,None]*e),axis=1).min())
    for i,j in ids:
        U,V=g[t[i]],g[t[j]]
        pts=np.array(segment_points(U,V,normal(V))+segment_points(V,U,normal(U)))
        # Intersections are on a line. Use true finite ends, not
        # face vertices or the contact coordinate projected to the rim.
        r,s=np.unravel_index(np.linalg.norm(pts[:,None]-pts[None],axis=-1).argmax(),(len(pts),len(pts)))
        x,y=pts[r],pts[s];depth.append(min(h[int(k)] for k in t[j]));counts[depth[-1]]+=1
        distances.append(min(dist(x),dist(y)));mid_distances.append(dist((x+y)*.5))
    return dict(pairs=len(ids),hard_boundary_vertices=len(np.unique(b)),
      boundary_vertices_gum_flagged=int(gum[np.unique(b)].sum()),
      hit_hard_face_min_boundary_hops=dict(counts),hard_faces_hit_off_boundary=int((np.array(depth)>0).sum()),
      crossing_end_nearest_boundary_min_mm_min_median_p95_max=q(distances),
      crossing_mid_nearest_boundary_mm_min_median_p95_max=q(mid_distances),
      mid_more_than_1mm_from_boundary_count=int((np.array(mid_distances)>1).sum()))
def selftest(hit):
    # Tangent coplanar patches do not satisfy the legacy proper crossing.
    p=np.array([[0.,0.,0.],[1.,0.,0.],[0.,0.,1.]])
    q=p[[0,2,1]]
    assert not hit(p[None]*.001,q[None]*.001,1e-12)[0]
    # Test opposed finite planes with a known sign-changing gap on overlap.
    q=np.array([[0.,-.3,0.],[0.,-.3,1.],[1.,.7,0.]])
    assert normal(p)[1]<0 and normal(q)[1]>0
    v=vertical_gap(p,q);assert np.allclose(v[:3],[-.7,.3,.5],atol=1e-10)
    assert abs(v[3]-.245)<1e-10
    L,d,s=crossing(p,q);assert abs(L-.7)<1e-10 and s>0
    ideal=q.copy();ideal[:,1]=0.;assert np.allclose(vertical_gap(p,ideal)[:2],[0.,0.])
    # Nonzero negative area is only an observation; no acceptance here.

def main():
    st=time.perf_counter();p=argparse.ArgumentParser()
    for k in ("weights","asset-dir","render-base","pair-source","oral-probe"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    assert sha(a.weights)==WEIGHTS and all(sha(a.asset_dir/k)==v for k,v in SHA.items())
    with np.load(a.weights,allow_pickle=False) as z:
        assert str(z["version"])=="4.0" and str(z["variant"])=="body"
        raw=z["template_vertex_positions"];t=z["triangles"];G=z["vertex_groups"];names=z["vertex_group_names"].tolist()
    assert hashlib.sha256(t.tobytes()).hexdigest()==TRI and t.shape==(74000,3)
    def M(k):return G[names.index(k)]>0
    manifest=json.loads((a.asset_dir/"body.json").read_text());b=(a.asset_dir/"body.bin").read_bytes()
    def read(k,dtype):
        c=manifest["chunks"][k]
        return np.frombuffer(b[c["offset"]:c["offset"]+c["bytes"]],dtype=dtype).reshape(c["shape"])
    exported=read("positions","<f4");assert np.array_equal(t,read("indices","<u4").reshape(-1,3))
    with np.load(a.render_base,allow_pickle=False) as z:actor=z["base"]
    assert hashlib.sha256(actor.tobytes()).hexdigest()==BASE and actor.shape==raw.shape
    hit=fn(a.pair_source,"triangles_hit",PREDICATE);pairsets=fn(a.oral_probe,"pairsets",HELPER);selftest(hit)
    idx=lambda m:np.flatnonzero(m[t].all(1))
    upper,lower=M("upper_lip"),M("lower_lip");ms=M("mouth_sock");skin=M("skin");ext=M("skin_exterior")
    hard=M("teeth");gum=M("gums")
    U,L,MS,S,UR,LR=[idx(x) for x in (upper,lower,ms,skin,M("upper_lip_region"),M("lower_lip_region"))]
    uh,lh=M("upper_teeth_and_gums"),M("lower_teeth_and_gums")
    ud,ld=idx(uh),idx(lh);ht_u,ht_l=idx(uh&hard),idx(lh&hard)
    d=np.r_[ud,ld];dh=np.r_[ht_u,ht_l];dg=np.r_[idx(uh&gum),idx(lh&gum)]
    assert not np.intersect1d(dh,dg).size
    dm=np.setdiff1d(d,np.r_[dh,dg]);tongue=idx(M("tongue"))
    hu,nu=hops(t,upper,ms);hl,nl=hops(t,lower,ms)
    print("NEUTRAL_SOURCE_IDENTITY",json.dumps(dict(rim_seed_counts=[nu,nl],lip_both_groups_overlap=int((upper&lower).sum()),
           lip_outside_exterior=[int((upper&~ext).sum()),int((lower&~ext).sum())],
           lip_skin_faces=[int(np.isin(U,S).sum()),int(np.isin(L,S).sum())],
           mouth_sock_outside_skin=int((ms&~skin).sum()),mouth_sock_exterior_overlap=int((ms&ext).sum()),
           raw_to_export_lips_socket_teeth_tongue_exact=bool(np.array_equal(raw[upper|lower|ms|uh|lh|M("tongue")],exported[upper|lower|ms|uh|lh|M("tongue")])),
           teeth_group_overlap_vertices=int((hard&gum).sum()),dental_groups_faces=[len(dh),len(dg),len(dm)]),sort_keys=True),flush=True)
    for k,F in (("upper_lip",U),("lower_lip",L),("mouth_sock",MS),("whole_skin_component",S),
                ("upper_dental_composite",ud),("lower_dental_composite",ld),
                ("upper_hard_teeth",ht_u),("lower_hard_teeth",ht_l),("tongue",tongue)):
        emit("NEUTRAL_TOPOLOGY "+k,topology(t,F))
    # All arrays are private. Only observations, no vertices or poses saved.
    outcomes={}
    boundaries={k:hard_boundary(t,F) for k,F in (("upper",ht_u),("lower",ht_l))}
    for label,g in (("raw",raw),("export",exported),("actor",actor)):
        v,base=summarize(g,t,U,L,hit,pairsets,(hu,hl));emit("NEUTRAL_LIP_CROSS "+label,v)
        assert len(base)==143 and v["nonzero_segment_count"]==143
        out={"lips":base}
        for k,A,B in (("literal_lips_hard",np.r_[U,L],dh),("broad_lips_hard",np.union1d(UR,LR),dh),
                      ("cheeks_hard",idx(M("left_cheek_region")|M("right_cheek_region")),dh),
                      ("hard_upper_lower",ht_u,ht_l),("all_upper_lower_dental",ud,ld),
                      ("sock_hard",MS,dh),("sock_gums_only",MS,dg),("sock_mixed_dental_faces",MS,dm),
                      ("tongue_hard",tongue,dh),("tongue_gums_only",tongue,dg),("tongue_mixed_dental_faces",tongue,dm)):
            assert len(A)
            v,s=summarize(g,t,A,B,hit,pairsets);emit("NEUTRAL_DENTAL_CROSS "+label+" "+k,v);out[k]=s
        for k,F in (("upper",ht_u),("lower",ht_l)):
            b,h=boundaries[k];emit("NEUTRAL_HARD_BOUNDARY "+label+" "+k,hard_crossing_boundary_distances(g,t,MS,F,b,h,out["sock_hard"],gum))
        outcomes[label]=out
    assert outcomes["raw"]==outcomes["export"]
    same=outcomes["raw"]["lips"]&outcomes["actor"]["lips"]
    emit("NEUTRAL_RESULT",dict(raw_and_export_pair_identity_exact=True,raw_actor_lip_same_pairs=len(same),
      all_strict_pairs_retained=True,no_separate_lip_volume_identified=True,no_change_no_candidate=True,
      selected_closed_lip_pose_needs_apposition_not_validated_by_crossing=True,elapsed_s=time.perf_counter()-st))
if __name__=="__main__":main()
