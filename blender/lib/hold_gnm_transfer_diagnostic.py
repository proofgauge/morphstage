"""Authentic source -> actual target lower-rotation diagnostic, no skin/actor.

Geometry-aligned and explicit production-world knee hinge are two different
diagnostics. Neither changes ROM, source angle, clock, source path or existing
contact gates. Missing/unrated toes prevent retarget acceptance.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
import math

import numpy as np

from .hold_bvh_intake import BvhClip, BvhIntakeError, evaluate_native_fk
from .hold_source_analysis import source_report, _gradient, _unit_horizontal, _runs, _geometric_candidates, UP
from .retarget_math_prototype import (
    RetargetError, decode_semantic_angles, transfer_local_rotation, validate_target_layout,
)

SIDES = ("left", "right")
RATED = ("hips", "left_leg", "left_knee", "left_foot", "right_leg", "right_knee", "right_foot")


def _unit(v):
    v = np.asarray(v, dtype=np.float64)
    norm = np.linalg.norm(v, axis=-1, keepdims=True)
    if not np.isfinite(v).all() or np.any(norm <= 1e-8):
        raise BvhIntakeError("degenerate anatomical segment")
    return v/norm


def _frames(points, lookup, source, up):
    """Explicit geometry-defined neutral frames, not a clinical calibration."""
    left_name,right_name = ("LeftUpLeg","RightUpLeg") if source else ("left_leg","right_leg")
    lateral = points[lookup[left_name]]-points[lookup[right_name]]
    lateral = _unit(lateral - up*(up@lateral))
    forward = np.cross(lateral,up)
    result = {"hips":np.column_stack((lateral,up,forward))}
    for side in SIDES:
        s = side.capitalize()
        chain = ((s+"UpLeg",s+"Leg",s+"Foot",s+"ToeBase") if source else
                 tuple(side+"_"+x for x in ("leg","knee","foot","toe_base")))
        u,k,f,t = [lookup[name] for name in chain]
        for name,a,b in ((side+"_leg",u,k),(side+"_knee",k,f)):
            y = _unit(points[a]-points[b])  # toward proximal end
            x = _unit(lateral-y*(y@lateral))
            z = np.cross(x,y)
            if y@up <= .85 or z@forward <= .85:
                raise BvhIntakeError("rest leg not compatible with declared upright anatomical basis")
            result[name] = np.column_stack((x,y,z))
        z = _unit(points[t]-points[f])
        x = _unit(lateral-z*(z@lateral))
        y = np.cross(z,x)
        if y@up <= .6 or z@forward <= .6:
            raise BvhIntakeError("rest foot forward/up basis incompatible")
        result[side+"_foot"] = np.column_stack((x,y,z))
    return result


def _yaw_matrix(theta):
    c,s = math.cos(theta),math.sin(theta)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])


def split_stage_heading(global_pelvis, start, end):
    """One explicit geometry-derived heading for a candidate straight window.

    Only the remaining local pelvis rotation is checked against hip ROM.
    The global route yaw is not a hip articulation and is not clamped.
    """
    delta = np.asarray(end)-np.asarray(start)
    if delta.shape != (3,) or not np.isfinite(delta).all() or np.hypot(delta[0],delta[2]) <= 1e-8:
        raise RetargetError("no explicit candidate road heading")
    yaw = math.atan2(float(delta[0]),float(delta[2]))
    stage = _yaw_matrix(yaw)
    local = stage.T @ global_pelvis
    if np.max(np.abs(stage@local-global_pelvis)) > 1e-9:
        raise RetargetError("global heading/local pelvis roundtrip mismatch")
    return yaw, local


def _axis_angles_xyz(rotation):
    """Principal Euler angles, diagnostic only. Acceptance uses strict decoder."""
    rx = np.arctan2(rotation[:,2,1],rotation[:,2,2])
    ry = np.arctan2(-rotation[:,2,0],np.hypot(rotation[:,0,0],rotation[:,1,0]))
    rz = np.arctan2(rotation[:,1,0],rotation[:,0,0])
    return np.rad2deg(np.column_stack((rx,ry,rz)))


def _diagnose_joint(name, matrices, rom):
    valid = np.zeros(len(matrices),dtype=bool)
    reasons = Counter()
    for i,rotation in enumerate(matrices):
        try:
            decode_semantic_angles(name,rotation,rom)
            valid[i] = True
        except RetargetError as exc:
            reasons[str(exc).split(": ",1)[-1]] += 1
    xyz = _axis_angles_xyz(matrices)
    return valid, {"pass":int(np.sum(valid)),"rejected":dict(reasons),
                   "local_xyz_degrees_min":xyz.min(axis=0).tolist(),
                   "local_xyz_degrees_max":xyz.max(axis=0).tolist()}


def signed_knee_geometry(proximal, joint, distal, lateral_axis):
    """Signed model-segment angle, independent of Euler order/decomposition."""
    u = _unit(proximal-joint)
    v = _unit(joint-distal)
    axis = _unit(lateral_axis)
    return np.rad2deg(np.arctan2(np.sum(np.cross(u,v)*axis,axis=-1),np.sum(u*v,axis=-1)))


def _ranges(mask, first, dt):
    return [{"frames":[a+first,b+first],"span_s":(b-a)*dt}
            for a,b in sorted(_runs(mask,dt),key=lambda q:(-(q[1]-q[0]),q[0]))[:5]]


def diagnose_transfer(clip: BvhClip, target_rig, target_bind, target_bone_orient):
    """Scalar-only measurements for exact source and authorized target metadata."""
    cal, source = source_report(clip)
    if cal is None or source["best_window_contact_candidates"] is None:
        raise BvhIntakeError("no verified source reference or geometric window")
    repeat = source["best_window_contact_candidates"]["candidate_same_side_repeat"]
    if repeat is None:
        raise BvhIntakeError("no candidate same-side reference repeat")
    layout = validate_target_layout(target_rig)
    target_bind = np.asarray(target_bind,dtype=np.float64)
    target_bone_orient = np.asarray(target_bone_orient,dtype=np.float64)
    tn = {name:i for i,name in enumerate(target_rig["jointNames"])}
    if (target_bind.shape!=(len(tn),3) or target_bone_orient.shape!=(len(tn),3,3)
            or not np.isfinite(target_bind).all() or not np.isfinite(target_bone_orient).all()):
        raise BvhIntakeError("invalid target metadata")
    names = {j.name:i for i,j in enumerate(clip.joints)}
    raw = np.zeros((1,clip.channel_count))
    root_channels = len(clip.joints[0].channels)
    raw[0,:root_channels] = clip.values[0,:root_channels]
    if not np.allclose(clip.values[:,:root_channels],raw[0,:root_channels],atol=1e-9,rtol=0):
        raise BvhIntakeError("source outer root not constant; reference ambiguous")
    rest_p,rest_r = evaluate_native_fk(replace(clip,values=raw))
    p0,r0 = rest_p[0],rest_r[0]
    p,r = evaluate_native_fk(clip)
    sf = _frames(p0,names,True,UP)
    tf = _frames(target_bind,tn,False,np.array([0.,1.,0.]))
    mapping = {"hips":"Hips"}
    parents = {}
    for side in SIDES:
        prev = "hips"
        for target,source_name in (("leg","UpLeg"),("knee","Leg"),("foot","Foot"),("toe_base","ToeBase")):
            j = side+"_"+target
            mapping[j] = side.capitalize()+source_name
            parents[j] = prev
            prev = j
    frames = {}
    for name,rest in sf.items():
        i = names[mapping[name]]
        frames[name] = r[:,i]@r0[i].T@rest
    desired = {}
    hinge = {}
    basis_equivalence = 0.
    canonical = {}
    for name,rest in tf.items():
        if name == "hips":
            continue
        parent = parents[name]
        delta = (sf[parent].T@sf[name]).T@(np.swapaxes(frames[parent],-1,-2)@frames[name])
        canonical[name] = delta
        desired[name] = rest@delta@rest.T
        # The explicit basis conversion through official boneOrient must
        # agree with the direct geometry-frame form within numerical error.
        b = target_bone_orient[tn[name]]
        joint_alignment = b.T@rest
        # Use independent previous single-frame transfer implementation at
        # exact selected episode positions as a matrix/convention oracle.
        for f in repeat["candidate_onsets"]:
            check = transfer_local_rotation(sf[parent],sf[name],frames[parent][f],frames[name][f],b,joint_alignment)
            basis_equivalence = max(basis_equivalence,float(np.max(np.abs(check-desired[name][f]))))
        if name.endswith("_knee"):
            # Deliberate alternative: map pure source anatomical flex to
            # production GNM world-X hinge; not the geometry-frame claim.
            hinge[name] = delta
    if basis_equivalence > 2e-6:
        raise RetargetError("target basis oracle mismatch")
    hips_global = cal.source_to_stage@frames["hips"]@tf["hips"].T
    hips_native = p[:,names["Hips"]]
    stage_native = (hips_native-cal.origin_native)@cal.source_to_stage.T
    a,b,c = repeat["candidate_onsets"]
    root_yaw, hip_local = split_stage_heading(hips_global[a:c+1],stage_native[a],stage_native[c])
    cycle = slice(a,c+1)
    rom = target_rig["rom"]
    strictly_valid = np.ones(c-a+1,dtype=bool)
    hinge_valid = np.ones(c-a+1,dtype=bool)
    cycle_report = {}
    v,diag = _diagnose_joint("hips",hip_local,rom)
    cycle_report["hips"] = diag
    strictly_valid &= v;hinge_valid &= v
    for name,rotations in desired.items():
        v,diag = _diagnose_joint(name,rotations[cycle],rom)
        strictly_valid &= v
        cycle_report[name] = diag
        if name in hinge:
            h_valid,h_diag = _diagnose_joint(name,hinge[name][cycle],rom)
            cycle_report[name+"_semantic_hinge_contrast"] = h_diag
            hinge_valid &= h_valid
        else:
            hinge_valid &= v

    # Investigate zero calibration with source geometry independently.
    # A consistent source negative angle is still a skeletal-model angle,
    # not proof of physical hyperextension versus capture/zero offset.
    knee_report = {}
    quiet = slice(cal.frames[0],cal.frames[1]+1)
    for side in SIDES:
        name = side+"_knee"
        u,k,f = [names[mapping[side+"_"+key]] for key in ("leg","knee","foot")]
        delta = canonical[name]
        xyz = _axis_angles_xyz(delta)
        signed = signed_knee_geometry(p[:,u],p[:,k],p[:,f],frames[side+"_leg"][:,:,0])
        u0 = _unit(p0[u]-p0[k]);v0=_unit(p0[k]-p0[f])
        zero = math.degrees(math.atan2(float(np.linalg.norm(np.cross(u0,v0))),float(u0@v0)))
        target_axis_angle = math.degrees(math.acos(float(np.clip(tf[name][:,0]@np.array([1.,0,0]),-1,1))))
        knee_report[side] = {"source_zero_pose_segment_angle_degrees":zero,
            "source_geometry_vs_canonical_signed_max_error_degrees":float(np.max(np.abs(signed-xyz[:,0]))),
            "source_canonical_off_axis_abs_max_degrees":float(np.max(np.abs(xyz[:,1:]))),
            "source_quiet_flex_range_degrees":[float(xyz[quiet,0].min()),float(xyz[quiet,0].max())],
            "source_quiet_flex_median_degrees":float(np.median(xyz[quiet,0])),
            "source_cycle_flex_range_degrees":[float(xyz[cycle,0].min()),float(xyz[cycle,0].max())],
            "source_full_trial_negative_flex_frames":int(np.sum(xyz[:,0]<0)),
            "target_geometry_axis_vs_production_world_x_degrees":target_axis_angle,
            "no_zero_offset_correction_applied":True}
        toe_i = names[mapping[side+"_toe_base"]]
        parent_i = clip.joints[toe_i].parent
        relative = (r0[parent_i].T@r0[toe_i]).T@(np.swapaxes(r[cycle,parent_i],-1,-2)@r[cycle,toe_i])
        mags = np.rad2deg(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)))
        knee_report[side]["source_toe_rotation_magnitude_p5_p50_max_degrees"] = np.quantile(mags,[.05,.5,1]).tolist()

    # Inspect all previously defined geometric candidate windows (including
    # overlaps), not just the five shown by the source report. No alternative
    # angle threshold or arbitrary yaw. Non-root masks are window-independent.
    dt = clip.frame_time_s
    leg = cal.leg_length_native
    root_v = _gradient(hips_native[:,:2],dt,6)
    speed = np.linalg.norm(root_v,axis=1)
    lateral = _unit_horizontal(p[:,names["LeftUpLeg"]]-p[:,names["RightUpLeg"]])
    forward = _unit_horizontal(np.cross(lateral,UP))
    heading = np.unwrap(np.arctan2(forward[:,1],forward[:,0]))
    alignment = np.divide(np.sum(root_v*forward[:,:2],axis=1),speed,
                          out=np.zeros(len(p)),where=speed>1e-8)
    candidates = _geometric_candidates(hips_native,speed,alignment,heading,dt,leg)
    if len(candidates) != source["geometric_forward_window_count"]:
        raise RetargetError("source window selection disagreement")
    geo_nonroot = np.ones(len(p),dtype=bool)
    hinge_nonroot = np.ones(len(p),dtype=bool)
    knees_ankles_nonroot = np.ones(len(p),dtype=bool)
    for name,rots in desired.items():
        mask,_ = _diagnose_joint(name,rots,rom)
        geo_nonroot &= mask
        if name in hinge:
            alt,_ = _diagnose_joint(name,hinge[name],rom)
            hinge_nonroot &= alt
            knees_ankles_nonroot &= alt
        else:
            hinge_nonroot &= mask
            if name.endswith("_foot"):
                knees_ankles_nonroot &= mask
    window_reports = []
    for w in candidates:
        first,last = w["frames"]
        sl = slice(first,last+1)
        yaw,local = split_stage_heading(hips_global[sl],stage_native[first],stage_native[last])
        rv,_ = _diagnose_joint("hips",local,rom)
        geometry_mask = rv & geo_nonroot[sl]
        hinge_mask = rv & hinge_nonroot[sl]
        knees_ankles = knees_ankles_nonroot[sl]
        window_reports.append({"source_frames":[first,last],"stage_chord_yaw_deg":math.degrees(yaw),
            "geometry_all_rated_frames":int(np.sum(geometry_mask)),
            "semantic_hinge_contrast_all_rated_frames":int(np.sum(hinge_mask)),
            "semantic_hinge_contrast_knee_ankle_frames":int(np.sum(knees_ankles)),
            "geometry_longest_contiguous":_ranges(geometry_mask,first,dt),
            "hinge_contrast_longest_contiguous":_ranges(hinge_mask,first,dt),
            "knee_ankle_longest_contiguous":_ranges(knees_ankles,first,dt)})
    top_geo_ids = {tuple(w["frames"]):i for i,w in enumerate(source["geometric_forward_windows"])}
    top_geo = sorted([w for w in window_reports if tuple(w["source_frames"]) in top_geo_ids],
                     key=lambda w:top_geo_ids[tuple(w["source_frames"])])
    def longest(key):
        choices = [{"source_window":w["source_frames"],"valid_interval":v}
                   for w in window_reports for v in w[key]]
        return max(choices,key=lambda q:q["valid_interval"]["span_s"]) if choices else None
    all_windows = {"windows_scanned":len(window_reports),
        "geometry_full_window_count":sum(w["geometry_all_rated_frames"] == w["source_frames"][1]-w["source_frames"][0]+1 for w in window_reports),
        "hinge_contrast_full_window_count":sum(w["semantic_hinge_contrast_all_rated_frames"] == w["source_frames"][1]-w["source_frames"][0]+1 for w in window_reports),
        "geometry_longest":longest("geometry_longest_contiguous"),
        "hinge_contrast_longest":longest("hinge_contrast_longest_contiguous"),
        "knee_ankle_longest":longest("knee_ankle_longest_contiguous")}

    target_leg = float(np.mean([np.linalg.norm(target_bind[tn[s+"_leg"]]-target_bind[tn[s+"_knee"]])
                +np.linalg.norm(target_bind[tn[s+"_knee"]]-target_bind[tn[s+"_foot"]]) for s in SIDES]))
    scale = cal.morphology_scale(target_leg)
    root = stage_native[cycle]*scale
    root[:,1] += .012  # existing stage floor reference; no time-varying shift
    return {"source_hash":clip.sha256,"cycle_frames":[a,c],"frame_count":c-a+1,
        "cycle_span_s":(c-a)*clip.frame_time_s,
        "stage_heading_yaw_degrees":math.degrees(root_yaw),
        "source_to_target_basis_oracle_error":basis_equivalence,
        "target_native_unit_conversion":"explicit morphology-relative scaling, source units unconfirmed",
        "target_leg_length_m":target_leg,"target_m_per_native_source_unit":scale,
        "proposed_root_height_m_range":[float(root[:,1].min()),float(root[:,1].max())],
        "target_bind_hips_height_m":float(target_bind[tn["hips"],1]),
        "proposed_world_displacement_m":float(np.linalg.norm(root[-1,[0,2]]-root[0,[0,2]])),
        "cycle_local_representation":cycle_report,
        "geometry_cycle_all_rated_frames":int(np.sum(strictly_valid)),
        "semantic_hinge_cycle_all_rated_frames":int(np.sum(hinge_valid)),
        "knee_zero_diagnostic":knee_report,"top_source_window_scan":top_geo,"all_source_window_scan":all_windows,
        "missing_target_toe_rom":list(layout.missing_rom),
        "upper_body_transfer_validated":False,"actual_weighted_skin_contact_evaluated":False,
        "all_transfer_gates_pass":False,"actor_retargeted":False}
