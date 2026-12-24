"""One rigid chest-yoke material seam freedom: necessary contact and directional reach only.

Uses the existing garment-material .20 ring and one previously measured
armhole contour, not a body cross section. Compare one independent
thorax-panel rigid material anchor against real lower/135° body surfaces,
and native neutral material meridians by directional paths. No solver,
new body, source seam shape, collar size, fabric property or mesh.
"""
from pathlib import Path
import argparse,json,sys,heapq,hashlib,base64
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools"),str(ROOT/"tests")]
import diagnose_independent_armhole_strip as U
import diagnose_sleeve_material_sections as D
import diagnose_overhead_local_material as M
import diagnose_actual_overhead_reach as H
from lib.gnm_io import load_gnm_asset
from export_gnm import _load_gnm
from lib.lbs import euler_xyz_matrix
from test_cloth_collision import _collision_normals

EPS=1e-5
BODY=.008
LAYER=.006

def rigid_yoke(rest,ev,bind,idx):
    """One whole-panel rigid chest transport, same exact neutral seam.
    Numerical polar projection removes only tiny FK float32 nonrotation;
    no body transform or shape is changed.
    """
    O=np.asarray(getattr(ev["pose"],"orient",np.zeros(3)),float)
    rot=euler_xyz_matrix(*np.deg2rad(O)).astype(float)@ev["rotations"][idx].astype(float)
    u,_,v=np.linalg.svd(rot);R=u@v
    assert np.linalg.det(R)>0 and np.max(abs(R-rot))<1e-5
    q=(rest.astype(float)-bind[idx].astype(float))@R.T+ev["joints"][idx].astype(float)
    return q,float(np.max(abs(R-rot)))

def seam_lengths(P):return np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=1)
def measure(P,rest):
    L=seam_lengths(P);R=seam_lengths(rest)
    return dict(length_mm=float(L.sum()*1000),max_material_segment_error_mm=float(np.max(abs(L-R))*1000),segment_delta_outside_band=int((abs(L-R)>EPS).sum()),
                min_edge_ratio=float((L/R).min()),max_edge_ratio=float((L/R).max()),seam_nodes=len(P))

def edge_gap(a,b,tri,clear):
    lo,hi=tri.min(1),tri.max(1)
    keep=(lo<=np.maximum(a,b)+clear+1e-9).all(1)&(hi>=np.minimum(a,b)-clear-1e-9).all(1)
    Q=tri[keep]
    if not len(Q):return 0,0,0,None
    A=np.broadcast_to(a,Q[:,0].shape);B=np.broadcast_to(b,Q[:,0].shape)
    q=[M._point_triangle2(A,Q),M._point_triangle2(B,Q)]
    q.extend(M._segments2(A,B,Q[:,k],Q[:,(k+1)%3]) for k in range(3))
    d=np.sqrt(np.maximum(0,np.minimum.reduce(q)));h=M.segment_hit(A,B,Q);d[h]=0.
    return len(Q),int(h.sum()),int((d<clear-EPS).sum()),float(d.min()*1000)
def finite_curve(P,body,indices,clear):
    tri=body[indices].astype(float)
    rows=[edge_gap(P[i],P[(i+1)%len(P)],tri,clear) for i in range(len(P))]
    ds=[r[3] for r in rows if r[3] is not None]
    return dict(segments=len(rows),broadphase_pairs=sum(x[0] for x in rows),strict_pairs=sum(x[1] for x in rows),deficit_pairs=sum(x[2] for x in rows),
                segments_with_crossings=sum(x[1]>0 for x in rows),segments_with_deficits=sum(x[2]>0 for x in rows),
                minimum_subset_gap_mm=min(ds) if ds else None,static_unsigned=True)
def augment_values(original,ring):
    E=ring["edges"];t=ring["weights"]
    return np.vstack([original.astype(float),original[E[:,0]].astype(float)*(1-t[:,None])+original[E[:,1]].astype(float)*t[:,None]])
