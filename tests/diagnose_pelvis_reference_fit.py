"""One bilateral pelvis morphology/reference registration feasibility study.

Use official paired hip-width identity only, then a single fixed pelvis-local
registration between source modeled hip midpoint and target native root.
Keep source *anatomical reference trajectory*, clock/orientation, material
station IDs/world coordinates, chain lengths, and prior ROM/floor/slip/jerk
bands. This is a bounded research candidate, not clinical pelvis geometry,
a per-frame root fit, or physical COM/contact acceptance.
"""
from __future__ import annotations
from dataclasses import replace
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference,evaluate_native_fk
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,SOURCE_WEIGHTS,_source_frames,_partial_pose_frame)
from lib.hold_gnm_transfer_diagnostic import _frames,_yaw_matrix
from lib.hold_source_analysis import UP as SOURCE_UP
from lib.hold_support_transfer_diagnostic import (
    FIRST,LAST,LEFT_LAST,RIGHT_FIRST,SIDES,_source_and_maps,_targets,_fit_lists,_measure_block,
    _runs,provisional_foot_vectors)
from lib.hold_support_roll_diagnostic import (
    diagnose_support_roll,_vectors_for,_small_so3,one_minimum_transfer,constrained_gap_minimum_jerk,
    _pelvis_rejections,_subtick)
from lib.constrained_retarget_prototype import choose_continuous
from lib.retarget_math_prototype import RetargetError,_limits
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin
from diagnose_shank_phase_cause import exact_source_sagittal_candidates,shank_angle

MAX_SHARED_COEFFICIENT=.05  # ours, predeclared narrow anatomy study; not GNM clinical bound


def fit_pair_coefficient(source_pair,target_pair,response_pair):
    """Unique least-squares shared coefficient in measured separation space.

    Source/target 2x3 offsets in corresponding fixed pelvis local frames.
    Only the separation, not the absolute origin, determines shape.
    """
    S,T,D=[np.asarray(x,dtype=np.float64) for x in (source_pair,target_pair,response_pair)]
    if any(x.shape!=(2,3) or not np.isfinite(x).all() for x in (S,T,D)):
        raise RetargetError("invalid paired pelvis offsets")
    s=S[0]-S[1];t=T[0]-T[1];d=D[0]-D[1]
    if d@d<1e-12:raise RetargetError("zero official paired hip separation response")
    c=float((s-t)@d/(d@d))
    if abs(c)>MAX_SHARED_COEFFICIENT:raise RetargetError("pair coefficient exceeds predeclared narrow study")
    return c


def register_reference(source_root,pelvis,source_pair,target_pair):
    """One pelvis-local rigid origin registration; no framewise optimizer.

    Source modeled bilateral hip midpoint trajectory remains exactly the
    target homologous midpoint. Native GNM root coordinates need not be the
    original BVH root coordinates when the modeled origins differ.
    """
    S,T=np.asarray(source_pair,dtype=np.float64),np.asarray(target_pair,dtype=np.float64)
    r=np.asarray(source_root,dtype=np.float64);R=np.asarray(pelvis,dtype=np.float64)
    if S.shape!=(2,3) or T.shape!=(2,3) or r.ndim!=2 or r.shape[1]!=3 or R.shape!=(len(r),3,3):
        raise RetargetError("invalid reference registration layouts")
    if not all(np.isfinite(x).all() for x in (S,T,r,R)) or np.max(np.abs(
        R.swapaxes(1,2)@R-np.eye(3)))>2e-6 or np.max(np.abs(np.linalg.det(R)-1))>2e-6:
        raise RetargetError("invalid reference registration values")
    o=S.mean(axis=0)-T.mean(axis=0)
    result=r+np.einsum("nij,j->ni",R,o)
    return result,o


def span(x):return [float(np.min(x)),float(np.max(x))]
def xyzspan(v):
    v=np.asarray(v,dtype=np.float64)
    return np.stack([v.min(axis=0),v.max(axis=0)],axis=-1).tolist()
def peaks(v,dt):
    return [float(np.linalg.norm(np.diff(v,n=k,axis=0),axis=1).max()/dt**k) for k in (1,2,3)]


