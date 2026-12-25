"""One six-panel independent neutral shirt topology from material measurements.

Research only. True neutral body source and existing garment measurements,
not a skin correspondence. Front/back measurement cuts plus paired raglan
seams, exact sewn edge lengths, independent disk grids and a test of flat
chart metric. No pose/deformation iteration, no fitted fabric constants.
"""
from pathlib import Path
from collections import defaultdict
import argparse,heapq,json,sys,time,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_material_panel_freedom as G
import diagnose_rigid_material_yoke_seam as Y
import diagnose_independent_armhole_strip as U
import diagnose_global_material_projection as P0
import diagnose_actual_overhead_reach as H
import diagnose_sleeve_material_sections as D
import diagnose_finite_triangle_fast as Q
from lib.gnm_io import load_gnm_asset,apply_morphs
from export_gnm import _load_gnm
from lib.wardrobe import resolve_wardrobe,build_wardrobe

EPS=1e-5
RINGS=4 # independent numeric sampling, not physical dimensions

def paths_from_edges(E):
    adj=defaultdict(set)
    for i,j in E:adj[i].add(j);adj[j].add(i)
    rem=set(adj);out=[]
    while rem:
        seed=min(rem);group={seed};q=[seed]
        while q:
            k=q.pop()
            for j in adj[k]-group:group.add(j);q.append(j)
        rem-=group;ends=sorted(i for i in group if len(adj[i])==1)
        if len(ends)!=2 or any(len(adj[i])>2 for i in group):raise ValueError("shared rail not simple open path")
        p=[ends[0]];prev=None
        while p[-1]!=ends[1]:
            nxt=adj[p[-1]]-({prev} if prev is not None else set())
            assert len(nxt)==1
            prev=p[-1];p.append(next(iter(nxt)))
        assert len(p)==len(group);out.append(np.array(p,int))
    return out

def classify_openings(V,T):
    loops=G.boundaries(T);assert len(loops)==4
    H=sorted(loops,key=lambda p:V[p,1].mean())
    # Both wrists below neckline; hem lowest in this fixed source.
    hem,neck=H[0],H[-1];others=sorted(H[1:-1],key=lambda p:V[p,0].mean())
    assert V[others[0],0].mean()<0<V[others[1],0].mean()
    return dict(hem=hem,neck=neck,cuff_r=others[0],cuff_l=others[1])

def plane_split(V,T,d,labels):
    """Exact piecewise planar split of the neutral measurement surface;
    the final new panel lattice will not retain these interior faces.
    """
    V=V.astype(float);p=V.tolist();cache={};labels=dict(labels);sides=[[],[]];boundary={k for k,f in U.mesh_edges(T).items() if len(f)==1}
    assert (abs(d)>1e-10).all(),"measured plane hits vertex: unresolved topology"
    def crossing(a,b):
        k=U.key(a,b)
        if k not in cache:
            t=float(d[a]/(d[a]-d[b]));assert 0<t<1
            cache[k]=len(p);p.append((V[a]*(1-t)+V[b]*t).tolist())
            if k in boundary and a in labels and labels.get(b)==labels[a]:labels[cache[k]]=labels[a]
        return cache[k]
    for face in T:
        for si,sign in enumerate((1.,-1.)):
            poly=[]
            for i,j in zip(face,np.roll(face,-1)):
                if sign*d[i]>0:poly.append(int(i))
                if d[i]*d[j]<0:poly.append(crossing(int(i),int(j)))
            if len(poly)>=3:
                for k in range(1,len(poly)-1):sides[si].append((poly[0],poly[k],poly[k+1]))
    P=np.array(p,float);sides=[np.array(x,int) for x in sides]
    area=float(U.area(V,T).sum());a=sum(float(U.area(P,t).sum()) for t in sides)
    assert abs(area-a)<1e-10
    return P,sides,labels,len(cache)

