"""Adjacent measured negative-curvature raglan fragment; neutral local study.

Keep the established positive dart unchanged. A terminal simple dart cannot
develop an angle surplus without overlap. Test one explicit two-edge local
continuing seam, preserving every source face, edge, area and previous
eight-face chart. The two seam ends are artificial fragment boundaries, not
an approved full garment cut. No cloth contact, fitting or pose changes.
"""
from pathlib import Path
from collections import defaultdict
import argparse,json,time,hashlib,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_local_raglan_dart as L
import diagnose_raglan_development_prerequisites as R
import diagnose_independent_neutral_pattern as N
import diagnose_independent_armhole_strip as U
import diagnose_material_panel_freedom as G
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import resolve_wardrobe,build_wardrobe

APEX=7403;MOUTH=7161;CONCAVE=7404
SADDLE=5942
NEG_ENDS=(5941,7455)
C_SHA=L.C_SHA
EDGE_BAND=1e-10 # exact development floating error, not textile allowance
AREA_BAND=L.AREA_EPS

def groups(adj):
    remaining=set(adj);parts=[]
    while remaining:
        s=min(remaining);remaining.remove(s);stack=[s];part={s}
        while stack:
            j=stack.pop()
            for k in sorted(adj[j]&remaining):
                remaining.remove(k);part.add(k);stack.append(k)
        parts.append(sorted(part))
    return parts

def open_cuts(V,T,cuts):
    """Disjoint corner fan components across uncut edges; every cut pair
    uses opposite original face orientation. No new material triangles.
    """
    E=U.mesh_edges(T);cuts={U.key(*e) for e in cuts}
    assert all(e in E and len(E[e])==2 for e in cuts)
    adj=defaultdict(set)
    face_adj={j:set() for j in range(len(T))}
    for e,rows in E.items():
        assert len(rows)<=2
        if e not in cuts and len(rows)==2:
            i,j=rows;face_adj[i].add(j);face_adj[j].add(i)
            for x in e:adj[x,i].add(j);adj[x,j].add(i)
    A=np.empty_like(T);src=[]
    for v in np.unique(T):
        fids=np.flatnonzero((T==v).any(1))
        fan={int(j):adj[v,int(j)] for j in fids}
        for part in groups(fan):
            k=len(src);src.append(int(v))
            for j in part:A[j,T[j]==v]=k
    src=np.array(src,int);Q=V[src]
    assert np.array_equal(src[A],T) and np.array_equal(Q[A],V[T])
    flatE=U.mesh_edges(A);seams=[]
    for e in sorted(cuts):
        copies=[];dirs=[]
        for j in E[e]:
            row=T[j];a,b=e
            if row[(list(row).index(a)+1)%3]!=b:a,b=b,a
            a0=int(A[j,list(row).index(a)]);b0=int(A[j,list(row).index(b)])
            assert len(flatE[U.key(a0,b0)])==1
            copies.append([a0,b0]);dirs.append([a,b])
        assert dirs[0]==dirs[1][::-1] and copies[0]!=copies[1][::-1]
        seams.append((list(e),copies,list(E[e])))
    comps=groups(face_adj)
    assert set(range(len(T)))==set(j for comp in comps for j in comp)
    return Q,A,src,seams,comps

