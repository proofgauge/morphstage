"""Research-only separate display/simulation mesh with a fixed barycentric bind.

The display geometry is exactly a piecewise linear refinement; it creates
no new folds or simulation degrees of freedom. No raw arrays are exported.
"""
from __future__ import annotations
import argparse,hashlib,json,math,time,statistics,sys
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch
import numpy as np

# Exact prior hem comparison, avoiding an unverified alternate garment.
PRIOR_SHA="0567f4aea6c66d4f8acde87e1effbc7f7d056c9f0e30c3724fe2c3855048b580"
WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
ASSET={"body.bin":"860f98f37fd23a93f70e62ca99fba830a56ead1837cb11438e0cf1a06604512f","body.json":"4f3616dd8653223a9fe3c4bf2b2e10f712749699b0180173cab13fa17d9ba25d","rig.json":"2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017","parts.bin":"bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4"}
REST="9d03b280a40e9c360e10de81faff96a66680361d419e295759df43d8d0cd25b2"
POSED="3cc8e179c74dd7d00b9382ffffad39de43e45b3626ed7ccbcb84b08c538bda79"
TOPO="407a0049e7831cb526211634b9ce72e285cc5f174f6d01db4c6013730d463e6a"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def emit(k,v):print(k,json.dumps(v,sort_keys=True),flush=True)
def readonly(a,dtype=None):
    a=np.array(a,dtype=dtype,copy=True,order="C");a.setflags(write=False);return a

@dataclass(frozen=True)
class RenderProxy:
    # Stable coarse topology and immutable source provenance, one owner
    # for each display vertex. A child also retains its exact parent face.
    coarse_faces:np.ndarray
    source_vertex:np.ndarray
    source_face:np.ndarray
    midpoint_edges:np.ndarray
    vertex_owner:np.ndarray
    bary_numerator2:np.ndarray
    display_faces:np.ndarray
    child_parent:np.ndarray
    child_bary_numerator2:np.ndarray
    @property
    def coarse_count(self):return len(self.source_vertex)
    def transfer(self,positions,dtype=None):
        """One gather per endpoint; unchanged coarse vertices copied.
        Only the caller's render array returned. No simulation mutation.
        """
        p=np.asarray(positions)
        if p.shape!=(self.coarse_count,3) or p.dtype.kind!="f" or not np.isfinite(p).all():
            raise ValueError("finite same-topology Nx3 floating coordinates required")
        if np.abs(p).max(initial=0)>1e6:raise ValueError("bounded research coordinates required")
        result_dtype=np.dtype(dtype if dtype is not None else p.dtype)
        if result_dtype not in (np.dtype(np.float32),np.dtype(np.float64)):
            raise ValueError("float32/float64 output only")
        out=np.empty((self.coarse_count+len(self.midpoint_edges),3),dtype=result_dtype)
        out[:self.coarse_count]=p
        e=self.midpoint_edges
        # float64 intermediate, then one rounding to the requested format.
        out[self.coarse_count:]=(p[e[:,0]].astype(np.float64)+p[e[:,1]].astype(np.float64))*.5
        return out

def build_proxy(coarse_faces,source_vertex,source_face):
    f=np.asarray(coarse_faces);vid=np.asarray(source_vertex);fid=np.asarray(source_face)
    if (f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in "iu" or
        vid.ndim!=1 or fid.shape!=(len(f),) or vid.dtype.kind not in "iu" or fid.dtype.kind not in "iu"
        or len(f)==0 or len(vid)==0 or len(vid)>2**30 or len(f)>2**29
        or np.any(f<0) or np.any(f>=len(vid)) or np.any(vid<0) or np.any(fid<0)
        or len(np.unique(vid))!=len(vid) or len(np.unique(fid))!=len(fid)
        or len(np.unique(f))!=len(vid)):
        raise ValueError("invalid coarse topology or source identity")
    f=f.astype(np.int64);vs=np.sort(f,axis=1)
    if np.any(vs[:,1:]==vs[:,:-1]) or len(np.unique(vs,axis=0))!=len(f):
        raise ValueError("degenerate or duplicate topological face")
    # All edges canonical. Opposite orientation on shared manifold edges.
    directed=np.stack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]),axis=1).reshape(-1,2)
    edges,inv,cnt=np.unique(np.sort(directed,axis=1),axis=0,return_inverse=True,return_counts=True)
    winding=np.bincount(inv,weights=np.where(directed[:,0]<directed[:,1],1.,-1.))
    if np.any(cnt>2) or np.any(winding[cnt==2]!=0):raise ValueError("nonmanifold or inconsistent winding")
    mid=(len(vid)+inv).reshape(-1,3)
    # Fixed 2-denominator weights in each parent triangle's material
    # coordinate basis. Local vertices a,b,c,ab,bc,ca.
    local_ids=np.concatenate((f,mid),axis=1)
    W=np.array([[2,0,0],[0,2,0],[0,0,2],[1,1,0],[0,1,1],[1,0,1]],np.uint8)
    child=np.array([[0,3,5],[3,1,4],[5,4,2],[3,4,5]],np.int64)
    display=local_ids[:,child].reshape(-1,3);parents=np.repeat(np.arange(len(f)),4)
    local_b=np.broadcast_to(W[child],(len(f),4,3,3)).reshape(-1,3,3).copy()
    # Deterministic owner chosen by minimum actual source face identifier.
    owner=np.full(len(vid)+len(edges),-1,np.int64);weights=np.zeros((len(owner),3),np.uint8)
    for i in np.argsort(fid):
        loc=local_ids[i];k=owner[loc]<0
        owner[loc[k]]=i;weights[loc[k]]=W[k]
    assert np.all(owner>=0) and np.all(weights.sum(1)==2)
    # Canonical source supports from both owner and every child occurrence.
    # Integer equality, not distance-based nearest lookup.
    for i in range(len(f)):
        for j,k in enumerate(local_ids[i]):
            owner_support=sorted((int(v),int(w)) for v,w in zip(f[owner[k]],weights[k]) if w)
            local_support=sorted((int(v),int(w)) for v,w in zip(f[i],W[j]) if w)
            assert owner_support==local_support
    return RenderProxy(*(readonly(x) for x in (f,vid,fid,edges,owner,weights,display,parents,local_b)))