def source_normal_seam_gap(P,curve,ring,top_sources,ev):
    # Diagnostic only: old garment-material correspondence is used to
    # measure signed offsets, not to generate or constrain new seam.
    a=augment_values(ev["body"][top_sources],ring)
    b=augment_values(_collision_normals(ev)[top_sources],ring)
    pos=U.curve(curve,a);n=U.curve(curve,b)
    lens=np.linalg.norm(n,axis=1);assert (lens>0).all();n/=lens[:,None]
    g=np.einsum("ij,ij->i",P-pos,n)
    return dict(minimum_mm=float(g.min()*1000),below_8mm_numeric_band=int((g<BODY-EPS).sum()),
                backside_count=int((g<0).sum()),mean_mm=float(g.mean()*1000),not_a_signed_solid_test=True)

def collar_path(V,T,dist,L,seed,target_edges,t):
    """One fixed neutral garment graph material path inside the selected
    layer sublevel. Paths are explicit old material edge polylines
    + one final partial material edge, not fabric-stiffness allowances.
    Do not allow external bodice rows."""
    free=dist<=L+LEVEL_EPS
    graph={}
    for a,b in U.mesh_edges(T):
        if not(free[a] and free[b]):continue
        w=float(np.linalg.norm(V[a]-V[b]));graph.setdefault(a,[]).append((b,w));graph.setdefault(b,[]).append((a,w))
    p={int(seed):0.};prev={};q=[(0.,int(seed))]
    while q:
        c,k=heapq.heappop(q)
        if c!=p[k]:continue
        for j,w in sorted(graph.get(k,[])):
            z=c+w
            if z<p.get(j,np.inf):p[j]=z;prev[j]=k;heapq.heappush(q,(z,j))
    a,b=map(int,target_edges);l=float(np.linalg.norm(V[b]-V[a]))
    ends=[(p.get(a,np.inf)+t*l,a),(p.get(b,np.inf)+(1-t)*l,b)]
    value,end=min(ends)
    if not np.isfinite(value):return None
    ids=[end]
    while ids[-1]!=seed:ids.append(prev[ids[-1]])
    ids=ids[::-1];curve=np.vstack([V[ids],V[a]*(1-t)+V[b]*t])
    assert abs(np.linalg.norm(np.diff(curve,axis=0),axis=1).sum()-value)<1e-10
    return dict(length=value,path=ids,end=end,final_partial_edge_mm=float((t if end==a else 1-t)*l*1000))
LEVEL_EPS=1e-10

def chart(source,lower,raised):
    a,b=M.top(lower),M.top(raised);names=source["manifest"]["jointNames"];bind=raised["asset"]["joint_bind"]
    frame=D.station(M.arm_chain(bind,names,"right"),.20)
    aw,hw,_=M.skin_group(source,"right");aw=np.where(hw>=.5,0.,aw)[a["sources"]]
    T=a["indices"].reshape(-1,3).astype(int);ring=D.slicing(a["positions"],T,frame,aw)["good"];assert ring is not None and ring["nodes"]==83
    pts={"rest":a["positions"],"lower":a["posed"],"raised":b["posed"]}
    aug,Tnew,ori,nodes,cuts,area=U.split_ring(T,pts,ring)
    comps,seen,mesh=U.components(Tnew,cuts);attached=sorted({seen[f] for e in cuts for f in mesh[e]})
    sel,progress,*_=M.material_selection(source,a);cuff=set(sel[progress>=.8].tolist())
    dis=[i for i in attached if set(Tnew[comps[i]].ravel())&cuff];assert len(dis)==1 and len(attached)==2
    prox=next(i for i in attached if i!=dis[0]);Tp=Tnew[comps[prox]]
    L=frame["distance"];dist,prev=U.material_distance(aug["rest"],Tp,nodes)
    seam,metric=U.contour(aug["rest"],Tp,dist,L)
    assert metric["closed"]==1 and metric["open"]==0 and len(seam)==1 and len(seam[0]["edges"])==109
    return a,b,bind,frame,ring,aug,nodes,Tp,dist,L,seam[0],metric

