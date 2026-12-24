"""Independent authored one-step world-sole reference preflight — HOLD.

Use a registered official GNM neutral shape, its fixed material sole points
and bilateral hip midpoint. New anchors differ from old schematic planner
offsets but are fixed during stance. The authored route/time, existing
vertical midpoint-height witness, swing and all numerical bounds stay
fixed. No HOLD motion slots or contact labels are generated from source.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SOURCE_WEIGHTS,_source_frames,_partial_pose_frame)
from lib.hold_gnm_transfer_diagnostic import _frames,_yaw_matrix
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import (
    one_step_plan,material_reference,_targets,authored_swing,LIFT,DISTANCE,RATE)
from lib.authored_root_height import derive_reachable_height,hinge_distance_interval,height_interval
from lib.constrained_retarget_prototype import fit_leg_candidates,choose_continuous
from lib.retarget_math_prototype import RetargetError
from diagnose_pelvis_reference_fit import source_rest_offsets,matched_asset
from diagnose_plantar_area import PlantarRegionGeometry

SIDES=("left","right")


def span(x):return [float(np.min(x)),float(np.max(x))]


def calibrated_site(route,anchor,offset):
    """One immutable material site per plan station, not root-time relative."""
    p=np.asarray(offset,dtype=np.float64)
    if p.shape!=(3,) or not np.isfinite(p).all() or p[1]!=0.:
        raise ValueError("expected fixed finite horizontal material offset")
    s=float(anchor["station_m"]);yaw=float(anchor["yaw_rad"])
    if not np.isfinite([s,yaw]).all() or not 0<=s<=route.distance_m:
        raise ValueError("invalid bounded station")
    r=np.asarray(route.at_distance(s)["position"],dtype=np.float64)
    res=r+_yaw_matrix(yaw)@p
    if abs(res[1])>1e-10:raise RetargetError("route site not a flat ground reference")
    return res


def corridor_distance(p):
    """Exact projected distance to this declared closed straight route."""
    q=np.asarray(p,dtype=np.float64)
    return np.hypot(q[...,0],q[...,2]-np.clip(q[...,2],0.,DISTANCE))


def xzdist(a,b):return float(np.linalg.norm((np.asarray(a)-np.asarray(b))[[0,2]]))


def static_pose(asset,registered_raw,root_mid,goals,anchor,refs,mask,tn,bind,tf,mid,old_length):
    """Only hold-pose check, no dynamic jerk/slip inference from one frame."""
    native=root_mid-mid;I=np.eye(3);rom=asset["rig"]["rom"];seq={}
    info={}
    for s in SIDES:
        h,k,f=[tn[s+"_"+q] for q in ("leg","knee","foot")]
        H=native+h-bind[tn["hips"]]
        cs,n=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],I,H,goals[s],I,(I,I,I),rom)
        info[s]={"analytic_roots":n,"existing_ROM_candidates":len(cs)}
        if cs:seq[s]=choose_continuous([cs],1./RATE)
    if len(seq)!=2:return {"both_rated_ROM_feasible":False,"sides":info,"actual_weighted":False}
    d={"tn":tn,"bind":bind,"root":native[None],"pelvis":I[None],"lengths":old_length}
    wp,wr,cor=_partial_pose_frame(d,asset,seq,0,0)
    skin=linear_blend_skin(apply_morphs(asset,{},cor),asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                           wp.astype(np.float32),wr.astype(np.float32))
    if not np.isfinite(skin).all():raise RetargetError("nonfinite actual hold skin")
    neutral=apply_morphs(asset,{})
    for s in SIDES:
        foot=skin[mask[s]].astype(np.float64)
        low=foot[refs[s][0]];target=anchor[s].copy();target[1]=FLOOR
        tol=FLOOR_TOL_L*old_length[s];err=float(np.linalg.norm(low-target))
        g=PlantarRegionGeometry(asset,registered_raw,neutral,s,mask[s])
        patch=g.measure(foot,FLOOR,tol)
        info[s].update(actual_min_floor_m=float(foot[:,1].min()-FLOOR),
            material_station_residual_m=err,material_floor_error_abs_m=float(abs(low[1]-FLOOR)),
            existing_floor_gate=bool(abs(foot[:,1].min()-FLOOR)<tol),
            existing_point_floor_gate=bool(abs(low[1]-FLOOR)<tol),
            existing_anchor_gate=bool(err/old_length[s]<=ANCHOR_RESIDUAL_L),
            strict_geometric_projected_patch_upper_m2=float(np.sum(patch["strict_floor_band_region_projected_sum_m2"])),
            exact_coplanar_minimum_faces=patch["exact_minimum_coplanar_face_count"])
    pairs=[(tn[s+"_"+a],tn[s+"_"+b]) for s in SIDES
           for a,b in (("leg","knee"),("knee","foot"),("foot","toe_base"))]
    err=max(abs(float(np.linalg.norm(wp[a]-wp[b])-np.linalg.norm(bind[a]-bind[b]))) for a,b in pairs)
    # User's requested COM proxy kept descriptive; actual body surface is
    # not mass data. Reference skin-triangle area weighting.
    tri=asset["indices"].reshape(-1,3);tri=tri[np.all(asset["masks"]["skin"][tri],axis=1)]
    p=neutral[tri].astype(np.float64);areas=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    weights=np.zeros(len(neutral),dtype=np.float64);np.add.at(weights,tri.reshape(-1),np.repeat(areas/3,3));weights/=weights.sum()
    centroid=weights@skin.astype(np.float64);a=anchor["left"][[0,2]];b=anchor["right"][[0,2]]
    chord=b-a;u=float((centroid[[0,2]]-a)@chord/(chord@chord))
    distance=float(np.linalg.norm(centroid[[0,2]]-(a+np.clip(u,0.,1.)*chord)))
    return {"both_rated_ROM_feasible":True,"actual_weighted":True,"sides":info,"chain_length_error_max_m":err,
            "area_weighted_whole_skin_center_to_two_station_segment_m":distance,
            "this_is_not_COM_balance_or_load_area":True,"time_derivatives_or_slip_not_rated_from_one_sample":True}


def diagnose(clip,asset,model):
    source_data=_source_frames(clip,asset,"right")
    S=source_rest_offsets(clip,source_data)
    # This uses source rig rest anthropometry ONLY for the previous explicit
    # hip-width adaptation. No captured pose/root/time/contact label is
    # transferred to the independent authored one-step.
    newasset,raw0,raw1,T,Tnew,shape=matched_asset(asset,model,S)
    route,plan,times=one_step_plan()
    # Retain exactly the earlier authored height witness in homologous hip
    # midpoint coordinates; it is not re-solved for the new sole references.
    oldbind=asset["joint_bind"].astype(np.float64)
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    oldtf=_frames(oldbind,tn,False,np.array([0.,1.,0.]))
    oldneutral=apply_morphs(asset,{})
    oldm=dict(zip(SIDES,foot_masks(oldneutral),strict=True))
    oldrefs={s:material_reference(oldneutral[oldm[s]],oldbind[tn[s+"_foot"]]) for s in SIDES}
    oldgoals,oldcontacts,oldsupports=_targets(plan,times,oldrefs)
    yold,evidence=derive_reachable_height(route,plan,times,oldbind,tn,oldtf,oldrefs,oldgoals,
                                         asset["rig"]["rom"],floor=FLOOR,lift=LIFT)
    midold=(oldbind[tn["left_leg"]]+oldbind[tn["right_leg"]])/2.
    oldroot_to_mid=midold-oldbind[tn["hips"]]
    # The route reference is now explicitly the modeled midpoint, not the
    # differently located native hips. Preserve original pure route XZ,
    # authored height as the prior geometric midpoint height, and time.
    midpoint_path=np.array([route.at(float(t))["position"] for t in times])
    midpoint_path[:,1]=yold+oldroot_to_mid[1]
    bind=newasset["joint_bind"].astype(float);tf=_frames(bind,tn,False,np.array([0.,1.,0.]))
    native_mid=(bind[tn["left_leg"]]+bind[tn["right_leg"]])/2.;offset_mid=native_mid-bind[tn["hips"]]
    neutral=apply_morphs(newasset,{})
    masks=dict(zip(SIDES,foot_masks(neutral),strict=True))
    refs={s:material_reference(neutral[masks[s]],bind[tn[s+"_foot"]]) for s in SIDES}
    offsets={}
    for s in SIDES:
        p=neutral[masks[s]][refs[s][0]].astype(np.float64)
        offsets[s]=p-native_mid;offsets[s][1]=0.
    record=plan.record();event=record["events"][0]
    # Distinct fixed world sites. Each site is a constant of station
    # and neutral calibrated shape, never a current root-dependent value.
    initial={s:calibrated_site(route,record["initial"][s],offsets[s]) for s in SIDES}
    terminal={"left":calibrated_site(route,event["target"],offsets["left"]),"right":initial["right"].copy()}
    goals={s:[] for s in SIDES};contact={s:[] for s in SIDES};sites={s:[] for s in SIDES}
    for t in times:
        x=plan.at(float(t))
        for s in SIDES:
            f=x["feet"][s]
            if f["state"]=="stance":
                p=calibrated_site(route,f["anchor"],offsets[s]);contact[s].append(float(f["anchor"]["station_m"]))
            elif f["state"]=="swing":
                A=calibrated_site(route,f["from"],offsets[s]);B=calibrated_site(route,f["target"],offsets[s])
                u,h=authored_swing(f["progress"]);p=A+(B-A)*u;p[1]=h
                contact[s].append(None)
            else:raise RetargetError("unknown independent authored support state")
            refs_to_check=[f["anchor"]] if f["state"]=="stance" else [f["from"],f["target"]]
            if any(abs(row["yaw_rad"])>1e-12 for row in refs_to_check):
                raise RetargetError("nonstraight foot yaw not in this study")
            sites[s].append(p.copy())
            p[1]+=FLOOR;goals[s].append(p+refs[s][2])
    if contact!=oldcontacts:raise RetargetError("authored phase clock changed")
    goals={s:np.array(goals[s]) for s in SIDES};sites={s:np.asarray(sites[s]) for s in SIDES}
    # Exact stance anchor invariance, independent of sample visitation order.
    for s in SIDES:
        for k,st in enumerate(contact[s]):
            if st is not None:
                expect=initial[s] if st==0. else terminal[s]
                if not np.array_equal(sites[s][k],expect):raise RetargetError("stance moved")
    c=plan.settings
    # Along fixed convex straight route, max distance-to-route over each
    # convex translated sole/swing is bounded by endpoint vertices.
    # This is a reference and *unposed neutral geometry* envelope, not
    # physical contact, terrain or body-self-collision simulation.
    sites_all=np.stack([initial["left"],initial["right"],terminal["left"]])
    ref_corr=float(corridor_distance(sites_all).max())
    mesh_corr={}
    patch_corr={}
    for s in SIDES:
        foot=neutral[masks[s]].astype(float);rel=foot-foot[refs[s][0]]
        mesh_corr[s]=float(max(corridor_distance(rel+initial[s]).max(),corridor_distance(rel+terminal[s]).max()))
        rp=rel[refs[s][1]]
        patch_corr[s]=float(max(corridor_distance(rp+initial[s]).max(),corridor_distance(rp+terminal[s]).max()))
    ends=[(initial["left"],0.,event["lift_time_s"]),(terminal["left"],event["land_time_s"],route.duration_s),
          (initial["right"],0.,route.duration_s)]
    stance_reach=float(max(xzdist(P,np.asarray(route.at(t)["position"])) for P,a,b in ends for t in (a,b)))
    sw=xzdist(initial["left"],terminal["left"])
    sta=max(xzdist(initial["left"],initial["right"]),xzdist(terminal["left"],terminal["right"]))
    planner_gates={"reference_corridor_margin":ref_corr+c["foot_margin_m"]<=c["foot_corridor_m"],
        "stance_span":sta<=c["max_stance_span_m"],"swing_reach":sw<=c["max_swing_reach_m"],
        "planner_root_reach":stance_reach<=c["max_root_reach_m"],
        "actual_neutral_full_foot_corridor":max(mesh_corr.values())<=c["foot_corridor_m"]}
    lengths={};hinge={};bounds=np.empty((len(times),2,2));closed_lo=[];closed_hi=[];details={}
    rom=newasset["rig"]["rom"]
    for j,s in enumerate(SIDES):
        h,k,f=[tn[s+"_"+n] for n in ("leg","knee","foot")]
        u,v=bind[k]-bind[h],bind[f]-bind[k]
        lengths[s]=float(np.linalg.norm(oldbind[k]-oldbind[h])+np.linalg.norm(oldbind[f]-oldbind[k]))
        H=bind[h]-native_mid
        lim=hinge_distance_interval(u,v,tf[s+"_knee"][:,0],rom[s+"_knee"]["flex"])
        hinge[s]=lim
        for i in range(len(times)):bounds[i,j]=height_interval(midpoint_path[i,[0,2]],goals[s][i],H,lim)
        # Conservative all-time rectangle from bounded analytic route,
        # monotone quintic swing interpolation and nonnegative bump.
        gx=float(goals[s][0,0]);zlo=float(min(goals[s][0,2],goals[s][-1,2]));zhi=float(max(goals[s][0,2],goals[s][-1,2]))
        ay0=float(goals[s][0,1]);ay1=ay0+(LIFT if s=="left" else 0.)
        x=H[0]-gx;zl=H[2]-zhi;zh=DISTANCE+H[2]-zlo
        hmax=float(np.hypot(x,max(abs(zl),abs(zh))))
        if hmax>=lim[1]:raise RetargetError("no bounded continuous horizontal reach")
        closed_lo.append(ay1-H[1]+lim[0]);closed_hi.append(ay0-H[1]+math.sqrt(lim[1]**2-hmax*hmax))
        details[s]={"rated_distance_interval_m":list(lim),"sampled_min_height_range_m":span(bounds[:,j,0]),
                    "sampled_max_height_range_m":span(bounds[:,j,1]),"analytic_horizontal_distance_upper_m":hmax,
                    "actual_new_internal_leg_length_error_m":float(np.linalg.norm(u)+np.linalg.norm(v)-lengths[s])}
    low=bounds[:,:,0].max(axis=1);high=bounds[:,:,1].min(axis=1)
    pathY=midpoint_path[:,1]
    valid=(pathY>=low)&(pathY<=high)
    both_interval=low<=high
    # Precise necessary geometric bounds; no modification of this authored
    # height curve or global root track in response to a failure.
    shift_down=np.maximum(pathY-high,0.);shift_up=np.maximum(low-pathY,0.)
    out={"accepted":False,"independent_authored_no_capture_motion":True,
        "source_rest_geometry_only_for_official_shape":True,"previous_identity_coefficient":shape["single_coefficient"],
        "route_XZ_time_event_phase_exact_unchanged":True,"old_hip_midpoint_y_witness_retained":True,
        "root_midpoint_height_range_m":span(pathY),
        "registered_native_root_reference_translation_m":(-offset_mid).tolist(),
        "foot_site_offsets_from_neutral_midpoint_XZ_m":{s:offsets[s].tolist() for s in SIDES},
        "old_planner_initial_sites":record["initial"],
        "new_fixed_initial_sites_floor_y_zero":{s:initial[s].tolist() for s in SIDES},
        "new_fixed_terminal_sites_floor_y_zero":{s:terminal[s].tolist() for s in SIDES},
        "unchanged_step_event_clock":{"lift_s":event["lift_time_s"],"land_s":event["land_time_s"],"duration_s":route.duration_s},
        "reference_corridor_peak_m":ref_corr,"neutral_whole_foot_corridor_peak_m":mesh_corr,
        "neutral_4mm_patch_corridor_peak_m":patch_corr,"reference_swing_reach_m":sw,
        "reference_stance_span_m":sta,"reference_stance_root_reach_m":stance_reach,"old_world_planner_bounds":c,
        "world_reference_and_neutral_envelope_gates":planner_gates,
        "all_241_joint_center_height_interval_possible":bool(both_interval.all()),
        "minimum_sampled_bilateral_height_interval_width_m":float(np.min(high-low)),
        "conservative_all_time_constant_height_sufficient_interval_m":[max(closed_lo),min(closed_hi)],
        "conservative_interval_nonempty":bool(max(closed_lo)<=min(closed_hi)),
        "fixed_previous_height_path_geom_feasible_ticks":int(valid.sum()),"fixed_path_rejected_ticks":np.flatnonzero(~valid).tolist(),
        "fixed_path_necessary_downshift_max_m_diagnostic_not_applied":float(np.max(shift_down)),
        "fixed_path_necessary_upshift_max_m_diagnostic_not_applied":float(np.max(shift_up)),
        "hinge_by_side":details,"across_all_ticks_reach_height_only_not_ROM_or_contact":True}
    # Two actual explicitly stopped poses as isolated checks, not a motion
    # made from endpoints. Do not produce samples with an empty hinge
    # interval or pretend continuous contact from any endpoint.
    statics={}
    for i,label in ((0,"initial_double_support"),(len(times)-1,"final_double_support")):
        if not valid[i]:statics[label]={"geometric_reach":False,"actual_weighted":False};continue
        G={s:goals[s][i] for s in SIDES};A={s:sites[s][i] for s in SIDES}
        statics[label]=static_pose(newasset,raw1,midpoint_path[i],G,A,refs,masks,tn,bind,tf,offset_mid,lengths)
    out["isolated_actual_stopped_pose_tests"]=statics
    # No all-time ROM, weighted skin/contact, COM/jerk claim even if the
    # necessary sampled height interval is nonempty. This task preflights
    # the old path and only the two explicitly stopped pose candidates.
    out["continuous_ROM_contact_slip_balance_not_rated"]=True
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0];path=a.reference_file_for_rest_geometry_only
    if path.stat().st_size!=size:p.error("expected pinned HOLD 004 rest hierarchy")
    with path.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
