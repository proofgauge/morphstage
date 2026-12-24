"""One independently specified sleeve-cap strip sewing prerequisite on real GNM.

Use the established material .20 ring (not the skin section), cut the
garment chart topologically, build a cloth-geodesic armhole attachment
contour of one declared developed reach, and test a single flat annular
strip (ours) with fixed material seams at both actual poses. No arbitrary
new skin shell, no body change, no contacted material projection,
no full candidate mesh unless the sewing prerequisites can be met.
"""
from pathlib import Path
import argparse,json,sys,heapq,hashlib,base64
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_sleeve_material_sections as D
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm

EPS=1e-5 # same numeric comparison band for lengths, not fabric allowance
LEVEL_EPS=1e-10
def key(a,b):return (min(int(a),int(b)),max(int(a),int(b)))
def mesh_edges(T):
    result=defaultdict(list)
    for k,f in enumerate(T):
        for i,j in ((0,1),(1,2),(2,0)):result[key(f[i],f[j])].append(k)
    return result
def ring_edges(nodes):
    return {key(nodes[i],nodes[(i+1)%len(nodes)]) for i in range(len(nodes))}
def area(V,T):
    return .5*np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)

def split_ring(T,points,ring):
    """Cut original CLOTH material triangles by the existing .20 loop.
    Both sides retain exactly interpolated edges; no body ring used.
    Returns identical planar triangle cover and original-face provenance.
    """
    T=np.asarray(T,int);orig_count=len(next(iter(points.values())))
    E=ring["edges"];f=ring["weights"]
    mapping={tuple(map(int,e)):orig_count+i for i,e in enumerate(E)}
    aug={k:np.vstack([P.astype(float),P[E[:,0]].astype(float)*(1-f[:,None])+P[E[:,1]].astype(float)*f[:,None]]) for k,P in points.items()}
    nodes=np.arange(orig_count,orig_count+len(E),dtype=int);cuts=ring_edges(nodes)
    triangles=[];ids=[]
    for k,tri in enumerate(T):
        poly=[];new=[]
        for i in range(3):
            a,b=tri[i],tri[(i+1)%3];poly.append(int(a))
            j=mapping.get(key(a,b))
            if j is not None:poly.append(j);new.append(j)
        if not new:
            triangles.append(tuple(tri));ids.append(k);continue
        if len(new)!=2:raise ValueError("material loop does not cut triangle in two edges")
        i,j=sorted(poly.index(n) for n in new)
        for polygon in (poly[i:j+1],poly[j:]+poly[:i+1]):
            for a in range(1,len(polygon)-1):
                triangles.append((polygon[0],polygon[a],polygon[a+1]));ids.append(k)
    Tnew=np.asarray(triangles,int);ids=np.asarray(ids,int)
    Enew=mesh_edges(Tnew)
    if not all(len(Enew.get(k,[]))==2 for k in cuts):raise ValueError("cut seam not two-sided manifold")
    conservation={}
    for lab,P in points.items():
        a=area(P.astype(float),T)
        b=np.bincount(ids,weights=area(aug[lab],Tnew),minlength=len(T))
        err=float(abs(a-b).max())
        assert err<1e-12, (lab,err)
        conservation[lab]=err
    return aug,Tnew,ids,nodes,cuts,conservation

def components(T,cut):
    e=mesh_edges(T);adj=[set() for _ in T]
    for k,faces in e.items():
        if k in cut:continue
        for f in faces:
            adj[f].update(set(faces)-{f})
    visited=np.full(len(T),-1,int);comps=[]
    for seed in range(len(T)):
        if visited[seed]>=0:continue
        j=len(comps);queue=[seed];used=[]
        while queue:
            f=queue.pop()
            if visited[f]>=0:continue
            visited[f]=j;used.append(f)
            queue.extend(k for k in adj[f] if visited[k]<0)
        comps.append(np.asarray(sorted(used),int))
    return comps,visited,e

