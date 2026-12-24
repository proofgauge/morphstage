"""Actual GNM leg-envelope versus authored chiton material: necessary bounds.

One existing athletic garment, 25 ordered poses. Read-only evaluation.
A plane slice is a conditional necessary test, not the wanted cloth shape.
No numerical fabric property or photographed dimension inferred.
"""
from pathlib import Path
import argparse,json,math,sys,time
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import diagnose_knee_hem as m
from lib.chiton_lower import LOWER_JOINTS,SPEC
d=m.d
RADIUS_MM=8.0
NUMERIC_MM=.01
# Precise support at each of these directions. The polygon of actual
# maximizers underestimates the continuous expanded convex perimeter.
ANGLES=np.arange(144)*2*math.pi/144
DIRECTIONS=np.column_stack((np.cos(ANGLES),np.sin(ANGLES)))

def hull(points):
    """Andrew monotone chain; collinear interior points omitted."""
    p=sorted(set(map(tuple,np.asarray(points,float))))
    if len(p)<2:return np.asarray(p,float)
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    lo=[];hi=[]
    for x in p:
        while len(lo)>=2 and cross(lo[-2],lo[-1],x)<=0:lo.pop()
        lo.append(x)
    for x in reversed(p):
        while len(hi)>=2 and cross(hi[-2],hi[-1],x)<=0:hi.pop()
        hi.append(x)
    return np.asarray(lo[:-1]+hi[:-1],float)

def perimeter(p):
    if len(p)<2:return 0.
    return float(np.linalg.norm(p-np.roll(p,-1,axis=0),axis=1).sum())

def skin_edges(asset):
    skin=np.asarray(asset["parts"]["skin"],int).reshape(-1,3)
    names=asset["manifest"]["jointNames"]
    ids=[names.index(n) for n in LOWER_JOINTS if n in names]
    lower=(np.asarray(asset["skin_weight"],float)*np.isin(asset["skin_index"],ids)).sum(1)
    eligible=np.asarray(asset["masks"]["skin"],bool)&(lower>=SPEC["lower_weight_min"])
    faces=skin[eligible[skin].any(1)]
    return np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1),axis=0),len(faces)

