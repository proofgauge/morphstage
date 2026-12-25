"""Measured local gather coupon beside fixed neutral raglan seam.

The existing full-panel metric conflict is not repaired by adding material
while leaving its shorter original path available. A single finite-width
one-fold fabric coupon demonstrates explicit extra material length and area
at a measured native stitch interval without point welding. All original
geometry and constraints remain unchanged. No actual sewing or full fit.
"""
from pathlib import Path
import argparse,json,hashlib,time,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_adjacent_raglan_curvature as D
import diagnose_local_raglan_dart as L
import diagnose_raglan_development_prerequisites as R
import diagnose_independent_neutral_pattern as N
import diagnose_independent_armhole_strip as U
import diagnose_material_panel_freedom as G
import diagnose_finite_triangle_contact as F
import diagnose_finite_triangle_fast as Q
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.wardrobe import resolve_wardrobe,build_wardrobe

EPS=L.EPS
C_SHA=L.C_SHA
PATH_ENDPOINTS=(5939,5941)
PATH_WITNESS=(5939,5898,5941)
COUPON_EDGE=PATH_WITNESS[:2]
BODY_CLEAR=.008
LOWER_CLEAR=.006

def make_coupon(A,B,n,w,delta,d):
    """One folded rectangular material ribbon; midpoint ridge along
    transverse width. delta = exact desired excess arc, not stretch.
    d = geometrical outward separation, not a material or thread size.
    """
    l=float(np.linalg.norm(B-A));e=(B-A)/l;n=n/np.linalg.norm(n)
    assert abs(e@n)<1e-12 and w>0 and delta>0 and d>0
    q=np.cross(n,e);q/=np.linalg.norm(q)
    excess=l+delta
    h=.5*np.sqrt(delta*(2*l+delta))
    S=np.array([A,A+(B-A)/2+h*n,B])+d*n
    # Three transverse points allocate a distinct central sewing rail.
    P=(S[:,None,:]+np.array([-w/2,0.,w/2])[None,:,None]*q).reshape(-1,3)
    flat=np.column_stack((np.repeat([0.,excess/2,excess],3),np.tile([-w/2,0.,w/2],3)))
    t=[]
    for i in range(2):
        for j in range(2):
            a0=3*i+j;b0=a0+3;t.extend([[a0,b0,b0+1],[a0,b0+1,a0+1]])
    T=np.array(t,int)
    # Exact piecewise isometric hinge: every edge and every individual
    # triangle area retains the new material flat metric.
    e0=np.array(sorted(U.mesh_edges(T)),int);LL=np.linalg.norm(flat[e0[:,0]]-flat[e0[:,1]],axis=1);LL3=np.linalg.norm(P[e0[:,0]]-P[e0[:,1]],axis=1)
    a2=L.area2(flat,T);a3=U.area(P,T);assert (a2>0).all()
    assert max(abs(LL-LL3))<D.EDGE_BAND and max(abs(a2-a3))<D.AREA_BAND
    arc=float(np.linalg.norm(np.diff(P[[1,4,7]],axis=0),axis=1).sum());assert abs(arc-excess)<D.EDGE_BAND
    sep=np.linalg.norm(P[[1,7]]-np.array([A,B]),axis=1);assert (sep>F.GEOM_EPS).all() and max(abs(sep-d))<D.EDGE_BAND
    ov=L.check_overlap(flat,T);assert not ov["positive_area_overlap_pairs"]
    out=dict(original_chord_mm=l*1000,new_flat_length_mm=excess*1000,retained_3d_arc_mm=arc*1000,
        actual_excess_mm=(arc-l)*1000,one_fold_height_mm=h*1000,finite_width_mm=w*1000,
        flat_area_mm2=float(a2.sum()*1e6),spatial_area_mm2=float(a3.sum()*1e6),
        extra_area_vs_flat_chord_width_mm2=delta*w*1e6,maximum_material_edge_error_mm=float(max(abs(LL-LL3))*1000),
        maximum_material_triangle_area_error_mm2=float(max(abs(a2-a3))*1e6),
        flat_overlap_pairs=len(ov["positive_area_overlap_pairs"]),independent_material_vertices=len(P),faces=len(T),
        two_attachment_link_lengths_mm=(sep*1000).tolist(),same_point_welding=False,new_material_rail_ids_unchanged=True,
        one_fold_only_not_general_minimum_height=True,thread_pitch_thickness_strength_measured=False)
    return P,T,flat,out,q,h