def develop(V,T,cuts):
    Q,A,src,seams,comp=open_cuts(V,T,cuts)
    X=np.full((len(Q),2),np.nan);components=[];max_edge=0.;max_area=0.;max_revisit=0.
    # Pieces are independent local charts, not laid out on a fabric roll.
    for faces in comp:
        AA=A[faces];ids=np.unique(AA);m=np.searchsorted(ids,AA);QQ=Q[ids]
        B=G.boundaries(m);assert len(B)==1 and len(B[0])==len(ids)
        xx,revisit=L.place(QQ,m)
        assert not np.isfinite(X[ids]).any();X[ids]=xx
        edges=np.array(sorted(U.mesh_edges(m)),int)
        l0=np.linalg.norm(QQ[edges[:,0]]-QQ[edges[:,1]],axis=1);l1=np.linalg.norm(xx[edges[:,0]]-xx[edges[:,1]],axis=1)
        ae=np.max(abs(L.area2(xx,m)-U.area(QQ,m)))
        le=np.max(abs(l0-l1))
        assert le<EDGE_BAND and ae<AREA_BAND and (L.area2(xx,m)>0).all()
        ov=L.check_overlap(xx,m)
        paths=L.path_matrix(QQ,m);chords=np.linalg.norm(xx[:,None]-xx[None,:],axis=2);upper=np.triu(np.ones_like(chords,dtype=bool),1)
        assert not ((chords>paths+L.EPS)&upper).any()
        components.append(dict(faces=faces,flat_vertices=ids.tolist(),boundary_vertices=len(B[0]),dual_tree=True,
            material_area_mm2=float(U.area(QQ,m).sum()*1e6),flat_area_mm2=float(L.area2(xx,m).sum()*1e6),
            edge_error_mm=float(le*1000),triangle_area_error_mm2=float(ae*1e6),overlap=ov,
            intact_open_graph_path_pairs=int(upper.sum()),open_graph_path_violations=0))
        max_edge=max(max_edge,le);max_area=max(max_area,ae);max_revisit=max(max_revisit,revisit)
    assert np.isfinite(X).all()
    report=dict(flat_faces=len(A),flat_vertices=len(Q),pieces=len(comp),source_rejoin_exact=True,components=components,
        maximum_edge_error_mm=float(max_edge*1000),maximum_triangle_area_error_mm2=float(max_area*1e6),
        placement_revisit_error_mm=float(max_revisit*1000),
        overlap_pairs=sum(len(c["overlap"]["positive_area_overlap_pairs"]) for c in components),
        maximum_overlap_mm2=max(c["overlap"]["max_overlap_mm2"] for c in components),
        path_pairs=sum(c["intact_open_graph_path_pairs"] for c in components),path_violations=0)
    return Q,A,src,X,seams,comp,report

def corner_angle(P,center,face):
    v=[int(x) for x in face if x!=center];assert len(v)==2
    a,b=P[v]-P[center]
    return float(np.arctan2(np.linalg.norm(np.cross(a,b)),a@b))

def preserve_previous(P,T,ids,old_rows,A,src,X):
    """Exact old local flat chart modulo Euclidean placement, using corner
    correspondences, not a nearest-vertex match or regenerated pattern."""
    O=T[old_rows];oi=np.unique(O);OO=np.searchsorted(oi,O);V=P[oi]
    ap=int(np.flatnonzero(ids[oi]==APEX)[0]);m=int(np.flatnonzero(ids[oi]==MOUTH)[0])
    Q0,A0,S0,dup,_=L.cut_local(V,OO,ap,m);X0,_=L.place(Q0,A0)
    assert len(Q0)==10 and len(A0)==8
    corr={}
    for x,y in zip(A0.ravel(),A[old_rows].ravel()):
        a,b=int(x),int(y)
        assert oi[S0[a]]==src[b]
        assert corr.setdefault(a,b)==b
    j=np.array([corr[i] for i in range(len(Q0))],int);assert len(set(j))==len(Q0)
    D0=np.linalg.norm(X0[:,None]-X0[None,:],axis=2)
    D1=np.linalg.norm(X[j,None]-X[j][None,:],axis=2)
    err=float(abs(D0-D1).max());assert err<EDGE_BAND
    g0=float(np.linalg.norm(X0[m]-X0[dup]));g1=float(np.linalg.norm(X[j[m]]-X[j[dup]]))
    assert abs(g0-0.007608921814776662)<1e-10 and abs(g0-g1)<EDGE_BAND
    return dict(original_faces=8,original_flat_vertices=10,all_original_45_chord_pairs=True,
       max_old_chart_chord_error_mm=err*1000,prior_positive_dart_gap_mm=g0*1000,new_positive_dart_gap_mm=g1*1000,
       prior_corner_to_new_flat_ids=j.tolist(),no_previous_face_or_cut_changed=True)