def hinge_distance_bounds(upper,lower,axis,limits):
    """Exact squared-distance extrema within the same rated knee hinge ROM."""
    u,v,n=map(lambda x:np.asarray(x,dtype=np.float64),(upper,lower,axis))
    n=n/np.linalg.norm(n)
    par=n*(n@v);p=v-par
    base=u@u+v@v+2*(u@par);a=2*(u@p);b=2*(u@np.cross(n,v))
    lo,hi=np.deg2rad(limits)
    ph=math.atan2(b,a)
    ts=[float(lo),float(hi)]
    ts.extend(ph+k*math.pi for k in range(-3,4) if lo<=ph+k*math.pi<=hi)
    vals=[math.sqrt(max(0.,base+a*math.cos(th)+b*math.sin(th))) for th in ts]
    return min(vals),max(vals)


def reach_margins(data,asset,targets,ticks,diag):
    out={}
    for s in SIDES:
        tn=data["tn"];B=data["bind"];h,k,f=[tn[s+"_"+n] for n in ("leg","knee","foot")]
        u,v=B[k]-B[h],B[f]-B[k]
        a,b=hinge_distance_bounds(u,v,data["tf"][s+"_knee"][:,0],_limits(asset["rig"]["rom"],s+"_knee")[0])
        total=float(np.linalg.norm(u)+np.linalg.norm(v))
        H=data["root"][ticks]+data["pelvis"][ticks]@(B[h]-B[tn["hips"]])
        dist=np.linalg.norm(targets[s][0]-H,axis=1)
        notfit=np.isin(ticks,diag[s]["reach_rejected_frames"])
        out[s]={"rated_hinge_distance_range_m":[a,b],"unrestricted_chain_distance_upper_m":total,
            "reach_rejected_samples":int(notfit.sum()),
            "distance_minus_rated_hinge_max_all_range_m":span(dist-b)}
        if notfit.any():
            q=dist[notfit]
            out[s].update(rejected_distance_range_m=span(q),
                rejected_distance_minus_hinge_max_range_m=span(q-b),
                rejected_distance_minus_unrestricted_chain_max_range_m=span(q-total),
                rejected_beyond_hinge_max=int(np.sum(q>b)),
                rejected_beyond_unrestricted_chain_max=int(np.sum(q>total)),
                rejected_below_hinge_min=int(np.sum(q<a)))
    return out


def source_rest_offsets(clip,data):
    sn=data["names"];raw=np.zeros((1,clip.channel_count))
    rc=len(clip.joints[0].channels);raw[0,:rc]=clip.values[0,:rc]
    p,r=evaluate_native_fk(replace(clip,values=raw))
    frame=_frames(p[0],sn,True,SOURCE_UP)["hips"]
    C=data["tf"]["hips"]@frame.T
    return np.stack([C@(p[0,sn[s.capitalize()+"UpLeg"]]-p[0,sn["Hips"]])*data["scale"]
                     for s in SIDES])


