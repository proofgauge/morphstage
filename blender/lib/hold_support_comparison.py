"""Local-only full-mesh still comparison for the accepted numeric window.

The control is a direct *lower-body* map of original BVH FK, not a raw BVH
render or ROM-certified actor. Upper body remains neutral in both versions.
The corrected frames are emitted only by the original successful diagnostic.
No stored poses, network, exports or production scene changes.
"""
from __future__ import annotations
import math
import numpy as np

from .hold_support_roll_diagnostic import diagnose_support_roll
from .hold_support_transfer_diagnostic import _source_and_maps, FIRST, LAST, SIDES
from .hold_constrained_retarget_diagnostic import _source_frames, FLOOR, FLOOR_TOL_L
from .constrained_retarget_prototype import rotation_distance
from .retarget_math_prototype import RetargetError
from .gnm_io import apply_morphs
from .lbs import linear_blend_skin
from .plant import foot_masks
from . import motion

STILL_FRAMES=(2919,2925,2933,2946,2947)


def _direct_lower_matrices(data,asset,local,i):
    """Observed lower joint deltas at the same source root; never clamp pose.

    Shape-corrective drivers use the same production driver functions, with
    raw canonical knee and semantic hip flex values as inputs. Their existing
    morph-weight saturation is not a joint rotation clamp.
    """
    bind=data["bind"];tn=data["tn"];parent=asset["joint_parent"]
    rotations=np.repeat(np.eye(3)[None],len(bind),axis=0)
    rotations[tn["hips"]]=data["pelvis"][i]
    pose=motion.empty_pose()
    for s in SIDES:
        parent_world=data["pelvis"][i]
        for j in ("leg","knee","foot"):
            # Direct calibrated source world orientation for each segment;
            # the desired local matrix is relative to the actual target
            # parent's world orientation, not an IK preference delta.
            child_world=data["world"][s+"_"+j][i]
            rotations[tn[s+"_"+j]]=parent_world.T@child_world
            parent_world=child_world
        rotations[tn[s+"_toe_base"]]=local[s][i]
        k=data["tf"][s+"_knee"]
        D=k.T@rotations[tn[s+"_knee"]]@k
        pose.joint(s+"_knee").flex=math.degrees(math.atan2(float(D[2,1]),float(D[2,2])))
        H=rotations[tn[s+"_leg"]]
        pose.joint(s+"_leg").flex=math.degrees(math.atan2(float(H[2,1]),float(H[2,2])))/motion.SIGN[s+"_leg"][0]
    wp=np.empty_like(bind);wr=np.empty_like(rotations)
    for j,par in enumerate(parent):
        if par<0:wr[j]=rotations[j];wp[j]=data["root"][i]
        else:
            wr[j]=wr[par]@rotations[j]
            wp[j]=wp[par]+wr[par]@(bind[j]-bind[par])
    # The original direct transfer must reproduce the mapped world foot
    # orientation, without hidden IK or a visual-only adjustment.
    for s in SIDES:
        if rotation_distance(wr[tn[s+"_foot"]],data["world"][s+"_foot"][i])>2e-6:
            raise RetargetError("direct source orientation roundtrip mismatch")
    return wp.astype(np.float32),wr.astype(np.float32),motion.pose_corrective_weights(pose)


def _full_skin(asset,wp,wr,corr):
    out=linear_blend_skin(apply_morphs(asset,{},corr),asset["joint_bind"],asset["skin_index"],
                          asset["skin_weight"],wp,wr)
    if not np.isfinite(out).all() or out.shape!=asset["positions"].shape:
        raise RetargetError("invalid full-mesh skinning")
    return out


def camera_contract(root,yaw):
    """Fixed world-space cameras centered at the original window, no auto-zoom."""
    q=np.asarray(root,dtype=np.float64)
    if q.shape!=(LAST-FIRST+1,3) or not np.isfinite(q).all() or not math.isfinite(yaw):
        raise ValueError("expected original 36-tick source root")
    center=q.mean(axis=0);center[1]=0.
    side=np.array([math.cos(yaw),0.,-math.sin(yaw)])
    forward=np.array([math.sin(yaw),0.,math.cos(yaw)])
    # Side-on with a little frontal depth; same direction for every view,
    # image, time and candidate. No root-following/reframing per pose.
    aim=side+.20*forward;aim/=np.linalg.norm(aim)
    views={}
    for name,height,elevation,scale,res in (
        ("full",.93,.19,2.7,(900,760)),
        ("feet",.23,.06,1.65,(960,600))):
        target=center+np.array([0.,FLOOR+height,0.])
        eye=target+aim*3.2+np.array([0.,elevation*3.2,0.])
        views[name]={"target_yup":target.tolist(),"eye_yup":eye.tolist(),
                     "orthographic_width_m":scale,"resolution":list(res)}
    return views