def shortest_interior(V,T,a,b):
    E=U.mesh_edges(T);boundary=set(i for e,faces in E.items() if len(faces)==1 for i in e)
    allowed=(set(T.ravel())-boundary)|{int(a),int(b)}
    adj=defaultdict(list)
    for i,j in E:
        if i in allowed and j in allowed:
            d=float(np.linalg.norm(V[i]-V[j]));adj[i].append((j,d));adj[j].append((i,d))
    dist={int(a):0.};prev={};q=[(0.,int(a))]
    while q:
        d,i=heapq.heappop(q)
        if d!=dist[i]:continue
        if i==b:break
        for j,l in sorted(adj[i]):
            k=d+l
            if k<dist.get(j,np.inf):dist[j]=k;prev[j]=i;heapq.heappush(q,(k,j))
    if b not in dist:raise ValueError("no interior raglan sewing path")
    p=[int(b)]
    while p[-1]!=a:p.append(prev[p[-1]])
    return np.array(p[::-1],int)

def cut_layout(V,sides,labels):
    boundary=[{e for e,f in U.mesh_edges(T).items() if len(f)==1} for T in sides]
    shared=boundary[0]&boundary[1]
    rails=paths_from_edges(shared);assert len(rails)==4
    rows=[];under={};neck_end={}
    for z in rails:
        n0,n1=labels.get(z[0]),labels.get(z[-1])
        names={n0,n1};side="r" if "cuff_r" in names else "l" if "cuff_l" in names else None
        assert side is not None
        if "hem" in names:
            assert len(z)>2;under[side]=int(z[1:-1][np.argmax(V[z[1:-1],1])])
        elif "neck" in names:
            neck_end[side]=int(z[0] if n0=="neck" else z[-1])
        else:raise ValueError("rail endpoint labels not garment openings")
        rows.append(dict(end_types=[n0,n1],points=len(z),length_mm=U.length(V[z],False)*1000,
             kind="underarm_side" if "hem" in names else "upper_shoulder_sleeve"))
    assert set(under)==set(neck_end)=={"r","l"}
    patches=[];raglan=[]
    for k,T in enumerate(sides):
        # Neck half is a physical boundary arc. Choose an ours quarter
        # arclength seam notch on each side (not a fitted increase).
        neck_edges={e for e in boundary[k] if all(labels.get(i)=="neck" for i in e)}
        npaths=paths_from_edges(neck_edges);assert len(npaths)==1
        z=npaths[0]
        if z[0]!=neck_end["r"]:z=z[::-1]
        assert z[0]==neck_end["r"] and z[-1]==neck_end["l"]
        S=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(V[z],axis=0),axis=1))]
        notches={side:int(z[np.argmin(abs(S-f*S[-1]))]) for side,f in (("r",.25),("l",.75))}
        cuts=set();used=set()
        for side in ("r","l"):
            p=shortest_interior(V,T,notches[side],under[side])
            assert not set(p)&used;used|=set(p)
            E={U.key(a,b) for a,b in zip(p,p[1:])};assert not E&boundary[k];cuts|=E
            raglan.append(dict(side=side,half="front" if k==0 else "back",path=p.tolist(),length_mm=U.length(V[p],False)*1000))
        comps,seen,mesh=U.components(T,cuts);assert len(comps)==3
        for f in comps:
            F=T[f];B=G.boundaries(F);assert len(B)==1
            names={labels.get(i) for i in B[0]}
            kind="bodice" if "hem" in names else "sleeve_r" if "cuff_r" in names else "sleeve_l" if "cuff_l" in names else None
            assert kind is not None
            patches.append(dict(name=("front" if k==0 else "back")+"_"+kind,faces=F,boundary=B[0]))
    assert len({p["name"] for p in patches})==6
    return patches,rows,raglan

def cyclic_boundary(length):
    """One independent flat chart: cyclic polygon with exact measured
    boundary edge lengths. Not claimed as conventional raglan drafting.
    """
    length=np.asarray(length,float);assert (length>0).all()
    assert length.max()<length.sum()/2
    a=float(length.max()/2)*(1+1e-12);b=float(length.sum())
    def angles(r):return 2*np.arcsin(np.clip(length/(2*r),0,1))
    assert angles(a).sum()>2*np.pi and angles(b).sum()<2*np.pi
    for _ in range(80):
        c=(a+b)/2
        if angles(c).sum()>2*np.pi:a=c
        else:b=c
    r=(a+b)/2;v=angles(r);t=np.r_[0.,np.cumsum(v[:-1])]
    P=r*np.stack([np.cos(t),np.sin(t)],axis=1)
    err=np.max(abs(np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=1)-length))
    assert err<1e-10
    return P

