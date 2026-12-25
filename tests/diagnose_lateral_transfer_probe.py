"""One prescribed lateral transfer probe on preserved fixed Y/sole time.

This studies the authored two-step 481-tick trajectory, not a captured
motion. Root X alone changes by a declared 50 mm, toward each stance
side, with zero C2 jets across old holds. All XZ sole goals, Y, path Z,
time, support labels, registered morphology and ROM remain unchanged.
Actual mass CoM/force/contact are unavailable; never fill failed poses.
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
from lib.authored_one_step_diagnostic import RATE,DT,IK_RESIDUAL,authored_swing,_derivative
from lib.constrained_retarget_prototype import fit_leg_candidates
from lib.gait_cause_audit import hull_distance,_local_rotation_dynamics
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.motion import SIGN
from diagnose_registered_reach_height import source_configuration,setup_registered_route,finite_contact_geometry
from diagnose_closing_step import close_setup
from diagnose_closing_height_only import endpoint_height
from diagnose_terminal_support import geometry_summary,direction_bounds
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import span,corridor_distance

SIDES=("left","right")
AMP=.05 # ours conservative, NOT mass-centre displacement prescription


def lateral_path(times):
    """One predeclared zero-jet piecewise quintic respecting existing holds.

    First shift before first foot lifts, toward right stance, peak at
    first swing midpoint t=1.35, return to exact initial X before t=1.75.
    Prior stationary inter-step hold t=[1.75,2] unchanged. Closing X
    shift begins t=2, peaks t=2.4, returns at landing t=2.8. The prior
    clock leaves no anticipatory closing shift before right foot lifts;
    this is a real limitation, not a retroactively moved hold.
    """
    t=np.asarray(times,dtype=float)
    if t.shape!=(481,) or not np.array_equal(t,np.arange(481,dtype=float)/RATE):
        raise ValueError("unchanged exact 481-sample clock required")
    X=np.zeros_like(t)
    for start,peak,end,sign in ((.25,1.35,1.75,-1.),(2.,2.4,2.8,1.)):
        mask=(t>start)&(t<=peak)
        X[mask]=[sign*AMP*authored_swing(float((q-start)/(peak-start)))[0] for q in t[mask]]
        mask=(t>peak)&(t<end)
        X[mask]=[sign*AMP*(1.-authored_swing(float((q-peak)/(end-peak)))[0]) for q in t[mask]]
    holds=(t<=.25)|((t>=1.75)&(t<=2.))|(t>=2.8)
    if np.any(X[holds]!=0.):raise RetargetError("declared old static interval modified")
    return X


def allowable_X_interval(yz,hip_offset,ankle,distance_limits):
    """Exact lateral root interval if rated lower reach is inactive.

    Two-link squared distance is fixed nonnegative Y/Z term plus one
    squared lateral coordinate. If lower reach could split the interval,
    explicitly reject this proof domain; do not merge disconnected pieces.
    """
    yz=np.asarray(yz,dtype=float);H=np.asarray(hip_offset,dtype=float);A=np.asarray(ankle,dtype=float)
    lo,hi=distance_limits
    if (yz.shape!=(2,) or H.shape!=(3,) or A.shape!=(3,) or not all(np.isfinite(a).all() for a in (yz,H,A))
            or not np.isfinite([lo,hi]).all() or not 0.<=lo<=hi):
        raise ValueError("invalid fixed YZ lateral geometry")
    dv=yz+H[[1,2]]-A[[1,2]];fixed=float(dv@dv);center=float(A[0]-H[0])
    if not np.isfinite([fixed,lo*lo,hi*hi]).all():raise ValueError("nonfinite reach geometry")
    if fixed<lo*lo:raise RetargetError("lower reach would create disconnected lateral interval")
    if fixed>hi*hi:raise RetargetError("unreachable even without lateral deviation")
    radius=math.sqrt(hi*hi-fixed)
    return (center-radius,center+radius)


def blocks(valid):
    ss=np.flatnonzero(valid)
    return [row for row in np.split(ss,np.flatnonzero(np.diff(ss)!=1)+1) if len(row)]


def assemble(d):
    b,cg,cs,cc,cp,cert,pr=close_setup(d)
    Y,_=endpoint_height(d["times"],float(b[0,1]),float(b[-1,1]))
    close=b.copy();close[:,1]=Y
    root=np.concatenate([d["root"],close[1:]])
    goal={s:np.concatenate([d["goals"][s],cg[s][1:]]) for s in SIDES}
    site={s:np.concatenate([d["sites"][s],cs[s][1:]]) for s in SIDES}
    co={s:d["contacts"][s]+cc[s][1:] for s in SIDES};sup=d["supports"]+cp[1:]
    return root,goal,site,co,sup


def reach_check(d,base,root,goals,supports):
    H={s:d["bind"][d["tn"][s+"_leg"]]-d["mid"] for s in SIDES};bounds={};res={}
    both=np.ones(len(base),dtype=bool)
    for s in SIDES:
        lim=d["specs"][s]["hinge_reach_distance_interval_m"]
        a=np.array([allowable_X_interval(p[[1,2]],H[s],A,lim) for p,A in zip(base,goals[s],strict=True)])
        if np.min(-a[:,0])<-1e-10 or np.min(a[:,1])<-1e-10:
            raise RetargetError("previous X=0 no longer reaches original goal")
        valid=(root[:,0]>=a[:,0])&(root[:,0]<=a[:,1])
        error=np.maximum(np.maximum(a[:,0]-root[:,0],root[:,0]-a[:,1]),0.)
        radial=np.linalg.norm(root+H[s]-goals[s],axis=1)-lim[1]
        dyz=root+H[s]-goals[s]
        # Minimum downward shift for the proposed X if vertical hip is
        # above ankle. Diagnostic only; do not apply or choose alternative.
        h2=np.sum(dyz[:,[0,2]]**2,axis=1)
        if np.any(h2>=lim[1]**2) or np.any(dyz[:,1]<=0.):raise RetargetError("unrated horizontal separation")
        down=np.maximum(dyz[:,1]-np.sqrt(lim[1]**2-h2),0.)
        res[s]={"geometrically_feasible":int(valid.sum()),"failed_ticks":np.flatnonzero(~valid).tolist(),
            "failed_runs":[[int(r[0]),int(r[-1])] for r in blocks(~valid)],
            "X_interval_margin_violation_max_m":float(error.max()),
            "hinge_upper_radial_excess_max_m":float(max(radial.max(),0.)),
            "minimum_required_pelvis_downshift_m_diagnostic_not_applied":float(down.max()),
            "minimum_X_allowable_range_m":span(a[:,0]),"maximum_X_allowable_range_m":span(a[:,1])}
        both&=valid;bounds[s]=a
    lo=np.maximum(bounds["left"][:,0],bounds["right"][:,0]);hi=np.minimum(bounds["left"][:,1],bounds["right"][:,1])
    if np.any(lo>hi):raise RetargetError("original geometry should share X=0")
    out={"side":res,"both_geometric_feasible_count":int(both.sum()),"both_geometric_fail_count":int((~both).sum()),
        "both_geometric_failure_runs":[[int(r[0]),int(r[-1])] for r in blocks(~both)],
        "shared_X_interval_min_width_m":float(np.min(hi-lo)),
        "shared_X_lower_range_m":span(lo),"shared_X_upper_range_m":span(hi),
        "sampled_fixed_Y_radius_necessary_check_only":True,"supports":{}}
    for phase in ("right","left","double"):
        ids=np.flatnonzero([s==phase for s in supports])
        if len(ids):
            # Directional envelope in the active stance direction.
            reach=(-lo[ids] if phase=="right" else hi[ids] if phase=="left" else hi[ids]-lo[ids])
            out["supports"][phase]={"samples":len(ids),"both_geometric_feasible":int(both[ids].sum()),
                "stance_direction_X_capacity_m":span(reach),
                "fixed_proposed_X_range_m":span(root[ids,0])}
    for k in (162,288): # exact prescribed peaks t=1.35,2.4
        out.setdefault("peak_ticks",{})[str(k)]={"proposed_X_m":float(root[k,0]),
            "shared_allowable_X_m":[float(lo[k]),float(hi[k])],"both_geometric_feasible":bool(both[k])}
    return out,bounds


def fit_all(d,root,goals):
    # Same exact solver. Unreachable/no-ROM samples are retained as None,
    # never passed to LBS or spliced to fabricate a complete motion.
    bind,tn,tf,rom,mid=d["bind"],d["tn"],d["tf"],d["rom"],d["mid"];I=np.eye(3)
    result={};info={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
        H=h-mid;cache={};seq=[];badreach=[];badrom=[];badzero=[]
        for i,p in enumerate(root):
            hip=p+H;key=(hip.tobytes(),goals[s][i].tobytes())
            if key not in cache:cache[key]=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],I,hip,goals[s][i],I,(I,I,I),rom)
            cs,n=cache[key];fixed=[c for c in cs if abs(c.twist_rad)<1e-14]
            if n==0:badreach.append(i)
            elif not cs:badrom.append(i)
            elif n!=1 or len(fixed)!=1:badzero.append(i)
            seq.append(fixed[0] if n==1 and len(fixed)==1 else None)
        result[s]=seq
        info[s]={"rated_fixed_zero_count":sum(v is not None for v in seq),
            "reach_rejected_ticks":badreach,"ROM_all_twist_rejected_ticks":badrom,"fixed_zero_branch_rejected_ticks":badzero}
    return result,info


def weighted_blocks(d,new,raw,root,goal,site,co,sup,seq,valid):
    # Full weighted skin for each genuinely both-rated tick only. Never
    # bridge a derivative through a missing pose. Stance goals remain
    # original material anchors even for a fragment of a support period.
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    p=d["neutral"][tri].astype(float);area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(d["neutral"]),dtype=float);np.add.at(w,tri.reshape(-1),np.repeat(area/3,3));w/=w.sum()
    g={s:PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s]) for s in SIDES}
    out=[];single_margin={s:[] for s in SIDES}
    for ix in blocks(valid):
        sub={s:[seq[s][k] for k in ix] for s in SIDES};r=root[ix];G={s:goal[s][ix] for s in SIDES}
        center,feet,bone,ankle,flo=geometry_summary(d,new,sub,r,G,g,w)
        row={"ticks":[int(ix[0]),int(ix[-1])],"samples":len(ix),"all_bone_error_m":bone,
            "ankle_error_m":ankle,"whole_skin_floor_min_m":float(min(flo)),"sides":{}}
        for s in SIDES:
            foot=feet[s];ref=d["refs"][s];length=d["lengths"][s];tol=FLOOR_TOL_L*length
            fl=foot[:,:,1].min(1)-FLOOR;p=foot[:,ref[1]]
            m={"whole_foot_floor_m":span(fl),"whole_foot_nonpenetration":bool(fl.min()>=-tol),
                "actual_foot_corridor_m":float(corridor_distance(foot).max()),"stance_fragments":[]}
            data=dict(tn=d["tn"],bind=d["bind"],root=r-d["delta"],
                      pelvis=np.repeat(np.eye(3)[None],len(r),axis=0),lengths=d["lengths"])
            ankle_trace=[]
            for i in range(len(ix)):
                wp,wr,cor=_partial_pose_frame(data,new,sub,i,i);ankle_trace.append(wp[d["tn"][s+"_foot"]])
            q=np.array(ankle_trace)
            if len(ix)>=4:
                goaljerk=_derivative(G[s],3);actualjerk=_derivative(q,3)
                static=np.array_equal(G[s],np.broadcast_to(G[s][0],G[s].shape))
                ratio=None if static else actualjerk/goaljerk
                m.update(ankle_goal_jerk_m_s3=goaljerk,actual_ankle_jerk_m_s3=actualjerk,ankle_jerk_ratio=ratio,
                    jerk_gate=bool(actualjerk<=8.*IK_RESIDUAL/DT**3 if static else ratio<=1.15),
                    local_angular_dynamics={j:_local_rotation_dynamics([getattr(c,j+"_rotation") for c in sub[s]],DT)
                                            for j in ("hip","knee","foot")})
            else:m["derivatives_not_rated_on_short_fragment"]=True
            for station in sorted(set(co[s][k] for k in ix if co[s][k] is not None)):
                jj=np.flatnonzero([co[s][k]==station for k in ix])
                if not np.array_equal(jj,np.arange(jj[0],jj[-1]+1)):
                    raise RetargetError("fragment of fixed material station not contiguous")
                tgt=site[s][ix[jj[0]]].copy();tgt[1]=FLOOR;anchor=tgt+ref[3]
                error=float(np.linalg.norm(p[jj]-anchor,axis=2).max())
                slip=_derivative(p[jj,:][:,:,[0,2]],1) if len(jj)>1 else None
                gap=float(np.max(np.abs(foot[jj,ref[0],1]-FLOOR)));floorerr=float(np.max(np.abs(fl[jj])))
                area=[];cop=[]
                for i in jj:
                    a,c,z=finite_contact_geometry(g[s],foot[i],tol);area.append(float(np.sum(a)));cop.append(c)
                m["stance_fragments"].append({"station_m":station,"ticks":[int(ix[jj[0]]),int(ix[jj[-1]])],
                    "fixed_anchor_error_m":error,"slip_m_s":slip,"fixed_lowest_gap_m":gap,"min_floor_error_m":floorerr,
                    "old_gates":{"anchor":error/length<=ANCHOR_RESIDUAL_L,"slip":None if slip is None else slip/length<=SLIP_L_S,
                        "point_floor":gap<tol,"stance_floor":floorerr<tol},
                    "floor_band_geometric_area_upper_m2":span(area),"exact_coplanar_contact_area_m2":span(cop)})
            row["sides"][s]=m
        for i,k in enumerate(ix):
            support=sup[k]
            if support in SIDES:
                points=feet[support][i,d["refs"][support][1]][:,[0,2]]
                dist,n,inside=hull_distance(points,center[i,[0,2]])
                single_margin[support].append((float(direction_bounds(points,center[i,[0,2]])[0]),dist,bool(inside)))
        out.append(row)
    return out,{s:{"sample_count":len(q),"ML_projected_margin_m":span([x[0] for x in q]),
        "hull_unsigned_distance_m":span([x[1] for x in q]),"outside_hull_count":sum(not x[2] for x in q)}
        if q else {"sample_count":0,"not_rated":True} for s,q in single_margin.items()}


def stationary_invariance(d,new,base,root,seq,valid):
    # Exact source-root coordinates and deterministic existing fit on
    # all original static ticks. Verify old initial/middle/end rest
    # slices, unique full pose including corrective weights, and full
    # actual endpoint mesh equality within each original hold.
    holds=((0,30),(210,240),(336,480));ans=[]
    for a,b in holds:
        if not valid[a:b+1].all():
            ans.append({"ticks":[a,b],"verified":False});continue
        data=dict(tn=d["tn"],bind=d["bind"],root=root-d["delta"],pelvis=np.repeat(np.eye(3)[None],len(root),axis=0),
                  lengths=d["lengths"])
        p,r,c=_partial_pose_frame(data,new,seq,a,a)
        same=True
        for i in range(a,b+1):
            q,v,z=_partial_pose_frame(data,new,seq,i,i)
            same&=bool(np.array_equal(p,q) and np.array_equal(r,v) and c==z)
        sk=lambda P,R,C:linear_blend_skin(apply_morphs(new,{},C),new["joint_bind"],new["skin_index"],new["skin_weight"],
                                      P.astype(np.float32),R.astype(np.float32))
        ans.append({"ticks":[a,b],"root_exact_previous_hold":bool(np.array_equal(root[a:b+1],base[a:b+1])),
            "all_actual_joint_pose_and_corrective_inputs_identical":same,
            "full_skin_initial_terminal_exact":bool(np.array_equal(sk(p,r,c),sk(q,v,z)))})
    return ans


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    base,goals,sites,co,sup=assemble(d)
    root=base.copy();root[:,0]=lateral_path(np.arange(481,dtype=float)/RATE)
    if not np.array_equal(root[:,1:],base[:,1:]):raise RetargetError("old Y/Z path changed")
    necessary,_=reach_check(d,base,root,goals,sup)
    lay=validate_target_layout(new["rig"]);rom=new["rig"]["rom"]
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected toe ROM")
    decode_semantic_angles("hips",np.eye(3),rom)
    other_bad=[k for k in rom if k not in {"hips",*(s+"_"+j for s in SIDES for j in ("leg","knee","foot"))}
        and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    seq,info=fit_all(d,root,goals)
    valid=np.array([seq["left"][i] is not None and seq["right"][i] is not None for i in range(len(root))])
    out={"accepted":False,"authored_only_no_capture_motion":True,"sole_goal_YZ_clock_labels_unchanged":True,
        "only_root_X_modified":True,"root_X_range_m":span(root[:,0]),"candidate_amp_m_ours":AMP,
        "candidate_root_speed_accel_jerk":[_derivative(root,n) for n in (1,2,3)],
        "lateral_in_isolation_speed_accel_jerk":[_derivative(root[:,[0]],n) for n in (1,2,3)],
        "lateral_C2_zero_jets_at_declared_holds":True,
        "old_clock_no_anticipatory_closing_weight_shift_before_liftoff":True,
        "actual_neutral_ankle_center_separation_X_m":float(goals["left"][0,0]-goals["right"][0,0]),
        "actual_material_site_separation_X_m":float(sites["left"][0,0]-sites["right"][0,0]),
        "actual_hip_width_X_m":float(d["bind"][d["tn"]["left_leg"],0]-d["bind"][d["tn"]["right_leg"],0]),
        "exact_fixed_Y_lateral_reach_diagnostics":necessary,"actual_solver":info,
        "both_rated_fixed_zero_count":int(valid.sum()),"both_rated_fixed_zero_failure_runs":[[int(r[0]),int(r[-1])] for r in blocks(~valid)],
        "other_neutral_rated_ROM_rejections":other_bad,"actual_weighted_samples_only_both_rated":int(valid.sum()),
        "no_invalid_pose_or_interpolated_trajectory":True}
    out["stationary_holds"]=stationary_invariance(d,new,base,root,seq,valid)
    fragment,proxy=weighted_blocks(d,new,raw,root,goals,sites,co,sup,seq,valid)
    out["actual_weighted_fragments"]=fragment
    out["partial_surface_proxy_single_support_over_valid_fragments_only_not_mass_CoM"]=proxy
    out["complete_481_kinematics_eligible"]=bool(valid.all() and not other_bad)
    out["full_481_floor_slip_jerk_eligible"]=bool(valid.all())
    out["true_finite_contact_and_dynamic_support_accepted"]=False
    out["natural_gait_accepted"]=False
    return out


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