def material_distance(V,T,seeds):
    adj=defaultdict(list)
    for i,j in mesh_edges(T):
        L=float(np.linalg.norm(V[i]-V[j]))
        if L<=1e-12:raise ValueError("zero material edge")
        adj[i].append((j,L));adj[j].append((i,L))
    dist=np.full(len(V),np.inf);prev=np.full(len(V),-1,int)
    q=[]
    for v in sorted(seeds):dist[v]=0.;heapq.heappush(q,(0.,int(v)))
    while q:
        d,v=heapq.heappop(q)
        if d!=dist[v]:continue
        for j,l in sorted(adj[v]):
            c=d+l
            if c<dist[j]:
                dist[j]=c;prev[j]=v;heapq.heappush(q,(c,j))
    return dist,prev

def contour(V,T,dist,L):
    """Discrete material graph-distance level set, linearly interpolated
    across garment triangles. No claim exact continuous geodesic."""
    d=dist-L;D0=d[T]
    assert np.isfinite(D0).all()
    near=(abs(D0)<=LEVEL_EPS).any(1)
    relevant=(D0.min(1)<=LEVEL_EPS)&(D0.max(1)>=-LEVEL_EPS)
    active=(D0.min(1)<-LEVEL_EPS)&(D0.max(1)>LEVEL_EPS)&~near
    nodes={};adj=defaultdict(set);dup=0
    for tri in T[active]:
        es=[]
        for i,j in ((0,1),(1,2),(2,0)):
            a,b=key(tri[i],tri[j])
            if d[a]*d[b]<0:
                t=d[a]/(d[a]-d[b]);nodes[(a,b)]=float(t);es.append((a,b))
        assert len(es)==2
        a,b=es
        if b in adj[a]:dup+=1
        adj[a].add(b);adj[b].add(a)
    rem=set(adj);paths=[];bad=0
    while rem:
        seed=min(rem);stack=[seed];group=set()
        while stack:
            k=stack.pop()
            if k in group:continue
            group.add(k);stack.extend(adj[k]-group)
        rem-=group
        ends=sorted(k for k in group if len(adj[k])==1)
        closed=all(len(adj[k])==2 for k in group)
        if not closed and (len(ends)!=2 or any(len(adj[k])>2 for k in group)):
            bad+=1;continue
        seed=min(group) if closed else ends[0];path=[seed];prev=None;cur=seed
        while True:
            nxt=adj[cur]-({prev} if prev is not None else set())
            if not nxt:break
            j=min(nxt)
            if j==seed:break
            if j in path:raise AssertionError("unexpected contour graph")
            path.append(j);prev,cur=cur,j
        assert len(path)==len(group)
        E=np.asarray(path,int);w=np.array([nodes[k] for k in path])
        paths.append(dict(edges=E,weights=w,closed=closed))
    return paths,dict(plane_numeric_hits=int((near&relevant).sum()),duplicate_segments=dup,nonmanifold_components=bad,crossed_material_faces=int(active.sum()),closed=sum(p["closed"] for p in paths),open=sum(not p["closed"] for p in paths))

def curve(path,P):
    E=path["edges"];w=path["weights"]
    return P[E[:,0]]*(1-w[:,None])+P[E[:,1]]*w[:,None]
def length(P,closed):
    q=np.roll(P,-1,axis=0)-P if closed else np.diff(P,axis=0)
    return float(np.linalg.norm(q,axis=1).sum())
def path_data(path,points):
    data={}
    for lab,P in points.items():
        X=curve(path,P);data[lab]=dict(length_mm=length(X,path["closed"])*1000,nodes=len(X))
    return data