def inspect(source,D0,ep,scene,state,draw):
    lo=M.evaluate(source,D0,ep,scene,state,False);hi=M.evaluate(source,D0,ep,scene,state,True)
    a,b,bind,frame,ring,aug,nodes,Tp,dist,L,seam,metric=chart(source,lo,hi)
    names=source["manifest"]["jointNames"];sp=names.index("spine_3")
    assert not scene["character"].get("placement")  # this fixed fixture only
    rest=U.curve(seam,aug["rest"]);old={lab:U.curve(seam,V) for lab,V in aug.items()}
    distal={lab:V[nodes] for lab,V in aug.items()};rigid={"rest":rest}
    assert abs(U.length(rest,True)*1000-709.3684271475364)<1e-8
    q={}
    for lab,e in ("lower",lo),("raised",hi):
        y,fix=rigid_yoke(rest,e,bind,sp);rigid[lab]=y
        skin=source["parts"]["skin"].reshape(-1,3).astype(int)
        bottom=next(v for v in e["layers"] if v["name"]=="bottom")
        bt=bottom["indices"].reshape(-1,3).astype(int)
        q[lab]=dict(
          old_bodice_metric=measure(old[lab],rest),rigid_yoke_metric=measure(y,rest),distal_metric=measure(distal[lab],distal["rest"]),
          actual_rigid_rotation_polar_roundoff_max=fix,unchanged_legacy_body_layer=M.assert_gate(e),
          old_bodice_body_finite=finite_curve(old[lab],e["body"],skin,BODY),
          rigid_yoke_body_finite=finite_curve(y,e["body"],skin,BODY),
          rigid_yoke_bottom_finite=finite_curve(y,bottom["posed"],bt,LAYER),
          old_source_seam_diagnostic=source_normal_seam_gap(old[lab],seam,ring,a["sources"],e),
          rigid_yoke_source_seam_diagnostic=source_normal_seam_gap(y,seam,ring,a["sources"],e),
          max_anchor_displacement_from_legacy_mm=float(np.linalg.norm(y-old[lab],axis=1).max()*1000),
          old_uniform_strip_reach_reference_mm=L*1000,any_correspondence_vertex_reach_lower_bound_mm=max(
              U.vertex_to_closed_curve_max(y,distal[lab]),U.vertex_to_closed_curve_max(distal[lab],y))*1000)
    # Four directional meridians, fixed rest material indices, via graph
    # sublevel within this one collar. No new length added.
    pu=D.project(distal["rest"],frame);pv=D.project(rest,frame)
    cross_positive="superior_plane_axis" if frame["v"][1]>0 else "inferior_plane_axis"
    cross_negative="inferior_plane_axis" if frame["v"][1]>0 else "superior_plane_axis"
    directions=[("anterior_axis",np.array([1.,0.])),(cross_positive,np.array([0.,1.])),("posterior_axis",np.array([-1.,0.])),(cross_negative,np.array([0.,-1.]))]
    meridians=[]
    for name,v in directions:
        # Select closest directional azimuth, not largest radius.
        u=pu/np.maximum(np.linalg.norm(pu,axis=1,keepdims=True),1e-12)
        w=pv/np.maximum(np.linalg.norm(pv,axis=1,keepdims=True),1e-12)
        i=int(np.argmax(u@v));j=int(np.argmax(w@v))
        path=collar_path(aug["rest"],Tp,dist,L,int(nodes[i]),seam["edges"][j],seam["weights"][j])
        row=dict(direction=name,distal_node=i,bodice_seam_node=j,neutral_material_path=None if path is None else path["length"]*1000,
            fixed_graph_inside_collar=True,actual_source_path_indices=None if path is None else path["path"],poses={})
        if path is not None:
            available=path["length"]*1000
            for lab in ("rest","lower","raised"):
                chord=float(np.linalg.norm(distal[lab][i]-rigid[lab][j])*1000)
                old_chord=float(np.linalg.norm(distal[lab][i]-old[lab][j])*1000)
                row["poses"][lab]=dict(rigid_anchor_chord_mm=chord,old_anchor_chord_mm=old_chord,
                    native_neutral_path_budget_mm=available,minimum_shortage_mm=max(0.,chord-available),
                    insufficient_in_this_path_length_model=bool(chord>available+EPS*1000))
        meridians.append(row)
    out=dict(phase="result",source_neutral_bodice_mm=measure(rest,rest)["length_mm"],distal_source_neutral_mm=measure(distal["rest"],distal["rest"])["length_mm"],
         body_side_anchor="whole independent rigid thorax panel, spine_3 frame, existing garment contour as neutral material seam only",
         contour_summary=metric,body_and_clothes_unchanged=True,poses=q,directional_material_meridians=meridians,
         cross_axis_positive_vertical_component=float(frame["v"][1]),
         no_added_material=True,no_new_panel_assembled=True,decision="HOLD_BOUNDARY_NECESSARY_TEST_ONLY")
    print(json.dumps(out,allow_nan=False),flush=True)
    if draw:
        from PIL import Image,ImageDraw
        from io import BytesIO
        from test_gnm_visual_diagnostic import _meshes,_project
        im=Image.new("RGB",(1000,790),(31,36,45));d=ImageDraw.Draw(im)
        d.text((12,8),"RIGID MATERIAL YOKE SEAM TEST | ACTUAL GNM LOWER / 135° | HOLD",fill="white")
        d.text((12,25),"Cyan fixed sleeve ring; magenta old skin-following garment seam; green independent rigid thorax seam",fill="white")
        for i,(lab,e) in enumerate((("lower",lo),("raised",hi))):
            for j,yaw in enumerate((0.,-45.)):
                x=i*500;y=48+j*365
                rgb=_project(_meshes(e),yaw,width=500,height=600)[:340]
                im.paste(Image.fromarray(rgb),(x,y));d.text((x+5,y+342),f"{lab} / {yaw:.0f} deg",fill="white")
                angle=np.deg2rad(yaw);C=np.cos(angle);S=np.sin(angle);view=np.array([[C,0,-S],[0,1,0],[S,0,C]])
                scale=(600-16)/2
                def line(P,color):
                    V=P@view.T
                    XY=[(float(x+250+v[0]*scale),float(y+600-8-v[1]*scale)) for v in V]
                    for k in range(len(XY)):
                        a,b=XY[k],XY[(k+1)%len(XY)]
                        if all(x<=z[0]<x+500 and y<=z[1]<y+340 for z in (a,b)):
                            d.line((a,b),fill=color,width=2)
                line(distal[lab],(48,235,240));line(old[lab],(238,80,220));line(rigid[lab],(115,250,102))
        im.thumbnail((960,760));buf=BytesIO();im.save(buf,format="JPEG",quality=79,optimize=True);data=buf.getvalue()
        print(json.dumps({"phase":"visual","width":im.width,"height":im.height,"sha256":hashlib.sha256(data).hexdigest(),"jpeg_base64":base64.b64encode(data).decode()}),flush=True)

