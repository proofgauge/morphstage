"""Material-panel freedom contract for the real right-sleeve .20 boundary.
Diagnostic only: no new cut, fabric constants, skin correspondence,
rig, mesh, contact gate or garment geometry. Existing neutral material metric.
"""
from pathlib import Path
from collections import defaultdict
import argparse,heapq,json,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_rigid_material_yoke_seam as Y
import diagnose_independent_armhole_strip as U
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

EPS=1e-5 # numeric comparison only; no material allowance.
def boundaries(T):
    E=U.mesh_edges(T)
    adj=defaultdict(set)
    for (i,j),faces in E.items():
        if len(faces)==1: adj[i].add(j);adj[j].add(i)
    rem=set(adj);out=[]
    while rem:
        seed=min(rem);comp={seed};stack=[seed]
        while stack:
            i=stack.pop()
            for j in adj[i]-comp:comp.add(j);stack.append(j)
        rem-=comp
        if not all(len(adj[i])==2 for i in comp):raise ValueError("material opening not a simple topology cycle")
        path=[seed];previous=None;current=seed
        while True:
            candidate=min(adj[current]-({previous} if previous is not None else set()))
            if candidate==seed:break
            if candidate in path:raise ValueError("material opening traversal repeats")
            path.append(candidate);previous,current=current,candidate
        assert len(path)==len(comp)
        out.append(np.array(path,int))
    return out

def add_seam_graph(V,T,seam):
    Q=U.curve(seam,V);P=np.vstack([V,Q]);ids=np.arange(len(V),len(P),dtype=int)
    # Old edges and exact material segments cut within triangles. Adding
    # valid path segments cannot shorten beyond an actual material path.
    edges=set(U.mesh_edges(T))
    for i,(a,b) in zip(ids,seam["edges"]):
        edges.add(U.key(i,a));edges.add(U.key(i,b))
    edges|=U.ring_edges(ids)
    adj=[[] for _ in P]
    for a,b in sorted(edges):
        L=float(np.linalg.norm(P[a]-P[b]));assert L>0
        adj[a].append((b,L));adj[b].append((a,L))
    return P,ids,adj

def distances(adj,seed):
    D=np.full(len(adj),np.inf);P=np.full(len(adj),-1,int);D[seed]=0.;Q=[(0.,int(seed))]
    while Q:
        d,i=heapq.heappop(Q)
        if d!=D[i]:continue
        for j,w in adj[i]:
            v=d+w
            if v<D[j]:
                D[j]=v;P[j]=i;heapq.heappush(Q,(v,j))
    return D,P

def path_witness(prev,seed,target):
    p=[int(target)]
    while p[-1]!=seed:
        j=int(prev[p[-1]]);assert j>=0 and j not in p;p.append(j)
    return p[::-1]

def bound_displacements(A,B,AB):
    # Since a native material path from a_i to b_j cannot grow,
    # ||A_i-B_j||<=path budget is required. If A fixed and B free,
    # at least max_i(chord-path) relocation of old B_j is necessary.
    C=np.linalg.norm(A[:,None,:]-B[None,:,:],axis=2)
    deficit=C-AB;i,j=np.unravel_index(int(np.argmax(deficit)),deficit.shape)
    d=np.maximum(0.,deficit.max(0))
    return dict(pairs=int(deficit.size),violating_pairs=int((deficit>EPS).sum()),violating_target_points=int((d>EPS).sum()),
      maximum_required_relocation_mm=float(d.max()*1000),maximum_old_chord_mm=float(C[i,j]*1000),material_path_budget_mm=float(AB[i,j]*1000),
      worst_pair=[int(i),int(j)],raw_max_gap_mm=float(deficit.max()*1000)),d

def projected_bands(A,budgets,dirs):
    # Exact component-wise necessary bounds on any free material point;
    # all material anchor path-length balls are simultaneous.
    p=A@dirs.T
    lo=(p[:,None,:]-budgets[:,:,None]).max(0)
    hi=(p[:,None,:]+budgets[:,:,None]).min(0)
    return lo,hi