def arc_chart(curves,frame):
    """One fixed correspondence in neutral material arclength.
    Anchor the existing material loops along anterior axis, orient
    to a consistent signed projected winding; never use skin ring.
    """
    rest=curves["rest"];uv=D.project(rest,frame)
    first=int(np.argmax(uv[:,0]))
    order=np.roll(np.arange(len(rest)), -first)
    if D.area2(uv[order])<0:order=np.concatenate([order[:1],order[:0:-1]])
    X={lab:P[order] for lab,P in curves.items()}
    d=np.linalg.norm(np.roll(X["rest"],-1,axis=0)-X["rest"],axis=1)
    if (d<=1e-12).any():raise ValueError("degenerate seam segment")
    s=np.r_[0.,np.cumsum(d)]/d.sum()
    return X,s,float(d.sum())
def sample(X,s,U):
    P=np.vstack([X,X[:1]])
    return np.stack([np.interp(U,s,P[:,i]) for i in range(3)],axis=1)
def vertex_to_closed_curve_max(P,Q):
    """Independent conservative lower bound on best possible point
    correspondence: for each sampled vertex of one seam, minimize over
    every finite segment of the other closed seam. The max over sampled
    points is a necessary reach for any correspondence, not exact
    continuous Hausdorff distance."""
    V=np.roll(Q,-1,axis=0)-Q
    vv=np.einsum("ij,ij->i",V,V);assert (vv>0).all()
    d=P[:,None,:]-Q[None,:,:]
    t=np.clip(np.einsum("nki,ki->nk",d,V)/vv[None,:],0.,1.)
    distance=np.linalg.norm(d-t[:,:,None]*V[None,:,:],axis=2).min(1)
    return float(distance.max())

def strip_conditions(distal,prox,points,frame,L):
    """One uniform developed meridional strip with perimeter-defined
    flat annular sector. Explicit ours; necessary sewing conditions
    and endpoint chord tests on fixed material correspondences. No
    inferred cloth material stiffness, no physical shape solve."""
    D0={lab:curve(distal,P) for lab,P in points.items()};P0={lab:curve(prox,P) for lab,P in points.items()}
    A,sa,ca=arc_chart(D0,frame);B,sb,cb=arc_chart(P0,frame)
    U=np.unique(np.r_[sa[:-1],sb[:-1]])
    # Uniform slant length L, no change to existing .20 circumference.
    # Two circular sewn arcs of measured material seam circumferences:
    # alpha*(r_b-r_a)=cb-ca, |r_b-r_a|=L.
    alpha=abs(cb-ca)/L;rectangular=alpha<1e-10
    shape=dict(developed_reach_mm=L*1000,distal_hem_perimeter_mm=ca*1000,
        bodice_attachment_perimeter_mm=cb*1000,flat_sector_angle_rad=alpha,
        flat_sector_nonoverlap_necessary=bool(alpha<=2*np.pi+1e-12),
        rectangular_limit=bool(rectangular),inner_radius_mm=None if rectangular else min(ca,cb)/alpha*1000,
        outer_radius_mm=None if rectangular else max(ca,cb)/alpha*1000,ours_uniform_strip_not_real_pattern=True)
    rows={};impossible=False
    for lab in ("lower","raised"):
        a=sample(A[lab],sa,U);b=sample(B[lab],sb,U)
        chord=np.linalg.norm(a-b,axis=1);req=float(chord.max())
        # The fixed attached boundary itself must preserve its developed
        # arc lengths in this no-stretch seam design. Total perimeter alone
        # being unchanged cannot establish each seam edge.
        da=np.linalg.norm(np.roll(A[lab],-1,axis=0)-A[lab],axis=1)
        db=np.linalg.norm(np.roll(B[lab],-1,axis=0)-B[lab],axis=1)
        d0=np.linalg.norm(np.roll(A["rest"],-1,axis=0)-A["rest"],axis=1)
        b0=np.linalg.norm(np.roll(B["rest"],-1,axis=0)-B["rest"],axis=1)
        error_a=abs(da-d0);error_b=abs(db-b0);shortage=req-L
        arbitrary_lower=max(vertex_to_closed_curve_max(A[lab],B[lab]),vertex_to_closed_curve_max(B[lab],A[lab]))
        row=dict(correspondences=len(U),max_required_chord_mm=req*1000,max_uniform_length_shortage_mm=max(0.,shortage)*1000,
          chord_shortage_count=int((chord>L+EPS).sum()),worst_chord_parameter=float(U[int(np.argmax(chord))]),
          any_correspondence_sampled_vertex_reach_lower_bound_mm=arbitrary_lower*1000,
          any_correspondence_proven_shortage_mm=max(0.,arbitrary_lower-L)*1000,
          any_correspondence_uniform_reach_impossible=bool(arbitrary_lower>L+EPS),
          distal_perimeter_mm=float(da.sum()*1000),bodice_seam_perimeter_mm=float(db.sum()*1000),
          distal_max_abs_material_segment_change_mm=float(error_a.max()*1000),
          bodice_max_abs_material_segment_change_mm=float(error_b.max()*1000),
          distal_material_segments_outside_numeric_band=int((error_a>EPS).sum()),bodice_material_segments_outside_numeric_band=int((error_b>EPS).sum()),
          bodice_seam_perimeter_change_percent=float((db.sum()/b0.sum()-1)*100),
          bodice_segment_ratio_min=float((db/b0).min()),bodice_segment_ratio_max=float((db/b0).max()),
          fixed_boundary_or_reach_model_impossible=bool(shortage>EPS or (error_a>EPS).any() or (error_b>EPS).any()))
        impossible|=row["fixed_boundary_or_reach_model_impossible"];rows[lab]=row
    return dict(pattern=shape,poses=rows,
      fixed_uniform_strip_impossible=bool(impossible or not shape["flat_sector_nonoverlap_necessary"]),
      proof_local_and_conditional=True,not_a_global_cloth_impossibility=True,
      no_pattern_geometry_assembled_if_prerequisite_fails=True)