def controls():
    # rigid SO(3) seam preserves metric; finite material edge can
    # cross a triangle despite its endpoint distances.
    P=np.array([[0.,0.,0.],[0.,.1,0.],[.1,.1,0.],[.1,0.,0.]])
    r=euler_xyz_matrix(.3,.2,-.1).astype(float);u,_,v=np.linalg.svd(r);R=u@v
    assert measure(P@R.T+[.2,.3,.1],P)["max_material_segment_error_mm"]<1e-8
    T=np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.]])
    a=np.array([.02,.02,-.03]);b=np.array([.02,.02,.03]);n,h,d,m=edge_gap(a,b,T[None],BODY);assert h==1 and d==1
    print(json.dumps({"phase":"yoke_controls","rigid_segment_invariant":True,"finite_edge_cross_detected":True}),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--weights",type=Path,required=True);p.add_argument("--asset-dir",type=Path,required=True);p.add_argument("--draw",action="store_true");a=p.parse_args()
    D.controls();U.controls();controls()
    old=load_gnm_asset(a.asset_dir);model=_load_gnm(a.weights);source,_,_=H.prepare_poisson_candidate(model,old);D0,_,meta=H.prepare_raise_arm_candidate(model,source)
    assert meta["sha256_le_f32"]=="3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a"
    ep=H.source_endpoints(model,source);scene,profiles=H.profile_states()
    inspect(source,D0,ep,scene,profiles["athletic"],a.draw)
if __name__=="__main__":main()
