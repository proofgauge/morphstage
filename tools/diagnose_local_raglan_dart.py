"""One concave raglan dart-open material fragment, neutral only.

Retain original eight material triangles and their edge lengths/areas,
explicitly separate one previously measured radial cut, prove local planar
development and correspondence on rejoining. No garment or pose change.
"""
from pathlib import Path
from collections import defaultdict
import argparse,sys,json,time,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_raglan_development_prerequisites as R
import diagnose_independent_neutral_pattern as N
import diagnose_independent_armhole_strip as U
import diagnose_material_panel_freedom as G
import diagnose_finite_triangle_contact as F
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import resolve_wardrobe,build_wardrobe

EPS=1e-5
AREA_EPS=1e-12 # numeric 2D clipping/area comparison, not textile allowance
C_SHA=R.C_SHA

def cut_local(V,T,apex,mouth):
    """One explicit edge cut from interior apex to boundary mouth.
    Split only the mouth vertex fan into two topological copies; the
    apex becomes a boundary reflex corner without moving any 3D point.
    """
    E=U.mesh_edges(T);B=G.boundaries(T);assert len(B)==1 and apex not in B[0] and mouth in B[0]
    cut=U.key(apex,mouth);assert len(E[cut])==2
    incident=np.flatnonzero((T==mouth).any(1));adj={int(i):set() for i in incident}
    for edge,rows in E.items():
        if mouth not in edge or edge==cut:continue
        for i in rows:
            adj[i].update(j for j in rows if j!=i)
    todo=set(adj);groups=[]
    while todo:
        seed=min(todo);todo.remove(seed);q=[seed];g={seed}
        while q:
            i=q.pop()
            for j in adj[i]&todo:todo.remove(j);g.add(j);q.append(j)
        groups.append(sorted(g))
    assert len(groups)==2 and all(len(set(g)&set(E[cut]))==1 for g in groups)
    Q=np.vstack([V,V[mouth:mouth+1]]);A=T.copy();new=len(V)
    for k in groups[1]:A[k][A[k]==mouth]=new
    identity=np.r_[np.arange(len(V)),mouth]
    assert np.array_equal(identity[A],T)
    E0=U.mesh_edges(A);B0=G.boundaries(A);assert len(B0)==1
    assert len(E0[U.key(apex,mouth)])==len(E0[U.key(apex,new)])==1
    assert len(np.setdiff1d(np.unique(A),B0[0]))==0
    # Same source material triangles, no removal/addition/smoothing.
    assert len(A)==len(T) and np.array_equal(Q[A],V[T])
    return Q,A,identity,new,groups

def place(V,T):
    """Exact triangle unfolding by the oriented dual tree.
    Every adjacent face retains the shared edge; no metric relaxation.
    """
    adj=defaultdict(list);E=U.mesh_edges(T)
    for e,rows in E.items():
        assert len(rows)<=2
        if len(rows)==2:
            i,j=rows;adj[i].append((j,e));adj[j].append((i,e))
    assert sum(map(len,adj.values()))==2*(len(T)-1)
    X=np.full((len(V),2),np.nan)
    def third(face,a,b):
        i=list(face).index(a);assert face[(i+1)%3]==b;c=int(face[(i+2)%3])
        A=X[a];B=X[b];d=B-A;l=np.linalg.norm(d);assert l>1e-12
        ref=V[b]-V[a];ref_l=np.linalg.norm(ref);assert abs(l-ref_l)<1e-10
        u=d/l;v=np.array([-u[1],u[0]])
        # Native triangle's projection and altitude, exact metric.
        f=V[c]-V[a];h=float(f@ref/ref_l);alt=float(np.linalg.norm(np.cross(ref,f))/ref_l);assert alt>0
        return c,A+u*h+v*alt
    a,b,c=map(int,T[0]);X[a]=[0.,0.];X[b]=[np.linalg.norm(V[b]-V[a]),0.]
    k,P=third(T[0],a,b);assert k==c;X[c]=P
    seen={0};queue=[0];revisit=[]
    while queue:
        i=queue.pop(0)
        for j,e in sorted(adj[i]):
            if j in seen:continue
            face=T[j];a,b=e
            if face[(list(face).index(a)+1)%3]!=b:a,b=b,a
            c,P=third(face,a,b)
            if np.isfinite(X[c]).all():revisit.append(float(np.linalg.norm(X[c]-P)))
            else:X[c]=P
            seen.add(j);queue.append(j)
    assert len(seen)==len(T) and np.isfinite(X).all()
    assert not revisit or max(revisit)<1e-10
    return X,max(revisit,default=0.)