def section(points,edge,y,radius=RADIUS_MM):
    """Plane slice, then a stronger 3D rounded-surface intersection.
    For any y-height band in one skin triangle, maximum linear XZ
    support at that y is attained on an edge. Along each actual edge,
    maximize linear projection + sqrt(r^2 - height_error^2); this
    concave one-dimensional function has endpoint or analytic stationary
    maximizers. Maximizer points are in real surface-radius disks.
    Their polygon hull gives a lower (never upper) perimeter estimate.
    """
    P=points[edge];a=P[:,0];b=P[:,1]
    da=a[:,1]-y;db=b[:,1]-y;dy=b[:,1]-a[:,1]
    slice_ids=(np.minimum(da,db)<=1e-8)&(np.maximum(da,db)>=-1e-8)
    u=a[slice_ids];w=b[slice_ids];dd=w[:,1]-u[:,1]
    vertical=np.abs(dd)>1e-10
    slice_points=[]
    if vertical.any():
        t=np.clip((y-u[vertical,1])/dd[vertical],0,1)
        slice_points.append((u[vertical]+(w[vertical]-u[vertical])*t[:,None])[:,[0,2]])
    if (~vertical).any():
        slice_points.extend([u[~vertical][:,[0,2]],w[~vertical][:,[0,2]]])
    if not slice_points:return None
    h=hull(np.concatenate(slice_points));plain=perimeter(h)
    if len(h)<3:return None
    band=(np.minimum(da,db)<=radius)&(np.maximum(da,db)>=-radius)
    a,b,da,dy=a[band],b[band],da[band],dy[band]
    delta=b-a;xz=a[:,[0,2]];vx=delta[:,[0,2]]
    vertical=np.abs(dy)>1e-10
    lo=np.zeros(len(a));hi=np.ones(len(a))
    t0=(-radius-da[vertical])/dy[vertical];t1=(radius-da[vertical])/dy[vertical]
    lo[vertical]=np.maximum(0,np.minimum(t0,t1));hi[vertical]=np.minimum(1,np.maximum(t0,t1))
    assert np.all(hi>=lo-1e-8)
    # The projection of an edge at t, simultaneously for all directions.
    s0=xz@DIRECTIONS.T;ds=vx@DIRECTIONS.T
    k=np.zeros_like(ds);k[vertical]=ds[vertical]/dy[vertical,None]
    stat=radius*k/np.sqrt(1+k*k)
    t=np.empty_like(ds)
    t[vertical]=np.clip((stat[vertical]-da[vertical,None])/dy[vertical,None],lo[vertical,None],hi[vertical,None])
    t[~vertical]=np.where(ds[~vertical]>=0,hi[~vertical,None],lo[~vertical,None])
    err=da[:,None]+dy[:,None]*t
    cap=np.sqrt(np.maximum(0,radius*radius-err*err))
    score=s0+ds*t+cap
    ix=np.argmax(score,axis=0);jj=np.arange(len(DIRECTIONS));ts=t[ix,jj]
    winners=xz[ix]+vx[ix]*ts[:,None]+cap[ix,jj,None]*DIRECTIONS
    support=score[ix,jj]
    # Both analytic lower bounds refer to uniform in-plane containment.
    # Original body slice inflated by r has exact convex perimeter P+2πr.
    # The second hull only uses actual maximizers of the 3D offset.
    planar=plain+2*math.pi*radius;expanded=perimeter(hull(winners))
    # Ensure no accidental omission makes support smaller than the simple
    # slice inflation. Both represent subsets of the same actual offset.
    check=h@DIRECTIONS.T
    assert float(np.min(support-(check.max(0)+radius)))>=-1e-6
    return dict(body_hull_perimeter_mm=plain,plain_plus8_lower_perimeter_mm=planar,
                rounded_support_hull_lower_perimeter_mm=expanded,
                required_planar_perimeter_lb_mm=max(planar,expanded),
                support=support,support_edge_count=len(a),section_hull_vertices=len(h),
                width_x_mm=float(support[0]+support[len(DIRECTIONS)//2]),
                width_z_mm=float(support[len(DIRECTIONS)//4]+support[3*len(DIRECTIONS)//4]))

def edge_lengths(p):
    ring=np.linalg.norm(p-np.roll(p,-1,axis=1),axis=2)
    meridian=np.linalg.norm(np.diff(p,axis=0),axis=2)
    cum=np.vstack([np.zeros((1,p.shape[1])),np.cumsum(meridian,axis=0)])
    return ring,meridian,cum

def upper(rest,old):
    return rest*np.exp(np.abs(np.log(old/rest))+1e-5)

def reach(waist,y,support,meridian):
    # No assumed angle registration of waist/hem: any material meridian
    # could supply the extremal horizontal support of a closed ring.
    # Rest material arc length bounds its endpoint Euclidean chord.
    dy=np.abs(waist[:,1]-y);valid=meridian>=dy
    projected=waist[:,[0,2]]@DIRECTIONS.T
    needed=np.hypot(dy[:,None],np.maximum(0,support[None]-projected))
    extra_by_direction=(needed-meridian[:,None]).min(0)
    extra_lb=float(max(0.,extra_by_direction.max(),np.max(dy-meridian)))
    vert=np.maximum(0,dy-meridian)
    radii=np.sqrt(np.maximum(0,meridian*meridian-dy*dy))
    if not valid.any():
        return dict(any_planar_reach=False,unreachable_meridians=len(valid),
                    max_vertical_deficit_mm=float(vert.max()),max_support_deficit_mm=None,direction_index=None,
                    extra_material_arc_lower_bound_mm=extra_lb)
    u=waist[:,[0,2]]@DIRECTIONS.T+radii[:,None]
    u[~valid]=-np.inf
    gap=support-u.max(0);i=int(np.argmax(gap))
    return dict(any_planar_reach=True,unreachable_meridians=int((~valid).sum()),
                max_vertical_deficit_mm=float(vert.max()),max_support_deficit_mm=float(gap[i]),
                direction_index=i,extra_material_arc_lower_bound_mm=extra_lb)

def pose_report(e,asset,skin_e,ref,frame):
    lower=m.extract_layer(e,"chiton_lower")
    n=SPEC["segments"];rows=SPEC["stacks"]+1
    rest=np.asarray(lower["positions"],float).reshape(rows,n,3)*1000
    hipidx=asset["manifest"]["jointNames"].index("hips")
    bind_hip=np.asarray(e["bind_joints"][hipidx],float)*1000
    hip,rot=m.anatomy_axes(e)
    pos=((lower["posed"].astype(float)-hip)@rot).reshape(rows,n,3)*1000
    body=((e["body"].astype(float)-hip)@rot)*1000
    rring,rmer,rcum=edge_lengths(rest);oring,omer,ocum=edge_lengths(pos)
    if ref is None:ref=(rring.copy(),rmer.copy(),rcum.copy())
    ring0,mer0,cum0=ref
    budget_ring=upper(rring,oring);budget_mer=upper(rmer,omer)
    budget_cum=np.vstack((np.zeros((1,n)),np.cumsum(budget_mer,axis=0)))
    chord=np.linalg.norm(pos-pos[0:1],axis=2)
    result=dict(frame=frame,time=frame/24,skin_edge_count=len(skin_e),
                max_rest_edge_drift_from_frame0_mm=float(max(np.abs(rring-ring0).max(),np.abs(rmer-mer0).max())),
                max_rest_ring_circumference_drift_from_frame0_mm=float(np.abs(rring.sum(1)-ring0.sum(1)).max()),
                max_rest_waist_to_hem_meridian_drift_from_frame0_mm=float(np.abs(rcum[-1]-cum0[-1]).max()),
                rest_max_perimeter_mm=float(rring.sum(1).max()),
                waist_ring_rest_mm=float(rring[0].sum()),hem_ring_rest_mm=float(rring[-1].sum()),
                knee_joint_local_y_mm=[float(((e["joints"][asset["manifest"]["jointNames"].index(side+"_knee")]-hip)@rot)[1]*1000) for side in ("left","right")],
                rows=[])
    knee_planes=[]
    for side,y in zip(("left","right"),result["knee_joint_local_y_mm"],strict=True):
        p=section(body,skin_e,y)
        if p:
            close_row=int(np.argmin(np.abs((rest[:,:,1].mean(1)-bind_hip[1])-y)))
            knee_planes.append(dict(side=side,plane_y_mm=y,nearest_authored_row=close_row,required_planar_perimeter_lb_mm=p["required_planar_perimeter_lb_mm"],width_x_mm=p["width_x_mm"],width_z_mm=p["width_z_mm"],
                           nearest_row_rest_circumference_mm=float(rring[close_row].sum())))
    result["actual_knee_height_sections"]=knee_planes
    for row in range(1,rows):
        nominal=float(rest[row,:,1].mean()-bind_hip[1]);observed=float(pos[row,:,1].mean())
        ring_info=dict(row=row,nominal_y_mm=nominal,observed_mean_y_mm=observed,
                       observed_y_range_mm=float(np.ptp(pos[row,:,1])),
                       rest_row_perimeter_mm=float(rring[row].sum()),reference_frame0_perimeter_mm=float(ring0[row].sum()),
                       existing_posed_perimeter_mm=float(oring[row].sum()),generous_old_edge_budget_perimeter_mm=float(budget_ring[row].sum()),
                       authored_width_x_mm=float(np.ptp(rest[row,:,0])),authored_width_z_mm=float(np.ptp(rest[row,:,2])),
                       rest_meridian_to_fixed_waist_range_mm=[float(rcum[row].min()),float(rcum[row].max())],
                       reference_meridian_to_fixed_waist_range_mm=[float(cum0[row].min()),float(cum0[row].max())],
                       actual_pose_chord_over_rest_count=int((chord[row]-rcum[row]>NUMERIC_MM).sum()),
                       actual_pose_chord_over_rest_max_mm=float(np.maximum(0,chord[row]-rcum[row]).max()),
                       actual_pose_chord_over_reference_count=int((chord[row]-cum0[row]>NUMERIC_MM).sum()),
                       actual_pose_chord_over_reference_max_mm=float(np.maximum(0,chord[row]-cum0[row]).max()))
        for key,y in [("nominal",nominal),("observed_mean",observed)]:
            sec=section(body,skin_e,y)
            if sec is None:
                ring_info[key]={"section_available":False};continue
            support=sec.pop("support")
            required=sec["required_planar_perimeter_lb_mm"]
            ring_info[key]=dict(section_available=True,**sec,
                reference_circumference_shortfall_mm=required-ring_info["reference_frame0_perimeter_mm"],
                current_rest_circumference_shortfall_mm=required-ring_info["rest_row_perimeter_mm"],
                generous_old_upper_perimeter_shortfall_mm=required-ring_info["generous_old_edge_budget_perimeter_mm"],
                actual_pose_perimeter_shortfall_mm=required-ring_info["existing_posed_perimeter_mm"],
                reach_with_frame0_material=reach(pos[0],y,support,cum0[row]),
                reach_with_current_rest_material=reach(pos[0],y,support,rcum[row]),
                reach_with_generous_old_upper=reach(pos[0],y,support,budget_cum[row]))
        result["rows"].append(ring_info)
    return result,ref

ROW_FIELDS=("row","nominal_y_mm","observed_mean_y_mm","observed_y_range_mm",
 "rest_row_perimeter_mm","reference_frame0_perimeter_mm","existing_posed_perimeter_mm",
 "generous_old_edge_budget_perimeter_mm","authored_width_x_mm","authored_width_z_mm",
 "rest_meridian_to_fixed_waist_range_mm","reference_meridian_to_fixed_waist_range_mm",
 "actual_pose_chord_over_rest_count","actual_pose_chord_over_rest_max_mm",
 "actual_pose_chord_over_reference_count","actual_pose_chord_over_reference_max_mm")
SECTION_FIELDS=("body_hull_perimeter_mm","plain_plus8_lower_perimeter_mm","rounded_support_hull_lower_perimeter_mm",
 "required_planar_perimeter_lb_mm","support_edge_count","section_hull_vertices","width_x_mm","width_z_mm",
 "reference_circumference_shortfall_mm","current_rest_circumference_shortfall_mm",
 "generous_old_upper_perimeter_shortfall_mm","actual_pose_perimeter_shortfall_mm")
REACH_FIELDS=("any_planar_reach","unreachable_meridians","max_vertical_deficit_mm","max_support_deficit_mm",
 "direction_index","extra_material_arc_lower_bound_mm")
REACH_ORDER=("reach_with_frame0_material","reach_with_current_rest_material","reach_with_generous_old_upper")
def compact(info):
    # Keep every aggregate, but avoid repeat keys for 24 section records.
    # Round only at serialization, after all geometric calculations.
    def short(v):
        if isinstance(v,float):return round(v,6)
        if isinstance(v,list):return [short(x) for x in v]
        return v
    def pack(row):
        ps=[]
        for key in ("nominal","observed_mean"):
            v=row[key]
            ps.append(None if not v["section_available"] else
                [[short(v[k]) for k in SECTION_FIELDS],
                 *[[short(v[l][k]) for k in REACH_FIELDS] for l in REACH_ORDER]])
        return [[short(row[k]) for k in ROW_FIELDS],*ps]
    return {**{k:short(v) for k,v in info.items() if k!="rows"},"compact_rows":[pack(r) for r in info["rows"]]}

def synthetic_oracles():
    # Two horizontal triangles. The farther x apex of the elevated
    # triangle is reached by a 4-mm offset sphere cross-section.
    p=np.array([[0,0,0],[20,0,0],[0,0,20],[40,4,0],[50,4,0],[40,4,10]],float)
    e=np.array([[0,1],[1,2],[2,0],[3,4],[4,5],[5,3]],int)
    v=section(p,e,0.,8.)
    assert abs(v["support"][0]-(50+math.sqrt(64-16)))<1e-9
    assert abs(v["support"][36]-28)<1e-9
    # Finite support maximum along a sloping edge; independently
    # brute sample that edge densely (test only, not the solver).
    p=np.array([[0,0,0],[10,0,0],[0,0,10],[30,-10,20],[52,10,23],[30,-10,21]],float)
    e=np.array([[0,1],[1,2],[2,0],[3,4],[4,5],[5,3]],int)
    x=section(p,e,0.,8.)
    t=np.linspace(0,1,20001)
    sample=np.concatenate([p[i]+(p[j]-p[i])*t[:,None] for i,j in e])
    sample=sample[abs(sample[:,1])<=8+1e-10]
    cap=np.sqrt(np.maximum(0,64-sample[:,1]**2))
    for i in (0,16,36,91,100):
        approx=float((sample[:,[0,2]]@DIRECTIONS[i]+cap).max())
        assert x["support"][i]>=approx-1e-8 and x["support"][i]-approx<.0002
    # Analytic reach lower bound for a single anchored meridian.
    w=np.array([[0,0,0]],float);h=np.zeros(len(DIRECTIONS));h[0]=12
    q0=reach(w,-16,h,np.array([19.]))
    assert abs(q0["extra_material_arc_lower_bound_mm"]-1)<1e-9
    print(json.dumps({"numeric_oracles_passed":3}))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--accelerated-nearest",action="store_true");p.add_argument("--frames",type=int,default=25);p.add_argument("--full-outfit",action="store_true")
    p.add_argument("--compact",action="store_true");p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:synthetic_oracles();return
    if args.compact:print(json.dumps({"schema":{"row_fields":ROW_FIELDS,"section_fields":SECTION_FIELDS,"reach_order":REACH_ORDER,"reach_fields":REACH_FIELDS,"row_order":["base","nominal","observed_mean"]}},separators=(",",":")),flush=True)
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    if args.accelerated_nearest:m.use_diagnostic_acceleration()
    scene=m.make_scene("athletic",a,d.load_scene(ROOT/"presets"/"athletic_walk.json"),"greek_chiton")
    edge,face_count=skin_edges(a);wind_state={};plant_state={};ref=None
    solver=d.character.resolve_garment_collisions
    def isolated(body,normals,skin,layers,joints,names):
        target=next(l for l in layers if l["name"]=="chiton_lower")
        rank=d.collide.garment_rank(target["name"])
        assert not any(d.collide.garment_rank(l["name"]) is not None and
                       d.collide.garment_rank(l["name"])<rank and
                       d.collide.stays_under_outer(l["name"]) for l in layers)
        result=solver(body,normals,skin,[target],joints,names)[0]
        return [result if l["name"]=="chiton_lower" else l for l in layers]
    for frame in range(args.frames):
        # The lower-only path uses the same actual body and existing
        # rank-independent lower solver; prior full/isolated witness in
        # ea376. It does not claim to validate other garment layers.
        with patch.object(d.character,"get_asset",lambda:a),patch.object(d.character,"_WIND_STATE",wind_state),patch.object(d.plant,"_STATE",plant_state),patch.object(d.character,"resolve_garment_collisions",solver if args.full_outfit else isolated):
            e=d.character.evaluate_character(scene,frame/24)
        data,ref=pose_report(e,a,edge,ref,frame)
        data["skin_face_count"]=face_count;data["isolated_exact_rank"]=not args.full_outfit
        print(json.dumps(compact(data) if args.compact else data,allow_nan=False,separators=(",",":")),flush=True)
if __name__=="__main__":main()