def geom_metrics(proxy,p):
    q=proxy.transfer(p,np.float64);F=proxy.coarse_faces;C=proxy.display_faces
    corners=p.astype(np.float64)[F];tri=q[C]
    n=np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])
    nn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    areas=np.linalg.norm(n,axis=1)/2;sub=np.linalg.norm(nn,axis=1)/2
    par=proxy.child_parent;assert np.all(areas>0) and np.all(sub>0)
    orientation=np.einsum("ij,ij->i",n[par],nn)
    area_error=float(np.abs(np.bincount(par,weights=sub,minlength=len(F))-areas).max())
    area_ratio_error=float(np.abs(sub/areas[par]-.25).max())
    assert np.all(orientation>0) and area_ratio_error<1e-10
    # Direct material-space evaluation, independent of global midpoint gather.
    ideal=np.einsum("tvc,tcx->tvx",proxy.child_bary_numerator2.astype(np.float64)*.5,corners[par])
    direct=float(np.abs(tri-ideal).max());assert direct<1e-12
    q32=proxy.transfer(p,np.float32);assert np.array_equal(q32[:proxy.coarse_count],p.astype(np.float32))
    maxround=float(np.linalg.norm(q32.astype(np.float64)-q,axis=1).max())
    # For the actual float32 source, midpoint arithmetic is exact in float64
    # and body-render float32 introduces only a measured conversion error.
    planar=abs(np.einsum("tvc,tc->tv",q32[C].astype(np.float64)-corners[par,0,None,:],
                             n[par]/np.linalg.norm(n[par],axis=1)[:,None]))
    # No full-body clearance guarantee follows from the small roundoff.
    return dict(area_m2=float(areas.sum()),display_area_m2=float(sub.sum()),
      max_parent_area_error_m2=area_error,quarter_area_ratio_error=area_ratio_error,
      max_barycentric_direct_error_m=direct,all_child_orientations_match=True,
      float32_rounding_max_m=maxround,float32_parent_plane_max_distance_m=float(planar.max()))

def topology(proxy,pins,hem):
    f=proxy.display_faces;D=np.stack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]),axis=1).reshape(-1,2)
    e,inv,c=np.unique(np.sort(D,axis=1),axis=0,return_inverse=True,return_counts=True)
    winding=np.bincount(inv,weights=np.where(D[:,0]<D[:,1],1.,-1.));assert np.all(c<=2) and np.all(winding[c==2]==0)
    mid=proxy.midpoint_edges;V=proxy.coarse_count
    cut=np.r_[pins,V+np.flatnonzero(np.isin(mid,pins).all(1))]
    bottom=np.r_[hem,V+np.flatnonzero(np.isin(mid,hem).all(1))]
    assert np.array_equal(np.unique(e[c==1]),np.sort(np.r_[cut,bottom]))
    bound=np.array([V+len(mid),len(e),len(f)])
    assert int(bound@[1,-1,1])==0
    return cut,bottom,dict(display_vertices=int(bound[0]),display_edges=int(bound[1]),display_faces=int(bound[2]),
      display_pin_boundary_count=len(cut),display_hem_boundary_count=len(bottom),euler=0,shared_edge_winding_exact=True)

