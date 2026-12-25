"""One native material seam continuation to established raglan boundary.

Retain the prior 11-face saddle cut and eight-face positive dart. Find one
pair of vertex-disjoint shortest continuations on the real neutral source
sleeve material graph. Only cut topology and graph path necessary conditions
are audited. No full-panel flattening, cloth fit, runtime or pose change.
"""
from pathlib import Path
from collections import defaultdict
import argparse,heapq,json,hashlib,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_adjacent_raglan_curvature as D
import diagnose_local_raglan_dart as L
import diagnose_raglan_development_prerequisites as R
import diagnose_independent_neutral_pattern as N
import diagnose_independent_armhole_strip as U
import diagnose_material_panel_freedom as G
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import resolve_wardrobe,build_wardrobe

EPS=L.EPS
EDGE_BAND=D.EDGE_BAND
APEX=D.APEX;MOUTH=D.MOUTH;CONCAVE=D.CONCAVE;SADDLE=D.SADDLE;ENDS=D.NEG_ENDS
C_SHA=D.C_SHA

def route(graph,E,start,targets,stop,blocked):
    """Shortest allowed native edge path, deterministic positive-cost
    Dijkstra; every boundary is absorbing, only eligible raglan accepted.
    No previously examined local vertex may be transited.
    """
    d={start:0.};pred={};queue=[(0.,start)]
    while queue:
        dist,u=heapq.heappop(queue)
        if dist!=d[u]:continue
        if u in targets:
            p=[u]
            while p[-1]!=start:p.append(pred[p[-1]])
            return p[::-1],dist
        if u in stop:continue
        for v,w in sorted(graph[u]):
            if v in blocked or (v in stop and v not in targets) or len(E[U.key(u,v)])!=2:continue
            assert w>0
            n=dist+w
            if n<d.get(v,float("inf")):
                d[v]=n;pred[v]=u;heapq.heappush(queue,(n,v))
    return [],float("inf")

def graph_controls():
    # An independently shortest path can still be forbidden by a blocked
    # source chart or an unrelated boundary. An absorbing off-target
    # boundary must not be traversed. One deterministic positive control.
    graph=[[(1,1.),(2,2.)],[(0,1.),(3,1.)],[(0,2.),(4,2.)],[(1,1.),(4,1.)],[(2,2.),(3,1.)]]
    E={U.key(i,j):[0,1] for i,a in enumerate(graph) for j,_ in a}
    a,l=route(graph,E,0,{4},{4},set());assert a==[0,1,3,4] and l==3.
    b,k=route(graph,E,0,{4},{3,4},set());assert b==[0,2,4] and k==4.
    c,m=route(graph,E,0,{4},{3,4},{2});assert not c and np.isinf(m)
    print(json.dumps(dict(phase="controls",shortest_allowed_length=3.,off_target_boundary_absorbing_length=4.,
        blocked_disconnected_route_rejected=True)),flush=True)

def disk_partition(V,T,components):
    rows=[]
    for f in components:
        A=T[f];i=np.unique(A);p=np.searchsorted(i,A);q=V[i]
        E=U.mesh_edges(p);B=G.boundaries(p);assert len(B)==1
        assert len(i)-len(E)+len(f)==1
        I,K,k,cv=R.curvature(q,p,B[0])
        rows.append(dict(faces=len(f),vertices=len(i),edges=len(E),euler=1,
            simple_boundary_vertices=len(B[0]),remaining_interior_nonzero_defects=int((abs(K)>R.ANGLE_EPS).sum()),
            max_abs_interior_defect_deg=float(np.rad2deg(abs(K).max())) if len(I) else 0.,
            source_material_area_mm2=float(U.area(q,p).sum()*1e6),curvature=cv))
    return rows