def inspect(source,D0,ep,scene,state,draw=False):
    lower=M.evaluate(source,D0,ep,scene,state,False);raised=M.evaluate(source,D0,ep,scene,state,True)
    a,b=M.top(lower),M.top(raised)
    assert np.array_equal(a["positions"],b["positions"]) and np.array_equal(a["indices"],b["indices"]) and np.array_equal(a["sources"],b["sources"])
    names=source["manifest"]["jointNames"];chain=M.arm_chain(raised["asset"]["joint_bind"],names,"right");frame=D.station(chain,.20)
    aw,hw,_=M.skin_group(source,"right");aw=np.where(hw>=.5,0.,aw);aw=aw[a["sources"]]
    T=a["indices"].reshape(-1,3).astype(int)
    section=D.slicing(a["positions"],T,frame,aw);ring=section["good"];assert ring is not None and ring["nodes"]==83
    points={"rest":a["positions"],"lower":a["posed"],"raised":b["posed"]}
    aug,Tnew,orig,nodes,cuts,conservation=split_ring(T,points,ring)
    comps,seen,mesh=components(Tnew,cuts)
    attached=sorted({seen[f] for e in cuts for f in mesh[e]})
    sel,progress,_,_,_=M.material_selection(source,a)
    cuff_rows=set(sel[progress>=.8].tolist())
    distal_candidates=[i for i in attached if set(Tnew[comps[i]].ravel().tolist())&cuff_rows]
    assert len(attached)==2 and len(distal_candidates)==1
    dis=distal_candidates[0];pro=next(i for i in attached if i!=dis)
    Tp=Tnew[comps[pro]];Td=Tnew[comps[dis]];pmesh=mesh_edges(Tp)
    # Seam cut itself is the fixed .20 distal material path. Select
    # ONE proposed proximal attachment at the nominal GH-to-ring
    # axial distance in the rest frame: an ours developed reach.
    L=frame["distance"];dist,prev=material_distance(aug["rest"],Tp,nodes)
    other_boundary=[e for e,k in pmesh.items() if len(k)==1 and e not in cuts]
    boundary_ids=np.unique(np.asarray(other_boundary,int).ravel())
    end=min(boundary_ids.tolist(),key=lambda i:float(dist[i]))
    p=[int(end)]
    while prev[p[-1]]>=0:p.append(int(prev[p[-1]]))
    p=p[::-1];assert p[0] in set(nodes)
    reach=float(dist[end]);witness=float(np.linalg.norm(np.diff(aug["rest"][p],axis=0),axis=1).sum())
    assert abs(reach-witness)<1e-12
    intersected=[e for e in other_boundary if (dist[e[0]]-L)*(dist[e[1]]-L)<0]
    seam,m=contour(aug["rest"],Tp,dist,L)
    print(json.dumps({"phase":"material_chart","candidate_reach_mm":L*1000,"top_old_faces":len(T),"split_faces":len(Tnew),"cut_ring_nodes":len(nodes),
         "proximal_faces":len(Tp),"distal_faces":len(Td),"cut_area_conservation_max_m2":conservation,
         "other_boundary_edges":len(other_boundary),"closest_other_boundary_graph_distance_mm":reach*1000,
         "graph_path_length_check_mm":witness*1000,"nearest_existing_boundary_material_vertex":end,"closest_path_indices":p,
         "strict_level_boundary_edge_hits":len(intersected),"contour_summary":m,"inside_collar_extra_boundary":bool(reach<L-EPS),
         "lower_legacy":M.assert_gate(lower),"raised_legacy":M.assert_gate(raised),"unchanged_geometry":True},allow_nan=False),flush=True)
    distal={"edges":ring["edges"],"weights":ring["weights"],"closed":True}
    P0={"rest":aug["rest"],"lower":aug["lower"],"raised":aug["raised"]}
    # Original distal ring nodes already exact in augmented arrays. Use
    # degenerate edge representation only as point interpolation for this
    # known material vertex loop; not geometry or body contact triangle.
    Dpath=dict(edges=np.repeat(nodes[:,None],2,axis=1),weights=np.zeros(len(nodes)),closed=True)
    assert all(np.allclose(curve(Dpath,P0[k]),curve(distal,points[k]),atol=0,rtol=0) for k in points)
    out=dict(phase="armhole_chart_result",ours_developed_length_mm=L*1000,
       distal_fixed_loop=path_data(Dpath,P0),proximal_attachment_contours=[dict(closed=q["closed"],nodes=len(q["edges"]),material_metrics=path_data(q,P0)) for q in seam],
       prerequisite_single_seam=bool(m["closed"]==1 and m["open"]==0 and m["nonmanifold_components"]==0 and m["duplicate_segments"]==0 and m["plane_numeric_hits"]==0 and len(intersected)==0 and reach>L+EPS),
       source_material_only=True,no_cloth_surface_copied=True,no_mesh_candidate_generated=True)
    if m["closed"]==1 and m["open"]==0 and m["nonmanifold_components"]==0:
        out["uniform_strip_necessary_conditions"]=strip_conditions(Dpath,next(q for q in seam if q["closed"]),P0,frame,L)
    else:out["uniform_strip_necessary_conditions"]=None
    # A sublevel collar containing another old material boundary cannot
    # be the specified two-boundary independent strip, irrespective of a
    # prospective collision solver. No other cut distance tested.
    out["decision"]="HOLD_INSUFFICIENT_INDEPENDENT_ARMHOLE_PREREQUISITES"
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        from test_gnm_visual_diagnostic import _meshes,_project
        rest_ev={**lower,"body":lower["rest"],"layers":[{**l,"posed":l["positions"]} for l in lower["layers"]]}
        W,Hh=1200,800;im=Image.new("RGB",(W,Hh),(31,36,45));d=ImageDraw.Draw(im)
        d.text((12,8),"ONE MATERIAL-CHART ARMHOLE / UNIFORM STRIP PREREQUISITE | RESEARCH HOLD",fill="white")
        d.text((12,25),"Cyan: fixed .20 material sleeve ring ; magenta: proposed contour ; orange: shortest old opening path (diagnostic overlay)",fill="white")
        for i,(lab,ev) in enumerate((("rest",rest_ev),("lower",lower),("raised",raised))):
            for row,yaw in enumerate((0.,-45.)):
                x=i*400;y=48+row*370
                rgb=_project(_meshes(ev),yaw,width=400,height=600)[:350]
                im.paste(Image.fromarray(rgb),(x,y));d.text((x+5,y+350),f"{lab} / {yaw:.0f} deg",fill="white")
                angle=np.deg2rad(yaw);C=np.cos(angle);S=np.sin(angle);view=np.array([[C,0,-S],[0,1,0],[S,0,C]])
                scale=(600-16)/2
                def line(P,closed,color):
                    V=P@view.T
                    XY=[(float(x+200+v[0]*scale),float(y+600-8-v[1]*scale)) for v in V]
                    # Keep any actual segments in same panel; no invented
                    # geometry outside crop.
                    for k in range(len(XY) if closed else len(XY)-1):
                        a,b=XY[k],XY[(k+1)%len(XY)]
                        if all(x<=v[0]<x+400 and y<=v[1]<y+350 for v in (a,b)):
                            d.line((a,b),fill=color,width=2)
                line(curve(Dpath,P0[lab]),True,(48,235,240))
                for q in seam:line(curve(q,P0[lab]),q["closed"],(238,80,220))
                line(P0[lab][p],False,(250,167,75))
        im.thumbnail((1000,700));buf=BytesIO();im.save(buf,format="JPEG",quality=77,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)