def path_invariants(V,T,Q,A,src,X,components,W,whole,ids):
    original=L.path_matrix(V,T)
    graph=R.graph(W,whole);rows=[]
    for j in ids:
        d,_=G.distances(graph,int(j));assert np.isfinite(d[ids]).all();rows.append(d[ids])
    whole_dist=np.array(rows)
    out=[]
    for f in components:
        a=A[f];use=np.unique(a);q=Q[use];m=np.searchsorted(use,a)
        path=L.path_matrix(q,m);orig=original[src[use,None],src[use][None,:]]
        native=whole_dist[src[use,None],src[use][None,:]]
        chord=np.linalg.norm(X[use,None]-X[use][None,:],axis=2);upper=np.triu(np.ones(chord.shape,bool),1)
        intact=(path<=orig+EDGE_BAND)&upper
        localbad=(chord>orig+L.EPS)&upper;wholebad=(chord>native+L.EPS)&upper
        assert not (localbad&intact).any()
        w=np.where(wholebad,chord-native,0.);i,j=np.unravel_index(np.argmax(w),w.shape)
        out.append(dict(pairs=int(upper.sum()),unchanged_local_path_pairs=int(intact.sum()),
            local_uncut_path_shortcut_violations=int(localbad.sum()),local_uncut_violation_with_intact_path=0,
            full_panel_uncut_path_shortcut_violations=int(wholebad.sum()),max_full_uncut_excess_mm=float(w.max()*1000),
            worst_source_ids=ids[src[use[[i,j]]]].tolist() if wholebad.any() else [],
            worst_flat_chord_mm=float(chord[i,j]*1000) if wholebad.any() else 0.,
            worst_full_uncut_path_mm=float(native[i,j]*1000) if wholebad.any() else 0.))
    return dict(pieces=out,uncut_full_panel_shortcuts_not_valid_after_real_seam=True,
          no_cross_piece_planar_chord_constraint=True,continuation_beyond_fragment_not_proven=True)

def synthetic_controls():
    # A saddle fan with alternating z: angles exceed 360 degrees even
    # though all four original triangles and edges are nondegenerate.
    V=np.array([[0.,0.,0.],[.1,0.,.05],[0.,.1,-.05],[-.1,0.,.05],[0.,-.1,-.05]])
    T=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,1]])
    theta=sum(corner_angle(V,0,t) for t in T);assert theta>2*np.pi
    _,_,_,_,_,c1,negative=develop(V,T,[(0,1)])
    _,_,_,_,_,c2,positive=develop(V,T,[(0,1),(0,3)])
    assert len(c1)==1 and negative["overlap_pairs"]>0
    assert len(c2)==2 and positive["overlap_pairs"]==0
    print(json.dumps(dict(phase="saddle_controls",synthetic_surplus_deg=float(np.rad2deg(theta-2*np.pi)),
        single_terminal_cut_overlaps=negative["overlap_pairs"],single_terminal_max_overlap_mm2=negative["maximum_overlap_mm2"],
        two_edge_continuation_pieces=len(c2),two_edge_overlap_pairs=positive["overlap_pairs"],source_rejoin=True)),flush=True)

