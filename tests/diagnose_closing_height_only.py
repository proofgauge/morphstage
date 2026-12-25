"""One Y-only closing trajectory under fixed existing contact clocks — HOLD.

The prior 481 samples and sole path are the comparison. Change only new
closing modeled hip-midpoint Y, not old step, x/z, anchors, toe orientation,
rig, support state, or timing. The unique minimum squared-jerk endpoint
polynomial is a geometric/kinematic design, not human force or mass CoM.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,FLOOR,ANCHOR_RESIDUAL_L,SLIP_L_S
from lib.gnm_io import load_gnm_asset
from lib.authored_root_height import lower_soft_min,height_interval,SOFTMIN_M,RESERVE_M
from lib.authored_one_step_diagnostic import RATE,DT,LIFT,IK_RESIDUAL,authored_swing,_derivative
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.motion import SIGN
from lib.gait_cause_audit import _local_rotation_dynamics
from diagnose_registered_reach_height import source_configuration,setup_registered_route
from diagnose_terminal_support import choose_zero,geometry_summary,quantify
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import span
from diagnose_closing_step import (close_setup,continuous_branch,choose_new,weighted_checks,
    seam_check,held_end_check,SWING,LAND_TICK,DURATION,SIDES)


def endpoint_height(times,start,end):
    """Unique fixed-endpoint min integral squared jerk on existing swing."""
    t=np.asarray(times,dtype=float)
    if (t.shape!=(241,) or not np.array_equal(t,np.arange(241,dtype=float)/RATE)
        or not np.isfinite([start,end]).all() or not 0.<start<end):
        raise ValueError("invalid original clock or positive endpoint rise")
    y=np.array([start+(end-start)*authored_swing(float(x/SWING))[0] if i<LAND_TICK else end
                for i,x in enumerate(t)])
    if y[0]!=start or y[-1]!=end or np.any(np.diff(y)<0.):raise RetargetError("unexpected endpoint trajectory")
    delta=end-start
    return y,{"analytic_velocity_abs_max_m_s":1.875*delta/SWING,
        "analytic_acceleration_abs_max_m_s2":10.*math.sqrt(3.)/3.*delta/SWING**2,
        "analytic_jerk_abs_supremum_inside_swing_m_s3":60.*delta/SWING**3,
        "analytic_integral_squared_jerk_m2_s5":720.*delta**2/SWING**5,
        "C2_endpoint_values_velocities_accelerations_exact":True,
        "not_C3_jumps_in_jerk_at_start_and_end":True}


def concave_cap_certificate(y,upper,lower,constant_left,lower_ceiling):
    """All-time reach reserve follows from the concave right upper cap.

    Right horizontal XZ = p0+(p1-p0)q, fixed other axes; square-root
    upper reach cap concave in that segment and vertical lift >=0.
    The candidate Y is exactly the q-weighted chord of endpoint Y's.
    Thus the gap at every time is >= min(endpoint upper gaps).
    Left upper cap is constant. Lower ceiling is conservative analytic.
    The proof assumes this previously fixed swing geometry, verified
    by the caller in cap_reconstruction. No fitted sample envelope.
    """
    a=np.asarray(y,dtype=float);u=np.asarray(upper,dtype=float);l=np.asarray(lower,dtype=float)
    if (a.shape!=(241,) or u.shape!=(241,2) or l.shape!=u.shape
        or not all(np.isfinite(v).all() for v in (a,u,l)) or not np.isfinite([constant_left,lower_ceiling]).all()):
        raise ValueError("invalid fixed geometric root bounds")
    if (np.max(np.abs(u[:,0]-constant_left))>1e-12 or
        lower_ceiling+1e-12<l.max() or np.any(np.diff(a)<0.)):
        raise RetargetError("invalid invariant cap or conservative lower bound")
    lower_margin=float(a[0]-lower_ceiling)
    right_margin=float(min(u[0,1]-a[0],u[-1,1]-a[-1]))
    left_margin=float(constant_left-a[-1]);margin=min(left_margin,right_margin)
    actual_upper=float(np.min(u-a[:,None]));actual_lower=float(np.min(a[:,None]-l))
    if (lower_margin<=0. or margin<RESERVE_M-1e-12 or actual_upper<margin-1e-12
            or actual_lower<lower_margin-1e-12):
        raise RetargetError("candidate violates old all-time geometric reach reserve")
    return {"proved_all_time_reach":True,"conservative_lower_margin_m":lower_margin,
        "left_constant_cap_min_margin_m":left_margin,"right_concave_cap_endpoint_margin_m":right_margin,
        "continuous_upper_margin_m":margin,"sampled_min_upper_margin_m":actual_upper,
        "sampled_min_lower_margin_m":actual_lower}


def cap_reconstruction(d,base,goals,cert):
    """Exact analytic prior cap jets, source of the old curvature, no new fit."""
    times=d["times"];T=SWING
    u=np.minimum(times/T,1.);q=u**3*(10.+u*(-15.+6.*u))
    q1=30.*u*u*(1.-u)**2/T
    q2=60.*u*(1.-u)*(1.-2.*u)/T**2
    h=64.*LIFT*u**3*(1.-u)**3
    h1=64.*LIFT*(3.*u*u-12.*u**3+15.*u**4-6.*u**5)/T
    h2=64.*LIFT*(6.*u-36.*u*u+60.*u**3-30.*u**4)/T**2
    goal=goals["right"];delta=goal[-1]-goal[0]
    if not np.array_equal(delta[[0,1]],np.zeros(2)) or abs(delta[2]-.25)>1e-12:
        raise RetargetError("not the previous one-dimensional horizontal chord")
    expected=goal[0]+q[:,None]*delta;expected[:,1]+=h
    if np.max(np.abs(goal-expected))>1e-12:raise RetargetError("previous swing path changed")
    if not np.array_equal(goals["left"],np.broadcast_to(goals["left"][0],goals["left"].shape)):
        raise RetargetError("fixed left anchor changed")
    H={s:d["bind"][d["tn"][s+"_leg"]]-d["mid"] for s in SIDES}
    x=base[0,0]+H["right"][0]-goal[0,0];z0=base[0,2]+H["right"][2]-goal[0,2]
    Z=z0-delta[2]*q;Z1=-delta[2]*q1;Z2=-delta[2]*q2
    R=cert["sides"]["right"]["hinge_range_m"][1];A=R*R-x*x
    if np.min(A-Z*Z)<=0.:raise RetargetError("singular cap")
    F=np.sqrt(A-Z*Z)
    U=goal[0,1]+h-H["right"][1]+F
    U1=h1-Z*Z1/F
    U2=h2-(Z1*Z1+Z*Z2)/F-(Z*Z*Z1*Z1)/F**3
    UB=np.empty((241,2));LB=np.empty_like(UB)
    for j,s in enumerate(SIDES):
        lim=cert["sides"][s]["hinge_range_m"]
        for i,p in enumerate(goals[s]):LB[i,j],UB[i,j]=height_interval(base[i,[0,2]],p,H[s],lim)
    if np.max(np.abs(UB[:,1]-U))>1e-12 or np.ptp(UB[:,0])>1e-12:
        raise RetargetError("analytic cap doesn't match exact previous geometry")
    uleft=float(UB[0,0]);deltaU=(U-uleft)/SOFTMIN_M
    r=np.exp(-np.maximum(deltaU,0.));l=np.exp(np.minimum(deltaU,0.));wr=r/(r+l)
    prior=np.array([lower_soft_min(x) for x in UB])
    if not np.allclose(prior,base[:,1],atol=1e-12,rtol=0.):raise RetargetError("prior softmin changed")
    weighted=wr*U2;variance=-wr*(1.-wr)*U1**2/SOFTMIN_M;acc=weighted+variance
    k=int(np.argmax(np.abs(acc)));fd=np.diff(base[:,1],n=2)/DT**2
    out={"old_analytic_accel_sample_range_m_s2":span(acc),"old_discrete_second_difference_range_m_s2":span(fd),
        "peak_analytic_sample_global_time_s":2.+float(times[k]),
        "peak_sample_right_cap_slope_m_s":float(U1[k]),"peak_right_softmin_weight":float(wr[k]),
        "weighted_cap_accel_at_peak_m_s2":float(weighted[k]),
        "negative_slope_variance_at_peak_m_s2":float(variance[k]),
        "total_analytic_root_accel_at_peak_m_s2":float(acc[k]),
        "cap_curvature_term_is_mathematical_not_mass_CoM_force":True}
    return UB,LB,uleft,out


def combined_checks(d,old,newseq,oldfeet,feet,oldank,newank,goals,sites,contacts):
    combined={};dyn={}
    for s in SIDES:
        r=d["refs"][s];m=np.concatenate([oldfeet[s],feet[s][1:]],axis=0)
        co=d["contacts"][s]+contacts[s][1:];pos=np.concatenate([d["sites"][s],sites[s][1:]],axis=0)
        rows=[]
        for station in sorted(set(z for z in co if z is not None)):
            ix=np.flatnonzero([z==station for z in co]);target=pos[ix[0]].copy();target[1]=FLOOR
            if not np.array_equal(ix,np.arange(ix[0],ix[-1]+1)):raise RetargetError("combined stance not consecutive")
            patch=m[ix][:,r[1]];err=float(np.linalg.norm(patch-(target+r[3]),axis=2).max())
            slip=_derivative(patch[:,:,[0,2]],1)
            rows.append({"station_m":station,"combined_ticks":[int(ix[0]),int(ix[-1])],"anchor_error_m":err,"slip_m_s":slip,
                "gate":err/d["lengths"][s]<=ANCHOR_RESIDUAL_L and slip/d["lengths"][s]<=SLIP_L_S})
        combined[s]=rows
        a=np.concatenate([oldank[s],newank[s][1:]])
        G=np.concatenate([d["goals"][s],goals[s][1:]])
        ratio=_derivative(a,3)/_derivative(G,3)
        dyn[s]={"goal_speed_acceleration_jerk":[_derivative(G,n) for n in (1,2,3)],
            "actual_speed_acceleration_jerk":[_derivative(a,n) for n in (1,2,3)],
            "existing_jerk_ratio":ratio,"existing_jerk_gate":ratio<=1.15,
            "combined_local_angular_dynamics":{j:_local_rotation_dynamics(
                [getattr(c,j+"_rotation") for c in old[s]+newseq[s][1:]],DT) for j in ("hip","knee","foot")}}
    return combined,dyn


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    base,goals,sites,contacts,supports,cert,oldproof=close_setup(d)
    UB,LB,uleft,cause=cap_reconstruction(d,base,goals,cert)
    Y,analytic=endpoint_height(d["times"],float(base[0,1]),float(base[-1,1]))
    lower_ceiling=max(x["lower_ceiling_m"] for x in cert["sides"].values())
    proof=concave_cap_certificate(Y,UB,LB,uleft,lower_ceiling)
    root=base.copy();root[:,1]=Y
    if (not np.array_equal(root[:,[0,2]],base[:,[0,2]]) or not np.array_equal(root[0],base[0])
            or not np.array_equal(root[-1],base[-1])):raise RetargetError("other path attributes changed")
    branch={}
    for s in SIDES:
        h,k,f=[d["bind"][d["tn"][s+"_"+j]] for j in ("leg","knee","foot")]
        H=h-d["mid"];spec=cert["sides"][s]
        branch[s]=continuous_branch(k-h,f-k,d["tf"][s+"_knee"][:,0],d["rom"][s+"_knee"]["flex"],
            float(H[1]),spec["goal_y_max_m"],float(Y[0]),spec["hinge_range_m"])
    lay=validate_target_layout(new["rig"]);rom=new["rig"]["rom"]
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected missing ROM")
    decode_semantic_angles("hips",np.eye(3),rom)
    other_bad=[k for k in rom if k not in {"hips",*(s+"_"+q for s in SIDES for q in ("leg","knee","foot"))}
        and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    seq,info=choose_new(d,root,goals)
    result={"accepted":False,"authored_no_capture_motion":True,"old_step_241_exact_unchanged":True,
        "all_481_unique_clock_ticks_unchanged":True,"new_only_Y_replacement":True,
        "no_ankle_goal_anchor_XZ_support_label_or_toe_rotation_change":True,"prior_softmin_causal":cause,
        "design_analytic":analytic,"continuous_reach_certificate":proof,"branch_proofs":branch,
        "prior_root_speed_accel_jerk":[_derivative(base,n) for n in (1,2,3)],
        "new_root_speed_accel_jerk":[_derivative(root,n) for n in (1,2,3)],
        "new_root_Y_range_m":span(Y),"new_minus_prior_Y_m":span(Y-base[:,1]),
        "new_241_ROM":info,"rated_other_neutral_rejects":other_bad,
        "endpoint_stationary_y_unchanged":True,"old_internal_route_accel_discontinuities_unmodified":True}
    if len(seq)!=2:
        result.update(actual_weighted_evaluated=False,old_partial_gate=False,finite_contact_gate=False,
                      natural_gait_accepted=False)
        return result
    old=choose_zero(d,d["root"],d["goals"]);result["seam"]=seam_check(d,new,old,seq,root)
    g={s:PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s]) for s in SIDES}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    p=d["neutral"][tri].astype(float);areas=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(d["neutral"]),dtype=float);np.add.at(w,tri.reshape(-1),np.repeat(areas/3,3));w/=w.sum()
    oc,of,ob,oa,ofl=geometry_summary(d,new,old,d["root"],d["goals"],g,w)
    c,feet,b,a,flo=geometry_summary(d,new,seq,root,goals,g,w)
    result.update(actual_weighted_evaluated=True,old_bone_residual_m=ob,new_bone_residual_m=b,
        old_ankle_residual_m=oa,new_ankle_residual_m=a,old_global_skin_floor_m=min(ofl),new_global_skin_floor_m=min(flo),
        old_sides={},new_sides={})
    oldank={};newank={}
    for s in SIDES:
        result["old_sides"][s],oldank[s]=weighted_checks(d,of,d["goals"],d["sites"],d["contacts"],old,g,d["root"],new,s)
        result["new_sides"][s],newank[s]=weighted_checks(d,feet,goals,sites,contacts,seq,g,root,new,s)
    combined,dyn=combined_checks(d,old,seq,of,feet,oldank,newank,goals,sites,contacts)
    result["combined_stance"]=combined;result["combined_angular_and_ankle_dynamics"]=dyn
    result["combined_root_speed_accel_jerk"]=[_derivative(np.concatenate([d["root"],root[1:]]),n) for n in (1,2,3)]
    result["terminal_hold"]=held_end_check(d,new,seq,root)
    result["closing_surface_proxy_not_mass_CoM"]=quantify(c,feet,contacts,supports,d["refs"],sum(d["lengths"].values())/2.)
    result["old_and_new_scoped_partial_gate"]=bool(not other_bad and max(ob,b)<=IK_RESIDUAL
        and result["seam"]["whole_skin_exact_at_same_time"] and all(v["proved"] for v in branch.values())
        and result["terminal_hold"]["all_actual_joint_pose_and_corrective_inputs_identical"]
        and result["terminal_hold"]["full_skin_first_final_exact"]
        and all(m["old_partial_gates"] for key in ("old_sides","new_sides") for m in result[key].values())
        and all(v["gate"] for rows in combined.values() for v in rows)
        and all(x["existing_jerk_gate"] for x in dyn.values()))
    result["finite_contact_support_gate"]=all(m["finite_contact_gate"] for key in ("old_sides","new_sides") for m in result[key].values())
    result["natural_gait_accepted"]=False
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
