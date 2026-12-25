"""One explicit additional authored closing step, independent HOLD research.

Preserve all 241 old samples through their stationary end; add 241 samples
over the next two seconds (one shared endpoint). Sole stations, old root,
support labels, times and all measured foot/ROM thresholds are unchanged.
The added right swing is the already-defined C2 0.8 s/35 mm shape and ends
with the previously proved geometry of the parallel stationary stance.
No dynamic balance, force, native toe ROM or captured motion is inferred.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import (
    SOURCE_WEIGHTS,FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,_partial_pose_frame)
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import RATE,DT,LIFT,IK_RESIDUAL,authored_swing,_derivative
from lib.authored_root_height import hinge_distance_interval,height_interval,SOFTMIN_M,RESERVE_M
from lib.authored_twist_audit import _sinusoid_range
from lib.constrained_retarget_prototype import hinge_reach_angles,fit_leg_candidates,rotation_distance
from lib.gait_cause_audit import _local_rotation_dynamics
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.motion import SIGN
from diagnose_registered_reach_height import source_configuration,setup_registered_route,continuous_height,finite_contact_geometry
from diagnose_terminal_support import choose_zero,geometry_summary,quantify
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import calibrated_site,span,corridor_distance

SIDES=("left","right")
DURATION=2.0 # ours added diagnostic duration, not a measured stopping time
SWING=.8 # exactly previous authored swing duration
LAND_TICK=96


def closing_sites(times,start,finish):
    """C2 right swing, station state fixed before/after, no support invented from BVH."""
    t=np.asarray(times,dtype=float);a=np.asarray(start,dtype=float);b=np.asarray(finish,dtype=float)
    if (t.shape!=(241,) or not np.array_equal(t,np.arange(241,dtype=float)/RATE)
        or a.shape!=(3,) or b.shape!=(3,) or not np.isfinite([a,b]).all()
        or a[1]!=0. or b[1]!=0. or a[0]!=b[0] or abs(b[2]-a[2]-.25)>1e-12):
        raise ValueError("unchanged clock and one horizontal closing station pair required")
    p=[];labels=[]
    for i,q in enumerate(t):
        if i==0:P=a.copy();label=0.
        elif i>=LAND_TICK:P=b.copy();label=.25
        else:
            u,h=authored_swing(float(q/SWING));P=a+(b-a)*u;P[1]=h;label=None
        p.append(P);labels.append(label)
    return np.array(p),labels


def continuous_branch(u,v,n,limits,H_y,goal_y_max,lower_y,hinge_range):
    """Same exact unique hinge/shortest-alignment branch proof, any swing side."""
    u,v,n=[np.asarray(q,dtype=float) for q in (u,v,n)]
    if (any(q.shape!=(3,) or not np.isfinite(q).all() for q in (u,v,n))
            or not np.isfinite([*limits,H_y,goal_y_max,lower_y,*hinge_range]).all()
            or not 0.<=limits[0]<=limits[1]<=180. or np.linalg.norm(n)<=1e-9):
        raise ValueError("invalid hinge geometry")
    n=n/np.linalg.norm(n);par=n*(n@v);perp=v-par;cross=np.cross(n,v)
    A=float(2.*(u@perp));B=float(2.*(u@cross));lo,hi=np.deg2rad(limits)
    derivative=_sinusoid_range(0.,B,-A,lo,hi);down=lower_y+H_y-goal_y_max
    if derivative[1]>=-1e-12 or not 0.<down<hinge_range[1]:
        return {"proved":False,"D2_derivative_bounds":list(derivative),"target_downward_lower_m":down}
    if down<=hinge_range[0]:angle=hi
    else:
        roots=hinge_reach_angles(u,v,n,down,limits)
        if len(roots)!=1:return {"proved":False,"root_count":len(roots)}
        angle=roots[0]
    Y=_sinusoid_range(float(u[1]+par[1]),float(perp[1]),float(cross[1]),lo,angle)
    return {"proved":bool(Y[1]<0.),"D2_derivative_bounds":list(derivative),"target_downward_lower_m":down,
        "neutral_resultant_Y_m":list(Y),"maximum_hinge_angle_bound_deg":math.degrees(angle),
        "C2_geometric_branch_only_not_continuous_other_ROM_or_dynamics":True}


def close_setup(d):
    root0=d["root"];oldgoals=d["goals"];oldsites=d["sites"];times=d["times"]
    station=d["rec"]["events"][0]["target"]
    finish=calibrated_site(d["route"],station,d["offsets"]["right"])
    expected=np.array([-.16057486087083817,0.,.159527157433331])
    if not np.array_equal(finish,expected):raise RetargetError("previous static closing endpoint changed")
    sites_right,cr=closing_sites(times,oldsites["right"][-1],finish)
    sites={"left":np.repeat(oldsites["left"][-1][None],len(times),axis=0),"right":sites_right}
    contacts={"left":[.25]*len(times),"right":cr}
    supports=["double" if z is not None else "left" for z in cr]
    goals={}
    for s in SIDES:
        p=sites[s].copy();p[:,1]+=FLOOR;goals[s]=p+d["refs"][s][2]
        if not np.array_equal(goals[s][0],oldgoals[s][-1]):raise RetargetError("ankle target seam changed")
        if any(z is not None and not np.array_equal(sites[s][i],sites[s][0 if z==0. else -1])
               for i,z in enumerate(contacts[s])):
            raise RetargetError("fixed closing support site was changed")
    root=np.repeat(root0[-1][None],len(times),axis=0)
    H={s:d["bind"][d["tn"][s+"_leg"]]-d["mid"] for s in SIDES}
    bounds=np.empty((len(times),2,2));specs={}
    for j,s in enumerate(SIDES):
        lim=d["specs"][s]["hinge_reach_distance_interval_m"]
        for i,p in enumerate(goals[s]):bounds[i,j]=height_interval(root[i,[0,2]],p,H[s],lim)
        xmin,xmax=np.min(goals[s][:,[0,2]],axis=0),np.max(goals[s][:,[0,2]],axis=0)
        # All-time bounds from monotone quintic interpolation and fixed X,
        # not an optimistic sample-only range for vertical bump.
        horiz=root[0,[0,2]]+H[s][[0,2]]
        maximum=float(np.linalg.norm(np.maximum(np.abs(horiz-xmin),np.abs(horiz-xmax))))
        ay0=float(goals[s][0,1]);ay1=ay0+(LIFT if s=="right" else 0.)
        if maximum>=lim[1]:raise RetargetError("no all-time horizontal reach certificate")
        specs[s]={"hinge_range_m":lim,"horizontal_upper_m":maximum,"goal_y_min_m":ay0,"goal_y_max_m":ay1,
            "lower_ceiling_m":ay1-H[s][1]+lim[0],
            "upper_floor_m":ay0-H[s][1]+math.sqrt(lim[1]**2-maximum**2)}
    low=max(p["lower_ceiling_m"] for p in specs.values());high=min(p["upper_floor_m"] for p in specs.values())
    y,cert=continuous_height(bounds,low,high)
    root[:,1]=y
    if not np.array_equal(root[0],root0[-1]):raise RetargetError("softmin seam not bit exact")
    if root[-1,1]!=root0[0,1]:raise RetargetError("previous closed endpoint height changed")
    cert["analytic_height_C2_for_added_segment"]=True
    cert["not_C2_because_existing_route_has_acceleration_jumps"]=False
    cert["old_path_still_C1_with_internal_acceleration_jumps"]=True
    cert["sides"]=specs
    proof={};lower_y=high-SOFTMIN_M*math.log(2.)-RESERVE_M
    for s in SIDES:
        h,k,f=[d["bind"][d["tn"][s+"_"+q]] for q in ("leg","knee","foot")]
        proof[s]=continuous_branch(k-h,f-k,d["tf"][s+"_knee"][:,0],d["rom"][s+"_knee"]["flex"],
            float(H[s][1]),specs[s]["goal_y_max_m"],lower_y,specs[s]["hinge_range_m"])
    return root,goals,sites,contacts,supports,cert,proof


def choose_new(d,root,goals):
    bind,tn,tf,rom,mid=d["bind"],d["tn"],d["tf"],d["rom"],d["mid"];I=np.eye(3)
    answer={};info={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+n]] for n in ("leg","knee","foot")]
        H=h-mid;cache={};seq=[];reject=[];raw=[];counts=[]
        for i,p in enumerate(root):
            hip=p+H;key=(hip.tobytes(),goals[s][i].tobytes())
            if key not in cache:cache[key]=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],I,hip,goals[s][i],I,(I,I,I),rom)
            cs,n=cache[key];fixed=[c for c in cs if abs(c.twist_rad)<1e-14];raw.append(n);counts.append(len(cs))
            if n!=1 or len(fixed)!=1:reject.append(i)
            else:seq.append(fixed[0])
        if not reject:answer[s]=seq
        info[s]={"rated_fixed_zero_branch_count":len(seq),"rejected_ticks":reject,"hinge_root_count_range":span(raw),"grid_candidate_count_range":span(counts)}
    return answer,info


def frame(d,new,seq,root,i):
    data=dict(tn=d["tn"],bind=d["bind"],root=root-d["delta"],
        pelvis=np.repeat(np.eye(3)[None],len(root),axis=0),lengths=d["lengths"])
    wp,wr,c=_partial_pose_frame(data,new,seq,i,i)
    return wp,wr,c


def seam_check(d,new,oldseq,newseq,root):
    prev=d["root"]
    a,b,ca=frame(d,new,oldseq,prev,len(prev)-1);c,e,ce=frame(d,new,newseq,root,0)
    skin=lambda p,r,x:linear_blend_skin(apply_morphs(new,{},x),new["joint_bind"],new["skin_index"],new["skin_weight"],
                                       p.astype(np.float32),r.astype(np.float32))
    u,v=skin(a,b,ca),skin(c,e,ce)
    # Previous 4 settled samples and new early 3 samples; discrete secant
    # derivatives illustrate C2 one-sided endpoint jets but not continuous
    # acceleration measurement. No duplicated sample in combined sequence.
    rr=np.concatenate([prev[-4:],root[1:4]])
    return {"same_root":bool(np.array_equal(prev[-1],root[0])),
        "all_joint_positions_exact":bool(np.array_equal(a,c)),"all_joint_world_rotations_exact":bool(np.array_equal(b,e)),
        "corrective_weights_exact":ca==ce,"whole_skin_exact_at_same_time":bool(np.array_equal(u,v)),
        "whole_skin_seam_max_m":float(np.linalg.norm(u.astype(float)-v.astype(float),axis=1).max()),
        "seam_root_speed_before_after_m_s":[float(np.linalg.norm(rr[3]-rr[2])/DT),float(np.linalg.norm(rr[4]-rr[3])/DT)],
        "seam_root_second_difference_before_center_after_m_s2":
            [float(np.linalg.norm(rr[i+1]-2.*rr[i]+rr[i-1])/DT**2) for i in (2,3,4)],
        "analytic_root_and_ankle_position_continuous_zero_velocity_zero_acceleration_at_seam":True}


def weighted_checks(d,feet,goals,sites,contacts,seq,g,root,new,side):
    s=side;p=feet[s];r=d["refs"][s];length=d["lengths"][s];tol=FLOOR_TOL_L*length
    flo=p[:,:,1].min(1)-FLOOR;patch=p[:,r[1]];low=p[:,r[0]];ank=[];orient=[];miderr=0.
    for i in range(len(root)):
        wp,wr,c=frame(d,new,seq,root,i)
        j=d["tn"][s+"_foot"];ank.append(wp[j]);orient.append(rotation_distance(wr[j],np.eye(3)))
        center=(wp[d["tn"]["left_leg"]]+wp[d["tn"]["right_leg"]])/2.
        miderr=max(miderr,float(np.linalg.norm(center-root[i])))
    ank=np.asarray(ank);goal=goals[s];ag=_derivative(goal,3);ak=_derivative(ank,3)
    still=np.array_equal(goal,np.broadcast_to(goal[0],goal.shape));ratio=None if still else ak/ag
    gatejerk=bool(ak<=8.*IK_RESIDUAL/DT**3 if still else ratio<=1.15)
    band=[];cop=[];mincop=[];sp=[]
    for station in sorted(set(z for z in contacts[s] if z is not None)):
        ix=np.flatnonzero([z==station for z in contacts[s]])
        if not np.array_equal(ix,np.arange(ix[0],ix[-1]+1)):
            raise RetargetError("nonconsecutive immutable support")
        target=sites[s][ix[0]].copy();target[1]=FLOOR;anchor=target+r[3]
        error=float(np.linalg.norm(patch[ix]-anchor,axis=2).max())
        slip=_derivative(patch[ix,:][:,:,[0,2]],1) if len(ix)>1 else None
        gap=float(np.max(np.abs(low[ix,1]-FLOOR)));m=float(np.max(np.abs(flo[ix])))
        for i in ix:
            a,c,z=finite_contact_geometry(g[s],p[i],tol);band.append(float(np.sum(a)));cop.append(c);mincop.append(z)
        gates={"fixed_anchor":error/length<=ANCHOR_RESIDUAL_L,
            "fixed_slip":None if slip is None else slip/length<=SLIP_L_S,
            "fixed_lowest_floor":gap<tol,"stance_floor":m<tol}
        sp.append({"station_m":station,"ticks":[int(ix[0]),int(ix[-1])],
            "samples":len(ix),"anchor_error_m":error,"slip_m_s":slip,"lowest_floor_error_m":gap,
            "minimum_floor_error_m":m,"gates":gates})
    actualcorr=float(corridor_distance(p).max());ar=float(np.linalg.norm(ank-goal,axis=1).max())
    ret={"knee_flex_deg":span([c.knee_flex_deg for c in seq[s]]),"initial_knee_flex_deg":float(seq[s][0].knee_flex_deg),
        "terminal_knee_flex_deg":float(seq[s][-1].knee_flex_deg),"floor_gap_m":span(flo),
        "midpoint_path_error_m":miderr,"ankle_error_m":ar,"world_foot_orientation_error_max_deg":float(np.rad2deg(max(orient))),
        "goal_ankle_speed_acceleration_jerk":[_derivative(goal,n) for n in (1,2,3)],
        "actual_ankle_speed_acceleration_jerk":[_derivative(ank,n) for n in (1,2,3)],
        "ankle_jerk_ratio":ratio,"existing_ankle_jerk_gate":gatejerk,
        "angular_dynamics":{j:_local_rotation_dynamics([getattr(c,j+"_rotation") for c in seq[s]],DT) for j in ("hip","knee","foot")},
        "actual_whole_foot_corridor_m":actualcorr,"floor_band_plantar_upper_area_m2":span(band),
        "exact_coplanar_floor_area_m2":span(cop),"exact_minimum_coplanar_count":span(mincop),
        "stance":sp,"finite_contact_gate":min(cop)>0.}
    ret["old_partial_gates"]=bool(ar<=IK_RESIDUAL and miderr<=IK_RESIDUAL and flo.min()>=-tol and gatejerk
        and actualcorr<=d["plan"].settings["foot_corridor_m"] and all(
            v is not False for row in sp for v in row["gates"].values()))
    return ret,ank


def held_end_check(d,new,seq,root):
    first=LAND_TICK;wp,wr,cor=frame(d,new,seq,root,first)
    poses_identical=True
    for i in range(first+1,len(root)):
        p,r,c=frame(d,new,seq,root,i)
        poses_identical &= bool(np.array_equal(wp,p) and np.array_equal(wr,r) and c==cor)
    sk=lambda p,r,c:linear_blend_skin(apply_morphs(new,{},c),new["joint_bind"],new["skin_index"],
        new["skin_weight"],p.astype(np.float32),r.astype(np.float32))
    a=sk(wp,wr,cor);b=sk(p,r,c)
    return {"samples":len(root)-first,"all_actual_joint_pose_and_corrective_inputs_identical":poses_identical,
        "full_skin_first_final_exact":bool(np.array_equal(a,b)),
        "full_skin_first_final_max_m":float(np.linalg.norm(a.astype(float)-b.astype(float),axis=1).max()),
        "analytic_root_and_ankle_velocity_acceleration_at_land_zero":True,
        "root_second_differences_around_land_m_s2":[float(np.linalg.norm(root[i+1]-2.*root[i]+root[i-1])/DT**2)
            for i in (first-1,first,first+1)]}


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    root,goals,sites,contacts,supports,cert,proof=close_setup(d)
    lay=validate_target_layout(new["rig"])
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected missing ROM")
    rom=new["rig"]["rom"];decode_semantic_angles("hips",np.eye(3),rom)
    other_bad=[k for k in rom if k not in {"hips",*(s+"_"+q for s in SIDES for q in ("leg","knee","foot"))}
        and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    seq,info=choose_new(d,root,goals)
    result={"accepted":False,"authored_no_captured_motion":True,"existing_241_clock_preserved":True,
        "additional_samples":241,"combined_unique_times":481,"additional_duration_s":DURATION,"total_duration_s":4.,
        "additional_swing_start_global_s":2.,"additional_swing_land_global_s":2.8,
        "additional_root_XZ_identical_to_old_endpoint":True,"additional_left_support_fixed":True,
        "support_samples":{s:supports.count(s) for s in ("double","left","right")},
        "new_height_certificate":cert,"continuous_fixed_geometric_branch_proof":proof,
        "sampled_midpoint_height_range_m":span(root[:,1]),"height_start_m":float(root[0,1]),"height_end_m":float(root[-1,1]),
        "new_root_speed_acceleration_jerk":[_derivative(root,n) for n in (1,2,3)],
        "rated_zero_branch":info,"neutral_other_rated_ROM_rejections":other_bad,
        "upper_body_neutral_toe_ROM_unknown":True,"old_route_internal_acceleration_discontinuities_preserved":True}
    if len(seq)!=2:
        result.update(actual_weighted_evaluated=False,old_partial_gate=False,finite_contact_gate=False)
        return result
    oldseq=choose_zero(d,d["root"],d["goals"]);result["seam"]=seam_check(d,new,oldseq,seq,root)
    g={s:PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s]) for s in SIDES}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    p=d["neutral"][tri].astype(float);areas=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(d["neutral"]),dtype=float);np.add.at(w,tri.reshape(-1),np.repeat(areas/3,3));w/=w.sum()
    old_c,old_feet,ob,oa,oflo=geometry_summary(d,new,oldseq,d["root"],d["goals"],g,w)
    c,feet,b,a,flo=geometry_summary(d,new,seq,root,goals,g,w)
    result.update(actual_weighted_evaluated=True,old_full_actual_bone_error_m=ob,old_full_actual_ankle_error_m=oa,
        old_whole_skin_floor_m=min(oflo),new_full_actual_bone_error_m=b,new_full_actual_ankle_error_m=a,
        new_whole_skin_floor_m=min(flo),sides={},old_sides={})
    newank={};oldank={}
    for s in SIDES:
        result["sides"][s],newank[s]=weighted_checks(d,feet,goals,sites,contacts,seq,g,root,new,s)
        result["old_sides"][s],oldank[s]=weighted_checks(d,old_feet,d["goals"],d["sites"],d["contacts"],oldseq,g,d["root"],new,s)
    result["terminal_hold"]=held_end_check(d,new,seq,root)
    whole_root=np.concatenate([d["root"],root[1:]])
    result["combined_root_speed_acceleration_jerk"]=[_derivative(whole_root,n) for n in (1,2,3)]
    result["combined_ankle_dynamics"]={}
    for s in SIDES:
        q=np.concatenate([oldank[s],newank[s][1:]])
        G=np.concatenate([d["goals"][s],goals[s][1:]])
        ratio=_derivative(q,3)/_derivative(G,3)  # both move once on combined clock
        result["combined_ankle_dynamics"][s]={"goal_speed_acceleration_jerk":[_derivative(G,n) for n in (1,2,3)],
            "actual_speed_acceleration_jerk":[_derivative(q,n) for n in (1,2,3)],"existing_jerk_ratio":ratio,
            "existing_jerk_gate":bool(ratio<=1.15),
            "combined_local_angular_dynamics":{j:_local_rotation_dynamics(
                [getattr(c,j+"_rotation") for c in oldseq[s]+seq[s][1:]],DT) for j in ("hip","knee","foot")}}
    # Combined stance: left's final original anchor is shared with whole
    # added step, right's original anchor unique tick through the seam.
    # Verify across concatenated actual support samples, no seam resets.
    combined={}
    for s in SIDES:
        m=np.concatenate([old_feet[s],feet[s][1:]],axis=0);r=d["refs"][s]
        # Old right still holds at seam; new closing right lands on .25.
        co=d["contacts"][s]+contacts[s][1:]
        pos=np.concatenate([d["sites"][s],sites[s][1:]],axis=0)
        rows=[]
        for station in sorted(set(z for z in co if z is not None)):
            ix=np.flatnonzero([z==station for z in co]);target=pos[ix[0]].copy();target[1]=FLOOR
            if not np.array_equal(ix,np.arange(ix[0],ix[-1]+1)):raise RetargetError("combined stance reused nonconsecutively")
            patch=m[ix][:,r[1]];err=float(np.linalg.norm(patch-(target+r[3]),axis=2).max())
            slips=_derivative(patch[:,:,[0,2]],1)
            rows.append({"station_m":station,"combined_ticks":[int(ix[0]),int(ix[-1])],"fixed_anchor_error_m":err,"slip_m_s":slips,
                "gate":err/d["lengths"][s]<=ANCHOR_RESIDUAL_L and slips/d["lengths"][s]<=SLIP_L_S})
        combined[s]=rows
    result["combined_support_gates"]=combined
    result["additional_proxy"]=quantify(c,feet,contacts,supports,d["refs"],sum(d["lengths"].values())/2.)
    result["terminal_4mm_hull_proxy_not_measured_balance"]=True
    result["old_and_new_scoped_partial_gate"]=bool(not other_bad and max(ob,b)<=IK_RESIDUAL
        and result["seam"]["whole_skin_exact_at_same_time"] and all(z["proved"] for z in proof.values())
        and result["terminal_hold"]["all_actual_joint_pose_and_corrective_inputs_identical"]
        and result["terminal_hold"]["full_skin_first_final_exact"]
        and all(m["existing_jerk_gate"] for m in result["combined_ankle_dynamics"].values())
        and all(m["old_partial_gates"] for key in ("sides","old_sides") for m in result[key].values())
        and all(z["gate"] for rows in combined.values() for z in rows))
    result["finite_contact_gate"]=all(m["finite_contact_gate"] for key in ("old_sides","sides") for m in result[key].values())
    result["natural_stop_or_whole_dynamic_gait_accepted"]=False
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
