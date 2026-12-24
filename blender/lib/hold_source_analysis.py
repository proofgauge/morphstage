"""Native-coordinate source diagnostics for the licensed HOLD human clip.

Estimated sole bones are not measured force/contact ground truth. Reference
selection and source-calibration are diagnostic only; never loosen GNM
contact/reach gates or emit actor motion here.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from .hold_bvh_intake import BvhClip, BvhIntakeError, HOLD_SHA256, evaluate_native_fk

SOLE_NAMES = ("LeftSoleHeel_Estimated", "LeftSoleToe_Estimated",
              "RightSoleHeel_Estimated", "RightSoleToe_Estimated")
UP = np.array([0., 0., 1.])  # specific official HOLD Z-up documentation


def _runs(mask: np.ndarray, dt: float, minimum_span_s: float = 0.) -> list[tuple[int, int]]:
    """Inclusive source frame endpoints. No morphology or timing changes."""
    edge = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return [(int(a), int(b-1)) for a, b in zip(edge[::2], edge[1::2], strict=True)
            if (b-1-a)*dt >= minimum_span_s]


def _unit_horizontal(v):
    flat = np.asarray(v, dtype=np.float64).copy()
    flat[..., 2] = 0
    norm = np.linalg.norm(flat, axis=-1, keepdims=True)
    if not np.isfinite(flat).all() or np.any(norm < 1e-8):
        raise BvhIntakeError("degenerate horizontal anatomical reference")
    return flat/norm


def _gradient(points, dt, half_window=1):
    if len(points) < 2 or dt <= 0:
        raise BvhIntakeError("insufficient time data")
    index = np.arange(len(points))
    lo = np.maximum(0, index-half_window)
    hi = np.minimum(len(points)-1, index+half_window)
    shape = (len(points),) + (1,)*(points.ndim-1)
    return (points[hi]-points[lo])/((hi-lo)*dt).reshape(shape)


def _summary(values):
    return [float(v) for v in np.quantile(values, [0., .05, .5, .95, 1.])]


@dataclass(frozen=True)
class SourceCalibration:
    frames: tuple[int, int]
    origin_native: np.ndarray  # chosen fixed pelvis XY / estimated floor Z
    source_to_stage: np.ndarray  # proper basis, not unit conversion
    leg_length_native: float
    stationary_floor_native: float

    def morphology_scale(self, target_leg_length_m: float) -> float:
        """Explicit anatomy-relative native→target metres, not source unit proof."""
        if not math.isfinite(target_leg_length_m) or target_leg_length_m <= 0:
            raise BvhIntakeError("invalid target anatomical length")
        return target_leg_length_m / self.leg_length_native


def stationary_reference(hips, left, right, sole_points, sole_x_axes, dt, leg_length):
    """Select first quiet two-sole candidate without moving or fitting motion.

    Source stationarity is a kinematic heuristic, not GRF. Frame-labeled
    evidence is required; no fallback reference invented when absent.
    Thresholds dimensionless relative to source leg length L: all four
    estimated sole speeds <= .04 L/s, pelvis planar <= .05 L/s,
    four heights spread <= .05 L, consecutive span >= .25 seconds.
    The fixed source floor offset is the median of those candidate points;
    official declared Z=0 remains independently assessed.
    """
    arrays = [np.asarray(x, dtype=np.float64) for x in (hips, left, right, sole_points, sole_x_axes)]
    hips, left, right, sole_points, sole_x_axes = arrays
    n = len(hips)
    if (n < 2 or n > 20_000 or not math.isfinite(dt) or dt <= 0
            or not math.isfinite(leg_length) or leg_length <= 0
            or any(a.shape != (n,3) for a in arrays[:3])
            or any(a.shape != (n,4,3) for a in arrays[3:])
            or not all(np.isfinite(a).all() for a in arrays)):
        raise BvhIntakeError("invalid stationary reference arrays")
    root_v = np.linalg.norm(_gradient(hips[:, :2], dt), axis=1)/leg_length
    sole_v = np.linalg.norm(_gradient(sole_points, dt), axis=2)/leg_length
    z = sole_points[:,:,2]
    quiet = ((root_v <= .05) & np.all(sole_v <= .04, axis=1)
             & (np.ptp(z, axis=1) <= .05*leg_length))
    windows = _runs(quiet, dt, .25)
    report = {"quiet_candidate_frames": int(np.sum(quiet)),
              "quiet_windows": len(windows), "first_quiet_window": None}
    if not windows:
        return None, report
    a,b = windows[0]; segment = slice(a,b+1)
    lateral = _unit_horizontal(left-right)
    forward = _unit_horizontal(np.cross(lateral, UP))
    f = _unit_horizontal(np.mean(forward[segment], axis=0))
    l = np.cross(UP, f)
    basis = np.stack((l, UP, f))
    toes = _unit_horizontal(sole_points[segment][:,(1,3)]-sole_points[segment][:,(0,2)])
    sole_dir = _unit_horizontal(sole_x_axes[segment])
    lateral_agreement = float(np.min(lateral[segment]@l))
    toe_agreement = float(np.median(toes@f))
    sole_agreement = float(np.median(sole_dir@f))
    floor = float(np.median(z[segment]))
    report.update(first_quiet_window=[a,b], first_quiet_span_s=(b-a)*dt,
                  quiet_floor_z_native=floor,
                  quiet_floor_z_quantiles_native=_summary(z[segment]),
                  lateral_min_alignment=lateral_agreement,
                  toe_median_alignment=toe_agreement,
                  estimated_sole_x_median_alignment=sole_agreement,
                  basis_determinant=float(np.linalg.det(basis)))
    if (lateral_agreement < .95 or toe_agreement < .8 or sole_agreement < .8
            or abs(float(np.linalg.det(basis))-1.) > 1e-8):
        report["calibration_rejected"] = "stationary anatomical/sole orientation not consistent"
        return None, report
    origin = np.r_[np.mean(hips[segment,:2], axis=0), floor]
    return SourceCalibration((a,b), origin, basis, leg_length, floor), report


def _geometric_candidates(hips, speed, alignment, heading, dt, leg):
    """Whole-window straight travel selection, not a pelvis-yaw-rate gate.

    1.2 s source windows every 0.1 s: mean speed .7–1.9 L/s, 5th
    percentile >=.5; median forward alignment >=.90 and p5 >=.80;
    horizontal chord/arc >=.97, body heading span <=35 degrees.
    Keeps normal within-stride pelvis yaw instead of requiring its
    instantaneous angular velocity to remain tiny across a whole period.
    """
    n = len(hips)
    width, stride = math.ceil(1.2/dt), math.ceil(.1/dt)
    arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(hips[:,:2],axis=0),axis=1))]
    candidates = []
    for lo in range(0,n-width,stride):
        hi = lo+width
        sl = slice(lo,hi+1)
        mean = float(np.mean(speed[sl])/leg)
        p5 = float(np.quantile(speed[sl],.05)/leg)
        forward_median = float(np.median(alignment[sl]))
        forward_p5 = float(np.quantile(alignment[sl],.05))
        span = float(np.rad2deg(np.ptp(heading[sl])))
        distance = float(np.linalg.norm(hips[hi,:2]-hips[lo,:2]))
        chord = distance/(arc[hi]-arc[lo]) if arc[hi]>arc[lo] else 0.
        if (.7 <= mean <= 1.9 and p5 >= .5 and forward_median >= .9
                and forward_p5 >= .8 and chord >= .97 and span <= 35.):
            candidates.append({"frames":[lo,hi],"span_s":(hi-lo)*dt,
                "chord_arc_ratio":chord,"mean_speed_L_s":mean,"p5_speed_L_s":p5,
                "forward_median":forward_median,"forward_p5":forward_p5,
                "heading_span_degrees":span,"displacement_L":distance/leg})
    return candidates


def _geometric_windows(hips, speed, alignment, heading, dt, leg):
    candidates = _geometric_candidates(hips, speed, alignment, heading, dt, leg)
    selected = []
    for w in sorted(candidates,key=lambda q:(-q["chord_arc_ratio"],-q["forward_median"],q["frames"][0])):
        lo, hi = w["frames"]
        if not any(lo <= s["frames"][1] and hi >= s["frames"][0] for s in selected):
            selected.append(w)
            if len(selected) == 5:
                break
    return len(candidates), selected


def _source_window_contacts(soles, speed_L, calibration, hips, heading, dt, window):
    """Heuristic source candidate intervals and sensitivity, never GRF."""
    leg, floor = calibration.leg_length_native, calibration.stationary_floor_native
    lo, hi = window["frames"]
    margin = math.floor(.2/dt)
    diagnostics = []
    moderate = None
    for height, velocity in ((.01,.03),(.02,.06),(.03,.06)):
        mask = (np.abs(soles[:,:,2]-floor)<=height*leg) & (speed_L<=velocity)
        sides = [np.any(mask[:,:2],axis=1),np.any(mask[:,2:],axis=1)]
        runs = [_runs(side,dt,.06) for side in sides]
        if (height,velocity) == (.02,.06):
            moderate = runs
        diag = {"height_limit_L":height,"speed_limit_L_s":velocity,
                "both_frames":int(np.sum((sides[0]&sides[1])[lo:hi+1])),
                "neither_frames":int(np.sum((~sides[0]&~sides[1])[lo:hi+1])),
                "side_candidate_runs":{name:[[a,b] for a,b in intervals if a<=hi+margin and b>=lo-margin]
                       for name,intervals in zip(("left","right"),runs,strict=True)}}
        if (height,velocity) == (.02,.06):
            diag["sole_candidate_drift_L"] = {}
            for i,name in enumerate(SOLE_NAMES):
                out = []
                for a,b in _runs(mask[:,i],dt,.06):
                    if a<=hi+margin and b>=lo-margin:
                        delta = soles[a:b+1,i,:2]-soles[a,i,:2]
                        out.append({"frames":[a,b],"max_horizontal_drift_L":float(np.max(np.linalg.norm(delta,axis=1))/leg)})
                diag["sole_candidate_drift_L"][name] = out
        diagnostics.append(diag)
    # A candidate same-side repeat with an intervening opposite onset, close
    # to the independent geometry-selected window. This is NOT a contact
    # acceptance gate and never forces either foot to be in contact.
    cycles = []
    assert moderate is not None
    for side,(runs,other) in enumerate((moderate,moderate[::-1])):
        for (a,_),(b,_) in zip(runs,runs[1:]):
            if not (.8 <= (b-a)*dt <= 1.6 and a>=lo-margin and b<=hi+margin):
                continue
            inside = [o for o,_ in other if a < o < b]
            if len(inside) != 1:
                continue
            mid = inside[0]
            cycles.append({"side":("left","right")[side],"candidate_onsets":[a,mid,b],
                "span_s":(b-a)*dt,"candidate_steps_per_second":2/((b-a)*dt),
                "displacement_L":float(np.linalg.norm(hips[b,:2]-hips[a,:2])/leg),
                "heading_span_degrees":float(np.rad2deg(np.ptp(heading[a:b+1])))})
    cycles.sort(key=lambda q:(abs(q["candidate_onsets"][0]-lo)+abs(q["candidate_onsets"][-1]-hi),q["candidate_onsets"][0]))
    return {"source_window":window["frames"],"contact_thresholds":diagnostics,
            "candidate_same_side_repeat":cycles[0] if cycles else None}


def source_report(clip: BvhClip) -> tuple[SourceCalibration | None, dict]:
    """Read only authenticated reference frames, return local calibration/scalars."""
    if clip.sha256 != HOLD_SHA256:
        raise BvhIntakeError("source report requires pinned HOLD reference")
    pos, rot = evaluate_native_fk(clip)
    names = {joint.name:i for i,joint in enumerate(clip.joints)}
    n, dt = clip.frame_count, clip.frame_time_s
    hips = pos[:, names["Hips"]]
    left, right = pos[:, names["LeftUpLeg"]], pos[:, names["RightUpLeg"]]
    ids = [names[name] for name in SOLE_NAMES]
    soles = pos[:,ids]
    axes = rot[:,ids][:,:,:,0]
    lengths = []
    for side in ("Left","Right"):
        u,k,f = (names[side+suffix] for suffix in ("UpLeg","Leg","Foot"))
        lengths.append(float(np.mean(np.linalg.norm(pos[:,k]-pos[:,u],axis=1)
                                     + np.linalg.norm(pos[:,f]-pos[:,k],axis=1))))
    leg = sum(lengths)/2.
    calibration, quiet = stationary_reference(hips,left,right,soles,axes,dt,leg)
    root_delta = np.swapaxes(rot[0,0], -1, -2) @ rot[:,0]
    root_angles = np.arccos(np.clip((np.trace(root_delta,axis1=1,axis2=2)-1)/2,-1,1))
    root_v = _gradient(hips[:,:2],dt,6)
    speed = np.linalg.norm(root_v,axis=1)
    lateral = _unit_horizontal(left-right)
    forward = _unit_horizontal(np.cross(lateral,UP))
    heading = np.unwrap(np.arctan2(forward[:,1],forward[:,0]))
    angular = np.abs(_gradient(heading,dt,6))
    alignment = np.divide(np.sum(root_v*forward[:,:2],axis=1),speed,
                          out=np.zeros(n),where=speed>1e-8)
    # A reproducible forward/approximately straight selection diagnostic.
    # Centered +/-6 frame difference affects selection only, not source poses.
    forward_mask = ((speed/leg >= .7) & (speed/leg <= 1.9)
                    & (alignment >= .90) & (angular <= .5))
    episodes = []
    for a,b in _runs(forward_mask,dt,1.2):
        episodes.append({"frames":[a,b],"span_s":(b-a)*dt,
            "displacement_leg_lengths":float(np.linalg.norm(hips[b,:2]-hips[a,:2])/leg),
            "mean_speed_leg_lengths_s":float(np.mean(speed[a:b+1])/leg),
            "heading_span_degrees":float(np.rad2deg(np.ptp(heading[a:b+1])))})
    episodes.sort(key=lambda q:(-q["span_s"],q["frames"][0]))
    window_count, windows = _geometric_windows(hips,speed,alignment,heading,dt,leg)
    sole_speed = np.linalg.norm(_gradient(soles,dt),axis=2)/leg
    best_contacts = (_source_window_contacts(soles,sole_speed,calibration,hips,heading,dt,windows[0])
                     if calibration is not None and windows else None)
    # Two floors, three height and two velocity limits. Contact inference
    # sensitivity, not ground truth; zero floor never silently replaced.
    floors = [("official_z0",0.)]
    if calibration is not None:
        floors.append(("stationary_estimate",calibration.stationary_floor_native))
    sensitivity = []
    for label,floor in floors:
        for h in (.01,.02,.03):
            for v in (.03,.06):
                mask = (np.abs(soles[:,:,2]-floor)<=h*leg) & (sole_speed<=v)
                left_on, right_on = np.any(mask[:,:2],axis=1), np.any(mask[:,2:],axis=1)
                sensitivity.append({"floor":label,"height_limit_L":h,"speed_limit_L_s":v,
                    "left_frames":int(np.sum(left_on)),"right_frames":int(np.sum(right_on)),
                    "both_frames":int(np.sum(left_on & right_on)),
                    "neither_frames":int(np.sum(~left_on & ~right_on))})
    return calibration, {
        "source_sha256":clip.sha256,"frames":n,"sample_interval_s":dt,
        "time_span_s":(n-1)*dt,"native_units":"unconfirmed; anatomy-relative diagnostics",
        "leg_length_native":leg,"left_right_leg_lengths_native":lengths,
        "root_height_native_quantiles":_summary(hips[:,2]),
        "root_speed_L_s_quantiles":_summary(speed/leg),
        "world_root_orientation_change_max_degrees":float(np.rad2deg(root_angles.max())),
        "source_fk_max_orth_error":float(np.max(np.abs(np.swapaxes(rot,-1,-2)@rot-np.eye(3)))),
        "estimated_sole_height_native_quantiles":{name:_summary(soles[:,i,2]) for i,name in enumerate(SOLE_NAMES)},
        "stationary_calibration":quiet,
        "instant_rate_forward_episode_count":len(episodes),
        "instant_rate_longest_forward_episodes":episodes[:5],
        "geometric_forward_window_count":window_count,"geometric_forward_windows":windows,
        "best_window_contact_candidates":best_contacts,
        "contact_sensitivity":sensitivity,
        "measured_grf":False,"actor_retargeted":False,
    }
