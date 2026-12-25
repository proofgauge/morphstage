"""One front-right raglan sleeve flat-development prerequisite.

Same six-panel neutral measurement layout, no new surface and no pose.
Diagnose fixed cyclic boundary metric, intrinsic boundary turning, and
one near-raglan vertex fan with an exact cut-open development.
"""
from pathlib import Path
from collections import defaultdict
import argparse,sys,json,hashlib,time,heapq,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_independent_neutral_pattern as N
import diagnose_independent_armhole_strip as U
import diagnose_material_panel_freedom as G
import diagnose_rigid_material_yoke_seam as Y
import diagnose_actual_overhead_reach as H
import diagnose_sleeve_material_sections as D
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import resolve_wardrobe,build_wardrobe

EPS=1e-5
ANGLE_EPS=1e-6 # numeric sign classification, no physical allowance
C_SHA="c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f"

def curvature(V,T,B):
    """Exact discrete angle sums with atan2, not inferred fabric strain."""
    total=np.zeros(len(V));A=V[T]
    for k in range(3):
        a=A[:,(k+1)%3]-A[:,k];b=A[:,(k+2)%3]-A[:,k]
        c=np.linalg.norm(np.cross(a,b),axis=1);dot=np.einsum("ij,ij->i",a,b)
        ang=np.arctan2(c,dot);assert (ang>0).all() and (ang<np.pi).all()
        np.add.at(total,T[:,k],ang)
    active=np.unique(T);I=np.setdiff1d(active,B)
    K=2*np.pi-total[I];k=np.pi-total[B];chi=len(active)-len(U.mesh_edges(T))+len(T)
    assert chi==1 and abs(K.sum()+k.sum()-2*np.pi*chi)<1e-8
    return I,K,k,dict(euler=chi,interior_vertices=len(I),boundary_vertices=len(B),
        interior_positive=int((K>ANGLE_EPS).sum()),interior_negative=int((K< -ANGLE_EPS).sum()),
        interior_sum_rad=float(K.sum()),boundary_sum_rad=float(k.sum()),gauss_bonnet_error_rad=float(K.sum()+k.sum()-2*np.pi),
        interior_max_abs_deg=float(np.rad2deg(abs(K).max())),interior_abs_p95_deg=float(np.rad2deg(np.percentile(abs(K),95))),
        boundary_concave=int((k< -ANGLE_EPS).sum()),boundary_positive=int((k>ANGLE_EPS).sum()))

def graph(V,T):
    a=[[] for _ in V]
    for i,j in U.mesh_edges(T):
        d=float(np.linalg.norm(V[i]-V[j]));assert d>0
        a[i].append((j,d));a[j].append((i,d))
    return a

def boundary_labels(W,sides,L,patch,raglan):
    e0={e for e,f in U.mesh_edges(sides[0]).items() if len(f)==1}
    e1={e for e,f in U.mesh_edges(sides[1]).items() if len(f)==1}
    rails=N.paths_from_edges(e0&e1);mapping={}
    for z in rails:
        names={L.get(z[0]),L.get(z[-1])}
        if "cuff_r" not in names:continue
        k="shoulder" if "neck" in names else "underarm"
        for a,b in zip(z,z[1:]):mapping[U.key(a,b)]=k
    rg=next(r for r in raglan if r["side"]=="r" and r["half"]=="front")
    for a,b in zip(rg["path"],rg["path"][1:]):mapping[U.key(a,b)]="raglan"
    B=patch["boundary"]
    for a,b in zip(B,np.roll(B,-1)):
        e=U.key(a,b)
        if e not in mapping:
            k=L.get(a)
            assert k in ("neck","cuff_r") and L.get(b)==k,(a,b,k,L.get(b))
            mapping[e]="neck" if k=="neck" else "cuff"
    E=[mapping[U.key(a,b)] for a,b in zip(B,np.roll(B,-1))]
    # Junctions are separate rather than assigning ambiguous curvature to
    # one of two seams. Pair grouping includes all vertices.
    vertex=[a if a==b else "junction" for a,b in zip(E,np.roll(E,1))]
    return E,vertex,np.array(rg["path"],int)