def tangent_requirements(A,R,S,rest,dirs):
    lo,hi=projected_bands(A,R,dirs)
    delta=S@dirs.T
    violation=np.maximum(lo-delta,delta-hi)
    raw_gap=lo-hi
    # With fixed stitch identities and exact rest chord l_i, the unit
    # tangent u_i of each seam segment can rotate but cannot follow an
    # arbitrary skin tangent. For neighbor bands, l_i*(u_i·v) lies in
    # [lo_{i+1}-hi_i, hi_{i+1}-lo_i].
    L=Y.seam_lengths(rest);old=np.roll(S,-1,axis=0)-S
    U0=old/np.linalg.norm(old,axis=1)[:,None]
    target=U0@dirs.T*L[:,None]
    lower=np.roll(lo,-1,axis=0)-hi;upper=np.roll(hi,-1,axis=0)-lo
    required=np.maximum(lower-target,target-upper)
    e=np.maximum(required,0)/L[:,None];e=np.clip(e,0.,2.)
    # |du·v|<=||du||=2sin(angle/2) gives a lower bound if
    # any feasible tangent exists; no exact angular solution claimed.
    deg=np.rad2deg(2*np.arcsin(e/2)).max(1)
    return dict(directions=int(len(dirs)),points_with_empty_axis_interval=int((raw_gap>EPS).any(1).sum()),
        maximum_empty_band_gap_mm=float(max(0.,raw_gap.max())*1000),points_old_outside_band=int((violation>EPS).any(1).sum()),
        maximum_old_coordinate_relocation_lower_bound_mm=float(max(0.,violation.max())*1000),
        edges_requiring_old_tangent_rotation=int((required>EPS).any(1).sum()),max_tangent_rotation_lower_bound_deg=float(deg.max()),
        necessary_only=True,may_be_empty_from_other_constraints=True)

def controls():
    A=np.array([[0.,0.,0.],[.1,0.,0.]])
    R=np.array([[.025],[.025]])
    lo,hi=projected_bands(A,R,np.eye(3))
    assert abs((lo-hi)[0,0]-.05)<1e-12
    d,v=bound_displacements(A,np.array([[.12,0.,0.]]),R)
    assert abs(v[0]-.095)<1e-12
    d0,_=bound_displacements(A,np.array([[.05,0.,0.]]),np.array([[.08],[.08]]));assert d0["violating_pairs"]==0
    # NOTE these are necessary geometric controls, not cloth simulation.
    print(json.dumps({"phase":"controls","impossible_bands":True,"mandatory_relocation":True,"positive_necessary_case":True}),flush=True)