def transform_test(proxy,raw):
    p=raw.astype(np.float64);q=proxy.transfer(p,np.float64)
    rng=np.random.default_rng(10578);max_aff=0.;max_rig=0.
    for i in range(32):
        A=rng.normal(size=(3,3))*.4+np.eye(3);b=rng.uniform(-.3,.3,3)
        g=p@A+b;d=proxy.transfer(g,np.float64)
        max_aff=max(max_aff,float(np.abs(d-(q@A+b)).max()))
        Q,_=np.linalg.qr(rng.normal(size=(3,3)))
        if np.linalg.det(Q)<0:Q[:,0]*=-1
        d=proxy.transfer(p@Q+b,np.float64)
        max_rig=max(max_rig,float(np.abs(d-(q@Q+b)).max()))
    const=np.tile([.125,-.75,1.25],(len(raw),1));ct=proxy.transfer(const,np.float64)
    assert np.array_equal(ct,np.tile(const[0],(len(q),1))) and max(max_rig,max_aff)<1e-12
    # Interpolate any common parent edge from either face; integer source
    # weights at eighths, constant vertex association for arbitrary poses.
    f=proxy.coarse_faces;edge_to_faces={}
    for i,(a,b,c) in enumerate(f):
        for u,v in ((a,b),(b,c),(c,a)):edge_to_faces.setdefault(tuple(sorted((u,v))),[]).append(i)
    edge_error=0.;sub_error=0.;n=0
    e0=proxy.midpoint_edges;edge_index={tuple(e):proxy.coarse_count+i for i,e in enumerate(e0)}
    for (a,b),parents in edge_to_faces.items():
        if len(parents)!=2:continue
        m=q[edge_index[a,b]]
        for k in range(9):
            frac=k/8
            w=[]
            for j in parents:
                W=np.zeros(3);W[np.where(f[j]==a)[0][0]]=1-frac;W[np.where(f[j]==b)[0][0]]=frac
                w.append(W@p[f[j]])
            edge_error=max(edge_error,float(abs(w[0]-w[1]).max()))
            d=p[a]*(1-2*frac)+m*(2*frac) if k<=4 else m*(2-2*frac)+p[b]*(2*frac-1)
            sub_error=max(sub_error,float(abs(d-w[0]).max()));n+=1
    assert edge_error<1e-12 and sub_error<1e-12
    # Invalid same-count shape, nonfinite and out-of-bounds input rejection.
    for v in (p[:1],p.copy()*np.nan,p.copy()+1e7):
        try:proxy.transfer(v)
        except ValueError:pass
        else:raise AssertionError("invalid input accepted")
    return dict(constant_exact=True,affine_trials=32,rigid_trials=32,
        max_affine_error_m=max_aff,max_rigid_error_m=max_rig,
        shared_edge_evaluations=n,max_two_parent_error_m=edge_error,max_subedge_parent_error_m=sub_error)

def benchmark(proxy,raw):
    # Same real source poses, repeated prebound array transfer only.
    # Includes finite validation/out allocation and no rendering/simulation.
    q=raw.copy();frames=np.stack([q+np.array([i*1e-5,0.,0.],np.float32) for i in range(16)])
    for a in frames:proxy.transfer(a)
    samples=[];reps=3200
    for j in range(5):
        st=time.perf_counter()
        for i in range(reps):out=proxy.transfer(frames[i%16],np.float32)
        samples.append((time.perf_counter()-st)*1e6/reps)
        assert out.shape==(proxy.coarse_count+len(proxy.midpoint_edges),3)
    return dict(repetitions_per_batch=reps,batches=len(samples),single_thread_us_median=statistics.median(samples),
        us_min_max=[min(samples),max(samples)],one_display_frame_position_bytes=out.nbytes,
        bind_topology_bytes=sum(getattr(proxy,k).nbytes for k in proxy.__dataclass_fields__),
        simulation_or_render_timing=False)