def cyclic_obstruction(V,T,B,flat,labels):
    R=[];pred=[];adj=graph(V,T)
    for i in B:
        d,p=G.distances(adj,int(i));assert np.isfinite(d[B]).all()
        R.append(d[B]);pred.append(p)
    R=np.array(R);assert np.max(abs(R-R.T))<1e-10
    C=np.linalg.norm(flat[:,None,:]-flat[None,:,:],axis=2);diff=C-R
    triu=np.triu(np.ones_like(diff,dtype=bool),1);bad=(diff>EPS)&triu
    ii,jj=np.unravel_index(int(np.argmax(np.where(triu,diff,-np.inf))),diff.shape)
    p=G.path_witness(pred[ii],int(B[ii]),int(B[jj]))
    L=float(np.linalg.norm(np.diff(V[p],axis=0),axis=1).sum())
    assert abs(L-R[ii,jj])<1e-10
    pairs=defaultdict(lambda:{"pairs":0,"violations":0,"maximum_shortage_mm":0.})
    for i,j in zip(*np.where(triu)):
        key="/".join(sorted([labels[i],labels[j]]));r=pairs[key];r["pairs"]+=1;r["violations"]+=int(bad[i,j]);r["maximum_shortage_mm"]=max(r["maximum_shortage_mm"],float(max(0.,diff[i,j])*1000))
    for k,r in pairs.items():r["fraction"]=r["violations"]/r["pairs"]
    rows=dict(total_pairs=int(triu.sum()),violating_pairs=int(bad.sum()),max_shortage_mm=float(max(0.,diff[ii,jj])*1000),
        worst_pair_boundary_indices=[int(ii),int(jj)],worst_pair_types=[labels[ii],labels[jj]],
        cyclic_chord_mm=float(C[ii,jj]*1000),valid_intrinsic_path_mm=L*1000,witness_material_nodes=p,
        graph_path_upper_bound_not_exact_geodesic=True,by_boundary_pair=dict(pairs))
    return rows,p,ii,jj

def turns(flat):
    a=flat-np.roll(flat,1,axis=0);b=np.roll(flat,-1,axis=0)-flat
    return np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0],np.einsum("ij,ij->i",a,b))
def seam_develop(V,B,flat,k,raglan):
    bidx={int(x):j for j,x in enumerate(B)}
    p=raglan.copy()
    if not all((bidx[b]-bidx[a])%len(B)==1 for a,b in zip(p,p[1:])):p=p[::-1]
    assert all((bidx[b]-bidx[a])%len(B)==1 for a,b in zip(p,p[1:]))
    idx=np.array([bidx[int(x)] for x in p])
    L=np.linalg.norm(np.diff(V[p],axis=0),axis=1);angles=k[idx[1:-1]]
    out=[np.zeros(2)];phi=0.
    for j,l in enumerate(L):
        if j:phi+=angles[j-1]
        out.append(out[-1]+l*np.array([np.cos(phi),np.sin(phi)]))
    X=np.array(out);F=flat[idx]-flat[idx[0]]
    t=math.atan2(F[1,1],F[1,0]);c,s=np.cos(t),np.sin(t);F=F@np.array([[c,-s],[s,c]])
    err=np.max(abs(np.linalg.norm(np.diff(X,axis=0),axis=1)-L));assert err<1e-10
    return dict(seam_nodes=len(p),exact_material_length_mm=float(L.sum()*1000),local_developed_turn_sum_deg=float(np.rad2deg(angles.sum())),
      cyclic_turn_sum_deg=float(np.rad2deg(turns(flat)[idx[1:-1]].sum())),
      local_developed_end_chord_mm=float(np.linalg.norm(X[-1])*1000),cyclic_end_chord_mm=float(np.linalg.norm(F[-1])*1000),
      max_point_difference_after_first_edge_alignment_mm=float(np.linalg.norm(X-F,axis=1).max()*1000),
      exact_developed_edge_length_error_mm=float(err*1000),boundary_curve_only_not_full_pattern=True),X,F,p

