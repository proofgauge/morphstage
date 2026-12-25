"""Audit dynamic support interpretation and one aligned terminal stance.

Preserve exact prior 241 authored registered-sole motion. Skin area center
is NOT mass CoM; X-like and implied-CoP-like quantities describe its
translation in a declared ideal pendulum only. A separate static endpoint
candidate closes the trailing foot; it is not an extra generated step.
No change to main, route clock, solver, existing gates or captured motion.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,_partial_pose_frame
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import DT,IK_RESIDUAL,RATE
from lib.authored_root_height import hinge_distance_interval,height_interval,lower_soft_min
from lib.constrained_retarget_prototype import fit_leg_candidates
from lib.gait_cause_audit import hull_distance
from lib.retarget_math_prototype import RetargetError
from diagnose_registered_reach_height import source_configuration,setup_registered_route,finite_contact_geometry
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import calibrated_site,span,corridor_distance

SIDES=("left","right")
G=9.81 # illustrative ideal model, not measured gravity or a gait threshold


def direction_bounds(points,query):
    """Signed AP/ML projection interval margins; negative means outside."""
    a=np.asarray(points,dtype=float);q=np.asarray(query,dtype=float)
    if (a.ndim!=2 or a.shape[1]!=2 or not len(a) or q.shape!=(2,)
            or not np.isfinite(a).all() or not np.isfinite(q).all()):
        raise ValueError("invalid 2D support geometrical projection")
    return np.minimum(q-a.min(0),a.max(0)-q)


def pendulum_proxy(center,length,dt):
    """Illustrative kinematics only; no segment mass, load or true CoP."""
    p=np.asarray(center,dtype=float)
    if (p.ndim!=2 or p.shape[1]!=3 or len(p)<4 or not np.isfinite(p).all()
            or not np.isfinite([dt,length]).all() or min(dt,length)<=0.):
        raise ValueError("invalid finite center proxy trace")
    invw=math.sqrt(length/G)
    v=np.gradient(p[:,[0,2]],dt,axis=0,edge_order=2)
    a=np.gradient(v,dt,axis=0,edge_order=2)
    x=p[:,[0,2]]+v*invw
    cop=p[:,[0,2]]-a*invw**2
    if not all(np.isfinite(x).all() for x in (x,cop,v,a)):raise ValueError("nonfinite proxy")
    return x,cop,v,a


def choose_zero(d,root,goals):
    bind,tn,tf,rom,mid=d["bind"],d["tn"],d["tf"],d["rom"],d["mid"]
    root=np.asarray(root,dtype=float);out={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        H=h-mid;cache={};seq=[]
        for i,p in enumerate(root):
            hip=p+H;key=(hip.tobytes(),goals[s][i].tobytes())
            if key not in cache:
                cache[key]=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],np.eye(3),
                    hip,goals[s][i],np.eye(3),(np.eye(3),)*3,rom)
            cs,n=cache[key];fixed=[v for v in cs if abs(v.twist_rad)<1e-14]
            if n!=1 or len(fixed)!=1:raise RetargetError("previous fixed branch cannot reconstruct")
            seq.append(fixed[0])
        out[s]=seq
    return out


def geometry_summary(d,new,seq,roots,goals,g,area_weights):
    n=len(roots);tn,bind,mid=d["tn"],d["bind"],d["mid"];native=roots-d["delta"]
    data=dict(tn=tn,bind=bind,root=native,pelvis=np.repeat(np.eye(3)[None],n,0),lengths=d["lengths"])
    pa=new["joint_parent"];jj=np.flatnonzero(pa>=0)
    lens=np.linalg.norm(bind[jj]-bind[pa[jj]],axis=1)
    feet={s:[] for s in SIDES};centers=[];bone=0.;ankle=0.;body_floor=[];hulls=[]
    for i in range(n):
        wp,wr,cor=_partial_pose_frame(data,new,seq,i,i)
        bone=max(bone,float(np.max(np.abs(np.linalg.norm(wp[jj]-wp[pa[jj]],axis=1)-lens))))
        mesh=linear_blend_skin(apply_morphs(new,{},cor),new["joint_bind"],new["skin_index"],new["skin_weight"],
                              wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(mesh).all():raise RetargetError("nonfinite actual skin")
        body_floor.append(float(mesh[:,1].min()-FLOOR))
        centers.append(area_weights@mesh.astype(float))
        for s in SIDES:
            foot=mesh[d["masks"][s]].astype(float);feet[s].append(foot)
            ankle=max(ankle,float(np.linalg.norm(wp[tn[s+"_foot"]]-goals[s][i])))
    return np.array(centers),{s:np.array(p) for s,p in feet.items()},bone,ankle,body_floor


def terminal_y_bounds(d,goals,root,knee_caps):
    """Geometric Y feasibility of at-most-initial authored hinge flex."""
    bind,tn,tf,rom,mid=d["bind"],d["tn"],d["tf"],d["rom"],d["mid"];answer={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        lo,hi=rom[s+"_knee"]["flex"]
        cap=float(knee_caps[s])
        if not lo<=cap<=hi:raise RetargetError("invalid original initial hinge cap")
        lim=hinge_distance_interval(k-h,f-k,tf[s+"_knee"][:,0],(lo,cap))
        answer[s]=height_interval(root[[0,2]],goals[s],h-mid,lim)
    shared=[max(v[0] for v in answer.values()),min(v[1] for v in answer.values())]
    return answer,shared


def quantify(center,feet,contacts,supports,refs,length):
    x,u,v,a=pendulum_proxy(center,length,DT)
    points=[np.concatenate([feet[s][i,refs[s][1]][:,[0,2]] for s in SIDES if contacts[s][i] is not None])
            for i in range(len(center))]
    single=np.array([s in SIDES for s in supports]);terms=np.arange(210,241)
    def info(values,ids):
        ds=[];inside=[];m=[]
        for i in ids:
            q,k,f=hull_distance(points[i],values[i]);ds.append(q);inside.append(f)
            m.append(direction_bounds(points[i],values[i]))
        return {"outside_hull_count":sum(not q for q in inside),"hull_unsigned_distance_m":span(ds),
            "ML_projected_margin_m":span(np.array(m)[:,0]),"AP_projected_margin_m":span(np.array(m)[:,1])}
    ids=np.flatnonzero(single)
    return {"ideal_pendulum_l_m_ours_average_model_chain_length":length,"g_m_s2_ours":G,
        "inv_omega_s":math.sqrt(length/G),"single_support_samples":len(ids),
        "single_support_surface_center":info(center[:,[0,2]],ids),
        "single_support_X_like_surface_proxy":info(x,ids),
        "single_support_CoP_like_inferred_from_proxy_acceleration":info(u,ids),
        "single_support_surface_center_velocity_ML_m_s":span(v[ids,0]),
        "single_support_surface_center_velocity_AP_m_s":span(v[ids,1]),
        "single_support_surface_center_accel_ML_m_s2":span(a[ids,0]),
        "single_support_surface_center_accel_AP_m_s2":span(a[ids,1]),
        "terminal_two_support_surface_center":info(center[:,[0,2]],terms),
        "terminal_two_support_X_like_surface_proxy":info(x,terms),
        "terminal_center_velocity_peak_m_s":float(np.linalg.norm(v[terms],axis=1).max()),
        "terminal_center_last_velocity_m_s":float(np.linalg.norm(v[-1])),
        "proxy_not_measured_CoM_or_CoP_and_4mm_hull_not_loaded_BoS":True}


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model)
    d=setup_registered_route(asset,new);root,goals=d["root"],d["goals"]
    g={s:PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s]) for s in SIDES}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    p=d["neutral"][tri].astype(float);areas=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    weights=np.zeros(len(d["neutral"]),dtype=np.float64);np.add.at(weights,tri.reshape(-1),np.repeat(areas/3,3));weights/=weights.sum()
    seq=choose_zero(d,root,goals);center,feet,bone,ankle,body_floor=geometry_summary(d,new,seq,root,goals,g,weights)
    result=quantify(center,feet,d["contacts"],d["supports"],d["refs"],sum(d["lengths"].values())/2.)
    result.update(original_motion_preserved=True,source_rest_geometry_only=True,authored_no_capture_poses=True,
        original_bone_residual_m=bone,original_ankle_residual_m=ankle,original_global_skin_floor_min_m=min(body_floor),
        original_stance_patch={})
    for s in SIDES:
        q=feet[s][:,d["refs"][s][1]];worst=0.;slip=0.;floor=0.
        for station in set(x for x in d["contacts"][s] if x is not None):
            ix=np.flatnonzero(np.array([x==station for x in d["contacts"][s]]))
            target=d["sites"][s][ix[0]].copy();target[1]=FLOOR
            anchor=target+d["refs"][s][3]
            worst=max(worst,float(np.linalg.norm(q[ix]-anchor,axis=2).max()))
            slip=max(slip,float(np.linalg.norm(np.diff(q[ix,:][:,:,[0,2]],axis=0),axis=2).max()/DT))
            floor=max(floor,float(np.max(np.abs(feet[s][ix,:,1].min(1)-FLOOR))))
        result["original_stance_patch"][s]={"anchor_error_m":worst,"slip_m_s":slip,"floor_error_m":floor}
    caps={s:seq[s][0].knee_flex_deg for s in SIDES}
    end={s:goals[s][-1] for s in SIDES};E=root[-1].copy()
    per,shared=terminal_y_bounds(d,end,E,caps)
    result["original_terminal_knee_deg"]={s:seq[s][-1].knee_flex_deg for s in SIDES}
    result["own_initial_knee_cap_deg_not_clinical"]={s:float(caps[s]) for s in SIDES}
    result["terminal_height_only_both_initial_or_smaller_knee_intervals_m"]=per
    result["terminal_height_only_shared_interval_m"]=shared
    result["terminal_height_only_both_initial_or_smaller_possible"]=shared[0]<=shared[1]
    result["terminal_height_only_gap_m"]=max(shared[0]-shared[1],0.)
    # One separately declared static candidate: last right foot at the
    # same terminal route station as left. This requires a subsequent
    # closing step, not an alteration to the preserved one-step clock.
    # With existing root XZ, fixing that returned sole does not optimize Y;
    # the identical predetermined height law is evaluated for that
    # alternate stationary geometry. No dynamic trajectory is generated.
    station=d["rec"]["events"][0]["target"]["station_m"];r=d["rec"]["events"][0]["target"]
    new_site=calibrated_site(d["route"],r,d["offsets"]["right"])
    rightgoal=new_site.copy();rightgoal[1]=FLOOR;rightgoal+=d["refs"]["right"][2]
    endnew={"left":end["left"].copy(),"right":rightgoal}
    heights={}
    for s in SIDES:
        h=d["bind"][d["tn"][s+"_leg"]]-d["mid"]
        lim=d["specs"][s]["hinge_reach_distance_interval_m"]
        heights[s]=height_interval(E[[0,2]],endnew[s],h,lim)
    Y=lower_soft_min([heights[s][1] for s in SIDES]);E[1]=Y
    p2=E[None];g2={s:endnew[s][None] for s in SIDES}
    seq2=choose_zero(d,p2,g2)
    c2,f2,b2,a2,bf2=geometry_summary(d,new,seq2,p2,g2,g,weights)
    patch=np.concatenate([f2[s][0,d["refs"][s][1]][:,[0,2]] for s in SIDES])
    dist,n,inside=hull_distance(patch,c2[0,[0,2]])
    # Translation from original standing pose is an independent
    # geometry consistency witness, not a simulated recovery motion.
    shift=np.array([0.,0.,station])
    exact={}
    for s in SIDES:
        q=f2[s][0];tol=FLOOR_TOL_L*d["lengths"][s]
        aa,cop,mincop=finite_contact_geometry(g[s],q,tol)
        anchor=endnew[s]-d["refs"][s][2]+d["refs"][s][3];patchq=q[d["refs"][s][1]]
        res=float(np.linalg.norm(patchq-anchor,axis=1).max())
        exact[s]={"knee_flex_deg":float(seq2[s][0].knee_flex_deg),
            "same_initial_standing_foot_translation_max_residual_m":float(np.linalg.norm(q-feet[s][0]-shift,axis=1).max()),
            "actual_floor_gap_m":float(q[:,1].min()-FLOOR),"anchor_error_m":res,
            "fixed_anchor_gate":res/d["lengths"][s]<=ANCHOR_RESIDUAL_L,
            "existing_floor_gate":bool(abs(q[:,1].min()-FLOOR)<tol),
            "floor_band_projected_upper_m2":float(np.sum(aa)),"exact_coplanar_floor_area_m2":cop,
            "exact_min_coplanar_nonzero_area_faces":mincop,
            "actual_whole_foot_corridor_m":float(corridor_distance(q).max())}
    result["separate_static_closing_stance"]={"necessary_right_station_m":station,
        "right_material_site_floor_y_zero_m":new_site.tolist(),"left_terminal_site_unchanged":True,
        "original_final_root_XZ_unchanged":True,"same_height_formula_evaluated_not_optimized":True,
        "new_static_midpoint_y_m":Y,"original_final_midpoint_y_m":float(root[-1,1]),
        "initial_midpoint_y_m":float(root[0,1]),"rated_zero_twist_bilateral_ROM":True,
        "all_bone_residual_m":b2,"ankle_error_m":a2,"global_skin_floor_min_m":min(bf2),
        "area_center_optimistic_hull_distance_m":dist,"optimistic_hull_inside":inside,
        "sides":exact,"no_transition_or_velocity_or_slip_inferred_from_single_pose":True,
        "actual_pressure_or_mass_balance_unknown":True}
    result["natural_stop_or_dynamic_gait_accepted"]=False
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file_for_rest_geometry_only.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file_for_rest_geometry_only.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