def area2(X,T):
    A=X[T];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0]
    return .5*(u[:,0]*v[:,1]-u[:,1]*v[:,0])
def check_overlap(X,T):
    Z=np.column_stack([X,np.zeros(len(X))]);out=[];maximum=0.
    for i in range(len(T)):
        for j in range(i+1,len(T)):
            a=F.clipped_area(Z[T[i]],Z[T[j]],2,1e-12)
            maximum=max(a,maximum)
            if a>AREA_EPS:out.append([i,j,float(a*1e6)])
    return dict(triangle_pairs=len(T)*(len(T)-1)//2,positive_area_overlap_pairs=out,
                max_overlap_mm2=maximum*1e6,area_numeric_band_mm2=AREA_EPS*1e6,not_physical_sewing_force=True)
def path_matrix(V,T):
    A=R.graph(V,T);D=[]
    for i in range(len(V)):
        d,p=G.distances(A,i);assert np.isfinite(d).all();D.append(d)
    return np.array(D)
def compare_paths(X,V,T,Q,A,identity,full_V,full_T,source_ids):
    d0=path_matrix(V,T);d1=path_matrix(Q,A)
    # Full original panel path budgets for these original identities.
    adj=R.graph(full_V,full_T);D=[]
    for i in source_ids:
        d,p=G.distances(adj,int(i));assert np.isfinite(d[source_ids]).all();D.append(d[source_ids])
    d2=np.array(D)
    all_chord=np.linalg.norm(X[:,None,:]-X[None,:,:],axis=2);upper=np.triu(np.ones_like(all_chord,dtype=bool),1)
    old=d0[identity[:,None],identity[None,:]];full=d2[identity[:,None],identity[None,:]]
    intact=d1<=old+1e-10
    new_bad=(all_chord>d1+EPS)&upper
    old_bad=(all_chord>old+EPS)&upper
    full_bad=(all_chord>full+EPS)&upper
    assert not new_bad.any() and not (old_bad&intact).any()
    pairs=[]
    for i,j in zip(*np.where(old_bad)):
        pairs.append(dict(flat_vertices=[int(i),int(j)],source_material_vertices=[int(source_ids[identity[i]]),int(source_ids[identity[j]])],
         flat_chord_mm=float(all_chord[i,j]*1000),pre_cut_local_path_mm=float(old[i,j]*1000),open_cut_local_path_mm=float(d1[i,j]*1000)))
    # Rejoin cuts by exact ID. All source triangle/edge/area identities restored.
    assert np.array_equal(identity[A],T)
    return dict(local_flat_pairs=int(upper.sum()),open_cut_path_violations=int(new_bad.sum()),
        inherited_intact_local_path_pairs=int((intact&upper).sum()),uncut_local_shortcut_violations=int(old_bad.sum()),
        original_full_panel_shortcut_violations=int(full_bad.sum()),old_path_violations_only_disconnected_by_cut=True,
        maximum_uncut_local_chord_excess_mm=float(max(0.,(all_chord-old)[upper].max())*1000),
        maximum_full_panel_chord_excess_mm=float(max(0.,(all_chord-full)[upper].max())*1000),
        interrupted_local_pairs=pairs,source_identity_rejoin_exact=True,full_panel_not_proven=True)
def boundary_turn(X,T,idx):
    B=G.boundaries(T)[0];P=X[B]
    if np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1))<0:B=B[::-1];P=X[B]
    k=int(np.flatnonzero(B==idx)[0]);return float(np.rad2deg(R.turns(P)[k])),B

def controls():
    # Cone-like 4 triangle positive-curvature disk. Cut from the
    # interior vertex to existing physical boundary; exact development.
    V=np.array([[0.,0.,.05],[.1,0.,0.],[0.,.1,0.],[-.1,0.,0.],[0.,-.1,0.]])
    T=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,1]])
    Q,A,i,b,g=cut_local(V,T,0,1);X,r=place(Q,A)
    assert np.max(abs(area2(X,A)-U.area(V,T)))<AREA_EPS
    assert not check_overlap(X,A)["positive_area_overlap_pairs"]
    assert np.linalg.norm(X[1]-X[b])>EPS;assert np.array_equal(i[A],T)
    print(json.dumps({"phase":"controls","positive_conic_fan_exact_dart":True,"no_overlap":True,"rejoin_exact":True}),flush=True)