def _camera_axes(view):
    target=np.asarray(view["target_yup"],dtype=float)
    eye=np.asarray(view["eye_yup"],dtype=float)
    forward=(target-eye)/np.linalg.norm(target-eye)
    right=np.cross(forward,np.array([0.,1.,0.]));right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    return target,right,up


def _framing_margin(points,view):
    target,right,up=_camera_axes(view)
    p=np.asarray(points,dtype=np.float64)-target
    width=view["orthographic_width_m"];rx,ry=view["resolution"]
    height=width*ry/rx
    return [float(width/2.-np.max(np.abs(p@right))),
            float(height/2.-np.max(np.abs(p@up)))]


def prepare_comparison(clip,asset,frames=STILL_FRAMES):
    """Return private in-process images' mesh data + scalar audit.

    Callers must not serialize or upload positions/rotations. The renderer
    may only write local PNG stills to an explicit external output location.
    """
    frames=tuple(frames)
    if (not frames or len(frames)>len(STILL_FRAMES) or len(set(frames))!=len(frames)
            or any(type(i) is not int or i not in STILL_FRAMES for i in frames)):
        raise ValueError("select one or more prespecified still frames")
    sn,tn,local,meta,votes=_source_and_maps(clip,asset)
    data=_source_frames(clip,asset,"right")
    compare={};stats={}
    def emit(i,seconds,wp,wr,corr):
        # Exact joint/shape-corrective outputs from the passing diagnostic.
        if (wp.flags.writeable or wr.flags.writeable or
                np.linalg.norm(wp[tn["hips"]]-data["root"][i])>1e-6):
            raise RetargetError("corrected visual callback violated root or mutability")
        baseline=_direct_lower_matrices(data,asset,local,i)
        if not np.array_equal(baseline[0][tn["hips"]],wp[tn["hips"]]):
            raise RetargetError("comparison roots differ")
        # Non-leg upper skeleton is neutral and identical between controls.
        lower=set()
        for s in SIDES:
            lower.update(tn[s+"_"+j] for j in ("leg","knee","foot","toe_base"))
        upper=[j for j in range(len(wp)) if j not in lower]
        if (not np.array_equal(baseline[0][upper],wp[upper]) or
                not np.array_equal(baseline[1][upper],wr[upper])):
            raise RetargetError("upper-body comparison control differs")
        compare[i]={"source_direct":_full_skin(asset,*baseline),
                    "corrected":_full_skin(asset,wp,wr,corr)}
        stats[i]={"source_seconds_from_record_start":i*clip.frame_time_s,
                  "seconds_from_comparison_start":seconds}
    report=diagnose_support_roll(clip,asset,frame_callback=emit,visual_frames=frames)
    if not report["conditional_discrete_and_one_subtick_numeric_pass"] or sorted(compare)!=sorted(frames):
        raise RetargetError("passing measured-frame gate/callback required")
    cameras=camera_contract(data["root"][FIRST:LAST+1],data["yaw"])
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    for i in frames:
        for mode,mesh in compare[i].items():
            actual={s:float(mesh[masks[s],1].min()-FLOOR) for s in SIDES}
            if mode=="corrected" and any(actual[s]/data["lengths"][s]<-FLOOR_TOL_L for s in SIDES):
                raise RetargetError("corrected full mesh violates original floor test")
            full_margin=_framing_margin(mesh,cameras["full"])
            # Feet-only view deliberately clips upper body; must include all
            # masked feet including source-direct penetrations.
            feet_margin=_framing_margin(mesh[masks["left"]|masks["right"]],cameras["feet"])
            if min(full_margin+feet_margin)<=0.:
                raise RetargetError("fixed camera crops intended comparison geometry")
            stats[i][mode]={"actual_foot_min_floor_m":actual,
                           "full_camera_margin_horizontal_vertical_m":full_margin,
                           "feet_camera_margin_horizontal_vertical_m":feet_margin}
    return compare,{"original_numeric_gate_pass":True,"source_sha256":clip.sha256,
                    "frames":list(frames),"same_cameras_all_frames_and_modes":True,
                    "camera":cameras,"floor_m":FLOOR,"still_stats":stats,
                    "source_direct_is_unconstrained_lower_body_map_only":True,
                    "upper_body_neutral_in_both":True,"visual_acceptance":False}