def load_exact_fixture(a):
    # Source-only input, matching the actual parent hem baseline and all
    # pinned source files from the prior experimental setup.
    b=a.prior.read_bytes();assert hashlib.sha256(b).hexdigest()==PRIOR_SHA
    import ast
    node=next(n for n in ast.parse(b).body if isinstance(n,ast.Assign) and
              any(isinstance(x,ast.Name) and x.id=="source_blobs" for x in n.targets))
    for name,want in ast.literal_eval(node.value).items():assert blob((a.runtime/name).read_bytes())==want
    sys.path.insert(0,str(a.runtime.resolve()/"blender"))
    from lib import character,plant
    from lib.gnm_io import load_gnm_asset
    from lib.scene import load_scene
    from lib.chiton_lower import SPEC
    assert all(sha(a.asset_dir/k)==want for k,want in ASSET.items())
    asset=load_gnm_asset(a.asset_dir);assert asset["manifest"]["sourceWeightsSha256"]==WEIGHTS
    assert (asset["manifest"]["vertexCount"],asset["manifest"]["triangleCount"],asset["manifest"]["jointCount"])==(37105,74000,64)
    scene=load_scene(a.runtime/"presets/studio_turntable.json")
    scene["character"]["outfit"]="greek_chiton";scene["character"]["wardrobe"]={"modesty_mode":"youtube_safe","fabric":"linen"}
    scene["animation"]["clip"]="idle";scene["wind"]={"strength":0.,"direction_deg":40.,"gust":0.,"turbulence":0.}
    observed={}
    def observe(body,normals,skin,layers,joints,names):
        observed["body"]=body.copy();return layers
    with patch.object(character,"get_asset",lambda:asset),patch.object(character,"resolve_garment_collisions",observe),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
        r=character.evaluate_character(scene,.36)
    assert r["wardrobe"]["modesty_mode"]=="youtube_safe" and np.array_equal(r["body"],observed["body"])
    lower=next(x for x in r["layers"] if x["name"]=="chiton_lower");N=SPEC["segments"];assert N==40 and SPEC["stacks"]==12
    first=3*N;vid=np.arange(first,len(lower["posed"]),dtype=np.int32);full=lower["indices"].reshape(-1,3);fid=np.flatnonzero(np.all(full>=first,axis=1))
    f=full[fid].astype(np.int32)-first;rest=lower["positions"][vid].copy();p=lower["posed"][vid].copy()
    assert len(p)==400 and len(f)==720
    assert hashlib.sha256(rest.tobytes()).hexdigest()==REST and hashlib.sha256(p.tobytes()).hexdigest()==POSED and hashlib.sha256(f.tobytes()).hexdigest()==TOPO
    emit("PROXY_EXACT_SOURCE",dict(file_sha256={k:sha(a.asset_dir/k) for k in ("body.bin","body.json","rig.json","parts.bin")},
        coarse_vertices=len(vid),coarse_faces=len(fid),source_vertex_min_max=[int(vid.min()),int(vid.max())],source_face_min_max=[int(fid.min()),int(fid.max())],
        rest_sha256=hashlib.sha256(rest.tobytes()).hexdigest(),posed_sha256=hashlib.sha256(p.tobytes()).hexdigest(),topology_sha256=hashlib.sha256(f.tobytes()).hexdigest(),
        exact_earlier_fixture_mesh=True,body_unchanged=True))
    return rest,p,f,vid,fid,N

def invalid_topology_test():
    f=np.array([[0,1,2],[1,3,2]],np.int32);v=np.arange(4);ids=np.arange(2)
    p=build_proxy(f,v,ids);assert len(p.display_faces)==8
    bad=[(f.astype(float),v,ids),(f,v,[1,1]),(f,[0,1,1,3],ids),
         (np.array([[0,0,2],[1,3,2]]),v,ids),
         (np.array([[0,1,2],[1,2,3]]),v,ids),
         (np.array([[0,1,2],[1,3,4]]),v,ids),
         (np.array([[0,1,2],[0,1,2]]),np.arange(3),ids),
         (np.array([[0,1,2],[1,0,3],[0,1,4]]),np.arange(5),np.arange(3))]
    for x,y,z in bad:
        try:build_proxy(x,y,z)
        except ValueError:pass
        else:raise AssertionError("invalid topology accepted")
    emit("PROXY_INVALID_TOPOLOGY",dict(rejected=len(bad),valid_two_faces=True))
def main():
    st=time.perf_counter();p=argparse.ArgumentParser()
    for k in ("runtime","asset-dir","prior"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();invalid_topology_test();rest,posed,f,vid,fid,N=load_exact_fixture(a)
    st0=time.perf_counter();proxy=build_proxy(f,vid,fid);bind_s=time.perf_counter()-st0
    assert np.array_equal(proxy.source_vertex,vid) and np.array_equal(proxy.source_face,fid)
    before=[hashlib.sha256(x.tobytes()).hexdigest() for x in (rest,posed,f,vid,fid)]
    cut,bottom,info=topology(proxy,np.arange(N),np.arange(len(vid)-N,len(vid)));emit("PROXY_TOPOLOGY",info)
    for k,g in (("rest",rest),("posed",posed)):emit("PROXY_LINEAR "+k,geom_metrics(proxy,g))
    emit("PROXY_TRANSFORMS",transform_test(proxy,posed))
    emit("PROXY_PERFORMANCE",dict(bind_s=bind_s,**benchmark(proxy,posed)))
    after=[hashlib.sha256(x.tobytes()).hexdigest() for x in (rest,posed,f,vid,fid)];assert before==after
    emit("PROXY_RESULT",dict(coarse_simulation_geometry_untouched=True,render_only_transfer_verified=True,
        no_new_surface_detail=True,no_smoothing_candidate_no_render_no_cloth_quality_claim=True,elapsed_s=time.perf_counter()-st))
if __name__=="__main__":main()
