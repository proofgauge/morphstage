"""Bounded independent forward-stance source audit; no production gait.

Choose a complete source-only heel->toe marker episode by existing
geometric ranking before any IK. Independent Take007 has no eligible
straight window; explicitly fall back once to original Take004.
Re-use the previous measured chord pitch correction unchanged and
the existing fixed material contact/continuous common-minimum idea.
No tissue correction, source time/root alteration, contact invention
or threshold weakening. Unknown support is not flight.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
sys.path.insert(0,str(ROOT/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference,evaluate_native_fk,reference_id_for_clip
from lib.hold_source_analysis import source_report,SOLE_NAMES,UP,_runs,_gradient,_unit_horizontal,_geometric_candidates
from lib.hold_toe_uncertainty_diagnostic import marker_votes
from lib.hold_cross_source_support import _map_source,_fixed_world
from lib.hold_world_route_diagnostic import route_fixture
from lib.hold_support_transfer_diagnostic import _fit_lists,_runs as valid_runs,explicit_marker_states,provisional_foot_vectors
from lib.hold_support_roll_diagnostic import _small_so3
from lib.hold_constrained_retarget_diagnostic import FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,SOURCE_WEIGHTS,_partial_pose_frame
from lib.constrained_retarget_prototype import fit_leg_candidates,choose_continuous,rotation_distance
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.plant import foot_masks
from diagnose_heel_chord_pitch import elevation,chord_rotation
from diagnose_plantar_area import PlantarRegionGeometry,band_fraction
from arm_source_contact import strict_skin_pairs,face_categories

SIDES=("left","right")
MIN_SPAN=.06
MAX_GAP=9
MAX_SAMPLES=128


def summaries(v):
    return [float(np.min(v)),float(np.max(v))]


def source_audit(clip):
    cal,report=source_report(clip)
    if cal is None:raise RetargetError("no source calibration")
    p,r=evaluate_native_fk(clip);names={j.name:i for i,j in enumerate(clip.joints)}
    sole=p[:,[names[s] for s in SOLE_NAMES]]
    votes=marker_votes(sole,clip.frame_time_s,cal.leg_length_native,cal.stationary_floor_native)
    vel=_gradient(p[:,names["Hips"],:2],clip.frame_time_s,6);speed=np.linalg.norm(vel,axis=1)
    lateral=_unit_horizontal(p[:,names["LeftUpLeg"]]-p[:,names["RightUpLeg"]])
    forward=_unit_horizontal(np.cross(lateral,UP));heading=np.unwrap(np.arctan2(forward[:,1],forward[:,0]))
    align=np.divide(np.sum(vel*forward[:,:2],axis=1),speed,out=np.zeros(len(p)),where=speed>1.e-8)
    windows=_geometric_candidates(p[:,names["Hips"]],speed,align,heading,clip.frame_time_s,cal.leg_length_native)
    if len(windows)!=report["geometric_forward_window_count"]:raise RetargetError("geometric selector changed")
    windows=sorted(windows,key=lambda w:(-w["chord_arc_ratio"],-w["forward_median"],w["frames"][0]))
    runs=[_runs(votes[:,m]==12,clip.frame_time_s,MIN_SPAN) for m in range(4)]
    chains=[];heels=[]
    for w in windows:
        a,b=w["frames"]
        for s in range(2):
            H=[(i,j) for i,j in runs[s*2] if a<=i<=j<=b]
            T=[(i,j) for i,j in runs[s*2+1] if a<=i<=j<=b]
            for h,k in H:
                heels.append((w,s,h,k))
                for l,m in T:
                    if h<l and k<m and l-k-1<=MAX_GAP and m-h+1<=MAX_SAMPLES:
                        chains.append((w,s,h,k,l,m))
    audit={"source_id":reference_id_for_clip(clip),"sha256":clip.sha256,"source_samples":len(p),
        "frame_time_s":clip.frame_time_s,"forward_episode_count":report["instant_rate_forward_episode_count"],
        "forward_geometric_windows":len(windows),"all_12_vote_counts":dict(zip(SOLE_NAMES,(votes==12).sum(0).tolist())),
        "complete_runs_at_least_.06s_by_marker":[len(x) for x in runs],"eligible_chains":len(chains),"eligible_heel_runs":len(heels),
        "no_target_fit_used_for_selection":True}
    chosen=chains[0] if chains else None
    if chosen:
        w,s,h,k,l,m=chosen;audit["chosen_source_chain"]={"window":w["frames"],"side":SIDES[s],"heel":[h,k],"toe":[l,m]}
    elif heels:
        w,s,h,k=heels[0];audit["source_only_heel_fallback_available"]={"window":w["frames"],"side":SIDES[s],"heel":[h,k]}
    return (cal,p,r,names,votes,chosen),audit


def continuous_roll(vectors,src_ankle,ar,L,R,ticks,tol):
    """One observed lowest material per phase, immutable world station.
    At adjacent ID changes use common-minimum SO3 interpolation as
    existing one_minimum_transfer; no tested or arbitrary re-selection.
    """
    v=np.asarray(vectors,float);src=np.asarray(src_ankle,float)
    if (v.ndim!=3 or v.shape[-1]!=3 or src.shape!=(len(v),3) or not np.isfinite(v).all() or not np.isfinite(src).all()
            or len(v)!=len(ticks) or len(v)<4 or tol<=0):
        raise RetargetError("invalid fixed geometric roll")
    mi=np.argmin(v[:,:,1],axis=1);changes=np.flatnonzero(np.diff(mi))+1
    cur=src[0]+v[0,mi[0]];cur[1]=FLOOR;goals=np.empty_like(src);stations=[];events=[];flags=[]
    for start,end in zip(np.r_[0,changes],np.r_[changes,len(v)],strict=True):
        k=int(mi[start])
        if start:
            j=int(start);old=int(mi[j-1]);new=k
            def q(u):return provisional_foot_vectors(*ar,_small_so3(L[j-1],L[j],u),_small_so3(R[j-1],R[j],u))
            def diff(u):
                z=q(u);return float(z[new,1]-z[old,1])
            u=np.linspace(0.,1.,17);delta=np.array([diff(t) for t in u]);gap=[]
            # No alternate support if an intermediate point becomes lower.
            for t in u:
                z=q(t);gap.append(min(z[new,1],z[old,1])-z[:,1].min())
            if not(delta[0]>0. and delta[-1]<0. and np.all(np.diff(delta)<0.) and max(gap)<tol):
                flags.append({"frames":[int(ticks[j-1]),int(ticks[j])],"reason":"ambiguous/third lower point or unbracketed common minimum"});return None,mi,[],events,flags
            a,b=0.,1.
            for _ in range(45):
                mid=.5*(a+b)
                if diff(mid)>0.:a=mid
                else:b=mid
            alpha=.5*(a+b);z=q(alpha)
            if abs(diff(alpha))>1e-10 or max(z[old,1],z[new,1])-z[:,1].min()>tol:
                flags.append({"frames":[int(ticks[j-1]),int(ticks[j])],"reason":"common-minimum gap"});return None,mi,[],events,flags
            next_=cur+z[new]-z[old];next_[1]=FLOOR
            closure=float(np.linalg.norm((cur-z[old])-(next_-z[new])))
            if closure>1e-10:raise RetargetError("geometry roll anchor transfer position jump")
            events.append(dict(index=j,alpha=alpha,old=old,new=new,old_station=cur.copy(),new_station=next_.copy(),
                scalar={"frames":[int(ticks[j-1]),int(ticks[j])],"fraction":alpha,"geometric_ankle_closure_m":closure,
                    "both_material_height_above_min_m":float(max(z[old,1],z[new,1])-z[:,1].min()),
                    "modeled_station_advance_m":float(np.linalg.norm(next_[[0,2]]-cur[[0,2]]))}))
            cur=next_
        goals[start:end]=cur-v[start:end,k]
        stations.append((int(start),int(end),k,cur.copy()))
    return goals,mi,stations,events,flags


def foot_geometry(asset,raw,base,masks,s,d,L,R,ticks):
    g=PlantarRegionGeometry(asset,raw,base,s,masks[s]);ids=g.ids
    f,t=[d["tn"][s+"_"+k] for k in ("foot","toe_base")];bind=d["bind"]
    wt=(asset["skin_weight"][ids]*(asset["skin_index"][ids]==t)).sum(axis=1)
    ar=(base[ids],wt,bind[f],bind[t])
    v=np.stack([provisional_foot_vectors(*ar,L[s][i],R[k]) for k,i in enumerate(ticks)])
    region=np.clip(np.searchsorted(g.bounds,g.along,side="right")-1,0,3)
    return g,ar,v,region


def patch_area(g,foot,tol):
    q=g.geometry(foot);down=g.material_down&q["down_now"]
    band=q["projected"]*band_fraction(q["y"],FLOOR-tol,FLOOR+tol)*down
    a=np.bincount(g.region,weights=band,minlength=4)
    tri=foot[g.tri];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);pr=.5*np.abs(cross[:,1])
    return a,float(pr[np.all(tri[:,:,1]==FLOOR,axis=1)].sum())


def ankle_derivatives(x,dt):
    return [float(np.linalg.norm(np.diff(x,n=n,axis=0),axis=1).max()/dt**n) for n in (1,2,3)] if len(x)>=4 else None


def actual_block(asset,d,local,ticks,block,cand,goals,R,masks,g,region,stations,events,dt,heading):
    lo,hi=block;first=int(ticks[0]);ix=np.arange(lo-first,hi-first+1)
    seq={s:choose_continuous(cand[s][ix[0]:ix[-1]+1],dt) for s in SIDES}
    bind=d["bind"];tn=d["tn"];pa=asset["joint_parent"];j=np.flatnonzero(pa>=0)
    lens=np.linalg.norm(bind[j]-bind[pa[j]],axis=1)
    feet={s:[] for s in SIDES};ank={s:[] for s in SIDES};shank={s:[] for s in SIDES};orient={s:[] for s in SIDES};bone=0.;bodyfloor=[];cross=[]
    tri=asset["indices"].reshape(-1,3);tri=tri[np.all(asset["masks"]["skin"][tri],axis=1)]
    labs=np.asarray(face_categories(asset,tri));keep=np.isin(labs,("left_leg","right_leg"));lt=tri[keep];ll=labs[keep]
    for n,i in enumerate(range(lo,hi+1)):
        wp,wr,cor=_partial_pose_frame(d,asset,seq,n,i)
        for s in SIDES:
            f,t=[tn[s+"_"+a] for a in ("foot","toe_base")];wr[t]=wr[f]@local[s][i]
            ank[s].append(wp[f]);shank[s].append(wp[tn[s+"_knee"]]-wp[f])
            orient[s].append(math.degrees(rotation_distance(wr[f],R[s][i-first])))
        bone=max(bone,float(np.max(np.abs(np.linalg.norm(wp[j]-wp[pa[j]],axis=1)-lens))))
        mesh=linear_blend_skin(apply_morphs(asset,{},cor),asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                              wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(mesh).all():raise RetargetError("nonfinite actual skin")
        bodyfloor.append(float(mesh[:,1].min()-FLOOR))
        P=strict_skin_pairs(mesh,lt);cross.append(sum({ll[a],ll[b]}=={"left_leg","right_leg"} for a,b in P))
        for s in SIDES:feet[s].append(mesh[masks[s]].astype(float))
    result={"frames":[lo,hi],"samples":len(ix),"whole_body_min_floor_m":min(bodyfloor),"all_control_parent_bone_error_m":bone,
        "actual_cross_leg_strict_pair_count_range":[min(cross),max(cross)],
        "actual_cross_leg_intersection_ticks":[int(lo+k) for k,v in enumerate(cross) if v>0],
        "all_actual_frames_leg_category_tested":True,"all_skin_self_contact_NOT_fully_tested":True,"sides":{}}
    for s in SIDES:
        a=np.asarray(ank[s]);p=np.asarray(feet[s]);F=p[:,:,1].min(1)-FLOOR;length=d["lengths"][s];tol=FLOOR_TOL_L*length
        src=d["source_world"][lo:hi+1,d["names"][s.capitalize()+"Foot"]]
        orig=ankle_derivatives(src,dt);now=ankle_derivatives(a,dt);ratio=now[2]/orig[2] if orig and orig[2]>0 else None
        shp=np.asarray(shank[s]);sp=d["source_world"][lo:hi+1,d["names"][s.capitalize()+"Leg"]]-src
        row={"foot_min_floor_m":summaries(F),"nonpenetration":bool(F.min()/length>=-FLOOR_TOL_L),
            "same_source_ankle_deviation_max_m":float(np.linalg.norm(a-src,axis=1).max()),
            "ankle_goal_error_max_m":float(np.linalg.norm(a-goals[s][ix],axis=1).max()),
            "foot_requested_orientation_error_max_deg":max(orient[s]),
            "source_ankle_speed_acceleration_jerk":orig,"actual_ankle_speed_acceleration_jerk":now,
            "source_relative_ankle_jerk_ratio":ratio,"old_ankle_jerk_gate":bool(ratio is not None and ratio<=1.15),
            "source_shank_heading_deg":summaries(np.rad2deg(np.arctan2(sp@heading,sp[:,1]))),
            "target_shank_heading_deg":summaries(np.rad2deg(np.arctan2(shp@heading,shp[:,1]))),
            "knee_flex_deg":summaries([q.knee_flex_deg for q in seq[s]]),"anchors":[]}
        if s=="right":
            for a,b,k,station in stations:
                ii=ix[(ix>=a)&(ix<b)]
                if not len(ii):continue
                vv=p[ii-ix[0]];point=vv[:,k];fl=vv[:,:,1].min(1)-FLOOR
                gap=float(np.max(np.abs(point[:,1]-FLOOR)));error=float(np.linalg.norm(point-station,axis=1).max())
                slip=float(np.linalg.norm(np.diff(point[:,[0,2]],axis=0),axis=1).max()/dt) if len(ii)>1 else None
                ar,co=zip(*(patch_area(g[s],q,tol) for q in vv),strict=True)
                row["anchors"].append({"ticks":[int(ticks[ii[0]]),int(ticks[ii[-1]])],
                    "material_region":int(region[s][k]),"fixed_anchor_max_residual_m":error,
                    "fixed_point_gap_m":gap,"slip_m_s":slip,"surface_min_gap_m":summaries(fl),
                    "existing_fixed_gates":{"anchor":error/length<=ANCHOR_RESIDUAL_L,
                        "slip":slip is not None and slip/length<=SLIP_L_S,"point_floor":gap/length<FLOOR_TOL_L,
                        "stance_floor":bool(max(map(abs,fl))/length<FLOOR_TOL_L)},
                    "geometric_floor_band_area_m2":summaries(np.sum(ar,axis=1)),
                    "exact_coplanar_floor_area_m2":summaries(co)})
            mins=np.argmin(p[:,:,1],axis=1);row["actual_lowest_material_regions"]=region[s][mins].tolist()
            row["actual_posterior_gap_m"]=summaries(p[:,:,1][:,region[s]==0].min(1)-p[:,:,1].min(1))
            row["actual_distal_gap_m"]=summaries(p[:,:,1][:,region[s]==3].min(1)-p[:,:,1].min(1))
        result["sides"][s]=row
    return result


def evaluate_mode(asset,d,local,ticks,pelvis_bad,base,raw,masks,R,phase,dt,heading):
    g={};ar={};v={};region={}
    for s in SIDES:g[s],ar[s],v[s],region[s]=foot_geometry(asset,raw,base,masks,s,d,local,R[s],ticks)
    src={s:d["source_world"][ticks,d["names"][s.capitalize()+"Foot"]] for s in SIDES}
    goals,mi,stations,events,flags=continuous_roll(v["right"],src["right"],ar["right"],local["right"][ticks],R["right"],ticks,
        FLOOR_TOL_L*d["lengths"]["right"])
    rm=region["right"][mi];h=phase=="heel_only";t=phase=="toe_only";last=v["right"].min(1)[:,1]
    result={"provisional_only":True,"source_exclusive_heel_lowest_region_counts":np.bincount(rm[h],minlength=4).tolist(),
        "source_exclusive_toe_lowest_region_counts":np.bincount(rm[t],minlength=4).tolist(),
        "all_provisional_lowest_material_regions":rm.tolist(),"fixed_geometric_roll_events":[e["scalar"] for e in events],
        "provisional_heel_posterior_gap_exclusive_m":summaries(v["right"][h][:,region["right"]==0,1].min(1)-last[h]),
        "provisional_toe_distal_gap_exclusive_m":summaries(v["right"][t][:,region["right"]==3,1].min(1)-last[t]),
        "geometric_support_ambiguity":flags}
    if goals is None:return result
    G={"left":src["left"].copy(),"right":goals}
    result["provisional_anchor_ankle_source_max_deviation_m"]=float(np.linalg.norm(goals-src["right"],axis=1).max())
    result["provisional_kinematic_ankle_derivatives"]=ankle_derivatives(goals,dt)
    cand,diag=_fit_lists(d,asset,{s:(G[s],R[s]) for s in SIDES},ticks)
    ok=np.array([bool(cand["left"][k] and cand["right"][k] and int(i) not in pelvis_bad) for k,i in enumerate(ticks)])
    blocks=valid_runs(ok,int(ticks[0]));rows=[]
    for a,b in blocks:rows.append(actual_block(asset,d,local,ticks,(a,b),cand,G,R,masks,g,region,stations,events,dt,heading))
    result.update(provisional_only=False,actual_all_rated_ticks=int(ok.sum()),full_run_joints_feasible=bool(ok.all()),
        leg_Rom_rejections=diag,actual_blocks_not_stitched=rows)
    return result


def diagnose(clip007,clip004,asset,raw,fixture):
    if asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:raise RetargetError("unexpected asset")
    A,audit7=source_audit(clip007);B,audit4=source_audit(clip004)
    if audit7["forward_geometric_windows"]!=0 or A[-1] is not None:raise RetargetError("pinned 007 result changed")
    cal,p,r,names,votes,selected=B
    if selected is None:raise RetargetError("pinned source 004 chain changed")
    w,s,h,k,l,m=selected
    if (w["frames"],s,h,k,l,m)!=([3159,3304],1,3169,3182,3175,3224):raise RetargetError("pinned data-only selection changed")
    ticks=np.arange(h,m+1);d,local,toe_meta,pelvis_local=_map_source(clip004,asset,cal,p,r,names,w)
    route,plan=route_fixture(fixture)["straight"];d,placement=_fixed_world(d,route,plan,ticks)
    base=apply_morphs(asset,{});masks=dict(zip(SIDES,foot_masks(base),strict=True))
    R={s:d["world"][s+"_foot"][ticks] for s in SIDES};R0={s:p.copy() for s,p in R.items()}
    g,ar,v,reg=foot_geometry(asset,raw,base,masks,"right",d,local,R["right"],ticks)
    # Exact same fixed neutral source-region proxies and chord formula
    # as d59fbc12, no floor-fitting angle.
    hp=np.flatnonzero(g.along<g.bounds[1]);tp=np.flatnonzero(g.along>=g.bounds[3])
    he=int(hp[np.argmin(raw[g.ids][hp,1])]);to=int(tp[np.argmin(raw[g.ids][tp,1])])
    src=d["source_world"];ch=src[ticks,names["RightSoleToe_Estimated"]]-src[ticks,names["RightSoleHeel_Estimated"]]
    pitch=np.array([elevation(vv) for vv in ch]);correct=[];angles=[]
    for q,rr,p0 in zip(v,R["right"],pitch,strict=True):
        c,ang=chord_rotation(q[to]-q[he],p0,1.);correct.append(c@rr);angles.append(ang)
    R["right"]=np.stack(correct)
    _,_,vv,_=foot_geometry(asset,raw,base,masks,"right",d,local,R["right"],ticks)
    pitcherr=float(np.max(np.abs(np.array([elevation(q[to]-q[he]) for q in vv])-pitch)))
    if pitcherr>1e-8:raise RetargetError("chord was not reconstructed")
    phase=np.full(len(ticks),"both_markers",dtype="<U16");phase[ticks<l]="heel_only";phase[ticks>k]="toe_only"
    if not np.all(votes[ticks,:2]==0):raise RetargetError("unknown opposite support changed")
    bad=[]
    for i in ticks:
        try:decode_semantic_angles("hips",pelvis_local[i-w["frames"][0]],asset["rig"]["rom"])
        except RetargetError:bad.append(int(i))
    head=route.at_distance(plan.events[0].target.station_m)["heading_rad"];heading=_yaw_matrix(head)@np.array([0.,0.,1.])
    dt=clip004.frame_time_s
    result={"accepted":False,"source_actual_007":audit7,"source_actual_004":audit4,"selection_before_target_fit":True,
        "source_samples_ticks":[h,m],"source_duration_s":(m-h)*dt,"marker_state":explicit_marker_states(votes,h,m),
        "fixed_world_placement":placement,"source_clock_root_and_target_shape_unchanged":True,
        "unknown_opposite_foot_support_not_inferred":True,"upper_body_neutral":True,"source_toe_unrated":toe_meta,
        "source_chord_pitch_deg":summaries(np.rad2deg(pitch)),"source_heel_only_toe_minus_heel_height_m":summaries(ch[phase=="heel_only",1]),
        "source_toe_only_toe_minus_heel_height_m":summaries(ch[phase=="toe_only",1]),
        "chord_correction_pitch_deg":summaries(np.rad2deg(angles)),"corrected_chord_oracle_max_rad":pitcherr,
        "pelvis_ROM_rejected_ticks":bad,"same_source_right_chord_method_as_d59":True,
        "source_upper_body_and_grf_unmeasured_for_candidate":True}
    result["old"]=evaluate_mode(asset,d,local,ticks,bad,base,raw,masks,R0,phase,dt,heading)
    result["one_chord_candidate"]=evaluate_mode(asset,d,local,ticks,bad,base,raw,masks,R,phase,dt,heading)
    result["natural_heel_to_toe_whole_motion_or_finite_support_accepted"]=False
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference007",type=Path);p.add_argument("reference004",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path);args=p.parse_args()
    def ref(path,name):
        size=HOLD_REFERENCES[name][0]
        if path.stat().st_size!=size:p.error("wrong pinned source size")
        with path.open("rb") as f:return parse_hold_reference(f.read(size+1),name)
    with args.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("wrong official weights")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(args.official_weights))
    raw=model(identity=np.zeros(model.identity_dim,np.float32),expression=np.zeros(model.expression_dim,np.float32))
    print(json.dumps(diagnose(ref(args.reference007,"007"),ref(args.reference004,"004"),
        load_gnm_asset(args.verified_gnm_pack),raw,ROOT/"tests/fixtures/world_footfalls_v1.json"),indent=2,allow_nan=False))
if __name__=="__main__":main()
