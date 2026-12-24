"""Isolated rest-arm geometric candidate using a fixed actual quiet reference.

Only two upper-arm and two elbow local rotations can change. No source arm
time-series, gait/route/foot/root/spine/shoulder/finger change, new bind
geometry, invented source twist or pose clamp. This is not dynamic swing.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
from .constrained_retarget_prototype import align_vectors,axis_rotation
from .retarget_math_prototype import RetargetError,_limits,_rotation,_ROT_TOL,_DISABLED_AXIS_TOL
from .motion import SIGN,empty_pose,pose_corrective_weights
from .lbs import euler_xyz_matrix
from .hold_bvh_intake import reference_id_for_clip
from .hold_constrained_retarget_diagnostic import _source_frames,SOURCE_WEIGHTS
from .gait_cause_audit import _source_body
from .plant import foot_masks

SIDES=("left","right")
JOINTS=tuple(s+"_"+j for s in SIDES for j in ("arm","elbow"))
QUIET=(0,30)


@dataclass(frozen=True)
class RestArmPose:
    local: dict
    semantic: dict


def unit(x):
    x=np.asarray(x,dtype=np.float64);n=np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.isfinite(x).all() or not np.isfinite(n).all() or np.any(n<=1e-9):
        raise RetargetError("invalid arm segment")
    return x/n


def angle(a,b):
    return float(np.rad2deg(np.arccos(np.clip(unit(a)@unit(b),-1.,1.))))


def decode_upper(name,matrix,rom):
    """Strict existing principal Euler SIGN and ROM; disabled axes fail."""
    if name not in JOINTS:raise RetargetError("not a permitted rest-arm joint")
    r=_rotation(matrix,name);sgn=SIGN[name]
    cy=math.hypot(float(r[0,0]),float(r[1,0]))
    if cy<=_ROT_TOL:raise RetargetError("singular rest arm Euler frame")
    xyz=(math.atan2(r[2,1],r[2,2]),math.atan2(-r[2,0],cy),math.atan2(r[1,0],r[0,0]))
    sem=[]
    for v,s,(lo,hi) in zip(xyz,sgn,_limits(rom,name),strict=True):
        if s==0 and abs(v)>_DISABLED_AXIS_TOL:raise RetargetError("upper unrepresentable axis")
        k=math.degrees(v/s) if s else 0.
        if not lo<=k<=hi:raise RetargetError("upper existing ROM rejection")
        sem.append(k)
    rebuilt=euler_xyz_matrix(*(math.radians(v)*s for v,s in zip(sem,sgn,strict=True)))
    if np.max(np.abs(rebuilt-r))>_ROT_TOL:raise RetargetError("upper semantic roundtrip")
    return tuple(sem)


def derive_rest_arm_pose(clip,asset):
    if reference_id_for_clip(clip)!="004" or asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:
        raise RetargetError("expected fixed actual 004 and official Body 4.0")
    d=_source_frames(clip,asset,"right")
    lo,hi=QUIET
    if d["cal"].frames[0]!=lo or d["cal"].frames[1]<hi:
        raise RetargetError("expected original quiet interval")
    body=_source_body(d,d["source_world"]);R=(d["pelvis"]@d["tf"]["hips"])[lo:hi+1]
    local={};semantic={};report={"source_sha256":clip.sha256,"quiet_ticks":list(QUIET),
        "source_dt_s":clip.frame_time_s,"no_source_motion_reconstruction":True,
        "static_median_segment_directions_only":True,"source_twist_unknown":True,"sides":{}}
    for side in SIDES:
        upper=unit(np.einsum("nji,nj->ni",R,(body[side+"_elbow"]-body[side+"_shoulder"])[lo:hi+1]))
        lower=unit(np.einsum("nji,nj->ni",R,(body[side+"_wrist"]-body[side+"_elbow"])[lo:hi+1]))
        # One geometric minimum-rotation convention; not a measured humeral twist.
        goal1=d["tf"]["hips"]@unit(np.median(upper,axis=0))
        goal2=d["tf"]["hips"]@unit(np.median(lower,axis=0))
        names=d["tn"];bind=d["bind"]
        a,e,h=[bind[names[side+"_"+j]] for j in ("arm","elbow","hand")]
        v1,v2=unit(e-a),unit(h-e);A=align_vectors(v1,goal1)
        # Existing elbow *only* permits world-aligned local Z geometry.
        # Closest representable forearm direction in the XY plane; no clamp.
        tgt=A.T@goal2
        if min(np.linalg.norm(tgt[:2]),np.linalg.norm(v2[:2]))<=1e-9:
            raise RetargetError("unobservably projected elbow axis")
        theta=math.atan2(tgt[1],tgt[0])-math.atan2(v2[1],v2[0])
        theta=(theta+math.pi)%(2.*math.pi)-math.pi
        E=axis_rotation([0.,0.,1.],theta)
        for name,m in ((side+"_arm",A),(side+"_elbow",E)):
            local[name]=m;semantic[name]=decode_upper(name,m,asset["rig"]["rom"])
        report["sides"][side]={"baseline_upper_direction_error_deg":angle(v1,goal1),
            "candidate_upper_direction_error_deg":angle(A@v1,goal1),
            "baseline_forearm_direction_error_deg":angle(v2,goal2),
            "candidate_forearm_direction_error_deg":angle(A@E@v2,goal2),
            "baseline_upper_abduction_from_down_deg":angle(v1,[0,-1,0]),
            "candidate_upper_abduction_from_down_deg":angle(A@v1,[0,-1,0]),
            "upper_semantic_flex_yaw_roll_deg":list(semantic[side+"_arm"]),
            "elbow_semantic_flex_yaw_roll_deg":list(semantic[side+"_elbow"]),
            "source_upper_direction_spread_deg":max(angle(x,unit(np.median(upper,axis=0))) for x in upper),
            "source_forearm_direction_spread_deg":max(angle(x,unit(np.median(lower,axis=0))) for x in lower),
            "forearm_axial_twist_and_wrist_unobserved":True}
    pose=RestArmPose(local,semantic)
    report["lower_contract"]=validate_rest_arm_pose(asset,pose)[-1]
    return pose,report


def arm_vertex_contract(asset,pose):
    names=asset["rig"]["jointNames"];tn={n:i for i,n in enumerate(names)}
    changed=tuple(j for j,n in enumerate(names) if any(n.startswith(s+"_hand") or n in (s+"_arm",s+"_elbow") for s in SIDES))
    weights=asset["skin_weight"]
    influenced=(np.isin(asset["skin_index"],changed)&(weights>0)).any(1)
    below=asset["positions"][:,1]<asset["joint_bind"][tn["hips"],1]
    foot=np.logical_or(*foot_masks(asset["positions"]))
    # The current A-pose hands may cross the pelvis Y plane even at rest;
    # lower anatomy means exposed lower-body material with no arm weights.
    legidx=[tn[s+"_"+j] for s in SIDES for j in ("leg","knee","foot","toe_base")]
    lower=(np.isin(asset["skin_index"],legidx)&(weights>0)).any(1)|foot|(below&~influenced)
    old={}
    p=empty_pose()
    for name,(f,y,r) in pose.semantic.items():
        j=p.joint(name);j.flex=f;j.yaw=y;j.roll=r
    new=pose_corrective_weights(p)
    allowed={"raise_arm_l","raise_arm_r","flex_elbow_l","flex_elbow_r"}
    delta=np.zeros_like(asset["positions"])
    for k in allowed:
        if new[k]:
            delta+=asset["correctives"][k]*float(new[k])
        old[k]=float(new[k])
    # Scope leakage cannot be fixed by truncating existing correctives.
    leak=float(np.max(np.abs(delta[lower])))
    foot_leak=float(np.max(np.abs(delta[foot])))
    report={"changed_joint_descendants":len(changed),
            "arm_weight_rows":int(influenced.sum()),"lower_material_rows":int(lower.sum()),
            "lower_rows_with_arm_weight":int(np.sum(lower&influenced)),
            "upper_corrective_lower_max_abs_m":leak,
            "upper_corrective_foot_max_abs_m":foot_leak,
            "strict_lower_material_source_unchanged":bool(leak==0. and not np.any(lower&influenced)),
            "strict_lower_material_gate_not_relaxed":True,
            "upper_corrective_weights_existing_semantics":old}
    return changed,lower,report


def validate_rest_arm_pose(asset,pose):
    if not isinstance(pose,RestArmPose) or set(pose.local)!=set(JOINTS) or set(pose.semantic)!=set(JOINTS):
        raise RetargetError("explicit rest-arm-only candidate required")
    for n in JOINTS:
        if not np.allclose(decode_upper(n,pose.local[n],asset["rig"]["rom"]),pose.semantic[n],rtol=0,atol=1e-12):
            raise RetargetError("upper semantic mismatch")
        # Existing scapulohumeral coupling inactive in this single rest pose;
        # otherwise shoulder motion would be a different experiment.
        if n.endswith("_arm") and pose.semantic[n][0]>asset["rig"]["scapulohumeral"]["onset_deg"]:
            raise RetargetError("existing shoulder coupling would change other joints")
    changed,lower,report=arm_vertex_contract(asset,pose)
    if report["lower_rows_with_arm_weight"]:
        raise RetargetError("arm rig weights overlap lower anatomical material")
    if report["upper_corrective_foot_max_abs_m"]!=0.:
        raise RetargetError("rest arm changes immutable feet")
    # Lower skin leakage is an explicit strict HOLD, not a reason to
    # hide the candidate's actual geometry or remove existing corrective.
    return changed,lower,report


def apply_rest_arm_pose(asset,pose,wp,wr,correctives):
    names=asset["rig"]["jointNames"];parent=asset["joint_parent"];bind=asset["joint_bind"].astype(np.float64)
    # Verify source WP/WR are the unchanged neutral upper parent frame.
    active=tuple(i for i,n in enumerate(names) if any(n.startswith(s+"_hand") or n in (s+"_arm",s+"_elbow") for s in SIDES))
    a=wp.copy();b=wr.copy();C=dict(correctives);p=empty_pose()
    I=np.eye(3)
    for j in active:
        par=parent[j];n=names[j]
        if np.max(np.abs(wr[par].T@wr[j]-I))>1e-10:
            raise RetargetError("expected unchanged neutral upper original pose")
        a[j]=a[par]+b[par]@(bind[j]-bind[par])
        b[j]=b[par]@pose.local.get(n,I)
        if n in JOINTS:
            f,y,r=pose.semantic[n];k=p.joint(n);k.flex=f;k.yaw=y;k.roll=r
    corrections=pose_corrective_weights(p)
    for k in ("raise_arm_l","raise_arm_r","flex_elbow_l","flex_elbow_r"):
        if C.get(k,0.)!=0.:raise RetargetError("expected unchanged neutral original upper corrective")
        C[k]=corrections[k]
    outside=np.ones(len(names),dtype=bool);outside[list(active)]=False
    if not np.array_equal(a[outside],wp[outside]) or not np.array_equal(b[outside],wr[outside]):
        raise RetargetError("non-arm joint changed")
    return a,b,C