def contact(P,T,X,Y,m,kind):
    # Exact hardened finite-triangle comparisons. The existing body and
    # lower clearance bands remain untouched. Top coupon contact must
    # be separated because its material IDs are independent.
    rows,a=Q.audit(P,T,X,Y,m)
    bad=[]
    for key,z in rows.items():
        if z["contact"]!="separated" or z["clearance"] in ("deficit","unresolved","threshold_band"):
            bad.append(dict(pair=list(key),contact=z["contact"],clearance=z["clearance"],distance_mm=None if z["distance_m"] is None else z["distance_m"]*1000))
    gaps=[float(z["distance_m"]*1000) for z in rows.values() if z["distance_m"] is not None]
    return dict(query=kind,clearance_threshold_mm=1000*m,finite_pairs=a["checked_pairs"],contact_counts=a["contact_counts"],
                clearance_counts=a["clearance_counts"],bad_pairs=len(bad),first_bad_pairs=bad[:8],strict_crossing_pairs=[list(k) for k,z in rows.items() if z["contact"]=="strict_interior_cross"],
                min_tested_gap_mm=min(gaps) if gaps else None,
                broadphase_outside_band_if_no_pairs=not bool(rows),broadphase_radius_mm=(m+F.DISTANCE_BAND+F.GEOM_EPS)*1000,physical_pass=False)

def self_test(P,T):
    rows,a=Q.audit(P,T,P,T,0.,same_mesh=True)
    extra=[];unrelated=[]
    for k,v in rows.items():
        s=v["shared"]
        if v["contact"] in ("strict_interior_cross","coplanar_overlap_or_near") and v["topology"]!="shared_edge_expected_contact":
            extra.append([list(k),v["contact"],v["topology"]])
        if s==0 and v["contact"]!="separated":unrelated.append([list(k),v["contact"]])
    # A finite sheet hinge shares only expected topology. No physical
    # thickness, layer stacking, or self-contact mechanics is certified.
    assert not extra and not unrelated
    return dict(finite_pairs=a["checked_pairs"],contact_counts=a["contact_counts"],topology_counts=a["topology_counts"],
        extra_overlap_pairs=extra,unrelated_touch_pairs=unrelated,physical_thickness_not_certified=True)

def controls():
    A=np.zeros(3);B=np.array([.02,0.,0.]);n=np.array([0.,0.,1.]);w=.006;delta=.001;d=.002
    P,T,x,z,q,h=make_coupon(A,B,n,w,delta,d)
    assert abs(z["retained_3d_arc_mm"]-21)<1e-9 and z["extra_area_vs_flat_chord_width_mm2"]>0
    self_test(P,T)
    # Add a longer route between two existing endpoints. The old
    # short path remains: pure addition cannot increase distance.
    base=[[(1,.02)],[(0,.02),(2,.015)],[(1,.015)],[]]
    db,_=G.distances(base,0);base[0].append((3,.011));base[3].extend([(0,.011),(1,.010)]);base[1].append((3,.010))
    da,_=G.distances(base,0);assert da[2]==db[2] and .036>da[2]
    print(json.dumps(dict(phase="controls",finite_ribbon_hinge_metric=True,positive_original_to_material_gap=True,
       original_shortcut_remains_after_longer_graph_route=True,synthetic_no_extra_overlap=True)),flush=True)