def matched_asset(asset,model,source_pair):
    Z=np.zeros(model.identity_dim,np.float32);expr=np.zeros(model.expression_dim,np.float32)
    n=list(map(str,model.identity_names));qi=[n.index(s) for s in ("skel_left_leg","skel_right_leg")]
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    hid=[tn["left_leg"],tn["right_leg"]];root=tn["hips"]
    base=model.joint_positions_bind_pose(Z).astype(np.float64)
    if (not np.array_equal(base,asset["joint_bind"].astype(np.float64)) or
        not np.array_equal(np.asarray(model.triangles).reshape(-1),asset["indices"])):
        raise RetargetError("runtime not exact official neutral bind/topology")
    T=base[hid]-base[root]
    d=np.sum(model.joint_identity_basis[qi].astype(np.float64),axis=0)
    D=d[hid]-d[root]
    c=fit_pair_coefficient(source_pair,T,D)
    ident=Z.copy();ident[qi]=c
    new=model.joint_positions_bind_pose(ident).astype(np.float32)
    pred=base+float(ident[qi[0]])*d
    jerr=float(np.max(np.abs(new.astype(np.float64)-pred)))
    if jerr>3e-7:raise RetargetError("official paired joint identity linear oracle mismatch")
    parents=asset["joint_parent"]
    edge_err=[]
    for i,j in enumerate(parents):
        if j<0 or i in hid:continue
        edge_err.append(float(np.linalg.norm((new[i].astype(float)-new[j].astype(float))-(base[i]-base[j]))))
    if max(edge_err)>3e-7:raise RetargetError("paired identity changed an unrelated bone vector")
    raw0=np.asarray(model(identity=Z,expression=expr),dtype=np.float32)
    raw1=np.asarray(model(identity=ident,expression=expr),dtype=np.float32)
    if raw0.shape!=asset["positions"].shape or raw1.shape!=raw0.shape or not np.isfinite(raw1).all():
        raise RetargetError("bad official identity shape")
    # Preserve existing neutral authored warp residual and each existing
    # material morph/corrective. The shape change is ONLY the official
    # paired identity residual, with matching official bind joint positions.
    newpos=(asset["positions"].astype(np.float64)+raw1.astype(np.float64)-raw0.astype(np.float64)).astype(np.float32)
    newasset=dict(asset,positions=newpos,joint_bind=new)
    target_pair=new[hid].astype(np.float64)-new[root].astype(np.float64)
    return newasset,raw0,raw1,T,target_pair,{"paired_official_names":[n[i] for i in qi],
        "single_coefficient":float(ident[qi[0]]),"official_linear_joint_oracle_max_m":jerr,
        "non_hip_link_bone_vector_max_error_m":max(edge_err),
        "old_target_hip_width_m":float(np.linalg.norm(T[0]-T[1])),
        "source_hip_width_m":float(np.linalg.norm(source_pair[0]-source_pair[1])),
        "new_official_hip_width_m":float(np.linalg.norm(target_pair[0]-target_pair[1])),
        "new_separation_residual_m":float(np.linalg.norm((target_pair[0]-target_pair[1])-
            (source_pair[0]-source_pair[1]))),
        "official_native_root_bind_change_xyz_m":(new[root].astype(float)-base[root]).tolist(),
        "official_raw_vertex_delta_max_m":float(np.linalg.norm(raw1.astype(float)-raw0.astype(float),axis=1).max()),
        "runtime_neutral_warp_residual_component_change_max_m":float(np.max(np.abs((newpos.astype(float)-raw1.astype(float))-
             (asset["positions"].astype(float)-raw0.astype(float))))),
        "other_morph_corrective_weights_arrays_same_objects":all(newasset[k] is asset[k] for k in ("morphs","correctives","skin_index","skin_weight"))}


