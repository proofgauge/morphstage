"""Isolated world footfall -> actual source-aware flat-foot IK experiment.

Not called by renderer or Studio. No new gait/scene schema, heel/toe roll,
body dynamics, collision or cloth acceptance. Original leg source helpers
are reused from the independent walk IK experiment, not adopted as gait.
"""
from __future__ import annotations

import math
import numpy as np

from .lbs import linear_blend_skin
from .plant import foot_masks
from .walk_ik import solve_two_bone, _align, MAX_KNEE, FLOOR, CLEARANCE

SIDES = ("left","right")
CONTACT_TOLERANCE_M = 1e-6
MAX_ITERATIONS = 10
LEG_END_MARGIN_M = .002


def yaw_matrix(angle):
    if not math.isfinite(angle):
        raise ValueError("Invalid world yaw")
    c,s = math.cos(angle),math.sin(angle)
    return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]],np.float64)


def _smooth(u):
    return u**3*(10+u*(-15+6*u))


def prepare_legs(asset, rest, bind):
    """Source IDs are neutral membership; geometry is caller's morphed rest/bind."""
    rest,bind=np.asarray(rest,np.float64),np.asarray(bind,np.float64)
    neutral=np.asarray(asset["positions"])
    names=asset["manifest"]["jointNames"]
    if rest.shape!=neutral.shape or rest.ndim!=2 or rest.shape[1]!=3 or bind.shape!=(len(names),3):
        raise ValueError("Morphed rest, bind and neutral topology must correspond")
    if not np.isfinite(rest).all() or not np.isfinite(bind).all():
        raise ValueError("Non-finite rest/bind geometry")
    skin=np.asarray(asset["masks"]["skin"],bool)
    masks=foot_masks(neutral)
    legs={}
    for side,mask in zip(SIDES,masks,strict=True):
        ids=np.flatnonzero(mask&skin)
        chain=np.array([names.index(side+"_"+key) for key in ("leg","knee","foot","toe_base")],np.int64)
        if len(ids)<3:
            raise ValueError("Missing real neutral foot sources")
        rest_points=rest[ids]
        ymin=float(rest_points[:,1].min())
        patch=rest_points[:,1]<=ymin+.016
        if not patch.any():
            raise ValueError("Missing fixed sole patch")
        base=rest_points[patch].mean(axis=0)
        base[1]=ymin
        hip,knee,ankle,toe=bind[chain]
        lengths=float(np.linalg.norm(knee-hip)),float(np.linalg.norm(ankle-knee))
        if min(lengths)<=LEG_END_MARGIN_M or np.linalg.norm(toe-ankle)<=1e-6:
            raise ValueError("Invalid actual leg segment length")
        legs[side]={"ids":ids,"chain":chain,"rest_points":rest_points,"relative":rest_points-base,
                    "sole_patch":patch,"base":base,"hip":hip,"knee":knee,"ankle":ankle,"toe":toe,
                    "lengths":lengths,"skin_index":asset["skin_index"][ids],"skin_weight":asset["skin_weight"][ids]}
    return legs


def sole_commands(plan, time_s, *, floor=FLOOR, clearance=CLEARANCE):
    """Immutable stance world sole, smooth C2 swing reference along accepted chord."""
    if not math.isfinite(floor) or not math.isfinite(clearance) or clearance<=0:
        raise ValueError("Invalid sole target height")
    state=plan.at(time_s)
    commands={}
    for side in SIDES:
        foot=state["feet"][side]
        if foot["state"]=="stance":
            q=foot["anchor"]
            position=np.asarray(q["position"],np.float64).copy()
            yaw=float(q["yaw_rad"])
            rise=0.
        elif foot["state"]=="swing":
            u=float(foot["progress"])
            if not 0<=u<1 or not math.isfinite(u):
                raise ValueError("Invalid planned swing progress")
            w=_smooth(u)
            a,b=foot["from"],foot["target"]
            position=(1-w)*np.asarray(a["position"],np.float64)+w*np.asarray(b["position"],np.float64)
            yaw=(1-w)*float(a["yaw_rad"])+w*float(b["yaw_rad"])
            # Zero value, velocity and acceleration at lift/land; no fake
            # global phase lag or horizontal overshoot of planned chord.
            rise=clearance*64*u**3*(1-u)**3
        else:
            raise ValueError("Unknown explicit support state")
        position[1]+=floor+rise
        commands[side]={"state":foot["state"],"origin":position,"yaw_rad":yaw,
                        "rotation":yaw_matrix(yaw),"rise_m":rise,"floor_m":floor}
    return state,commands


def _height_interval(legs, origin, root_rotation, ankles):
    """Simultaneous two-leg reach in the upper (hip above ankle) branch."""
    lower,upper=-math.inf,math.inf
    for side in SIDES:
        g=legs[side]
        hip=root_rotation@g["hip"]+origin
        ankle=ankles[side]
        d=hip-ankle
        horizontal2=float(d[0]**2+d[2]**2)
        a,b=g["lengths"]
        max_d=a+b-LEG_END_MARGIN_M
        min_d2=a*a+b*b+2*a*b*math.cos(math.radians(MAX_KNEE))
        if horizontal2>max_d**2:
            raise ValueError("Unreachable world contact: horizontal leg reach")
        lower=max(lower,-d[1]+math.sqrt(max(0.,min_d2-horizontal2)))
        upper=min(upper,-d[1]+math.sqrt(max(0.,max_d**2-horizontal2)))
    if not math.isfinite(lower) or not math.isfinite(upper) or lower>upper:
        raise ValueError("Unreachable world contact: incompatible root-height interval")
    return lower,upper