def run(source,state,draw):
    start=time.process_time();rest=apply_morphs(source,state,{})
    top=next(z for z in build_wardrobe(source,rest,resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}})) if z["name"]=="top")
    V=top["positions"].astype(float);T=top["indices"].reshape(-1,3).astype(int)
    assert (len(V),len(T))==(7468,14674)
    old=N.classify_openings(V,T);labels={int(i):k for k,z in old.items() for i in z}
    expected={"hem":1781.4078485248199,"neck":983.3574594609748,"cuff_r":314.32559652547525,"cuff_l":319.5366773847316}
    openings={k:U.length(V[z],True)*1000 for k,z in old.items()};assert max(abs(openings[k]-v) for k,v in expected.items())<1e-6
    a=V[old["hem"]].mean(0);c=V[old["neck"]].mean(0)
    W,sides,L,n=N.plane_split(V,T,V[:,2]-a[2]-(c[2]-a[2])/(c[1]-a[1])*(V[:,1]-a[1]),labels)
    patches,rails,raglan=N.cut_layout(W,sides,L);patch=next(p for p in patches if p["name"]=="front_sleeve_r");B=patch["boundary"];T=patch["faces"]
    assert (len(B),len(T),n)==(336,2372,672)
    E,types,r=R.boundary_labels(W,sides,L,patch,raglan);I,K,k,curv=R.curvature(W,T,B)
    # One predeclared measured positive curvature apex and concave
    # boundary fan from preceding diagnosis/inventory. Mouth chosen
    # near-straight neighboring raglan vertex, NOT concave 7404.
    apex_id=7403;concave=7404;mouth_id=7161
    assert apex_id in I and concave in r and mouth_id in r
    defect=float(K[np.flatnonzero(I==apex_id)[0]])
    native_concavity=float(np.rad2deg(k[np.flatnonzero(B==concave)[0]]))
    assert abs(np.rad2deg(defect)-30.197654728381973)<1e-7 and abs(native_concavity+29.49115424537031)<1e-7
    P=T[((T==apex_id)|(T==concave)).any(1)];ids=np.unique(P)
    assert len(P)==8 and len(ids)==9
    W0=W[ids];P0=np.searchsorted(ids,P);assert np.array_equal(ids[P0],P)
    ap=int(np.flatnonzero(ids==apex_id)[0]);m=int(np.flatnonzero(ids==mouth_id)[0]);bc=int(np.flatnonzero(ids==concave)[0])
    Q,A,identity,dup,groups=cut_local(W0,P0,ap,m);X,revisit=place(Q,A)
    E0=np.array(sorted(U.mesh_edges(A)),int);l0=np.linalg.norm(Q[E0[:,0]]-Q[E0[:,1]],axis=1);l1=np.linalg.norm(X[E0[:,0]]-X[E0[:,1]],axis=1)
    area0=U.area(W0,P0);area1=area2(X,A);assert (area1>0).all()
    err=float(np.max(abs(l0-l1)));area_err=float(np.max(abs(area1-area0)));assert err<1e-10 and area_err<AREA_EPS
    ov=check_overlap(X,A);turn,flatB=boundary_turn(X,A,bc);assert abs(turn-native_concavity)<1e-8
    path=compare_paths(X,W0,P0,Q,A,identity,W,T,ids)
    # Seam leg pair is exact source identity/edge length, not a width
    # suggestion. Sewn correspondence is restored by joining duplicates.
    leg=float(np.linalg.norm(Q[ap]-Q[m]));leg2=float(np.linalg.norm(X[ap]-X[dup]));leg1=float(np.linalg.norm(X[ap]-X[m]))
    gap=float(np.linalg.norm(X[dup]-X[m]));theory=2*leg*abs(np.sin(defect/2));assert abs(gap-theory)<1e-10
    # Full raglan curve subset from intact concave boundary fan. Choose
    # the mouth copy adjacent to 7164; no material identity remapping.
    src=[7161,7164,7404,5939];idx=[int(np.flatnonzero(ids==j)[0]) for j in src]
    if U.key(idx[0],idx[1]) not in U.mesh_edges(A):idx[0]=dup
    assert all(U.key(a,b) in U.mesh_edges(A) for a,b in zip(idx,idx[1:]))
    before=np.linalg.norm(np.diff(W[src],axis=0),axis=1);after=np.linalg.norm(np.diff(X[idx],axis=0),axis=1)
    assert np.max(abs(before-after))<1e-10
    out=dict(phase="result",decision="HOLD_LOCAL_DART_PLANAR_GEOMETRY_ONLY",neutral_only=True,panel="front_sleeve_r",
        opening_dimensions_mm=openings,original_material_vertex_ids=ids.tolist(),original_material_faces=P.tolist(),
        cut_material_edge=[apex_id,mouth_id],cut_duplicate_source_id=mouth_id,flat_to_source_material_ids=ids[identity].tolist(),
        original_local_faces=len(P0),flat_local_faces=len(A),original_local_vertices=len(W0),flat_local_vertices=len(Q),
        zero_inner_vertices_after_cut=True,exact_edge_max_error_mm=err*1000,triangle_area_max_error_mm2=area_err*1e6,
        material_area_mm2=float(area0.sum()*1e6),flat_area_mm2=float(area1.sum()*1e6),triangle_placement_revisit_error_mm=revisit*1000,
        cut_open_triangle_overlap=ov,path_constraints=path,
        dart=dict(angle_defect_deg=float(np.rad2deg(defect)),native_stitch_leg_mm=leg*1000,paired_flat_legs_mm=[leg1*1000,leg2*1000],
          maximum_paired_stitch_mismatch_mm=abs(leg1-leg2)*1000,mouth_gap_mm=gap*1000,predicted_gap_mm=theory*1000,
          seam_allowance_mm=None,seam_allowance_not_inferred=True,flat_cut_leg_identity_exact=True),
        concave_raglan=dict(material_vertex=concave,native_turn_deg=native_concavity,flat_turn_deg=turn,
           original_arc_material_ids=src,arc_length_mm=float(before.sum()*1000),flat_arc_length_mm=float(after.sum()*1000),
           retained_arc_edge_max_error_mm=float(np.max(abs(before-after))*1000)),
        whole_panel_other_interior_defects_unresolved=len(I)-1,no_runtime_or_contact_changes=True,cpu_seconds=float(time.process_time()-start))
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1000,560),(31,36,45));D=ImageDraw.Draw(im)
        D.text((12,10),"ONE LOCAL RAGLAN DART | EXACT CUT-OPEN MATERIAL GEOMETRY | HOLD FOR ENTIRE GARMENT",fill="white")
        D.text((12,29),"Cyan: original sleeve panel / white: selected patch / pink: intact raglan concavity / orange: paired stitch legs",fill="white")
        def tx(A,box,pad=15):
            lo=A.min(0);hi=A.max(0);s=min((box[2]-box[0]-2*pad)/max(1e-12,hi[0]-lo[0]),(box[3]-box[1]-2*pad)/max(1e-12,hi[1]-lo[1]));c=(lo+hi)/2
            return lambda P:np.column_stack([(box[0]+box[2])/2+(P[:,0]-c[0])*s,(box[1]+box[3])/2-(P[:,1]-c[1])*s])
        def poly(A,color,width=2):D.line([tuple(p) for p in A],fill=color,width=width)
        z=W[:,[0,1]];f=tx(z[np.unique(T)],(4,53,330,500));Z=f(z)
        for t in T:D.polygon([tuple(v) for v in Z[t]],fill=(63,115,133))
        for t in P:D.polygon([tuple(v) for v in Z[t]],fill=(240,240,240))
        poly(Z[r],(247,95,198),2);D.text((12,510),"Actual measurement panel / location",fill="white")
        # source 3D local patch front projection (not a flat pattern).
        f=tx(W0[:,[0,1]],(334,53,660,500));Z=f(W0[:,[0,1]])
        for t in P0:D.polygon([tuple(v) for v in Z[t]],fill=(75,101,127),outline=(200,210,220))
        poly(Z[[ap,m]],(255,153,54),3);poly(Z[[int(np.flatnonzero(ids==j)[0]) for j in src]],(247,95,198),3)
        D.text((342,510),"Actual neutral 8 triangles (front projection)",fill="white")
        f=tx(X,(664,53,996,500));Z=f(X)
        for t in A:D.polygon([tuple(v) for v in Z[t]],fill=(75,101,127),outline=(200,210,220))
        poly(Z[idx],(247,95,198),4);poly(Z[[ap,m]],(255,153,54),4);poly(Z[[ap,dup]],(255,153,54),4)
        poly(Z[[m,dup]],(255,255,255),2)
        for j,name in ((ap,"apex"),(m,"mouth A"),(dup,"mouth B"),(bc,"concave")):
            z=Z[j];D.text((z[0]+4,z[1]+3),name,fill="white")
        D.text((672,510),f"Exact planar chart / mouth gap {gap*1000:.3f} mm",fill="white")
        D.text((672,530),f"Concavity {turn:.3f} deg, seam allowance unset",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=80,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    source=load_gnm_asset(a.c_pack);_,profiles=R.H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__":main()