def star_unfold(V,T,I,K,raglan):
    # Near-raglan interior material ring, chosen before measuring angles.
    near=set()
    for a,b in U.mesh_edges(T):
        if a in set(raglan):near.add(b)
        if b in set(raglan):near.add(a)
    ids=[j for j,i in enumerate(I) if i in near]
    assert ids
    chosen=max(ids,key=lambda j:abs(K[j]));center=int(I[chosen]);defect=float(K[chosen])
    F=T[(T==center).any(1)];adj=defaultdict(set)
    for f in F:
        a,b=[int(x) for x in f if x!=center];adj[a].add(b);adj[b].add(a)
    assert all(len(v)==2 for v in adj.values())
    seed=min(adj);p=[seed];prev=None
    while True:
        j=min(adj[p[-1]]-({prev} if prev is not None else set()))
        if j==seed:break
        assert j not in p;prev=p[-1];p.append(j)
    assert len(p)==len(adj)==len(F)
    rv=V[p]-V[center];r=np.linalg.norm(rv,axis=1);w=np.roll(rv,-1,axis=0)
    a=np.arctan2(np.linalg.norm(np.cross(rv,w),axis=1),np.einsum("ij,ij->i",rv,w))
    angle=np.r_[0.,np.cumsum(a)];rad=np.r_[r,r[0]];X=rad[:,None]*np.stack([np.cos(angle),np.sin(angle)],axis=1)
    edge=np.linalg.norm(np.diff(np.vstack([V[p],V[p[:1]]]),axis=0),axis=1)
    err=float(np.max(abs(np.linalg.norm(np.diff(X,axis=0),axis=1)-edge)));assert err<1e-10
    gap=float(np.linalg.norm(X[-1]-X[0]));theory=2*r[0]*abs(np.sin(defect/2));assert abs(gap-theory)<1e-10
    assert abs(defect-(2*np.pi-a.sum()))<1e-10
    return dict(near_raglan_interior_nodes=len(ids),chosen_material_vertex=center,fan_faces=len(F),first_radial_edge_mm=float(r[0]*1000),
        angle_deficit_deg=float(np.rad2deg(defect)),unfolded_fan_angle_sum_deg=float(np.rad2deg(a.sum())),
        exact_triangle_edge_error_mm=err*1000,unclosed_duplicate_vertex_gap_mm=gap*1000,
        beyond_length_numeric_band=bool(gap>EPS),closure_formula_error_mm=abs(gap-theory)*1000,
        one_cut_fan_only_not_a_new_pattern=True),X,center

def controls():
    # Planar four triangle fan and raised pyramid star.
    B=np.array([1,2,3,4]);T=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,1]])
    P=np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.],[-.1,0.,0.],[0.,-.1,0.]])
    I,K,k,q=curvature(P,T,B);assert abs(K[0])<1e-12
    P[0,2]=.05;I,K,k,q=curvature(P,T,B);assert K[0]>.01
    fan,_,_=star_unfold(P,T,I,K,B);assert fan["unclosed_duplicate_vertex_gap_mm"]>1
    print(json.dumps({"phase":"controls","flat_fan_zero_defect":True,"curved_fan_closure_gap":True}),flush=True)