def inspect(source,D0,ep,scene,state,draw):
    start=time.process_time()
    lo=M.evaluate(source,D0,ep,scene,state,False);hi=M.evaluate(source,D0,ep,scene,state,True)
    a,b,bind,frame,ring,aug,nodes,Tp,dist,L,seam,metric=Y.chart(source,lo,hi)
    loops=boundaries(Tp)
    # Topological opening from actual source: distal cut identified
    # by ID set, others report classification by neutral centroids.
    rec=[]
    for i,z in enumerate(loops):
        p=aug["rest"][z];c=p.mean(0)
        rec.append(dict(id=i,nodes=len(z),centroid_mm=(c*1000).tolist(),mean_height_mm=float(c[1]*1000),
                 perimeter_mm=Y.measure(p,p)["length_mm"],distal_cut=set(z)==set(nodes)))
    assert sum(r["distal_cut"] for r in rec)==1
    free=[r for r in rec if not r["distal_cut"]]
    print(json.dumps({"phase":"boundary_inventory","openings":rec},allow_nan=False),flush=True)
    # Expected sewn sport top: neck, torso hem, opposite cuff.
    # If topology differs, inventory alone prevents arbitrary classification.
    assert len(free)==3,rec
    neck=max(free,key=lambda r:r["mean_height_mm"])
    hem=min(free,key=lambda r:r["mean_height_mm"])
    other=next(r for r in free if r["id"] not in (neck["id"],hem["id"]))
    assert neck["mean_height_mm"]>other["mean_height_mm"]>hem["mean_height_mm"]
    opening={"neck":loops[neck["id"]],"torso_hem":loops[hem["id"]],"opposite_cuff":loops[other["id"]]}
    V,ids,adj=add_seam_graph(aug["rest"],Tp,seam)
    posed={lab:np.vstack([P,U.curve(seam,P)]) for lab,P in aug.items()}
    # Only original physical boundary and established ring points can
    # be anchors. The 109 intermediate sleeve-cap nodes are ALL free.
    target=np.concatenate([opening["neck"],opening["torso_hem"],opening["opposite_cuff"],ids])
    assert len(np.unique(target))==len(target)
    R=[];pred=[]
    for i in nodes:
        d,p=distances(adj,int(i));assert np.isfinite(d[target]).all()
        R.append(d[target]);pred.append(p)
    R=np.array(R);pred=np.array(pred)
    bounds={};idx=0
    for lab,z in {**opening,"cap":ids}.items():
        bounds[lab]=R[:,idx:idx+len(z)];idx+=len(z)
    # 13 undirected axes in {-1,0,1}³, deterministic, not fitted.
    import itertools
    ds=[q for q in itertools.product((-1,0,1),repeat=3) if any(q) and next(v for v in q if v)!=-1]
    dirs=np.array(ds,float);dirs/=np.linalg.norm(dirs,axis=1)[:,None]
    out={};marks={}
    for lab,e in (("lower",lo),("raised",hi)):
        P=posed[lab];A=P[nodes]
        skin=source["parts"]["skin"].reshape(-1,3).astype(int)
        bottom=next(v for v in e["layers"] if v["name"]=="bottom")
        bt=bottom["indices"].reshape(-1,3).astype(int)
        row={};marks[lab]={}
        for name,z in {**opening,"cap":ids}.items():
            r,shift=bound_displacements(A,P[z],bounds[name])
            i,j=r["worst_pair"];p=path_witness(pred[i],int(nodes[i]),int(z[j]))
            length=float(np.linalg.norm(np.diff(V[p],axis=0),axis=1).sum())
            assert abs(length-r["material_path_budget_mm"]/1000)<1e-10
            r["native_path_witness_nodes"]=p
            r["rest_metric"]=Y.measure(P[z],V[z])
            r["actual_old_body_finite"]=Y.finite_curve(P[z],e["body"],skin,Y.BODY)
            r["actual_old_bottom_finite"]=Y.finite_curve(P[z],bottom["posed"],bt,Y.LAYER)
            row[name]=r;marks[lab][name]=(z,shift)
        # Fixed distal ring only: don't falsely fix torso points.
        row["free_cap_only_distal_bounds"]=tangent_requirements(A,bounds["cap"],P[ids],V[ids],dirs)
        row["distal_metric"]=Y.measure(A,V[nodes])
        row["legacy_8_6_14_gate"]=M.assert_gate(e)
        out[lab]=row
    result=dict(phase="result",decision="HOLD_NECCESSARY_FREEDOM_ONLY",actual_source_and_pose_unchanged=True,
      neutral_topology_unchanged=True,distal_nodes=len(nodes),free_cap_nodes=len(ids),material_graph_nodes=len(V),material_graph_pairs=int(R.size),
      loops={n:next(r for r in rec if r["id"]==k["id"]) for n,k in (("neck",neck),("torso_hem",hem),("opposite_cuff",other))},
      boundary_free_not_skin_correspondence=True,require_stitch_identity_not_sliding=True,
      poses=out,cpu_seconds=float(time.process_time()-start))
    print(json.dumps(result,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64,hashlib
        from test_gnm_visual_diagnostic import _meshes,_project
        im=Image.new("RGB",(1000,790),(31,36,45));d=ImageDraw.Draw(im)
        d.text((12,8),"MATERIAL PANEL FREEDOM | ACTUAL GNM LOWER / 135° | NECESSARY ONLY",fill="white")
        d.text((12,25),"cyan: fixed .20; gray: old cap/openings; orange: mandatory free displacement, if any",fill="white")
        for i,(lab,e) in enumerate((("lower",lo),("raised",hi))):
            for j,yaw in enumerate((0.,-45.)):
                x=i*500;y=48+j*365
                rgb=_project(_meshes(e),yaw,width=500,height=600)[:340]
                im.paste(Image.fromarray(rgb),(x,y));d.text((x+5,y+342),f"{lab} / {yaw:.0f} deg",fill="white")
                angle=np.deg2rad(yaw);C=np.cos(angle);S=np.sin(angle);view=np.array([[C,0,-S],[0,1,0],[S,0,C]])
                scale=(600-16)/2
                def coord(P):
                    Q=P@view.T
                    return [(float(x+250+v[0]*scale),float(y+600-8-v[1]*scale)) for v in Q]
                def valid(q):return x<=q[0]<x+500 and y<=q[1]<y+340
                def line(P,color):
                    X=coord(P)
                    for k in range(len(X)):
                        u,v=X[k],X[(k+1)%len(X)]
                        if valid(u) and valid(v):d.line((u,v),fill=color,width=2)
                line(posed[lab][nodes],(48,235,240))
                for name,(z,shift) in marks[lab].items():
                    line(posed[lab][z],(185,185,185))
                    for q,s in zip(coord(posed[lab][z]),shift):
                        if s>EPS and valid(q):
                            size=2+min(4,float(s*50));d.ellipse((q[0]-size,q[1]-size,q[0]+size,q[1]+size),fill=(255,125,40))
        im.thumbnail((960,760));buf=BytesIO();im.save(buf,format="JPEG",quality=76,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old);D0,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D0,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