def run(source,state,draw):
    start=time.process_time();rest=apply_morphs(source,state,{})
    top=next(z for z in build_wardrobe(source,rest,resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}})) if z["name"]=="top")
    V=top["positions"].astype(float);T=top["indices"].reshape(-1,3).astype(int)
    assert (len(V),len(T))==(7468,14674)
    old=N.classify_openings(V,T);labels={int(i):k for k,z in old.items() for i in z}
    expected={"hem":1781.4078485248199,"neck":983.3574594609748,"cuff_r":314.32559652547525,"cuff_l":319.5366773847316}
    openings={k:U.length(V[z],True)*1000 for k,z in old.items()};assert max(abs(openings[k]-v) for k,v in expected.items())<1e-6
    a=V[old["hem"]].mean(0);c=V[old["neck"]].mean(0)
    W,sides,S,n=N.plane_split(V,T,V[:,2]-a[2]-(c[2]-a[2])/(c[1]-a[1])*(V[:,1]-a[1]),labels)
    patches,rails,raglan=N.cut_layout(W,sides,S);patch=next(q for q in patches if q["name"]=="front_sleeve_r");B=patch["boundary"];T=patch["faces"]
    assert (len(B),len(T),n)==(336,2372,672)
    _,_,r=R.boundary_labels(W,sides,S,patch,raglan);I,K,k,curv=R.curvature(W,T,B)
    KM=dict(zip(map(int,I),map(float,K)))
    old_mask=((T==APEX)|(T==CONCAVE)).any(1);old_faces=T[old_mask];old_ids=np.unique(old_faces)
    assert len(old_faces)==8 and len(old_ids)==9
    # Select strongest absolute nonzero curvature among interior vertices
    # whose full fan shares at least one actual old face. This avoids
    # topologically disconnected merely vertex-touching additions.
    shared=[]
    for j in sorted(set(old_ids)&set(I)-{APEX}):
        union=T[(old_mask|(T==j).any(1))]
        it=np.unique(union);u=np.searchsorted(it,union);be=G.boundaries(u);assert len(be)==1
        shared.append(dict(source_id=int(j),K_deg=float(np.rad2deg(KM[j])),shared_faces=int((old_mask&(T==j).any(1)).sum()),
                           union_faces=len(union),union_interior=it[np.setdiff1d(np.arange(len(it)),be[0])].tolist()))
    shared.sort(key=lambda x:abs(x["K_deg"]),reverse=True);assert shared[0]["source_id"]==SADDLE
    mask=old_mask|(T==SADDLE).any(1);P=T[mask];old_rows=np.flatnonzero(old_mask[mask])
    ids=np.unique(P);p=np.searchsorted(ids,P);V0=W[ids];assert np.array_equal(ids[p],P) and len(P)==11
    idx={int(j):i for i,j in enumerate(ids)};ap=idx[APEX];mo=idx[MOUTH];sa=idx[SADDLE]
    boundary=G.boundaries(p)[0];nativeB=ids[boundary]
    assert set(ids[np.setdiff1d(np.arange(len(ids)),boundary)])=={APEX,SADDLE}
    olddart=U.key(ap,mo);assert APEX in I and SADDLE in I and MOUTH in r
    assert abs(np.rad2deg(KM[APEX])-30.197654728381973)<1e-7 and abs(np.rad2deg(KM[SADDLE])+6.20551499292998)<1e-7
    assert all(j in nativeB and j not in B for j in NEG_ENDS)
    E=U.mesh_edges(p)
    # Minimum two cuts at a surplus vertex. To keep previous eight-face
    # chart entirely intact, neither seam edge may split two old faces;
    # deliberately use the two edges strictly in the additional fan.
    eligible=[]
    for e,f in E.items():
        if sa in e and len(f)==2 and not set(f)&set(old_rows):
            other=next(x for x in e if x!=sa)
            if other in boundary:eligible.append(int(ids[other]))
    assert sorted(eligible)==list(NEG_ENDS)
    cut2=[U.key(sa,idx[j]) for j in NEG_ENDS]
    fan=np.flatnonzero((p==sa).any(1));theta=sum(corner_angle(V0,sa,p[i]) for i in fan)
    assert abs(theta-(2*np.pi-KM[SADDLE]))<1e-10 and theta>2*np.pi
    heights=[]
    for i in fan:
        a,b=V0[[int(x) for x in p[i] if x!=sa]]
        heights.append(float(np.linalg.norm(np.cross(a-V0[sa],b-a))/np.linalg.norm(b-a)))
    rho=min(heights)/2
    # On this radius each complete triangular sector contains the disk
    # wedge; a single terminal cut leaves one connected fan of >360 deg.
    # Exact development must overlap by at least excess-angle * r^2/2.
    overlap_lower=(theta-2*np.pi)*rho*rho/2
    assert overlap_lower>AREA_BAND
    # Negative control: keep positive dart, add only one terminal cut at
    # the negative apex. Exact chart develops but must overlap.
    Q1,A1,s1,X1,seam1,comp1,negative=develop(V0,p,[olddart,cut2[0]])
    assert len(comp1)==1 and int((s1==sa).sum())==1 and negative["overlap_pairs"]>0
    assert negative["maximum_overlap_mm2"]>=overlap_lower*1e6-1e-6 or sum(x[2] for z in negative["components"] for x in z["overlap"]["positive_area_overlap_pairs"])>=overlap_lower*1e6-1e-6
    # Single predeclared continuing seam (two local cut edges) through
    # saddle. Split into pieces, not widen, flatten, or smooth material.
    Q,A,src,X,seams,components,report=develop(V0,p,[olddart,*cut2])
    assert len(components)==2 and int((src==sa).sum())==2 and report["overlap_pairs"]==0
    old_chart=preserve_previous(V0,p,ids,old_rows,A,src,X)
    paths=path_invariants(V0,p,Q,A,src,X,components,W,T,ids)
    bypiece=[];sectors=[]
    for f in components:
        ss=sorted(set(f)&set(fan));ang=sum(corner_angle(V0,sa,p[i]) for i in ss)
        sectors.append(float(np.rad2deg(ang)));assert 0<ang<2*np.pi
        bypiece.append(dict(source_faces=P[f].tolist(),saddle_sector_deg=float(np.rad2deg(ang)),prior_8_faces=int(len(set(f)&set(old_rows)))))
    assert max(z["prior_8_faces"] for z in bypiece)==8 and abs(sum(sectors)-np.rad2deg(theta))<1e-8
    seamrows=[]
    for e,cp,f in seams:
        src_e=ids[e].tolist();L3=float(np.linalg.norm(V0[e[0]]-V0[e[1]]))
        lengths=[float(np.linalg.norm(X[z[0]]-X[z[1]])) for z in cp]
        assert max(abs(q-L3) for q in lengths)<EDGE_BAND
        seamrows.append(dict(source_edge=src_e,source_faces=P[f].tolist(),ordered_flat_edges=cp,
           ordered_source_corners=[ids[src[z]].tolist() for z in cp],native_length_mm=L3*1000,paired_length_mm=[x*1000 for x in lengths],
           paired_error_mm=abs(lengths[0]-lengths[1])*1000,kind="existing_positive_dart" if set(src_e)=={APEX,MOUTH} else "local_continuing_seam_unextended"))
    # Preserve raglan arc, not just end-to-end length; use matching source
    # vertex identity of all intact original edges. 7404 remains exact
    # native concave turn in the component holding the old 8 triangles.
    arc=[7161,7164,7404,5939];arc_local=[idx[j] for j in arc]
    z=[]
    for a,b in zip(arc_local,arc_local[1:]):
        choices=[tuple(map(int,x)) for x in U.mesh_edges(A) if set(src[list(x)])=={a,b}]
        assert len(choices)==1
        aa,bb=choices[0]
        if src[aa]!=a:aa,bb=bb,aa
        if not z:z=[aa]
        assert z[-1]==aa;z.append(bb)
    m=next(f for f in components if set(old_rows)<=set(f));uu=np.unique(A[m]);mm=np.searchsorted(uu,A[m]);cb=int(np.flatnonzero(uu==z[2])[0])
    turn,_=L.boundary_turn(X[uu],mm,cb);native=float(np.rad2deg(k[np.flatnonzero(B==CONCAVE)[0]]));assert abs(turn-native)<1e-8
    native_l=np.linalg.norm(np.diff(W[arc],axis=0),axis=1);flat_l=np.linalg.norm(np.diff(X[z],axis=0),axis=1)
    assert max(abs(native_l-flat_l))<EDGE_BAND
    assert np.array_equal(ids[src[A]],P)
    out=dict(phase="result",decision="HOLD_ADJACENT_CURVATURE_LOCAL_SEAM_ONLY",neutral_only=True,panel="front_sleeve_r",
       original_opening_dimensions_mm=openings,selection_among_complete_face_sharing_interior_fans=shared,
       measurement_source_vertex_ids=ids.tolist(),measurement_source_faces=P.tolist(),native_local_boundary_source_ids=nativeB.tolist(),
       prior_positive_K_deg=float(np.rad2deg(KM[APEX])),adjacent_negative_K_deg=float(np.rad2deg(KM[SADDLE])),
       saddle_total_fan_angle_deg=float(np.rad2deg(theta)),min_sector_radius_mm=rho*1000,
       terminal_cut_overlap_necessary_lower_mm2=overlap_lower*1e6,terminal_cut_negative_control=negative,
       terminal_cut_source_edge=[SADDLE,NEG_ENDS[0]],continuing_seam_source_path=[NEG_ENDS[0],SADDLE,NEG_ENDS[1]],
       two_eligible_cut_ends_strictly_in_added_fan=eligible,cut_ends_full_panel_boundary=False,
       component_material_sectors=bypiece,prior_chart_preservation=old_chart,continuing_seam_positive_local=report,uncut_vs_open_material_path_bounds=paths,
       flat_triangle_to_source_vertex_ids=ids[src[A]].tolist(),flat_to_source_vertex_ids=ids[src].tolist(),
       stitch_seams=seamrows,seam_allowance_mm=None,stitch_legs_are_existing_material_not_fabric_allowance=True,
       raglan_arc=dict(source_ids=arc,flat_ids=z,native_mm=float(native_l.sum()*1000),flat_mm=float(flat_l.sum()*1000),
           native_concave_turn_deg=native,flat_concave_turn_deg=turn),
       other_full_panel_interior_defects_unresolved=len(I)-2,
       no_runtime_or_contact_changes=True,cpu_seconds=float(time.process_time()-start))
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1240,600),(31,36,45));D=ImageDraw.Draw(im)
        D.text((12,10),"ADJACENT RAGLAN CURVATURE | LOCAL SEAM REQUIRED | NO FULL PATTERN / CONTACT PASS",fill="white")
        D.text((12,29),"Orange: existing positive dart; green: continuing material seam; pink: preserved raglan; red: triangle overlap or failed single cut",fill="white")
        def xy(A,box,pad=15):
            lo=A.min(0);hi=A.max(0);v=min((box[2]-box[0]-2*pad)/max(1e-12,hi[0]-lo[0]),(box[3]-box[1]-2*pad)/max(1e-12,hi[1]-lo[1]));q=(lo+hi)/2
            return lambda P:np.column_stack([(box[0]+box[2])/2+(P[:,0]-q[0])*v,(box[1]+box[3])/2-(P[:,1]-q[1])*v])
        def line(Z,e,col,w=3):D.line([tuple(Z[j]) for j in e],fill=col,width=w)
        def face(Z,f,fill):D.polygon([tuple(Z[j]) for j in f],fill=fill,outline=(181,196,203))
        J=W[:,[0,1]];Y=xy(J[np.unique(T)],(4,55,293,530))(J)
        for t in T:D.polygon([tuple(Y[j]) for j in t],fill=(63,115,133))
        for t in P:D.polygon([tuple(Y[j]) for j in t],fill=(230,230,230))
        line(Y,r,(247,95,198),2);D.text((12,540),"Actual panel / 11 faces",fill="white")
        J=V0[:,[0,1]];Y=xy(J,(302,55,588,530))(J)
        for i,t in enumerate(p):face(Y,t,(75,101,127) if i in old_rows else (52,115,88))
        line(Y,[ap,mo],(255,153,54),4);line(Y,[idx[NEG_ENDS[0]],sa,idx[NEG_ENDS[1]]],(63,238,154),4)
        line(Y,arc_local,(247,95,198),4)
        for j in (ap,sa):D.text(tuple(Y[j]+[3,3]),str(ids[j]),fill="white")
        D.text((309,540),"Actual 3D fragment projection",fill="white")
        Y=xy(X1,(600,55,892,530))(X1);bad=set(i for i,j,k in negative["components"][0]["overlap"]["positive_area_overlap_pairs"])|set(j for i,j,k in negative["components"][0]["overlap"]["positive_area_overlap_pairs"])
        for i,t in enumerate(A1):face(Y,t,(150,70,70) if i in bad else (75,101,127))
        for e,cp,f in seam1:
            for h in cp:line(Y,h,(255,153,54) if set(ids[e])=={APEX,MOUTH} else (238,87,83),3)
        D.text((604,540),"Single terminal saddle cut: FAIL",fill="white")
        D.text((604,558),f"Actual overlap {negative['maximum_overlap_mm2']:.4f} mm2",fill="white")
        for i,faces in enumerate(components):
            use=np.unique(A[faces]);box=(900,55,1234,345) if len(faces)>1 else (900,350,1234,526)
            Y=xy(X[use],box)(X)
            for j in faces:face(Y,A[j],(75,101,127) if j in old_rows else (52,115,88))
            for e,cp,f in seams:
                for h in cp:
                    if set(h)<=set(use):line(Y,h,(255,153,54) if set(ids[e])=={APEX,MOUTH} else (63,238,154),3)
            if set(z)<=set(use):line(Y,z,(247,95,198),3)
        D.text((905,540),"Two local pieces / exact stitch match",fill="white")
        D.text((905,558),"Green seam ends are not garment edges",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=82,optimize=True);b=buf.getvalue()
        print(json.dumps({"phase":"visual","sha256":hashlib.sha256(b).hexdigest(),"width":im.width,"height":im.height,"jpeg_base64":base64.b64encode(b).decode()}),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    L.controls();synthetic_controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    source=load_gnm_asset(a.c_pack);_,profiles=R.H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__": main()