def run(source,state,draw):
    t0=time.process_time();rest=apply_morphs(source,state,{})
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
    E=U.mesh_edges(T);_,_,r=R.boundary_labels(W,sides,S,patch,raglan);I,K,k,curv=R.curvature(W,T,B)
    nativeB=set(map(int,B));active=set(map(int,np.unique(T)));K0=dict(zip(map(int,I),map(float,K)))
    old_mask=((T==APEX)|(T==CONCAVE)).any(1);mask=old_mask|(T==SADDLE).any(1)
    P=T[mask];ids=np.unique(P);p=np.searchsorted(ids,P);V0=W[ids];assert len(P)==11 and len(ids)==11
    assert abs(np.rad2deg(K0[SADDLE])+6.20551499292998)<1e-7
    idx={int(j):i for i,j in enumerate(ids)};preserve=set(map(int,ids));assert all(j in active and j not in nativeB for j in ENDS)
    old_rows=np.flatnonzero(old_mask[mask]);assert len(old_rows)==8
    localcuts=[U.key(idx[APEX],idx[MOUTH]),*(U.key(idx[SADDLE],idx[j]) for j in ENDS)]
    Q0,A0,s0,X0,local_seams,local_components,local_report=D.develop(V0,p,localcuts)
    assert local_report["overlap_pairs"]==0 and len(Q0)==15 and len(local_components)==2
    prior_chart=D.preserve_previous(V0,p,ids,old_rows,A0,s0,X0)
    assert prior_chart["max_old_chart_chord_error_mm"]<1e-8

    # One criterion: independently shortest allowable routes. Both are
    # measured on the same source graph. A disjoint pair attaining each
    # individual lower bound is also jointly minimum total continuation.
    # Do not enter another actual boundary, the 11-face region, the
    # previously cut dart, or the raglan/rail junctions. End at the first
    # true raglan boundary vertex, never merely at a nearby body point.
    targets=set(map(int,r[1:-1]))-preserve;graph=R.graph(W,T)
    paths=[];lens=[]
    for e in ENDS:
        q,l=route(graph,E,e,targets,nativeB,preserve-{e})
        assert q and q[0]==e and q[-1] in targets and len(set(q))==len(q)
        assert not (set(q[1:])&preserve) and not (set(q[:-1])&nativeB)
        assert all(len(E[U.key(i,j)])==2 for i,j in zip(q,q[1:]))
        assert abs(l-np.linalg.norm(np.diff(W[q],axis=0),axis=1).sum())<EDGE_BAND
        paths.append(q);lens.append(l)
    assert not (set(paths[0])&set(paths[1]))
    assert paths==[[5941,5898,5897,5938],[7455,7456,7399,7400,7158]]
    line=paths[0][::-1]+[SADDLE]+paths[1]
    assert len(line)==len(set(line)) and set(line[1:-1]).isdisjoint(nativeB) and set(line[1:-1])&preserve=={SADDLE,*ENDS}
    continuing_edges=[U.key(i,j) for i,j in zip(line,line[1:])]
    assert len(continuing_edges)==len(set(continuing_edges))
    assert U.key(APEX,MOUTH) not in continuing_edges and set(line).isdisjoint({APEX,MOUTH,CONCAVE})
    total=float(np.linalg.norm(np.diff(W[line],axis=0),axis=1).sum())
    old_local_length=sum(np.linalg.norm(W[SADDLE]-W[j]) for j in ENDS)
    assert abs(total-sum(lens)-old_local_length)<EDGE_BAND

    # Topology audit, NOT a new planar development. Every original source
    # face and corner is retained by exact original identity.
    allcuts=[U.key(APEX,MOUTH),*continuing_edges]
    Q,A,src,seams,comps=D.open_cuts(W,T,allcuts)
    assert len(comps)==2 and np.array_equal(src[A],T) and np.array_equal(Q[A],W[T])
    cutE=U.mesh_edges(A)
    assert all(len(f)<=2 for f in cutE.values())
    assert sum(map(len,comps))==len(T)
    partition=disk_partition(Q,A,comps)
    face_comp={int(j):i for i,faces in enumerate(comps) for j in faces}
    local_faces=np.flatnonzero(mask)
    # All original local flat corner copies must map bijectively to a
    # consistent identity in the full continued-cut topology.
    lcorr={}
    for a,b in zip(A0.ravel(),A[local_faces].ravel()):
        a,b=int(a),int(b);assert ids[s0[a]]==src[b]
        assert lcorr.setdefault(a,b)==b
    ii=np.array([lcorr[j] for j in range(len(Q0))],int)
    assert len(set(ii))==len(Q0)
    local_component_map=[]
    for f in local_components:
        z={face_comp[int(local_faces[j])] for j in f};assert len(z)==1
        local_component_map.append(next(iter(z)))
    assert local_component_map[0]!=local_component_map[1]
    assert np.array_equal(Q[ii],Q0)

    # Old panel external boundary, including every existing raglan edge,
    # remains present once, in the original source orientation/metric.
    native_edges={e:f for e,f in E.items() if len(f)==1};audit=[]
    for e,f in sorted(native_edges.items()):
        j=f[0];a,b=e;aa=int(A[j,list(T[j]).index(a)]);bb=int(A[j,list(T[j]).index(b)])
        assert len(cutE[U.key(aa,bb)])==1 and np.array_equal(src[[aa,bb]],[a,b])
        audit.append(abs(np.linalg.norm(Q[aa]-Q[bb])-np.linalg.norm(W[a]-W[b])))
    assert len(native_edges)==len(B) and max(audit)<EDGE_BAND
    raglan_len=float(np.linalg.norm(np.diff(W[r],axis=0),axis=1).sum())
    seam_lengths=[];by_edge={}
    for e,cp,f in seams:
        lengths=[float(np.linalg.norm(Q[a]-Q[b])) for a,b in cp]
        nominal=float(np.linalg.norm(W[e[0]]-W[e[1]]));assert max(abs(x-nominal) for x in lengths)<EDGE_BAND
        row=dict(source_edge=e,original_faces=f,ordered_cut_edges=cp,ordered_source_vertices=[src[x].tolist() for x in cp],
           source_length_mm=nominal*1000,paired_material_length_mm=[x*1000 for x in lengths],paired_error_mm=abs(lengths[0]-lengths[1])*1000,
           kind="old_positive_dart" if e==list(U.key(APEX,MOUTH)) else "continuing_seam")
        seam_lengths.append(row);by_edge[tuple(e)]=row
    lseam=sum(row["paired_material_length_mm"][0] for row in seam_lengths if row["kind"]=="continuing_seam")
    rseam=sum(row["paired_material_length_mm"][1] for row in seam_lengths if row["kind"]=="continuing_seam")
    assert max(abs(lseam-total*1000),abs(rseam-total*1000))<1e-6

    # Two local piece coordinates retained exactly. Test their straight
    # chords against all *full-panel* paths now available after cutting,
    # including paths outside the 11-face fragment. This still says
    # nothing about flattening those exterior triangles.
    og=R.graph(W,T);cg=R.graph(Q,A);pathrows=[];bypass=[]
    for part,fullpart in zip(local_components,local_component_map):
        patch_ids=np.unique(A0[part]);map_ids=ii[patch_ids];original=ids[s0[patch_ids]]
        Dorig=[];Dcut=[]
        for j,j0 in zip(map_ids,original):
            dc,_=G.distances(cg,int(j));do,_=G.distances(og,int(j0))
            Dcut.append(dc[map_ids]);Dorig.append(do[original])
        dcut=np.array(Dcut);dorig=np.array(Dorig);assert np.isfinite(dcut).all()
        chord=np.linalg.norm(X0[patch_ids,None]-X0[patch_ids][None,:],axis=2);triu=np.triu(np.ones(chord.shape,bool),1)
        bad0=triu&(chord>dorig+EPS);bad1=triu&(chord>dcut+EPS)
        pathrows.append(dict(local_chart_piece_faces=len(part),whole_component_index=fullpart,pairs=int(triu.sum()),
           original_full_uncut_path_violations=int(bad0.sum()),continued_cut_full_graph_path_violations=int(bad1.sum()),
           unchanged_full_path_pairs=int((triu&(abs(dcut-dorig)<EDGE_BAND)).sum()),
           max_raw_continued_cut_chord_excess_mm=float(max(0.,(chord-dcut)[triu].max())*1000) if triu.any() else 0.,
           min_continued_cut_slack_mm=float((dcut-chord)[triu].min()*1000)))
        for a,b in zip(*np.where(bad1)):
            distance,pr=G.distances(cg,int(map_ids[a]));path=G.path_witness(pr,int(map_ids[a]),int(map_ids[b]))
            bypass.append(dict(local_flat_pair=patch_ids[[a,b]].tolist(),source_ids=original[[a,b]].tolist(),full_cut_path_source_ids=src[path].tolist(),
               flat_chord_mm=float(chord[a,b]*1000),full_cut_graph_path_mm=float(distance[map_ids[b]]*1000),
               full_cut_path_vertex_ids=list(map(int,path)),exact_path_edge_lengths_mm=(np.linalg.norm(np.diff(Q[path],axis=0),axis=1)*1000).tolist(),
               minimum_total_path_extension_or_chord_reduction_mm=float((chord[a,b]-distance[map_ids[b]])*1000),
               minimum_uniform_path_edge_expansion_percent=float((chord[a,b]/distance[map_ids[b]]-1)*100)))
    assert sum(r["pairs"] for r in pathrows)==69 and sum(r["original_full_uncut_path_violations"] for r in pathrows)==8

    # Each material seam interior vertex has two boundary fans after
    # cutting. Report intrinsic sector angles, not just a smooth-looking
    # line. No seam-allowance or grain measurement inferred.
    angle_rows=[]
    for j in line:
        copies=np.flatnonzero(src==j);assert len(copies)==2
        sector=[]
        for u in copies:
            faces=np.flatnonzero((A==u).any(1));s=sum(D.corner_angle(Q,int(u),A[f]) for f in faces)
            assert len({face_comp[int(f)] for f in faces})==1
            sector.append(float(np.rad2deg(s)))
        if j in nativeB:
            origtheta=np.pi-float(k[np.flatnonzero(B==j)[0]])
        else:origtheta=2*np.pi-K0[j]
        assert abs(sum(sector)-np.rad2deg(origtheta))<1e-8
        angle_rows.append(dict(source_id=j,native_boundary=j in nativeB,cut_side_sector_deg=sector,
            original_material_angle_deg=float(np.rad2deg(origtheta))))
    # Same original raglan seam boundary arcs, split at two new T junctions.
    start_i,end_i=sorted([int(np.flatnonzero(r==q)[0]) for q in (line[0],line[-1])])
    arc=r[start_i:end_i+1]
    arc_l=float(np.linalg.norm(np.diff(W[arc],axis=0),axis=1).sum())
    assert MOUTH in arc and all(U.key(i,j) in native_edges for i,j in zip(arc,arc[1:]))
    old_area=float(U.area(W,T).sum()*1e6);new_area=float(U.area(Q,A).sum()*1e6);assert abs(old_area-new_area)<1e-7
    remain=sum(z["curvature"]["interior_vertices"] for z in partition)
    out=dict(phase="result",decision="HOLD_NATIVE_CONTINUING_SEAM_TO_RAGLAN_BOUNDARY_TOPOLOGY_ONLY",
        neutral_only=True,material_panel="front_sleeve_r",opening_dimensions_mm=openings,local_11_faces=P.tolist(),
        prior_8_chart_preserved=prior_chart,prior_11_geometry=local_report,local_flat_to_full_cut_vertex_ids=ii.tolist(),
        local_piece_to_full_component=local_component_map,all_local_corner_identity_exact=True,
        shortest_continuation=dict(eligible_existing_raglan_terminal_ids=sorted(targets),blocked_local_material_ids=ids.tolist(),
          first_path=paths[0],second_path=paths[1],independent_shortest_lengths_mm=[q*1000 for q in lens],
          disjoint_vertex_ids=True,combined_continuation_is_graph_minimum_under_stated_constraints=True,
          not_continuous_surface_geodesic_or_manufacturable_minimum=True),
        completed_seam_source_path=line,completed_seam_length_mm=total*1000,existing_local_segment_length_mm=old_local_length*1000,
        true_raglan_endpoints=[line[0],line[-1]],relative_raglan_arc_between_endpoints=arc.tolist(),relative_raglan_arc_length_mm=arc_l*1000,
        all_source_face_corner_identity_exact=True,original_full_panel_faces=len(T),cut_full_panel_faces=len(A),
        original_used_material_vertices=len(active),cut_vertices=len(Q),component_topology=partition,
        source_material_area_mm2=old_area,cut_material_area_mm2=new_area,remaining_interior_vertices=remain,
        original_interior_vertices=len(I),all_original_native_boundary_edges_retained=len(native_edges),
        max_original_boundary_edge_length_error_mm=max(audit)*1000,original_raglan_arc_length_mm=raglan_len*1000,
        paired_cut_seams=seam_lengths,paired_continuation_material_lengths_mm=[lseam,rseam],
        seam_vertex_sector_angles=angle_rows,min_seam_sector_angle_deg=min(min(x["cut_side_sector_deg"]) for x in angle_rows),
        full_cut_graph_local_flat_chord_checks=pathrows,remaining_full_cut_graph_bypasses=bypass,
        seam_allowance_mm=None,body_clearance_or_sewing_strength_not_proven=True,no_global_flattening=True,no_runtime_or_contact_change=True,
        cpu_seconds=float(time.process_time()-t0))
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1250,650),(31,36,45));D0=ImageDraw.Draw(im)
        D0.text((12,9),"CONTINUING SEAM TO REAL RAGLAN BOUNDARY | MEASURED NEUTRAL SOURCE TOPOLOGY ONLY | HOLD",fill="white")
        D0.text((12,29),"Green: exact local seam extension | orange: original dart | pink: raglan boundary | white: original 11 material triangles",fill="white")
        def xy(P,box,pad=15):
            lo=P.min(0);hi=P.max(0);s=min((box[2]-box[0]-2*pad)/max(1e-12,hi[0]-lo[0]),(box[3]-box[1]-2*pad)/max(1e-12,hi[1]-lo[1]));m=(lo+hi)/2
            return lambda X:np.column_stack([(box[0]+box[2])/2+(X[:,0]-m[0])*s,(box[1]+box[3])/2-(X[:,1]-m[1])*s])
        def ln(Z,path,col,width=3):D0.line([tuple(Z[i]) for i in path],fill=col,width=width)
        cols=[(60,118,143),(103,147,99)]
        Y=W[:,[0,1]];Z=xy(Y[np.unique(T)],(4,53,415,590))(Y)
        for i,f in enumerate(T):D0.polygon([tuple(Z[j]) for j in f],fill=cols[face_comp[i]])
        for f in P:D0.polygon([tuple(Z[j]) for j in f],fill=(240,240,240))
        ln(Z,r,(247,95,197),3);ln(Z,line,(64,235,151),4);ln(Z,[APEX,MOUTH],(255,157,45),3)
        D0.text((13,603),"Full panel source view / component colors",fill="white")
        # Zoom original source near new seam; show local faces and
        # topologically separated pieces in the same source, not flattened.
        use=np.unique(np.r_[line,ids,np.r_[r[start_i:end_i+1]]]);lo=Y[use].min(0)-.014;hi=Y[use].max(0)+.014
        zoom=Image.new("RGB",(408,536),(31,36,45));DZ=ImageDraw.Draw(zoom)
        YZ=xy(Y[use],(0,0,408,536))(Y)
        for i,f in enumerate(T):
            if ((Y[f]>=lo)&(Y[f]<=hi)).all(1).any():DZ.polygon([tuple(YZ[j]) for j in f],fill=cols[face_comp[i]])
        for f in P:DZ.polygon([tuple(YZ[j]) for j in f],fill=(240,240,240),outline=(112,118,123))
        def zline(path,col,width):DZ.line([tuple(YZ[j]) for j in path],fill=col,width=width)
        zline(arc,(247,95,197),4);zline(line,(64,235,151),4);zline([APEX,MOUTH],(255,157,45),4)
        for row in bypass:zline(row["full_cut_path_source_ids"],(255,93,77),2)
        for j in line:
            x,y=YZ[j];DZ.ellipse([x-3,y-3,x+3,y+3],fill="white")
            DZ.text((x+4,y+3),str(j),fill="white",stroke_width=1,stroke_fill=(24,31,40))
        im.paste(zoom,(421,53))
        D0.text((430,603),f"Native material path {total*1000:.3f} mm",fill="white")
        D0.text((430,621),"Real raglan termini; red = remaining shortcut",fill="white")
        # The two known local charts only. No full component flattening.
        for f in local_components:
            use=np.unique(A0[f]);box=(840,55,1242,360) if len(f)>1 else (840,370,1242,590)
            Z=xy(X0[use],box)(X0)
            for j in f:D0.polygon([tuple(Z[q]) for q in A0[j]],fill=(75,101,127) if j in old_rows else (52,115,88),outline=(181,196,203))
            for e,cp,fs in local_seams:
                for h in cp:
                    if set(h)<=set(use):ln(Z,h,(255,153,54) if set(ids[e])=={APEX,MOUTH} else (63,238,154),3)
            for row in bypass:
                h=row["local_flat_pair"]
                if set(h)<=set(use):ln(Z,h,(255,93,77),3)
        D0.text((845,603),"Previously proven 11-face charts unchanged",fill="white")
        D0.text((845,621),f"Remaining chord shortage {max([q['minimum_total_path_extension_or_chord_reduction_mm'] for q in bypass],default=0.):.6f} mm",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=82,optimize=True);b=buf.getvalue()
        print(json.dumps({"phase":"visual","sha256":hashlib.sha256(b).hexdigest(),"width":im.width,"height":im.height,"jpeg_base64":base64.b64encode(b).decode()}),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    graph_controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    source=load_gnm_asset(a.c_pack);_,profiles=R.H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__":main()