def run(source,state,draw):
    start=time.process_time();rest=apply_morphs(source,state,{})
    w=resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}})
    top=next(z for z in build_wardrobe(source,rest,w) if z["name"]=="top")
    V=top["positions"].astype(float);T=top["indices"].reshape(-1,3).astype(int)
    assert (len(V),len(T))==(7468,14674)
    old=N.classify_openings(V,T);labels={int(i):k for k,z in old.items() for i in z}
    expected={"hem":1781.4078485248199,"neck":983.3574594609748,"cuff_r":314.32559652547525,"cuff_l":319.5366773847316}
    openings={k:U.length(V[z],True)*1000 for k,z in old.items()}
    assert max(abs(openings[k]-v) for k,v in expected.items())<1e-6
    centers={k:V[z].mean(0) for k,z in old.items()};a,c=centers["hem"],centers["neck"]
    d=V[:,2]-a[2]-(c[2]-a[2])/(c[1]-a[1])*(V[:,1]-a[1])
    W,sides,L,n=N.plane_split(V,T,d,labels);patches,rails,raglan=N.cut_layout(W,sides,L)
    patch=next(p for p in patches if p["name"]=="front_sleeve_r");B=patch["boundary"];F=patch["faces"]
    assert (len(B),len(F),n)==(336,2372,672)
    E,types,r=boundary_labels(W,sides,L,patch,raglan)
    ll=np.linalg.norm(np.roll(W[B],-1,axis=0)-W[B],axis=1);flat=N.cyclic_boundary(ll)
    ob,path,ii,jj=cyclic_obstruction(W,F,B,flat,types)
    print(json.dumps({"phase":"cyclic","obstruction":ob},allow_nan=False),flush=True)
    I,K,k,cu=curvature(W,F,B);t=turns(flat)
    assert abs(t.sum()-2*np.pi)<1e-8 and (t>0).all()
    categories={}
    for lab in sorted(set(types)):
        take=np.array(types)==lab;c0=k[take];c1=t[take];delta=c1-c0
        ee=np.array(E)==lab;categories[lab]=dict(boundary_vertices=int(take.sum()),negative_required_turn=int((c0< -ANGLE_EPS).sum()),
            required_turn_sum_deg=float(np.rad2deg(c0.sum())),cyclic_turn_sum_deg=float(np.rad2deg(c1.sum())),
            maximum_abs_turn_mismatch_deg=float(np.rad2deg(abs(delta).max())),seam_edge_length_mm=float(ll[ee].sum()*1000))
    cu["category"]=categories
    develop,X,X0,R=seam_develop(W,B,flat,k,r);star,S,center=star_unfold(W,F,I,K,r)
    out=dict(phase="result",decision="HOLD_NONDEVELOPABLE_MEASURED_RAGLAN_REGION",neutral_only=True,exact_openings_mm=openings,
         panel=patch["name"],panel_faces=len(F),panel_boundary_nodes=len(B),cyclic_obstruction=ob,curvature=cu,
         raglan_development=develop,local_fan=star,cpu_seconds=float(time.process_time()-start),new_cloth_or_skin_mapping=False)
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1080,650),(31,36,45));D0=ImageDraw.Draw(im)
        D0.text((12,10),"FRONT RIGHT RAGLAN | REAL NEUTRAL MATERIAL METRIC | NECESSARY CONDITIONS ONLY",fill="white")
        colors={"shoulder":(59,220,225),"underarm":(255,163,55),"raglan":(250,87,200),"neck":(115,250,102),"cuff":(168,174,252)}
        x=12
        for k0,col in colors.items():D0.line((x,30,x+19,30),fill=col,width=3);D0.text((x+23,23),k0,fill="white");x+=152
        def transform(P,box,pad=12):
            lo=P.min(0);hi=P.max(0);w,h=box[2]-box[0]-2*pad,box[3]-box[1]-2*pad
            s=min(w/max(hi[0]-lo[0],1e-8),h/max(hi[1]-lo[1],1e-8));C=(lo+hi)/2
            return lambda A:np.column_stack([(box[0]+box[2])/2+(A[:,0]-C[0])*s,(box[1]+box[3])/2-(A[:,1]-C[1])*s])
        def line(P,col,width=2):D0.line([tuple(q) for q in P],fill=col,width=width)
        # Actual neutral front-right material panel, not body / beauty.
        points=W[:,[0,1]]
        tx=transform(points[np.unique(F)],(8,62,340,435));Q0=tx(points)
        for f in F:D0.polygon([tuple(q) for q in Q0[f]],fill=(79,105,130))
        for i,j in zip(range(len(B)),np.roll(np.arange(len(B)),-1)):line(Q0[B[[i,j]]],colors[E[i]],2)
        line(Q0[path],(255,255,255),2);z=Q0[center];D0.ellipse((z[0]-4,z[1]-4,z[0]+4,z[1]+4),fill=(255,40,40))
        D0.text((12,49),"Actual 3D panel (front projection)",fill="white")
        D0.text((12,441),"White: valid native material path",fill="white")
        D0.text((12,458),"Red: selected near-raglan interior fan",fill="white")
        # Cyclic chart chord over budget.
        t2=transform(flat,(365,62,705,435));q=t2(flat)
        for i,j in zip(range(len(B)),np.roll(np.arange(len(B)),-1)):line(q[[i,j]],colors[E[i]],2)
        line(q[[ii,jj]],(255,255,255),3)
        D0.text((373,49),"Prior cyclic flat boundary / impossible chord",fill="white")
        D0.text((373,441),f"Flat chord {ob['cyclic_chord_mm']:.2f} mm",fill="white")
        D0.text((373,458),f"Native path only {ob['valid_intrinsic_path_mm']:.2f} mm",fill="white")
        # Boundary curve development and star gap, independently.
        D0.text((733,49),"Raglan seam curve (same edge lengths)",fill="white")
        t3=transform(np.vstack([X,X0]),(730,76,1072,294));line(t3(X0),(180,180,180),2);line(t3(X),(250,87,200),3)
        D0.text((735,294),"Gray cyclic / pink local angle development",fill="white")
        D0.text((735,326),"Exact local fan unfolded with one radial cut",fill="white")
        t4=transform(np.vstack([S,np.zeros((1,2))]),(730,345,1072,610));q=t4(S);c=t4(np.zeros((1,2)))[0]
        for a,b in zip(q,q[1:]):D0.polygon([tuple(c),tuple(a),tuple(b)],outline=(187,195,209))
        line(q[[0,-1]],(255,70,70),3)
        D0.text((735,616),f"Closure gap {star['unclosed_duplicate_vertex_gap_mm']:.4f} mm / defect {star['angle_deficit_deg']:.3f} deg",fill="white")
        im.thumbnail((1080,650));buf=BytesIO();im.save(buf,format="JPEG",quality=80,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    source=load_gnm_asset(a.c_pack);_,profiles=H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__":main()