def run(source,state,draw):
    start=time.process_time();rest=apply_morphs(source,state,{})
    layers=build_wardrobe(source,rest,resolve_wardrobe({"outfit":"sport_set","wardrobe":{"sleeve_length":1.}}))
    top=next(z for z in layers if z["name"]=="top");bottom=next(z for z in layers if z["name"]=="bottom")
    V=top["positions"].astype(float);T0=top["indices"].reshape(-1,3).astype(int)
    skinT=source["parts"]["skin"].reshape(-1,3).astype(int)
    bottomP=bottom["positions"].astype(float);bottomT=bottom["indices"].reshape(-1,3).astype(int)
    before_hash=[hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest() for x in (V,T0,rest,skinT,bottomP,bottomT)]
    assert (len(V),len(T0))==(7468,14674)
    opening=N.classify_openings(V,T0);labels={int(i):k for k,z in opening.items() for i in z}
    expected={"hem":1781.4078485248199,"neck":983.3574594609748,"cuff_r":314.32559652547525,"cuff_l":319.5366773847316}
    opens={k:U.length(V[z],True)*1000 for k,z in opening.items()};assert max(abs(opens[k]-v) for k,v in expected.items())<1e-6
    a=V[opening["hem"]].mean(0);c=V[opening["neck"]].mean(0)
    W,sides,S,n=N.plane_split(V,T0,V[:,2]-a[2]-(c[2]-a[2])/(c[1]-a[1])*(V[:,1]-a[1]),labels)
    patches,rails,raglan=N.cut_layout(W,sides,S);patch=next(q for q in patches if q["name"]=="front_sleeve_r");B=patch["boundary"];T=patch["faces"]
    assert (len(B),len(T),n)==(336,2372,672)
    _,_,r=R.boundary_labels(W,sides,S,patch,raglan);E=U.mesh_edges(T)
    local_mask=((T==D.APEX)|(T==D.CONCAVE)|(T==D.SADDLE)).any(1);P=T[local_mask];ids=np.unique(P);p=np.searchsorted(ids,P);M=W[ids]
    idx={int(j):i for i,j in enumerate(ids)};old_rows=np.flatnonzero(((P==D.APEX)|(P==D.CONCAVE)).any(1))
    q0,a0,s0,x0,seams0,comps0,pr=D.develop(M,p,[U.key(idx[D.APEX],idx[D.MOUTH]),*(U.key(idx[D.SADDLE],idx[j]) for j in D.NEG_ENDS)])
    previous=D.preserve_previous(M,p,ids,old_rows,a0,s0,x0)
    assert len(P)==11 and pr["overlap_pairs"]==0 and previous["max_old_chart_chord_error_mm"]<1e-8
    # Same previously measured continuation: no new route selection,
    # cuts or graph changes in this test.
    path=[5938,5897,5898,5941,5942,7455,7456,7399,7400,7158]
    orig_cuts=[U.key(D.APEX,D.MOUTH),*(U.key(a,b) for a,b in zip(path,path[1:]))]
    q1,a1,s1,seams1,whole_comps=D.open_cuts(W,T,orig_cuts)
    assert sorted(map(len,whole_comps))==[20,2352] and np.array_equal(s1[a1],T)
    faces=np.flatnonzero(local_mask);corr={}
    for i,j in zip(a0.ravel(),a1[faces].ravel()):assert corr.setdefault(int(i),int(j))==j
    Ppair=[0,3];j0,j1=[corr[i] for i in Ppair]
    assert ids[s0[Ppair]].tolist()==list(PATH_ENDPOINTS)
    cutgraph=R.graph(q1,a1);dist,pred=G.distances(cutgraph,j0);witness=G.path_witness(pred,j0,j1)
    assert s1[witness].tolist()==list(PATH_WITNESS)
    native=float(dist[j1]);chord=float(np.linalg.norm(x0[Ppair[0]]-x0[Ppair[1]]));delta=chord-native
    assert abs(delta*1000-.07822393603802019)<1e-8 and delta>EPS
    # The original 3D edge from outside the fixed 11-face local chart,
    # along its remaining whole-panel shortcut. 5939--5898 is not itself
    # on any prior cut, and neither incident source face is in the 11.
    edge=U.key(*COUPON_EDGE);ef=E[edge];assert len(ef)==2 and edge not in orig_cuts and not local_mask[ef].any()
    i,j=edge;A0=W[i];B0=W[j];e=(B0-A0)/np.linalg.norm(B0-A0);mid=(A0+B0)/2
    es=T[ef];third=[int(next(x for x in f if x not in edge)) for f in es]
    vv=W[es];normals=np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
    n0=normals.sum(0);n0-=e*(n0@e);n0/=np.linalg.norm(n0)
    # Source oriented face normals, choose away-facing sign only by
    # nearest skin sample. All contact later tested against actual
    # finite triangles (not against the nearest point approximation).
    near=int(np.argmin(np.linalg.norm(rest-mid,axis=1)))
    if (mid-rest[near])@n0<0:n0=-n0
    # Define one finite coupon width from actual adjacent face geometry.
    # This is an authored geometric fixture, not measured actual cloth
    # sewing allowance, thickness or a width optimization.
    heights=np.linalg.norm(np.cross(W[third]-A0,e),axis=1);width=float(min(heights));assert width>0
    side_proj=(W[np.unique(es)]-mid)@n0
    required_side_separation=max(0.,float(side_proj.max()))
    # For this single direction, one precise sufficient half-space
    # offset from adjacent source faces; add existing numerical path
    # comparison band solely to ensure strictly distinct positions.
    # It is not a physical thread, layer thickness or collision waiver.
    d=required_side_separation+EPS
    A,B0=W[COUPON_EDGE[0]],W[COUPON_EDGE[1]]
    Pnew,Tnew,flat,geom,q,h=make_coupon(A,B0,n0,width,delta,d)
    assert ((Pnew-mid)@n0>side_proj.max()).all()
    # Adding a longer independent route does not remove or alter the
    # original shorter whole-panel path. This test retains it explicitly.
    aug=[list(t) for t in cutgraph];u0,u1=witness[:2]
    # Hypothetical stitch/rail path lengths, graph abstraction only:
    # uniform centerline lift d at each end, real folded arc length.
    x=len(aug);aug.append([(u0,d)])
    y=len(aug);aug.append([(x,geom["retained_3d_arc_mm"]/1000),(u1,d)])
    aug[x].append((y,geom["retained_3d_arc_mm"]/1000));aug[u0].append((x,d));aug[u1].append((y,d))
    dist2,_=G.distances(aug,j0);assert abs(dist2[j1]-native)<D.EDGE_BAND and chord-dist2[j1]>EPS
    # Only new coupon is evaluated. Baseline old whole shirt has known
    # raw neutral contact failures; no claim of whole outfit pass.
    self_report=self_test(Pnew,Tnew)
    actual=[contact(Pnew,Tnew,rest,skinT,BODY_CLEAR,"actual_skin_8mm"),
            contact(Pnew,Tnew,bottomP,bottomT,LOWER_CLEAR,"actual_unchanged_bottom_6mm"),
            contact(Pnew,Tnew,V,T0,0.,"actual_unchanged_top_no_unrelated_contact")]
    after_hash=[hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest() for x in (V,T0,rest,skinT,bottomP,bottomT)]
    assert before_hash==after_hash
    # Original openings and exact native shoulder/raglan contour retained.
    raglan_arc=float(np.linalg.norm(np.diff(W[r],axis=0),axis=1).sum())
    out=dict(phase="result",decision="HOLD_GATHERED_EXTRA_RIBBON_NECESSARY_ONLY",neutral_only=True,
      original_openings_mm=opens,original_top_body_lower_arrays_byte_exact=True,original_full_material_graph_unchanged=True,
      previous_8_chart=previous,previous_11_geometry=pr,previous_raglan_arc_mm=raglan_arc*1000,
      original_full_cut_path_source_ids=list(PATH_WITNESS),original_full_cut_path_length_mm=native*1000,
      fixed_local_chart_chord_mm=chord*1000,measured_required_extra_path_mm=delta*1000,
      additional_coupon_source_edge=list(COUPON_EDGE),adjacent_original_source_faces=es.tolist(),
      edge_outside_fixed_11_faces=True,adjacent_source_triangle_altitudes_mm=(heights*1000).tolist(),
      fixture_width_rule="minimum adjacent source triangle altitude (ours, not textile allowance)",
      source_neighbor_normal_span_mm=[float(side_proj.min()*1000),float(side_proj.max()*1000)],
      half_space_offset_required_mm=required_side_separation*1000,
      numerical_extra_offset_mm=EPS*1000,selected_coupon_centerline_attachment_offset_mm=d*1000,
      measured_new_max_outward_height_mm=(d+h)*1000,source_nearest_skin_vertex_sign_proxy_distance_mm=float(np.linalg.norm(mid-rest[near])*1000),
      coupon_geometry=geom,coupon_self_finite=self_report,new_coupon_finite_actual_body_and_layer=actual,
      purely_additive_graph_shortcut_after_coupon_mm=float(dist2[j1]*1000),
      still_original_shortage_mm=float((chord-dist2[j1])*1000),graph_invariant_means_pure_addition_not_a_metric_remedy=True,
      no_existing_edge_stretched_or_removed=True,material_constants_and_thread_diameter=None,stitch_allowance_mm=None,
      actual_sewing_thread_contact_not_simulated=True,global_neutral_and_raised_pose_not_verified=True,
      no_runtime_change=True,cpu_seconds=float(time.process_time()-start))
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        import base64
        im=Image.new("RGB",(1200,560),(31,36,45));dr=ImageDraw.Draw(im)
        dr.text((12,8),"SINGLE GATHERED MATERIAL COUPON | FINITE 3D RIDGE | EXISTING RAGLAN SHORTCUT STILL FAILS",fill="white")
        dr.text((12,28),"Projection of actual source material and measured fixture; no garment solve, no manufacturing pattern, no point welding.",fill="white")
        def tx(A,box,pad=12):
            lo=A.min(0);hi=A.max(0);s=min((box[2]-box[0]-2*pad)/max(1e-12,hi[0]-lo[0]),(box[3]-box[1]-2*pad)/max(1e-12,hi[1]-lo[1]));c=(lo+hi)/2
            return lambda P:np.column_stack([(box[0]+box[2])/2+(P[:,0]-c[0])*s,(box[1]+box[3])/2-(P[:,1]-c[1])*s])
        Z=tx(W[np.unique(T)][:,[0,1]],(6,52,388,510))(W[:,[0,1]])
        for f in T:dr.polygon([tuple(Z[j]) for j in f],fill=(64,115,135))
        for f in P:dr.polygon([tuple(Z[j]) for j in f],fill=(228,228,228))
        dr.line([tuple(Z[j]) for j in r],fill=(247,95,198),width=3)
        dr.line([tuple(Z[j]) for j in PATH_WITNESS],fill=(255,89,82),width=4)
        dr.text((11,518),"Actual right raglan panel / red retained path",fill="white")
        dr.text((11,536),f"Graph shortage remains {delta*1000:.6f} mm",fill=(255,130,113))
        # Show a face-on projection of the source and coupon in its exact
        # local measurement frame; profile view contains real ridge height.
        loc=lambda X:np.column_stack([(X-mid)@e,(X-mid)@q,(X-mid)@n0])
        M0=loc(W[np.unique(es)]);mids=np.unique(es);M1=loc(Pnew)
        zoom=Image.new("RGB",(389,458),(31,36,45));dz=ImageDraw.Draw(zoom)
        f=tx(np.vstack([M0[:,:2],M1[:,:2]]),(0,0,389,458));Z0=f(loc(W)[:,:2]);Z1=f(M1[:,:2])
        for f0 in es:dz.polygon([tuple(Z0[j]) for j in f0],fill=(76,104,127),outline=(181,196,203))
        for f0 in Tnew:dz.polygon([tuple(Z1[j]) for j in f0],fill=(72,153,107),outline=(196,223,210))
        for j in sorted(set(k[1] for k in actual[2]["strict_crossing_pairs"])):
            vv=[tuple(Z0[k]) for k in T0[j]];dz.line(vv+vv[:1],fill=(255,95,87),width=2)
        dz.line([tuple(Z0[j]) for j in COUPON_EDGE],fill=(255,89,82),width=3)
        im.paste(zoom,(396,52))
        dr.text((400,518),f"Actual adjacent material / coupon width {width*1000:.3f} mm",fill="white")
        dr.text((400,536),f"Red outlines: {len(actual[2]['strict_crossing_pairs'])} strict upper-cloth pairs FAIL",fill=(255,130,113))
        a=loc(np.array([A,B0]));Z=tx(np.vstack([a[:,[0,2]],M1[:,[0,2]]]),(791,52,1196,510))(np.vstack([a[:,[0,2]],M1[:,[0,2]]]))
        dr.line([tuple(Z[0]),tuple(Z[1])],fill=(255,89,82),width=4)
        for k in (0,1,2):
            dr.line([tuple(Z[2+k]),tuple(Z[5+k]),tuple(Z[8+k])],fill=(63,238,154),width=4)
        for p0,p1 in ((0,3),(1,9)):dr.line([tuple(Z[p0]),tuple(Z[p1])],fill=(240,240,240),width=3)
        dr.text((795,518),f"Profile: 3D excess {delta*1000:.6f} mm, fold height {h*1000:.3f} mm",fill="white")
        dr.text((795,536),"White = distinct nominal stitch links (no weld)",fill="white")
        buf=BytesIO();im.save(buf,format="JPEG",quality=82,optimize=True);b=buf.getvalue()
        print(json.dumps({"phase":"visual","sha256":hashlib.sha256(b).hexdigest(),"width":im.width,"height":im.height,"jpeg_base64":base64.b64encode(b).decode()}),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--c-pack",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    controls();assert hashlib.sha256((a.c_pack/"body.bin").read_bytes()).hexdigest()==C_SHA
    source=load_gnm_asset(a.c_pack);_,profiles=R.H.profile_states();run(source,profiles["athletic"],a.draw)
if __name__=="__main__":main()
