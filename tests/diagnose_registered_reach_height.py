"""One authored registered-sole reach-height candidate, always research HOLD.

Only the previous authored modeled-midpoint Y witness is replaced. Same
registered GNM, fixed material anchor stations, 2-second clock, route XZ,
flat-foot orientation and support phases. No motion slots from HOLD input.
The existing one-mm soft-min and one-mm reserve, and zero twist branch are
fixed before fitting, not tuned after contact. No dynamic actor wiring.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))

from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,SOURCE_WEIGHTS,_source_frames,_partial_pose_frame)
from lib.hold_gnm_transfer_diagnostic import _frames
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import (
    one_step_plan,material_reference,_targets,authored_swing,LIFT,DISTANCE,RATE,DT,IK_RESIDUAL,_derivative)
from lib.authored_root_height import (
    derive_reachable_height,hinge_distance_interval,height_interval,lower_soft_min,SOFTMIN_M,RESERVE_M)
from lib.authored_twist_audit import zero_branch_geometry_proof
from lib.constrained_retarget_prototype import fit_leg_candidates,rotation_distance
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.motion import SIGN
from lib.gait_cause_audit import hull_distance,_local_rotation_dynamics
from diagnose_pelvis_reference_fit import source_rest_offsets,matched_asset
from diagnose_plantar_area import PlantarRegionGeometry,band_fraction
from diagnose_world_material_anchor_step import calibrated_site,span,corridor_distance

SIDES=("left","right")


def continuous_height(bounds,global_lower_ceiling,global_upper_floor):
    """Same prespecified lower soft-min with all-time bilateral reach certificate."""
    b=np.asarray(bounds,dtype=np.float64)
    lo=float(global_lower_ceiling);hi=float(global_upper_floor)
    if (b.ndim!=3 or b.shape[1:]!=(2,2) or not len(b) or not np.isfinite(b).all()
            or not np.isfinite([lo,hi]).all() or np.any(b[:,:,0]>b[:,:,1])):
        raise ValueError("invalid shared geometric intervals")
    if lo+1e-12<b[:,:,0].max() or hi-1e-12>b[:,:,1].min():
        raise RetargetError("conservative all-time interval contradicts sample bounds")
    floor=hi-SOFTMIN_M*math.log(2.)-RESERVE_M
    if floor<=lo:raise RetargetError("no continuous bilateral lower-reach certificate")
    y=np.array([lower_soft_min(x[:,1]) for x in b])
    low=y-b[:,:,0].max(1);high=b[:,:,1].min(1)-y
    if low.min()<0. or high.min()<RESERVE_M-1e-12:
        raise RetargetError("sampled height contradicts proof")
    return y,{"continuous_geometric_reach_certificate":True,
        "continuous_lower_margin_certificate_m":floor-lo,"continuous_upper_margin_reserve_m":RESERVE_M,
        "softmin_scale_m_ours":SOFTMIN_M,"sampled_lower_margin_min_m":float(low.min()),
        "sampled_upper_margin_min_m":float(high.min()),"analytic_height_C1":True,
        "not_C2_because_existing_route_has_acceleration_jumps":True}


def source_configuration(clip,asset,model):
    src=_source_frames(clip,asset,"right")
    new,_,raw,T,Tnew,shape=matched_asset(asset,model,source_rest_offsets(clip,src))
    return new,raw,shape


def setup_registered_route(asset,new):
    route,plan,times=one_step_plan();rec=plan.record();ev=rec["events"][0]
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    root=np.array([route.at(float(t))["position"] for t in times])
    oldbind=asset["joint_bind"].astype(float);oldneutral=apply_morphs(asset,{})
    oldmask=dict(zip(SIDES,foot_masks(oldneutral),strict=True))
    oldrefs={s:material_reference(oldneutral[oldmask[s]],oldbind[tn[s+"_foot"]]) for s in SIDES}
    oldg,oldc,supports=_targets(plan,times,oldrefs)
    oldy,_=derive_reachable_height(route,plan,times,oldbind,tn,_frames(oldbind,tn,False,np.array([0.,1.,0.])),
                                  oldrefs,oldg,asset["rig"]["rom"],floor=FLOOR,lift=LIFT)
    oldy+=(oldbind[tn["left_leg"],1]+oldbind[tn["right_leg"],1])/2-oldbind[tn["hips"],1]
    bind=new["joint_bind"].astype(float);tf=_frames(bind,tn,False,np.array([0.,1.,0.]))
    mid=(bind[tn["left_leg"]]+bind[tn["right_leg"]])/2.;delta=mid-bind[tn["hips"]]
    neutral=apply_morphs(new,{});masks=dict(zip(SIDES,foot_masks(neutral),strict=True))
    refs={s:material_reference(neutral[masks[s]],bind[tn[s+"_foot"]]) for s in SIDES}
    offsets={}
    for s in SIDES:
        p=neutral[masks[s]][refs[s][0]].astype(float)-mid;p[1]=0.;offsets[s]=p
    ini={s:calibrated_site(route,rec["initial"][s],offsets[s]) for s in SIDES}
    end={"left":calibrated_site(route,ev["target"],offsets["left"]),"right":ini["right"].copy()}
    # Pin the previous actual registered references exactly, not recompute
    # a more favorable anchor against the new vertical solution.
    previous=np.array([[.1599530503153801,0.,-.09210025053471327],
        [-.16057486087083817,0.,-.09047284256666899],
        [.1599530503153801,0.,.15789974946528673]])
    if not np.array_equal(np.array([ini["left"],ini["right"],end["left"]]),previous):
        raise RetargetError("previous ed9e material stations changed")
    sites={s:[] for s in SIDES};goals={s:[] for s in SIDES};contacts={s:[] for s in SIDES}
    for t in times:
        f=plan.at(float(t))["feet"]
        for s in SIDES:
            q=f[s]
            if q["state"]=="stance":
                p=calibrated_site(route,q["anchor"],offsets[s]);station=q["anchor"]["station_m"]
                if not np.array_equal(p,ini[s] if station==0. else end[s]):
                    raise RetargetError("fixed stance changed")
                contacts[s].append(station)
            elif q["state"]=="swing":
                a=calibrated_site(route,q["from"],offsets[s]);b=calibrated_site(route,q["target"],offsets[s])
                u,h=authored_swing(q["progress"]);p=a+(b-a)*u;p[1]=h;contacts[s].append(None)
            else:raise RetargetError("unknown authored support")
            sites[s].append(p.copy());p[1]+=FLOOR;goals[s].append(p+refs[s][2])
    if contacts!=oldc:raise RetargetError("support clock changed")
    goals={s:np.array(goals[s]) for s in SIDES};sites={s:np.array(sites[s]) for s in SIDES}
    rom=new["rig"]["rom"];bounds=np.empty((len(times),2,2));specs={};lengths={}
    for j,s in enumerate(SIDES):
        h,k,f=[bind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        u,v=k-h,f-k;H=h-mid;limits=hinge_distance_interval(u,v,tf[s+"_knee"][:,0],rom[s+"_knee"]["flex"])
        oh,ok,of=[oldbind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        lengths[s]=float(np.linalg.norm(ok-oh)+np.linalg.norm(of-ok))
        for i in range(len(times)):bounds[i,j]=height_interval(root[i,[0,2]],goals[s][i],H,limits)
        gx=float(goals[s][0,0]);zlo=float(min(goals[s][0,2],goals[s][-1,2]));zhi=float(max(goals[s][0,2],goals[s][-1,2]))
        ay0=float(goals[s][0,1]);ay1=ay0+(LIFT if s=="left" else 0.)
        x=H[0]-gx;zl=H[2]-zhi;zh=DISTANCE+H[2]-zlo
        hmax=float(np.hypot(x,max(abs(zl),abs(zh))))
        if hmax>=limits[1]:raise RetargetError("no bounded continuous horizontal reach")
        specs[s]={"hinge_reach_distance_interval_m":list(limits),
            "continuous_root_min_bound_ceiling_m":ay1-H[1]+limits[0],
            "continuous_root_max_bound_floor_m":ay0-H[1]+math.sqrt(limits[1]**2-hmax*hmax),
            "continuous_horizontal_distance_upper_m":hmax}
    lo=max(r["continuous_root_min_bound_ceiling_m"] for r in specs.values())
    hi=min(r["continuous_root_max_bound_floor_m"] for r in specs.values())
    y,certificate=continuous_height(bounds,lo,hi);certificate["sides"]=specs
    root[:,1]=y;native=root-delta
    return locals()


def finite_contact_geometry(g,foot,tol):
    """Optimistic geometric band area, and exact coplanar support separately."""
    q=g.geometry(foot);down=g.material_down&q["down_now"]
    band=q["projected"]*band_fraction(q["y"],FLOOR-tol,FLOOR+tol)*down
    a=np.bincount(g.region,weights=band,minlength=4)
    tri=foot[g.tri];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=.5*np.abs(n[:,1])
    cop=np.all(tri[:,:,1]==FLOOR,axis=1)&(area>0)
    at_min=np.all(tri[:,:,1]==q["min_y"],axis=1)&(area>0)
    return a,float(area[cop].sum()),int(at_min.sum())


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    d=setup_registered_route(asset,new)
    bind,tn,tf,rom=d["bind"],d["tn"],d["tf"],d["rom"];mid=d["mid"];root,native=d["root"],d["native"]
    goals,contacts,supports,sites=d["goals"],d["contacts"],d["supports"],d["sites"]
    refs,masks,neutral,lengths=d["refs"],d["masks"],d["neutral"],d["lengths"];times=d["times"]
    I=np.eye(3);lay=validate_target_layout(new["rig"])
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected missing ROM")
    decode_semantic_angles("hips",I,rom)
    seq={};result={"accepted":False,"authored_no_capture_motion":True,
        "source_rest_geometry_only":True,"exact_registered_shape_coefficient":shape["single_coefficient"],
        "fixed_previous_sites_and_XZ_time_support_clock":True,"support_ticks":{s:supports.count(s) for s in ("double","left","right")},
        "old_geometric_midpoint_y_m":span(d["oldy"]),"design_midpoint_y_m":span(root[:,1]),
        "height_change_from_previous_m":span(root[:,1]-d["oldy"]),"height_certificate":d["certificate"],
        "native_root_fixed_reference_translation_m":(-d["delta"]).tolist(),
        "midpoint_motion_derivatives_m_s_s2_s3":[_derivative(root,n) for n in (1,2,3)],
        "Y_motion_derivatives_m_s_s2_s3":[_derivative(root[:,[1]],n) for n in (1,2,3)],
        "continuous_speed_not_acceleration_the_existing_route_is_C1":True,
        "upper_body_neutral_toe_ROM_unknown_no_articulation":True,"sides":{}}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        u,v=k-h,f-k;axis=tf[s+"_knee"][:,0];H=h-mid
        proof=zero_branch_geometry_proof(u,v,axis,rom[s+"_knee"]["flex"],hip_offset_y=float(H[1]),
                                          goal_y_min=float(goals[s][0,1]),side=s,height=d["certificate"])
        cache={};cs=[];bad=[];nom=[];grid=[]
        for i in range(len(times)):
            hip=root[i]+H;key=(hip.tobytes(),goals[s][i].tobytes())
            if key not in cache:cache[key]=fit_leg_candidates(s,u,v,axis,I,hip,goals[s][i],I,(I,I,I),rom)
            candidates,n=cache[key];nom.append(n);grid.append(len(candidates))
            fixed=[c for c in candidates if abs(c.twist_rad)<1e-14]
            if n!=1 or len(fixed)!=1:bad.append(i)
            else:cs.append(fixed[0])
        if not bad:seq[s]=cs
        result["sides"][s]={"zero_twist_existing_ROM_reject_ticks":bad,"rated_zero_branch_ticks":len(cs),
            "hinge_roots_count_range":span(nom),"grid_candidate_count_range":span(grid),
            "continuous_branch_proof":proof}
    result["all_241_bilateral_rated_ROM"]=len(seq)==2
    if len(seq)!=2:
        result.update(actual_weighted_evaluated=False,partial_kinematic_gate=False,
                      finite_contact_support_gate=False,full_dynamic_gait_accepted=False)
        return result
    other_bad=[k for k in rom if k not in {"hips",*(s+"_"+q for s in SIDES for q in ("leg","knee","foot"))}
               and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    parents=new["joint_parent"];nonroot=np.flatnonzero(parents>=0)
    oldedge=np.linalg.norm(bind[nonroot]-bind[parents[nonroot]],axis=1)
    data=dict(tn=tn,bind=bind,root=native,pelvis=np.repeat(I[None],len(times),axis=0),lengths=lengths)
    g={s:PlantarRegionGeometry(new,raw,neutral,s,masks[s]) for s in SIDES}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    p=neutral[tri].astype(float);area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(neutral),dtype=np.float64);np.add.at(w,tri.reshape(-1),np.repeat(area/3,3));w/=w.sum()
    paths={s:[] for s in SIDES};floors={s:[] for s in SIDES};ankles={s:[] for s in SIDES};arest={s:[] for s in SIDES}
    band={s:[] for s in SIDES};cop={s:[] for s in SIDES};mincop={s:[] for s in SIDES}
    lowpos={s:[] for s in SIDES};corridor={s:[] for s in SIDES};miderr=0.;bone=0.;globalfloor=[]
    hull=[];single=[];static_error=0.;last=None
    for i in range(len(times)):
        wp,wr,cor=_partial_pose_frame(data,new,seq,i,i)
        bone=max(bone,float(np.max(np.abs(np.linalg.norm(wp[nonroot]-wp[parents[nonroot]],axis=1)-oldedge))))
        observed=(wp[tn["left_leg"]]+wp[tn["right_leg"]])/2.;miderr=max(miderr,float(np.linalg.norm(observed-root[i])))
        mesh=linear_blend_skin(apply_morphs(new,{},cor),new["joint_bind"],new["skin_index"],new["skin_weight"],
                              wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(mesh).all():raise RetargetError("nonfinite actual full skin")
        if last is not None and (i<=30 or i>=211):
            static_error=max(static_error,float(np.linalg.norm(mesh.astype(float)-last,axis=1).max()))
        last=mesh.astype(float);globalfloor.append(float(mesh[:,1].min()-FLOOR));points=[]
        for s in SIDES:
            q=mesh[masks[s]].astype(float);r=refs[s];j=tn[s+"_foot"]
            paths[s].append(q[r[1]]);lowpos[s].append(q[r[0]])
            floors[s].append(float(q[:,1].min()-FLOOR));ankles[s].append(wp[j].copy())
            arest[s].append(rotation_distance(wr[j],I));corridor[s].append(float(corridor_distance(q).max()))
            if contacts[s][i] is not None:
                a,c,m=finite_contact_geometry(g[s],q,FLOOR_TOL_L*lengths[s]);band[s].append(a);cop[s].append(c);mincop[s].append(m)
                # Optimistic near-floor 4mm hull, never a loaded footprint.
                points.extend(q[r[1]][:,[0,2]])
        center=w@mesh.astype(float);dist,n,inside=hull_distance(np.asarray(points),center[[0,2]])
        hull.append(dist)
        if supports[i] in SIDES:single.append((dist,inside))
    result.update(actual_weighted_evaluated=True,all_joint_bone_residual_max_m=bone,midpoint_path_error_max_m=miderr,
                  hold_pose_skin_difference_max_m=static_error,global_skin_floor_min_m=float(min(globalfloor)),
                  area_weighted_skin_center_to_optimistic_4mm_hull_m=span(hull),
                  single_support_surface_center_outside_count=sum(not q[1] for q in single),
                  single_support_surface_center_hull_distance_m=span([q[0] for q in single]),
                  surface_center_not_human_COM_COP_or_balance=True,other_neutral_rated_ROM_rejections=other_bad)
    gates={}
    for s in SIDES:
        r=refs[s];length=lengths[s];tol=FLOOR_TOL_L*length
        p=np.asarray(paths[s]);q=np.asarray(ankles[s]);fl=np.asarray(floors[s]);low=np.asarray(lowpos[s])
        a=goals[s];static=np.array_equal(a,np.broadcast_to(a[0],a.shape))
        ag=_derivative(a,3);ak=_derivative(q,3);ratio=None if static else ak/ag
        m=result["sides"][s];m.update(knee_flex_deg=span([c.knee_flex_deg for c in seq[s]]),
            stopped_initial_knee_flex_deg=float(seq[s][0].knee_flex_deg),stopped_terminal_knee_flex_deg=float(seq[s][-1].knee_flex_deg),
            floor_m=span(fl),ankle_reconstruction_max_m=float(np.linalg.norm(q-a,axis=1).max()),
            ankle_world_orientation_max_deg=float(np.rad2deg(max(arest[s]))),
            ankle_goal_velocity_accel_jerk=[_derivative(a,n) for n in (1,2,3)],
            ankle_actual_velocity_accel_jerk=[_derivative(q,n) for n in (1,2,3)],ankle_jerk_ratio=ratio,
            same_previous_ankle_jerk_gate=ak<=8.*IK_RESIDUAL/DT**3 if static else ratio<=1.15,
            local_angular_dynamics={j:_local_rotation_dynamics([getattr(c,j+"_rotation") for c in seq[s]],DT)
                                    for j in ("hip","knee","foot")},
            actual_whole_foot_route_corridor_max_m=max(corridor[s]),stance_intervals=[],
            strict_plantar_band_projected_area_upper_m2=span(np.sum(band[s],axis=1)),
            exact_world_floor_coplanar_projected_area_m2=span(cop[s]),exact_minimum_nonzero_area_faces=span(mincop[s]))
        for station in sorted(set(x for x in contacts[s] if x is not None)):
            jj=np.array([i for i,x in enumerate(contacts[s]) if x==station])
            if not np.array_equal(jj,np.arange(jj[0],jj[-1]+1)):raise RetargetError("stance discontinuity")
            # Same immutable reference and offsets; no skin-based reanchor.
            target=sites[s][jj[0]].copy();target[1]=FLOOR
            anchor=target+r[3];res=float(np.linalg.norm(p[jj]-anchor,axis=2).max())
            slip=_derivative(p[jj,:][:,:,[0,2]],1);gap=float(np.max(np.abs(low[jj,1]-FLOOR)));floorerr=float(np.max(np.abs(fl[jj])))
            gs={"fixed_anchor":res/length<=ANCHOR_RESIDUAL_L,"fixed_slip":slip/length<=SLIP_L_S,
                "fixed_lowest_floor":gap<tol,"stance_floor":floorerr<tol}
            m["stance_intervals"].append({"ticks":[int(jj[0]),int(jj[-1])],"station_m":station,"anchor_error_m":res,
                "slip_m_s":slip,"lowest_material_floor_error_m":gap,"minimum_floor_error_m":floorerr,"gates":gs})
        gates[s]={"floor":float(fl.min())>=-tol,"fixed_anchor_and_slip":all(all(v["gates"].values()) for v in m["stance_intervals"]),
            "ankle_reconstruction":m["ankle_reconstruction_max_m"]<=IK_RESIDUAL,
            "ankle_jerk":m["same_previous_ankle_jerk_gate"],"actual_whole_foot_corridor":max(corridor[s])<=d["plan"].settings["foot_corridor_m"],
            "finite_exact_floor_area_all_stance_samples":min(cop[s])>0.}
    result["gates_by_side"]=gates
    result["partial_kinematic_gate"]=bool(not other_bad and bone<=IK_RESIDUAL and miderr<=IK_RESIDUAL and static_error==0.
        and all(all(v for k,v in g.items() if k!="finite_exact_floor_area_all_stance_samples") for g in gates.values()))
    result["finite_contact_support_gate"]=all(v["finite_exact_floor_area_all_stance_samples"] for v in gates.values())
    result["full_dynamic_gait_accepted"]=False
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