def controls():
    # Constructed square fabric tube with four cross-rings; cut through
    # material faces rather than any skin, preserve area and topology.
    P=np.array([[x,y,z] for y in (-.1,0.,.1,.2) for x,z in ((-.05,-.05),(.05,-.05),(.05,.05),(-.05,.05))])
    T=[]
    for r in range(3):
        for k in range(4):
            a=4*r+k;b=4*r+(k+1)%4
            T.extend([(a,b,a+4),(b,b+4,a+4)])
    T=np.array(T,int)
    frame=dict(center=np.array([0.,.05,0.]),axis=np.array([0.,1.,0.]),u=np.array([0.,0.,1.]),v=np.array([1.,0.,0.]))
    ring=D.slicing(P,T,frame,np.ones(len(P)))["good"];assert ring is not None
    aug,Q,ids,nodes,cuts,err=split_ring(T,{"rest":P},ring)
    C,A,E=components(Q,cuts);touch={A[f] for e in cuts for f in E[e]};assert len(touch)==2
    pro=next(k for k in touch if 0 in set(Q[C[k]].ravel()))
    dist,prev=material_distance(aug["rest"],Q[C[pro]],nodes)
    p,info=contour(aug["rest"],Q[C[pro]],dist,.04)
    assert info["closed"]==1 and info["open"]==0
    ringA=P[:4];ringB=ringA+[0,.07,0.];V=np.vstack([ringA,ringB])
    a=dict(edges=np.repeat(np.arange(4)[:,None],2,axis=1),weights=np.zeros(4),closed=True)
    b=dict(edges=np.repeat(np.arange(4,8)[:,None],2,axis=1),weights=np.zeros(4),closed=True)
    same=strip_conditions(a,b,{"rest":V,"lower":V,"raised":V},frame,.1)
    far=V.copy();far[4:,1]+=.2
    bad=strip_conditions(a,b,{"rest":V,"lower":V,"raised":far},frame,.1)
    assert not same["fixed_uniform_strip_impossible"] and bad["fixed_uniform_strip_impossible"]
    assert bad["poses"]["raised"]["max_uniform_length_shortage_mm"]>169.999
    print(json.dumps({"phase":"seam_controls","split_area_conserved":True,"two_material_components":True,"closed_geodesic_contour":True,"same_dimension_uniform_strip_positive":True,"far_endpoint_necessary_rejection":True}),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    D.controls();controls()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old)
    D0,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D0,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