def diagnose(clip,asset,model):
    prior=diagnose_support_roll(clip,asset)
    if not prior["conditional_discrete_and_one_subtick_numeric_pass"]:
        return {"accepted":False,"old_baseline_gate":False,"previous":prior}
    _,tn,local,meta,votes=_source_and_maps(clip,asset)
    data=_source_frames(clip,asset,"right");ticks=np.arange(FIRST,LAST+1);dt=clip.frame_time_s
    bind=data["bind"];sn=data["names"];source=data["source_world"]
    S=source_rest_offsets(clip,data)
    # Verify same offsets in actual original moving source coordinates.
    srcH=np.stack([source[ticks,sn[s.capitalize()+"UpLeg"]] for s in SIDES],axis=1)
    actual_local=np.einsum("tji,tsj->tsi",data["pelvis"][ticks],srcH-data["root"][ticks,None])
    source_pair_err=float(np.max(np.abs(actual_local-S)))
    if source_pair_err>1e-8:raise RetargetError("source pelvis/hip offsets not a fixed rest registration")
    newasset,raw0,raw1,T,Tnew,shape=matched_asset(asset,model,S)
    Bnew=newasset["joint_bind"].astype(float)
    newroot,offset=register_reference(data["root"],data["pelvis"],S,Tnew)
    dnew=dict(data,root=newroot,bind=Bnew,tf=_frames(Bnew,tn,False,np.array([0.,1.,0.])))
    paired_old=np.stack([data["root"][ticks]+data["pelvis"][ticks]@T[i] for i in range(2)],axis=1)
    paired_new=np.stack([newroot[ticks]+data["pelvis"][ticks]@Tnew[i] for i in range(2)],axis=1)
    midpoint_err=float(np.linalg.norm(paired_new.mean(axis=1)-srcH.mean(axis=1),axis=1).max())
    perhip=lambda P:np.linalg.norm(P-srcH,axis=2).max(axis=0).tolist()
    # Original source scale/time/clock/angles retained, do not re-estimate
    # morphology scale from the slightly different float32 bind.
    newlengths={}
    for s in SIDES:
        h,k,f=[tn[s+"_"+q] for q in ("leg","knee","foot")]
        newlengths[s]=float(np.linalg.norm(Bnew[h]-Bnew[k])+np.linalg.norm(Bnew[k]-Bnew[f]))
        if abs(newlengths[s]-data["lengths"][s])>3e-7:raise RetargetError("leg length changed")
    # Keep exact previous normalized scales for threshold, not new slightly
    # rounded joint-length tolerance. Actual changed lengths checked above.
    oldmasks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    targets,spec,_=_targets(data,asset,local,oldmasks,ticks)
    vec,args=_vectors_for(data,asset,local,spec,ticks);ar,L,R=args["right"]
    ids,old,st,_,_=spec["right"]
    j,new,alpha,Q,_=one_minimum_transfer(vec["right"],old,RIGHT_FIRST-FIRST,FLOOR_TOL_L*data["lengths"]["right"],
        lambda a,b,u:provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u)))
    if tuple(ticks[j-1:j+1])!=(2946,2947):raise RetargetError("old transfer changed")
    new_st=st+(Q[new]-Q[old]);new_st[1]=FLOOR
    targets["right"][0][j:]=new_st-vec["right"][j:,new]
    g0=LEFT_LAST+1-FIRST;g1=RIGHT_FIRST-1-FIRST
    def unknown(s,t,v):
        return constrained_gap_minimum_jerk(t,g0,g1,FLOOR-v[g0:g1+1,:,1].min(axis=1))[0]
    for s in SIDES:targets[s]=(unknown(s,targets[s][0],vec[s]),targets[s][1])
    oldcs,_=_fit_lists(data,asset,targets,ticks)
    if any(not q for s in SIDES for q in oldcs[s]) or _pelvis_rejections(data,asset,ticks):
        raise RetargetError("old measured baseline no longer valid")
    oldseq={s:choose_continuous(oldcs[s],dt) for s in SIDES}
    # Fixed old material indices and foot orientations; use actual official
    # changed rest surface and matched joints to re-evaluate offset vectors.
    nv,na=_vectors_for(dnew,newasset,local,spec,ticks)
    candidate={s:(targets[s][0].copy(),targets[s][1]) for s in SIDES}
    li,lp,la,_,_=spec["left"]
    candidate["left"][0][:g0]=la-nv["left"][:g0,lp]
    candidate["right"][0][RIGHT_FIRST-FIRST:j]=st-nv["right"][RIGHT_FIRST-FIRST:j,old]
    candidate["right"][0][j:]=new_st-nv["right"][j:,new]
    for s in SIDES:candidate[s]=(unknown(s,candidate[s][0],nv[s]),candidate[s][1])
    cs,di=_fit_lists(dnew,newasset,candidate,ticks)
    ok=np.array([bool(cs["left"][k] and cs["right"][k]) for k in range(len(ticks))])
    # Pelvis source rotation exact; original root translation reference
    # changes but orientation, total source clock and existing ROM do not.
    bad=_pelvis_rejections(dnew,newasset,ticks)
    if bad:raise RetargetError("pelvis source ROM changed")
    blocks=_runs(ok,FIRST)
    oo=dict(spec,right=(ids,old,st,RIGHT_FIRST,int(ticks[j-1])))
    nn=dict(spec,right=(ids,new,new_st,int(ticks[j]),LAST))
    out={"accepted":False,"old_actual_36_weighted_gate":True,"source_sha256":clip.sha256,
        "fixed_source_scale_clock_orientation":True,"source_contact_unknown_unchanged":True,
        "immutable_old_material_stations_and_ids":True,
        "source_rest_hip_pair_local_m":S.tolist(),"old_native_hip_pair_local_m":T.tolist(),
        "new_official_hip_pair_local_m":Tnew.tolist(),"source_rest_offsets_frame_max_residual_m":source_pair_err,
        "paired_official_shape":shape,"pelvis_local_reference_translation_m":offset.tolist(),
        "native_root_trajectory_diff_norm_max_m":float(np.linalg.norm(newroot[ticks]-data["root"][ticks],axis=1).max()),
        "native_root_trajectory_diff_xyz_ranges_m":xyzspan(newroot[ticks]-data["root"][ticks]),
        "native_root_trajectory_old_fd_velocity_acceleration_jerk":peaks(data["root"][ticks],dt),
        "native_root_trajectory_registered_fd_velocity_acceleration_jerk":peaks(newroot[ticks],dt),
        "physical_modeled_bilateral_hip_midpoint_path_error_m":midpoint_err,
        "source_modeled_midpoint_path_fd_velocity_acceleration_jerk":peaks(srcH.mean(axis=1),dt),
        "candidate_modeled_midpoint_path_fd_velocity_acceleration_jerk":peaks(paired_new.mean(axis=1),dt),
        "old_hip_world_max_deviation_by_side_m":perhip(paired_old),
        "new_hip_world_max_deviation_by_side_m":perhip(paired_new),
        "left_right_internal_total_leg_length_diff_m":{s:newlengths[s]-data["lengths"][s] for s in SIDES},
        "candidate_joint_feasibility":di,"candidate_reach_margins":reach_margins(dnew,newasset,candidate,ticks,di),"bilateral_valid_blocks_not_stitched":[list(b) for b in blocks],
        "all_36_joint_valid":bool(ok.all()),"old_support_phase_weighted_blocks":[_measure_block(
             dnew,newasset,local,oo,b,oldmasks,cs,dt) for b in blocks],
        "new_support_phase_weighted_blocks":[_measure_block(dnew,newasset,local,nn,b,oldmasks,cs,dt) for b in blocks],
        "actual_foot_goal_change_max_by_side_m":{s:float(np.linalg.norm(candidate[s][0]-targets[s][0],axis=1).max()) for s in SIDES},
        "foot_material_relative_geometry_change_max_by_side_m":{s:float(np.linalg.norm(nv[s]-vec[s],axis=2).max()) for s in SIDES}}
    ar2,L2,R2=na["right"];q=provisional_foot_vectors(*ar2,_small_so3(L2[j-1],L2[j],alpha),_small_so3(R2[j-1],R2[j],alpha))
    out["source_station_exchange_ankle_gap_m"]=float(np.linalg.norm((st-q[old])-(new_st-q[new])))
    if ok.all():
        out["old_fraction_actual_subtick"]=_subtick(dnew,newasset,local,candidate,oo,nn,ticks,j,alpha,q,nv,na,cs,oldmasks,dt)
    # Exact source sagittal phase witness using same root/registered
    # morphology and old actual goals; no second optimized gait solver.
    heading=_yaw_matrix(data["yaw"])@np.array([0.,0.,1.])
    phase_exact={}
    for s,a,b in (("left",FIRST,LEFT_LAST),("right",RIGHT_FIRST,LAST)):
        h,k,f=[tn[s+"_"+n] for n in ("leg","knee","foot")];rows=[]
        for i in range(a,b+1):
            idx=i-FIRST;H=newroot[i]+data["pelvis"][i]@(Bnew[h]-Bnew[tn["hips"]])
            ss=source[i,sn[s.capitalize()+"Leg"]]-source[i,sn[s.capitalize()+"Foot"]]
            target=shank_angle(ss,heading)
            prefs=[data["prefs"][s+"_"+name][i] for name in ("leg","knee","foot")]
            try:
                cands,rr,nh=exact_source_sagittal_candidates(s,Bnew[k]-Bnew[h],Bnew[f]-Bnew[k],dnew["tf"][s+"_knee"][:,0],
                    data["pelvis"][i],H,candidate[s][0][idx],candidate[s][1][idx],prefs,asset["rig"]["rom"],heading,target)
                rows.append((bool(cands),len(rr),len(cands)))
            except RetargetError:rows.append((False,0,0))
        phase_exact[s]={"frames":[a,b],"exact_source_shank_angle_feasible_frames":sum(x[0] for x in rows),
            "exact_analytic_roots":sum(x[1] for x in rows),"exact_Rated_ROM_roots":sum(x[2] for x in rows)}
    out["registered_exact_source_sagittal_diagnostic"]=phase_exact
    # Only evaluate actual whole-skin centroid trajectory for complete
    # bilateral solve. This is explicitly area-weighted geometry, not mass,
    # dynamics, COP, or clinical COM. Same old neutral surface area weights.
    if not ok.all():
        out["whole_skin_proxy_evaluated"]=False
        return out
    newseq={s:choose_continuous(cs[s],dt) for s in SIDES}
    # Source identity changes only the rest positions, not topology.
    tri=asset["indices"].reshape(-1,3)
    tri=tri[np.all(asset["masks"]["skin"][tri],axis=1)]
    neutral=apply_morphs(asset,{})
    p=neutral[tri].astype(np.float64);area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(neutral),dtype=np.float64);np.add.at(w,tri.reshape(-1),np.repeat(area/3.,3));w/=w.sum()
    # Compare source projection and actual old/new shank in exact same stage.
    def eval_poses(D,A,SQ):
        center=[];sh={s:[] for s in SIDES};anch=[]
        for idx,i in enumerate(ticks):
            i=int(i);wp,wr,cor=_partial_pose_frame(D,A,SQ,idx,i)
            for s in SIDES:
                f,t=[tn[s+"_"+n] for n in ("foot","toe_base")]
                wr[t]=wr[f]@local[s][i]
                k=tn[s+"_knee"];sh[s].append(math.degrees(shank_angle(wp[k]-wp[f],heading)))
            skin=linear_blend_skin(apply_morphs(A,{},cor),A["joint_bind"],A["skin_index"],A["skin_weight"],
                  wp.astype(np.float32),wr.astype(np.float32)).astype(np.float64)
            if not np.isfinite(skin).all():raise RetargetError("whole-skin geometry nonfinite")
            c=w@skin;center.append(c)
            if i<=LEFT_LAST:station=la
            elif i>=RIGHT_FIRST:station=st if i<int(ticks[j]) else new_st
            else:continue # unknown, no support claim
            anch.append(float(np.linalg.norm((c-station)[[0,2]])))
        return np.asarray(center),sh,np.asarray(anch)
    oldc,oldsh,olddist=eval_poses(data,asset,oldseq)
    newc,newsh,newdist=eval_poses(dnew,newasset,newseq)
    out["whole_skin_proxy_evaluated"]=True
    out["whole_skin_geometric_center_not_COM"]={
        "max_old_new_xyz_shift_m":xyzspan(newc-oldc),"max_old_new_norm_m":float(np.linalg.norm(newc-oldc,axis=1).max()),
        "old_station_distance_min_max_m":span(olddist),"new_station_distance_min_max_m":span(newdist),
        "distance_to_existing_modeled_point_max_increase_m":float(np.max(newdist-olddist)),
        "old_center_fd_velocity_acceleration_jerk":peaks(oldc,dt),"new_center_fd_velocity_acceleration_jerk":peaks(newc,dt),
        "not_true_mass_or_balance_support_hull":True,"unknown_9_excluded_from_station_distance":True}
    def shsummary(s,a,b):
        sl=slice(a-FIRST,b-FIRST+1)
        srchead=[math.degrees(shank_angle(source[i,sn[s.capitalize()+"Leg"]]-source[i,sn[s.capitalize()+"Foot"]],heading))
                 for i in range(a,b+1)]
        return {"source_deg":span(srchead),"old_deg":span(oldsh[s][sl]),"new_deg":span(newsh[s][sl]),
                "old_source_abs_error_deg":span(np.abs(np.asarray(oldsh[s][sl])-srchead)),
                "new_source_abs_error_deg":span(np.abs(np.asarray(newsh[s][sl])-srchead))}
    out["actual_shank_phase_comparison"]={"left_conditional":shsummary("left",FIRST,LEFT_LAST),
        "right_heel_marker":shsummary("right",2931,2934),"right_toe_marker":shsummary("right",2941,2948)}
    out["physical_COM_or_full_gait_rated"]=False
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file",type=Path);p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