def measurement_chart(V,T,B):
    """Convex material chart via positive Tutte weights, used only to
    read sparse neutral GARMENT dimensions. Not body-skin parameterization.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    P=np.full((len(V),2),np.nan);L=np.linalg.norm(V[np.roll(B,-1)]-V[B],axis=1)
    Q=cyclic_boundary(L);P[B]=Q
    active=np.unique(T);interior=np.setdiff1d(active,B)
    mapping={int(i):k for k,i in enumerate(interior)}
    graph=defaultdict(set)
    for i,j in U.mesh_edges(T):graph[i].add(j);graph[j].add(i)
    data=[];rows=[];cols=[];rhs=np.zeros((len(interior),2))
    for i in interior:
        k=mapping[int(i)];adj=sorted(graph[int(i)])
        rows.append(k);cols.append(k);data.append(len(adj))
        for j in adj:
            if j in mapping:rows.append(k);cols.append(mapping[j]);data.append(-1.)
            else:rhs[k]+=P[j]
    if len(interior):P[interior]=spsolve(coo_matrix((data,(rows,cols)),shape=(len(interior),len(interior))).tocsr(),rhs)
    assert np.isfinite(P[active]).all()
    A=P[T];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];area=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    sign=1 if np.median(area)>0 else -1
    assert (sign*area>1e-14).all(),"material chart degenerate or folded"
    return P,Q,sign

def sample_measurement(V,T,uv,points):
    A=uv[T];lo=A.min(1);hi=A.max(1);X=[]
    for q in points:
        ids=np.flatnonzero((lo<=q+1e-12).all(1)&(hi>=q-1e-12).all(1))
        B=A[ids];u=B[:,1]-B[:,0];v=B[:,2]-B[:,0];w=q-B[:,0]
        d=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        a=(w[:,0]*v[:,1]-w[:,1]*v[:,0])/d;b=(u[:,0]*w[:,1]-u[:,1]*w[:,0])/d
        hit=np.flatnonzero((a>=-1e-9)&(b>=-1e-9)&(a+b<=1+1e-9))
        if not len(hit):raise ValueError("independent panel sample outside measured chart")
        i=hit[0];t=T[ids[i]];X.append(V[t[0]]*(1-a[i]-b[i])+V[t[1]]*a[i]+V[t[2]]*b[i])
    return np.array(X)

def sew_panels(V,patches):
    """Preserve measured seam vertices exactly, discard every interior
    source vertex identity. Independent radial chart grids for each panel.
    """
    boundary=np.unique(np.concatenate([p["boundary"] for p in patches]));P=V[boundary].tolist()
    global_id={int(x):i for i,x in enumerate(boundary)}
    faces=[];out=[];edge_panels=defaultdict(list)
    for p in patches:
        B=p["boundary"];T=p["faces"];uv,q,sign=measurement_chart(V,T,B)
        n=len(B);new_flat=[q*r/RINGS for r in range(1,RINGS)]+[np.zeros((1,2))]
        flat=np.vstack([q,*new_flat]);X=np.vstack([V[B],sample_measurement(V,T,uv,np.vstack(new_flat))])
        ids=np.r_[[global_id[int(x)] for x in B],np.arange(len(P),len(P)+len(flat)-n,dtype=int)]
        P.extend(X[n:].tolist());F=[]
        # Outer boundary index block 0; inner rings at 1..RINGS-1.
        # Array stored outer followed by fractions 1/R,... so connect
        # outer to R-1, then decreasing fractions.
        rings=[np.arange(n)]+[np.arange(k*n,(k+1)*n) for k in range(RINGS-1,0,-1)]
        for A,C in zip(rings,rings[1:]):
            for j in range(n):
                i=(j+1)%n
                F.extend([(A[j],A[i],C[i]),(A[j],C[i],C[j])])
        center=len(flat)-1;A=rings[-1]
        F.extend((A[j],A[(j+1)%n],center) for j in range(n))
        F=np.array(F,int)
        if sign<0:F=F[:,::-1]
        # Chart orientation must agree with source winding.
        test=flat[F];u=test[:,1]-test[:,0];v=test[:,2]-test[:,0];cross=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        assert (sign*cross>0).all()
        faces.extend(ids[F].tolist())
        E=np.array(sorted(U.mesh_edges(F)),int);l0=np.linalg.norm(flat[E[:,1]]-flat[E[:,0]],axis=1);l1=np.linalg.norm(X[E[:,1]]-X[E[:,0]],axis=1)
        seam_error=abs(np.linalg.norm(np.roll(q,-1,axis=0)-q,axis=1)-np.linalg.norm(np.roll(V[B],-1,axis=0)-V[B],axis=1))
        for i,j in zip(range(n),np.roll(np.arange(n),-1)):
            edge_panels[U.key(ids[i],ids[j])].append((p["name"],float(np.linalg.norm(q[i]-q[j]))))
        out.append(dict(name=p["name"],measurement_source_faces=len(T),boundary_points=n,independent_interior_points=len(flat)-n,
            new_triangles=len(F),seam_max_flat_to_3d_error_mm=float(seam_error.max()*1000),flat_to_neutral_edge_max_abs_mm=float(abs(l1-l0).max()*1000),
            flat_to_neutral_edges_outside_numeric_band=int((abs(l1-l0)>EPS).sum()),total_panel_edges=len(E),
            flat_to_neutral_edge_ratio_min=float((l1/l0).min()),flat_to_neutral_edge_ratio_max=float((l1/l0).max()),
            flat_to_neutral_abs_log_p95=float(np.percentile(abs(np.log(l1/l0)),95))))
    P=np.array(P,float);F=np.array(faces,int);E=U.mesh_edges(F)
    bad=[e for e,ff in E.items() if len(ff)>2]
    assert not bad
    seam_pairs=[v for v in edge_panels.values() if len(v)==2];assert seam_pairs
    assert all(len(v)<=2 for v in edge_panels.values())
    error=max(abs(v[0][1]-v[1][1]) for v in seam_pairs)
    assert error<1e-10
    assert all(len(E[e])==len(v) for e,v in edge_panels.items())
    # All panel boundary edges either shared as exact 2-sided seams
    # or intentional 1-sided physical openings. No extra holes.
    loops=G.boundaries(F);assert len(loops)==4
    assert all(len(ff)==2 for e,ff in E.items() if e not in edge_panels)
    return P,F,out,dict(exact_sewn_edge_pairs=len(seam_pairs),maximum_sewn_flat_length_mismatch_mm=error*1000,
        nonmanifold_edges=len(bad),physical_openings=len(loops),new_vertices=len(P),new_faces=len(F),
        source_boundary_measurement_vertices=len(boundary),independent_interior_vertices=len(P)-len(boundary))

def controls():
    D=cyclic_boundary(np.array([.1,.15,.1,.15]));assert np.max(abs(np.linalg.norm(np.roll(D,-1,axis=0)-D,axis=1)-[.1,.15,.1,.15]))<1e-10
    print(json.dumps({"phase":"controls","exact_flat_boundary_lengths":True}),flush=True)

def run(source,state,draw):
    start=time.process_time()
    # Real neutral/morphed bind source, no pose correctives or LBS.
    rest=apply_morphs(source,state,{})
    w=resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}})
    layers=build_wardrobe(source,rest,w);a=next(z for z in layers if z["name"]=="top");b=next(z for z in layers if z["name"]=="bottom")
    V=a["positions"].astype(float);T=a["indices"].reshape(-1,3).astype(int);skinT=source["parts"]["skin"].reshape(-1,3).astype(int);botT=b["indices"].reshape(-1,3).astype(int)
    old_open=classify_openings(V,T);labels={int(i):k for k,z in old_open.items() for i in z}
    centers={k:V[z].mean(0) for k,z in old_open.items()}
    # Derived material center plane through hem and neck centroids.
    a0,c0=centers["hem"],centers["neck"];s=(c0[2]-a0[2])/(c0[1]-a0[1])
    d=V[:,2]-a0[2]-s*(V[:,1]-a0[1])
    measure=[]
    for f in (.25,.5,.75):
        center=a0*(1-f)+c0*f;center[0]=0.
        frame=dict(center=center,axis=np.array([0.,1.,0.]),u=np.array([1.,0.,0.]),v=np.array([0.,0.,1.]))
        row={"height_mm":float(center[1]*1000),"material_fraction":f}
        for lab,X,F0 in (("body",rest,skinT),("old_top",V,T)):
            sec=D.slicing(X,F0,frame,np.ones(len(X)));g=[r for r in sec["loops"] if r["inside"] is True and r["simple"]]
            row[lab]=dict(closed_candidates=len(g),perimeter_mm=None if len(g)!=1 else float(g[0]["perimeter_m"]*1000),width_depth_mm=None if len(g)!=1 else (np.ptp(g[0]["uv"],axis=0)*1000).tolist(),degenerate=sec["degeneracy_faces"])
        measure.append(row)
    W,sides,label,C=plane_split(V,T,d,labels)
    inventory=dict(phase="layout",neutral_body=True,old_openings={k:dict(nodes=len(z),length_mm=U.length(V[z],True)*1000) for k,z in old_open.items()},
        center_plane_slope=float(s),cut_measurement_nodes=C,half_face_counts=[len(t) for t in sides],neutral_measured_sections=measure)
    print(json.dumps(inventory,allow_nan=False),flush=True)
    patches,rails,raglan=cut_layout(W,sides,label)
    P,F,panel,join=sew_panels(W,patches)
    new_open=classify_openings(P,F);opens={k:dict(old_mm=U.length(V[z],True)*1000,new_mm=U.length(P[new_open[k]],True)*1000) for k,z in old_open.items()}
    print(json.dumps(dict(phase="seams",panels=panel,joins=join,rails=rails,raglan=raglan,openings=opens),allow_nan=False),flush=True)
    contact={}
    for k,X,U0 in (("old",V,T),("candidate",P,F)):
        for label,S,ST,clear in (("body",rest,skinT,.008),("bottom",b["positions"],botT,.006)):
            rr,ss=Q.audit(X,U0,S,ST,clear)
            contact[k+"_"+label]=ss
            print(json.dumps(dict(phase="finite",label=k+"_"+label,summary=ss),allow_nan=False),flush=True)
    volume=dict(old=P0.capped_volume(V,T),candidate=P0.capped_volume(P,F))
    result=dict(phase="result",decision="HOLD_INDEPENDENT_NEUTRAL_PATTERN_ONLY",no_pose_or_skin_mapping=True,old_source_vertices=len(V),old_source_faces=len(T),
        panels=panel,joining=join,opening_dimensions=opens,measurement_rails=rails,raglan_seams=raglan,neutral_measured_sections=measure,
        finite_body_and_layer=contact,closed_shell_proxy=volume,old_neutral_area_m2=float(U.area(V,T).sum()),
        candidate_neutral_area_m2=float(U.area(P,F).sum()),cpu_seconds=float(time.process_time()-start),
        new_pattern_chart_not_manufacturing_fit_proven=True,no_raised_motion=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64,hashlib
        from test_gnm_visual_diagnostic import _project
        im=Image.new("RGB",(800,720),(31,36,45));drawctx=ImageDraw.Draw(im)
        drawctx.text((8,8),"NEUTRAL MEASUREMENT-BASED SIX PANEL SHIRT | INDEPENDENT TOPOLOGY | HOLD",fill="white")
        drawctx.text((8,24),"left old neutral | right candidate neutral. Same body, lower layer, camera and diagnostic light.",fill="white")
        for j,yaw in enumerate((0.,-45.)):
            for i,(X,U0) in enumerate(((V,T),(P,F))):
                rgb=_project([(1,rest,source["indices"],(191,180,160)),(2,X,U0,(111,143,171)),(4,b["positions"],botT,(103,174,137))],yaw,width=400,height=480)
                im.paste(Image.fromarray(rgb[:310]),(i*400,45+j*330))
                drawctx.text((i*400+6,45+j*330+312),f"{'old' if i==0 else 'new'} / {yaw:.0f} deg",fill="white")
        im.thumbnail((800,720));buf=BytesIO();im.save(buf,format="JPEG",quality=76,optimize=True);data=buf.getvalue()
        print(json.dumps(result,allow_nan=False),flush=True)
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
    else:print(json.dumps(result,allow_nan=False),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls();old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old)
    scene,profiles=H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__":main()