def _solve(legs,bind,route_sample,commands,ankles,desired_root_y):
    origin=np.asarray(route_sample["position"],np.float64)
    root_rotation=yaw_matrix(route_sample["heading_rad"])
    if not np.isfinite(origin).all() or origin.shape!=(3,) or abs(origin[1])>1e-9:
        raise ValueError("Expected finite flat ordered route origin")
    lower,upper=_height_interval(legs,origin,root_rotation,ankles)
    y=float(np.clip(desired_root_y,lower,upper))
    root=origin+np.array([0.,y,0.])
    joints=bind@root_rotation.T+root
    rotations=np.broadcast_to(root_rotation,(len(bind),3,3)).copy()
    flex={}
    forward=root_rotation@np.array([0.,0.,1.])
    for side in SIDES:
        g=legs[side]
        hi,ki,ai,ti=g["chain"]
        hip=joints[hi]
        ankle=ankles[side]
        knee,knee_flex=solve_two_bone(hip,ankle,*g["lengths"],pole=forward)
        upper_r=_align(root_rotation@(g["knee"]-g["hip"]),knee-hip)@root_rotation
        lower_r=_align(root_rotation@(g["ankle"]-g["knee"]),ankle-knee)@root_rotation
        foot_r=commands[side]["rotation"]
        toe=ankle+foot_r@(g["toe"]-g["ankle"])
        rotations[hi],rotations[ki],rotations[ai],rotations[ti]=upper_r,lower_r,foot_r,foot_r
        joints[ki],joints[ai],joints[ti]=knee,ankle,toe
        flex[side]=float(knee_flex)
    return root,joints,rotations,flex,(lower,upper)


def solve_world_feet(plan, time_s, legs, bind, *, desired_root_y=-.015, floor=FLOOR, clearance=CLEARANCE):
    """Actual weighted foot source residual solve. No translation of stance references.

    The returned frame is a contact experiment only. Root Y is the nearest
    feasible value to the explicit hint, not a dynamic pelvis or certified
    smooth body trajectory. Reject unreachable and nonconverged states.
    """
    if not math.isfinite(desired_root_y):
        raise ValueError("Invalid desired root height")
    bind=np.asarray(bind,np.float64)
    route_sample=plan.route.at(time_s)
    state,commands=sole_commands(plan,time_s,floor=floor,clearance=clearance)
    ankles={side:commands[side]["origin"]+commands[side]["rotation"]@(legs[side]["ankle"]-legs[side]["base"])
             for side in SIDES}
    for iteration in range(MAX_ITERATIONS+1):
        root,joints,rotations,flex,interval=_solve(legs,bind,route_sample,commands,ankles,desired_root_y)
        correction,metrics,patch_positions={},{},{}
        for side in SIDES:
            g,c=legs[side],commands[side]
            # Exactly existing LBS (only the unchanged actual foot source
            # subset); not a rigid proxy or nearest new vertex.
            points=linear_blend_skin(g["rest_points"].astype(np.float32),bind.astype(np.float32),g["skin_index"],
                                     g["skin_weight"],joints.astype(np.float32),rotations.astype(np.float32)).astype(np.float64)
            if not np.isfinite(points).all():
                raise ValueError("Non-finite weighted foot")
            ideal=c["origin"]+g["relative"]@c["rotation"].T
            index=int(np.argmin(points[:,1]))
            actual=points[index]
            if c["state"]=="stance":
                target=ideal[index].copy()
                target[1]=c["floor_m"]
                delta=target-actual
            else:
                target=None
                delta=np.array([0.,max(0.,c["origin"][1]-actual[1]),0.])
            correction[side]=delta
            patch=g["sole_patch"]
            residual=points[patch]-ideal[patch]
            patch_positions[side]=points[patch].copy()
            metrics[side]={"state":c["state"],"active_source":int(g["ids"][index]),
                           "min_floor_gap_m":float(actual[1]-floor),
                           "active_target_residual_m":float(np.linalg.norm(delta)),
                           "fixed_patch_xz_max_m":float(np.linalg.norm(residual[:,[0,2]],axis=1).max()),
                           "fixed_patch_xz_mean_m":float(np.linalg.norm(residual[:,[0,2]],axis=1).mean()),
                           "fixed_patch_count":int(patch.sum()),
                           "swing_reference_rise_m":float(c["rise_m"]),
                           "knee_flex_deg":flex[side]}
        error=max(float(np.linalg.norm(correction[s])) for s in SIDES)
        if error<=CONTACT_TOLERANCE_M:
            # Explicit world root XZ remains route position, not moved by
            # legacy plant delta, inherited clip root travel or correction.
            if not np.array_equal(root[[0,2]],np.asarray(route_sample["position"])[[0,2]]):
                raise RuntimeError("World root left authored route")
            return {"root":root,"joints":joints,"rotations":rotations,"state":state,"commands":commands,
                    "metrics":metrics,"iterations":iteration,"residual_m":error,
                    "root_y_interval_m":interval,"root_y_hint_m":desired_root_y,
                    "source_patch_positions":patch_positions}
        if iteration<MAX_ITERATIONS:
            for side in SIDES:
                ankles[side]+=correction[side]
    raise ValueError(f"Actual weighted world contact did not converge: residual {error:.9g} m")
