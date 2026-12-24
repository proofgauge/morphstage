"""Anatomically grounded motion for the GNM Body rig.

Poses are authored as semantic joint angles (flexion / yaw / roll, degrees),
clamped to human range-of-motion, coupled through the spine and scapulohumeral
rhythm, balanced over the support polygon, and blended with quaternion SLERP.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .shoulder_proxy import bounded, finite, shoulder_drive

CLIP_ALIASES = {
    "walk_cycle": "walk",
    "turntable": "idle",
    "none": "idle",
    "sleep": "sleep_supine",
    "lie_down": "sleep_supine",
    "get_up": "wake_up",
    "gassho": "pray_gassho",
    "orans": "pray_orans",
    "prostrate": "pray_prostrate",
}

BUILTIN_CLIPS = [
    "idle",
    "walk",
    "run",
    "crouch",
    "kneel",
    "pray",
    "sit",
    "talk",
    "walk_cane",
    "limp",
    "stand",
    "reach",
    "turn",
    "sleep_supine",
    "sleep_side",
    "sleep_curl",
    "wake_up",
    "pray_gassho",
    "pray_gassho_sit",
    "pray_orans",
    "pray_prostrate",
    "turntable",
    "walk_cycle",
    "none",
    "sleep",
    "lie_down",
    "get_up",
]

DEFAULT_POSTURE = {
    "lumbar_bend": 0.0,
    "thoracic_stoop": 0.0,
    "pelvic_tilt": 0.5,
    "knee_flex_l": 0.0,
    "knee_flex_r": 0.0,
}

DEFAULT_GAIT = {
    "limp_side": "none",
    "limp_bias": 0.0,
    "hip_drop": 0.0,
    "stride_compensation": 0.5,
    "cane_hand": "right",
}


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _ease(t: float) -> float:
    t = _clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _deg(value: float) -> float:
    return math.radians(value)


@dataclass
class JointPose:
    flex: float = 0.0
    yaw: float = 0.0
    roll: float = 0.0


@dataclass
class BodyPose:
    joints: dict[str, JointPose] = field(default_factory=dict)
    root: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    orient: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    support: str = "stand"
    expression: dict[str, float] = field(default_factory=dict)
    continuous_contact: bool = False

    def joint(self, name: str) -> JointPose:
        if name not in self.joints:
            self.joints[name] = JointPose()
        return self.joints[name]


# Semantic flexion to world-aligned XYZ. Signs follow GNM Body world axes:
# +X pitches the torso forward and flexes the right knee; hip forward swing is -X.
SIGN = {
    "hips": (1.0, 1.0, 1.0),
    "spine_1": (1.0, 1.0, 1.0),
    "spine_2": (1.0, 1.0, 1.0),
    "spine_3": (1.0, 1.0, 1.0),
    "neck": (1.0, 1.0, 1.0),
    "head": (1.0, 1.0, 1.0),
    "right_knee": (1.0, 0.0, 0.0),
    "left_knee": (1.0, 0.0, 0.0),
    "right_leg": (-1.0, 1.0, 1.0),
    "left_leg": (-1.0, -1.0, -1.0),
    "right_elbow": (0.0, 0.0, 1.0),
    "left_elbow": (0.0, 0.0, -1.0),
    "right_arm": (-0.15, 1.0, -1.0),
    "left_arm": (-0.15, -1.0, 1.0),
    "right_shoulder": (0.2, 1.0, -1.0),
    "left_shoulder": (0.2, -1.0, 1.0),
    "right_foot": (1.0, 1.0, 1.0),
    "left_foot": (1.0, -1.0, -1.0),
    "left_eye": (1.0, 1.0, 1.0),
    "right_eye": (1.0, 1.0, 1.0),
}


def empty_pose() -> BodyPose:
    return BodyPose()


def _cycle(t: float, period: float) -> float:
    return (t / period) * math.tau


def blink_amount(t: float, period: float = 3.4) -> float:
    phase = t % period
    start = period - 0.18
    if phase < start:
        return 0.0
    close = 0.09
    u = (phase - start) / close
    if u < 1.0:
        return _ease(u)
    opened = (phase - start - close) / 0.09
    return max(0.0, 1.0 - _ease(opened))


def apply_life(pose: BodyPose, time: float, life: dict | None = None, jaw: float | None = None) -> BodyPose:
    flags = {"blink": True, "saccade": True, "breath": True}
    if life:
        flags.update({k: bool(v) for k, v in life.items() if k in flags})
    sleeping = pose.support in {"lie", "sleep"}
    if flags["breath"] and not sleeping:
        breath = math.sin(time * 1.55)
        pose.joint("spine_2").flex += 0.7 * breath
        pose.joint("spine_3").flex += 0.45 * breath
        pose.root[1] += 0.003 * breath
    if sleeping:
        pose.expression["blink"] = 1.0
        pose.expression["sleep"] = 1.0
    elif flags["blink"]:
        pose.expression["blink"] = max(float(pose.expression.get("blink", 0.0)), blink_amount(time))
    if flags["saccade"] and not sleeping:
        glance = math.sin(time * 0.37) * 0.55 + math.sin(time * 1.13) * 0.25
        nod = math.sin(time * 0.29 + 1.2) * 0.2
        pose.joint("left_eye").yaw = glance * 6.0
        pose.joint("right_eye").yaw = glance * 6.0
        pose.joint("left_eye").flex = nod * 4.0
        pose.joint("right_eye").flex = nod * 4.0
    if jaw is not None:
        pose.expression["jaw_open"] = _clamp(float(jaw), 0.0, 1.0)
    return pose


def pose_idle(t: float) -> BodyPose:
    pose = empty_pose()
    breath = math.sin(t * 1.55)
    sway = math.sin(t * 0.55)
    pose.joint("spine_2").flex = 1.6 * breath
    pose.joint("spine_3").flex = 1.1 * breath
    pose.joint("neck").flex = -0.6 * breath
    pose.joint("head").yaw = 2.4 * sway
    pose.joint("hips").roll = 1.3 * sway
    pose.joint("left_arm").roll = 4.0 + 1.2 * breath
    pose.joint("right_arm").roll = 4.0 + 1.2 * breath
    pose.root[1] = 0.006 * breath
    pose.expression["blink"] = blink_amount(t)
    return pose


def _lerp_keys(u: float, keys: list[tuple[float, float]]) -> float:
    u = u % 1.0
    for i in range(len(keys) - 1):
        u0, v0 = keys[i]
        u1, v1 = keys[i + 1]
        if u0 <= u <= u1:
            span = max(u1 - u0, 1e-6)
            w = _ease((u - u0) / span)
            return v0 + (v1 - v0) * w
    return keys[-1][1]


# One leg, phase 0 = heel strike. Foot flex is negative for toe-up dorsiflexion
# and positive for heel-up plantarflexion on this GNM rig.
_WALK_LEG = [(0.0, 20.0), (0.10, 16.0), (0.30, 4.0), (0.48, -8.0), (0.62, -16.0), (0.76, 8.0), (0.90, 18.0), (1.0, 20.0)]
_WALK_KNEE = [(0.0, 5.0), (0.10, 16.0), (0.30, 7.0), (0.48, 26.0), (0.62, 40.0), (0.76, 68.0), (0.90, 24.0), (1.0, 5.0)]
# Experimental ordinary-walk profile. Keep late-stance knee quieter and move
# the thigh into forward recovery earlier; do not flatten the ankle/toe roll.
# Specialized gait and run retain their existing curves.
_WALK_RECOVERY_LEG = [(0.0, 20.0), (0.10, 16.0), (0.30, 4.0), (0.48, -8.0), (0.55, -12.0), (0.62, -5.0), (0.76, 18.0), (0.90, 18.0), (1.0, 20.0)]
_WALK_RECOVERY_KNEE = [(0.0, 5.0), (0.10, 16.0), (0.30, 7.0), (0.48, 12.0), (0.55, 20.0), (0.62, 36.0), (0.76, 58.0), (0.90, 24.0), (1.0, 5.0)]
_WALK_FOOT = [(0.0, -14.0), (0.10, -3.0), (0.30, 1.0), (0.48, 10.0), (0.62, 18.0), (0.76, -8.0), (0.90, -14.0), (1.0, -14.0)]
_WALK_TOE = [(0.0, -6.0), (0.30, 0.0), (0.48, 8.0), (0.62, 16.0), (0.80, 2.0), (1.0, -6.0)]
_RUN_LEG = [(0.0, 28.0), (0.12, 18.0), (0.32, 2.0), (0.46, -16.0), (0.58, -26.0), (0.74, -4.0), (0.90, 20.0), (1.0, 28.0)]
_RUN_KNEE = [(0.0, 12.0), (0.12, 28.0), (0.32, 16.0), (0.46, 18.0), (0.58, 48.0), (0.74, 88.0), (0.90, 36.0), (1.0, 12.0)]
_RUN_FOOT = [(0.0, -10.0), (0.12, -2.0), (0.32, 4.0), (0.46, 16.0), (0.58, 18.0), (0.74, -6.0), (0.90, -10.0), (1.0, -10.0)]

WALK_PERIOD = 1.08
RUN_PERIOD = 0.70
WALK_STEP = 0.56
RUN_STEP = 0.82


def locomotion_travel(clip: str, time: float) -> tuple[float, float]:
    key = canonical_clip(clip) if clip else "idle"
    if key == "run":
        return 0.0, (RUN_STEP / (RUN_PERIOD * 0.5)) * max(0.0, time)
    if key in {"walk", "limp", "walk_cane"}:
        return 0.0, (WALK_STEP / (WALK_PERIOD * 0.5)) * max(0.0, time)
    return 0.0, 0.0


def _apply_leg(pose: BodyPose, side: str, u: float, run: bool, recovery: bool = False) -> None:
    leg = _RUN_LEG if run else (_WALK_RECOVERY_LEG if recovery else _WALK_LEG)
    knee = _RUN_KNEE if run else (_WALK_RECOVERY_KNEE if recovery else _WALK_KNEE)
    foot = _RUN_FOOT if run else _WALK_FOOT
    pose.joint(f"{side}_leg").flex = _lerp_keys(u, leg)
    pose.joint(f"{side}_knee").flex = _lerp_keys(u, knee)
    pose.joint(f"{side}_foot").flex = _lerp_keys(u, foot)
    pose.joint(f"{side}_toe_base").flex = _lerp_keys(u, _WALK_TOE) * (1.15 if run else 1.0)


def _gait(t: float, run: bool = False, recovery: bool = False, continuous_contact: bool = False) -> BodyPose:
    pose = empty_pose()
    period = RUN_PERIOD if run else WALK_PERIOD
    step = RUN_STEP if run else WALK_STEP
    phase = (t / period) % 1.0
    _apply_leg(pose, "left", phase, run, recovery)
    _apply_leg(pose, "right", phase + 0.5, run, recovery)
    # Arms and shoulders counter-rotate against the legs and pelvis.
    left_swing = math.sin(phase * math.pi * 2.0)
    arm = 34.0 if run else 20.0
    pose.joint("left_arm").flex = -arm * left_swing
    pose.joint("right_arm").flex = arm * left_swing
    pose.joint("left_elbow").flex = (42.0 if run else 16.0) + (16.0 if run else 8.0) * max(0.0, -left_swing)
    pose.joint("right_elbow").flex = (42.0 if run else 16.0) + (16.0 if run else 8.0) * max(0.0, left_swing)
    pose.joint("left_shoulder").yaw = 5.0 * left_swing
    pose.joint("right_shoulder").yaw = -5.0 * left_swing
    pose.joint("hips").yaw = -7.0 * left_swing
    pose.joint("spine_1").yaw = 4.5 * left_swing
    pose.joint("spine_2").yaw = 3.5 * left_swing
    pose.joint("spine_3").yaw = 2.0 * left_swing
    pose.joint("spine_3").flex = 9.0 if run else 2.5
    pose.joint("head").yaw = -1.6 * left_swing
    # Pelvis drops into double support and rises over mid-stance; weight shifts onto the stance leg.
    bob = 0.5 - 0.5 * math.cos(phase * math.pi * 4.0)
    pose.root[1] = (-0.016 if run else -0.010) + (0.028 if run else 0.018) * bob
    stance_left = phase < 0.5
    if continuous_contact and not run:
        # Smooth the weight transfer around the half-cycle boundary, retaining
        # the prior peak amplitudes and anticipating the next support.
        transfer = -math.sin(phase * math.tau + math.pi / 6)
        pose.root[0] = 0.028 * transfer
        pose.joint("hips").roll = 4.2 * transfer
        pose.continuous_contact = True
    else:
        pose.root[0] = (-0.028 if stance_left else 0.028) * (0.55 + 0.45 * math.sin((phase % 0.5) / 0.5 * math.pi))
        pose.joint("hips").roll = (-4.2 if stance_left else 4.2)
    pose.root[2] = (step / (period * 0.5)) * max(0.0, t)
    pose.support = "run" if run else "walk"
    return pose


def pose_walk(t: float) -> BodyPose:
    return _gait(t, recovery=True, continuous_contact=True)


def pose_run(t: float) -> BodyPose:
    pose = _gait(t, True)
    pose.joint("spine_2").flex = 8.0
    return pose


def pose_crouch(t: float) -> BodyPose:
    pose = empty_pose()
    settle = 0.92 + 0.08 * math.sin(t * 1.2)
    pose.joint("left_leg").flex = 78.0 * settle
    pose.joint("right_leg").flex = 78.0 * settle
    pose.joint("left_knee").flex = 118.0 * settle
    pose.joint("right_knee").flex = 118.0 * settle
    pose.joint("left_foot").flex = 18.0
    pose.joint("right_foot").flex = 18.0
    pose.joint("hips").flex = 18.0
    pose.joint("spine_1").flex = 10.0
    pose.joint("spine_2").flex = 8.0
    pose.joint("left_arm").flex = 28.0
    pose.joint("right_arm").flex = 28.0
    pose.joint("left_elbow").flex = 42.0
    pose.joint("right_elbow").flex = 42.0
    pose.root[1] = -0.38 * settle
    pose.support = "stand"
    return pose


def pose_kneel(t: float) -> BodyPose:
    pose = empty_pose()
    settle = 1.0
    pose.joint("right_leg").flex = 18.0
    pose.joint("right_knee").flex = 92.0 * settle
    pose.joint("right_foot").flex = 28.0
    pose.joint("left_leg").flex = 72.0
    pose.joint("left_knee").flex = 88.0
    pose.joint("left_foot").flex = -12.0
    pose.joint("hips").flex = 8.0
    pose.joint("spine_2").flex = 4.0
    pose.joint("left_arm").flex = 12.0
    pose.joint("right_arm").flex = 12.0
    pose.root[1] = -0.42
    pose.support = "kneel"
    return pose


def pose_stand(t: float) -> BodyPose:
    pose = empty_pose()
    breath = math.sin(t * 1.35)
    pose.joint("spine_2").flex = 1.2 * breath
    pose.joint("left_arm").roll = 6.0
    pose.joint("right_arm").roll = 6.0
    pose.joint("left_elbow").flex = 8.0
    pose.joint("right_elbow").flex = 8.0
    pose.support = "stand"
    return pose


def pose_reach(t: float) -> BodyPose:
    pose = pose_stand(t)
    reach = 0.5 + 0.5 * math.sin(t * 1.1)
    pose.joint("right_arm").flex = 78.0 + 28.0 * reach
    pose.joint("right_arm").yaw = -12.0
    pose.joint("right_elbow").flex = 18.0
    pose.joint("right_shoulder").flex = 8.0
    pose.joint("left_arm").flex = 16.0
    pose.joint("spine_3").flex = 4.0
    pose.joint("head").flex = -4.0
    return pose


def pose_turn(t: float) -> BodyPose:
    pose = pose_stand(t)
    yaw = 48.0 * math.sin(t * 0.65)
    pose.joint("hips").yaw = yaw * 0.22
    pose.joint("spine_1").yaw = yaw * 0.28
    pose.joint("spine_2").yaw = yaw * 0.32
    pose.joint("spine_3").yaw = yaw * 0.24
    pose.joint("neck").yaw = yaw * 0.35
    pose.joint("head").yaw = yaw * 0.45
    pose.joint("left_arm").roll = 8.0
    pose.joint("right_arm").roll = 8.0
    return pose


def _sleep_breath(pose: BodyPose, t: float) -> None:
    breath = math.sin(t * 0.82)
    pose.joint("spine_2").flex += 2.4 * breath
    pose.joint("spine_3").flex += 1.8 * breath
    pose.expression["blink"] = 1.0
    pose.expression["sleep"] = 1.0
    pose.support = "lie"


def pose_sleep_supine(t: float) -> BodyPose:
    pose = empty_pose()
    pose.orient[0] = -88.0
    pose.joint("left_arm").roll = 18.0
    pose.joint("right_arm").roll = 18.0
    pose.joint("left_arm").flex = 8.0
    pose.joint("right_arm").flex = 8.0
    pose.joint("left_elbow").flex = 16.0
    pose.joint("right_elbow").flex = 22.0
    pose.joint("left_leg").flex = 4.0
    pose.joint("right_leg").flex = 6.0
    pose.joint("left_knee").flex = 8.0
    pose.joint("right_knee").flex = 10.0
    pose.joint("head").roll = 6.0
    _sleep_breath(pose, t)
    return pose


def pose_sleep_side(t: float) -> BodyPose:
    pose = pose_sleep_supine(t)
    pose.orient[2] = 82.0
    pose.joint("left_leg").flex = 28.0
    pose.joint("right_leg").flex = 34.0
    pose.joint("left_knee").flex = 42.0
    pose.joint("right_knee").flex = 48.0
    pose.joint("left_arm").flex = 36.0
    pose.joint("left_elbow").flex = 58.0
    pose.joint("right_arm").flex = 22.0
    pose.joint("right_elbow").flex = 40.0
    pose.joint("head").flex = 8.0
    pose.joint("spine_2").roll = 6.0
    return pose


def pose_sleep_curl(t: float) -> BodyPose:
    pose = pose_sleep_side(t)
    pose.joint("left_leg").flex = 62.0
    pose.joint("right_leg").flex = 68.0
    pose.joint("left_knee").flex = 96.0
    pose.joint("right_knee").flex = 104.0
    pose.joint("hips").flex = 18.0
    pose.joint("spine_1").flex = 16.0
    pose.joint("spine_2").flex = 14.0
    pose.joint("left_arm").flex = 48.0
    pose.joint("left_elbow").flex = 88.0
    pose.joint("right_arm").flex = 42.0
    pose.joint("right_elbow").flex = 76.0
    pose.joint("head").flex = 14.0
    return pose


def _clasp_hands(pose: BodyPose) -> None:
    pose.joint("left_arm").flex = 46.0
    pose.joint("right_arm").flex = 46.0
    pose.joint("left_arm").yaw = 32.0
    pose.joint("right_arm").yaw = 32.0
    pose.joint("left_elbow").flex = 98.0
    pose.joint("right_elbow").flex = 98.0
    pose.joint("left_shoulder").roll = 10.0
    pose.joint("right_shoulder").roll = 10.0


def pose_pray(t: float) -> BodyPose:
    pose = pose_kneel(t)
    breath = math.sin(t * 1.15)
    _clasp_hands(pose)
    pose.joint("head").flex = 14.0 + 1.2 * breath
    pose.joint("neck").flex = 8.0
    pose.joint("spine_2").flex = 6.0 + 0.8 * breath
    pose.expression["blink"] = 0.55
    return pose


def pose_pray_gassho(t: float) -> BodyPose:
    pose = pose_stand(t)
    breath = math.sin(t * 1.1)
    pose.joint("left_arm").flex = 38.0
    pose.joint("right_arm").flex = 38.0
    pose.joint("left_arm").yaw = 42.0
    pose.joint("right_arm").yaw = 42.0
    pose.joint("left_elbow").flex = 112.0
    pose.joint("right_elbow").flex = 112.0
    pose.joint("head").flex = 8.0 + 0.8 * breath
    pose.expression["blink"] = 0.4
    return pose


def pose_pray_gassho_sit(t: float) -> BodyPose:
    pose = pose_sit(t)
    gassho = pose_pray_gassho(t)
    for name in ("left_arm", "right_arm", "left_elbow", "right_elbow", "head", "neck"):
        pose.joints[name] = gassho.joints[name]
    pose.expression["blink"] = 0.45
    return pose


def pose_pray_orans(t: float) -> BodyPose:
    pose = pose_stand(t)
    breath = math.sin(t * 1.05)
    # Arm elevation on this rig is roll; flexion alone only swings the hands forward.
    pose.joint("left_arm").roll = 82.0
    pose.joint("right_arm").roll = 78.0
    pose.joint("left_arm").flex = 18.0
    pose.joint("right_arm").flex = 18.0
    pose.joint("left_arm").yaw = -12.0
    pose.joint("right_arm").yaw = 12.0
    pose.joint("left_elbow").flex = 14.0
    pose.joint("right_elbow").flex = 14.0
    pose.joint("left_shoulder").roll = 10.0
    pose.joint("right_shoulder").roll = 10.0
    pose.joint("head").flex = -14.0 + 0.6 * breath
    pose.joint("spine_3").flex = -6.0
    pose.expression["blink"] = 0.25
    return pose


def pose_pray_prostrate(t: float) -> BodyPose:
    pose = pose_kneel(t)
    pose.orient[0] = -62.0
    pose.joint("hips").flex = 28.0
    pose.joint("spine_1").flex = 22.0
    pose.joint("spine_2").flex = 24.0
    pose.joint("spine_3").flex = 16.0
    pose.joint("neck").flex = 18.0
    pose.joint("head").flex = 16.0
    pose.joint("left_arm").flex = 70.0
    pose.joint("right_arm").flex = 70.0
    pose.joint("left_elbow").flex = 28.0
    pose.joint("right_elbow").flex = 28.0
    pose.support = "prostrate"
    pose.expression["blink"] = 0.7
    return pose


def pose_wake_up(t: float) -> BodyPose:
    # Eight-second rise: supine, side push, sit, stand. Holds the last pose.
    u = _clamp(t / 8.0, 0.0, 1.0)
    keys = [
        (0.00, pose_sleep_supine(t)),
        (0.16, pose_sleep_side(t)),
        (0.34, _wake_push(t)),
        (0.52, pose_sit(t)),
        (0.74, _wake_rise(t)),
        (1.00, pose_stand(t)),
    ]
    if u <= keys[0][0]:
        pose = keys[0][1]
    else:
        pose = keys[-1][1]
        for i in range(len(keys) - 1):
            t0, a = keys[i]
            t1, b = keys[i + 1]
            if t0 <= u <= t1:
                pose = blend_poses(a, b, (u - t0) / max(1e-6, t1 - t0))
                break
    if u < 0.14:
        pose.expression["blink"] = 1.0
        pose.support = "lie"
    elif u < 0.48:
        pose.support = "wake"
        pose.expression["blink"] = max(0.0, 1.0 - (u - 0.14) / 0.12)
    elif u < 0.78:
        pose.support = "sit"
    else:
        pose.support = "stand"
    return pose


def _wake_push(t: float) -> BodyPose:
    pose = pose_sleep_side(t)
    pose.orient[0] = -48.0
    pose.orient[2] = 36.0
    pose.joint("right_arm").flex = 42.0
    pose.joint("right_elbow").flex = 28.0
    pose.joint("left_arm").flex = 30.0
    pose.joint("spine_2").flex = 18.0
    pose.expression["blink"] = 0.2
    pose.support = "wake"
    return pose


def _wake_rise(t: float) -> BodyPose:
    pose = pose_sit(t)
    pose.joint("left_leg").flex = 48.0
    pose.joint("right_leg").flex = 48.0
    pose.joint("left_knee").flex = 52.0
    pose.joint("right_knee").flex = 52.0
    pose.joint("hips").flex = 22.0
    pose.joint("spine_2").flex = 12.0
    pose.root[1] = -0.18
    pose.support = "stand"
    return pose


def pose_sit(t: float) -> BodyPose:
    pose = empty_pose()
    pose.joint("left_leg").flex = 86.0
    pose.joint("right_leg").flex = 86.0
    pose.joint("left_knee").flex = 88.0
    pose.joint("right_knee").flex = 88.0
    pose.joint("hips").flex = -6.0
    pose.joint("spine_2").flex = 4.0 + 1.2 * math.sin(t * 1.4)
    pose.joint("left_arm").flex = 16.0
    pose.joint("right_arm").flex = 16.0
    pose.joint("left_elbow").flex = 28.0
    pose.joint("right_elbow").flex = 28.0
    pose.root[1] = -0.40
    pose.root[2] = -0.04
    pose.support = "sit"
    return pose


def resolve_gait(gait: dict | None, force_limp: bool = False) -> dict:
    incoming = dict(gait or {})
    next_gait = {**DEFAULT_GAIT, **incoming}
    if force_limp and next_gait.get("limp_side", "none") == "none":
        next_gait["limp_side"] = "right"
    if force_limp and float(next_gait.get("limp_bias", 0.0)) <= 0.0:
        next_gait["limp_bias"] = 0.62
    if force_limp and float(next_gait.get("hip_drop", 0.0)) <= 0.0:
        next_gait["hip_drop"] = 0.5
    if "cane_hand" not in incoming:
        if next_gait.get("limp_side") == "right":
            next_gait["cane_hand"] = "left"
        elif next_gait.get("limp_side") == "left":
            next_gait["cane_hand"] = "right"
    return next_gait


def pose_limp(t: float, gait: dict | None = None) -> BodyPose:
    gait = resolve_gait(gait, force_limp=True)
    side = gait.get("limp_side", "right")
    bias = float(gait.get("limp_bias", 0.62))
    drop = float(gait.get("hip_drop", 0.5))
    compensate = float(gait.get("stride_compensation", 0.55))
    pose = _gait(t)
    weak = "left" if side == "left" else "right"
    strong = "right" if weak == "left" else "left"
    phase = math.sin(_cycle(t, WALK_PERIOD))
    weak_swing = max(0.0, phase if weak == "left" else -phase)
    # Antalgic gait: shorter weak swing, quieter knee, longer sound stride,
    # Trendelenburg pelvic drop, and a small vault over the painful stance.
    pose.joint(f"{weak}_leg").flex *= 1.0 - 0.58 * bias
    pose.joint(f"{weak}_knee").flex *= 1.0 - 0.42 * bias
    pose.joint(f"{weak}_foot").flex *= 1.0 - 0.3 * bias
    pose.joint(f"{strong}_leg").flex *= 1.0 + 0.38 * compensate
    pose.joint(f"{strong}_knee").flex *= 1.0 + 0.12 * compensate
    pose.joint("hips").roll += drop * 11.0 * (1.0 if weak == "left" else -1.0) * (0.55 + 0.45 * weak_swing)
    pose.joint("hips").yaw *= 1.0 - 0.25 * bias
    pose.joint("spine_1").roll += drop * 4.0 * (-1.0 if weak == "left" else 1.0)
    pose.joint("spine_2").flex += 3.0 * bias
    pose.root[0] += (-0.018 if weak == "left" else 0.018) * bias
    pose.root[1] -= 0.014 * bias
    pose.root[1] += 0.01 * compensate * (1.0 - weak_swing)
    return pose


def pose_walk_cane(t: float, gait: dict | None = None) -> BodyPose:
    incoming = dict(gait or {})
    gait = resolve_gait(incoming, force_limp=incoming.get("limp_side", "none") not in {None, "none"})
    pose = pose_limp(t, gait) if gait.get("limp_side", "none") != "none" else _gait(t)
    hand = gait.get("cane_hand", "right")
    phase = math.sin(_cycle(t, WALK_PERIOD))
    plant = 0.5 + 0.5 * (phase if hand == "right" else -phase)
    pose.joint(f"{hand}_arm").flex = 14.0 + 12.0 * plant
    pose.joint(f"{hand}_arm").roll = 8.0 if hand == "right" else -8.0
    pose.joint(f"{hand}_elbow").flex = 18.0 + 10.0 * (1.0 - plant)
    pose.joint(f"{hand}_shoulder").roll = 5.0 if hand == "right" else -5.0
    other = "left" if hand == "right" else "right"
    pose.joint(f"{other}_arm").flex *= 0.4
    pose.joint("spine_2").flex += 5.0
    pose.joint("spine_1").flex += 3.0
    pose.root[1] -= 0.008 * plant
    return pose


def clone_pose(pose: BodyPose) -> BodyPose:
    cloned = BodyPose(
        joints={name: JointPose(flex=joint.flex, yaw=joint.yaw, roll=joint.roll) for name, joint in pose.joints.items()},
        root=pose.root.copy(),
        orient=pose.orient.copy(),
        support=pose.support,
        continuous_contact=pose.continuous_contact,
        expression=dict(pose.expression),
    )
    return cloned


def apply_posture(pose: BodyPose, posture: dict | None) -> BodyPose:
    pose = clone_pose(pose)
    values = {**DEFAULT_POSTURE, **(posture or {})}
    lumbar = float(values["lumbar_bend"])
    thoracic = float(values["thoracic_stoop"])
    pelvic = (float(values["pelvic_tilt"]) - 0.5) * 2.0
    pose.joint("spine_1").flex += lumbar * 24.0
    pose.joint("spine_2").flex += thoracic * 22.0
    pose.joint("spine_3").flex += thoracic * 12.0
    pose.joint("hips").flex += pelvic * 14.0
    pose.joint("neck").flex += -thoracic * 10.0
    pose.joint("head").flex += -thoracic * 4.0
    pose.joint("left_knee").flex += float(values["knee_flex_l"]) * 70.0
    pose.joint("right_knee").flex += float(values["knee_flex_r"]) * 70.0
    pose.joint("left_leg").flex += float(values["knee_flex_l"]) * 18.0
    pose.joint("right_leg").flex += float(values["knee_flex_r"]) * 18.0
    pose.root[1] -= float(values["knee_flex_l"]) * 0.045 + float(values["knee_flex_r"]) * 0.045 + lumbar * 0.02
    return pose


def pose_talk(t: float) -> BodyPose:
    pose = pose_idle(t)
    beat = math.sin(t * 2.4)
    pose.joint("right_arm").flex = 28.0 + 16.0 * beat
    pose.joint("right_elbow").flex = 48.0 + 12.0 * math.sin(t * 2.4 + 0.6)
    pose.joint("right_shoulder").roll = 8.0
    pose.joint("head").yaw = 6.0 * math.sin(t * 1.1)
    pose.joint("head").flex = 3.0 * math.sin(t * 2.0)
    pose.joint("neck").yaw = 3.0 * math.sin(t * 1.1)
    pose.expression["jaw_open"] = 0.25 + 0.35 * max(0.0, math.sin(t * 7.5))
    pose.expression["smile"] = 0.2
    pose.expression["blink"] = blink_amount(t, 2.8)
    return pose


POSE_FNS = {
    "idle": pose_idle,
    "walk": pose_walk,
    "run": pose_run,
    "crouch": pose_crouch,
    "kneel": pose_kneel,
    "pray": pose_pray,
    "sit": pose_sit,
    "talk": pose_talk,
    "limp": pose_limp,
    "walk_cane": pose_walk_cane,
    "stand": pose_stand,
    "reach": pose_reach,
    "turn": pose_turn,
    "sleep_supine": pose_sleep_supine,
    "sleep_side": pose_sleep_side,
    "sleep_curl": pose_sleep_curl,
    "wake_up": pose_wake_up,
    "pray_gassho": pose_pray_gassho,
    "pray_gassho_sit": pose_pray_gassho_sit,
    "pray_orans": pose_pray_orans,
    "pray_prostrate": pose_pray_prostrate,
}


def canonical_clip(name: str) -> str:
    return CLIP_ALIASES.get(name, name)


def evaluate_clip(name: str, time: float, gait: dict | None = None, *, contact_experiment: bool = True) -> BodyPose:
    key = canonical_clip(name)
    if key == "limp":
        return pose_limp(time, gait)
    if key == "walk_cane":
        return pose_walk_cane(time, gait)
    fn = POSE_FNS.get(key, pose_idle)
    pose = _gait(time) if key == "walk" and not contact_experiment else fn(time)
    if gait and gait.get("limp_side", "none") != "none" and key in {"walk", "run"}:
        if key == "walk":
            pose = _gait(time)
        limp = pose_limp(time, gait)
        pose = blend_poses(pose, limp, float(gait.get("limp_bias", 0.5)))
    return pose


def apply_joint_overrides(pose: BodyPose, overrides: dict | None) -> BodyPose:
    if not overrides:
        return pose
    pose = clone_pose(pose)
    for name, angles in overrides.items():
        joint = pose.joint(name)
        if "flex" in angles:
            joint.flex = float(angles["flex"])
        if "yaw" in angles:
            joint.yaw = float(angles["yaw"])
        if "roll" in angles:
            joint.roll = float(angles["roll"])
    return pose


def apply_rom(pose: BodyPose, rom: dict) -> BodyPose:
    for name, joint in pose.joints.items():
        limits = rom.get(name)
        if not limits:
            continue
        joint.flex = _clamp(joint.flex, limits["flex"][0], limits["flex"][1])
        joint.yaw = _clamp(joint.yaw, limits["yaw"][0], limits["yaw"][1])
        joint.roll = _clamp(joint.roll, limits["roll"][0], limits["roll"][1])
    return pose


def apply_spine_coupling(pose: BodyPose) -> BodyPose:
    hips = pose.joint("hips")
    # Pelvis yaw drives opposite thoracic rotation; flexion cascades upward.
    pose.joint("spine_1").yaw += -0.35 * hips.yaw
    pose.joint("spine_2").yaw += -0.25 * hips.yaw
    pose.joint("spine_3").flex += 0.15 * hips.flex
    pose.joint("neck").flex += -0.25 * (pose.joint("spine_2").flex + pose.joint("spine_3").flex)
    pose.joint("head").yaw += -0.2 * pose.joint("neck").yaw
    return pose


def apply_scapulohumeral(
    pose: BodyPose, onset: float = 30.0, ratio: float = 0.33, *,
    joint_names: list[str] | None = None,
    bind: np.ndarray | None = None,
    rom: dict | None = None,
    overrides: dict | None = None,
) -> BodyPose:
    ratio = bounded(ratio, 0.0, 1.0, 0.33)
    for side in ("left", "right"):
        arm_name, shoulder_name = f"{side}_arm", f"{side}_shoulder"
        arm = pose.joint(arm_name)
        limits = (rom or {}).get(arm_name, {})
        angles = []
        for axis in ("flex", "yaw", "roll"):
            limit = limits.get(axis)
            value = finite(getattr(arm, axis))
            if limit and len(limit) == 2 and all(math.isfinite(v) for v in limit) and limit[0] <= limit[1]:
                value = bounded(value, limit[0], limit[1])
            angles.append(value)
        direction = None
        if bind is not None and joint_names and arm_name in joint_names and f"{side}_elbow" in joint_names:
            direction = bind[joint_names.index(f"{side}_elbow")] - bind[joint_names.index(arm_name)]
        elevation = shoulder_drive(angles, SIGN[arm_name], direction, onset)
        clav = pose.joint(shoulder_name)
        authored = (overrides or {}).get(shoulder_name, {})
        # An explicit shoulder axis is authored control, not an additive pose.
        if "roll" not in authored:
            clav.roll = finite(clav.roll) + ratio * elevation * 0.35
        if "flex" not in authored:
            clav.flex = finite(clav.flex) + ratio * elevation * 0.25
    return pose


def blend_poses(a: BodyPose, b: BodyPose, t: float) -> BodyPose:
    u = _ease(t)
    out = empty_pose()
    names = set(a.joints) | set(b.joints)
    for name in names:
        ja = a.joints.get(name, JointPose())
        jb = b.joints.get(name, JointPose())
        out.joints[name] = JointPose(
            flex=ja.flex + (jb.flex - ja.flex) * u,
            yaw=ja.yaw + (jb.yaw - ja.yaw) * u,
            roll=ja.roll + (jb.roll - ja.roll) * u,
        )
    out.root = (1.0 - u) * a.root + u * b.root
    out.orient = (1.0 - u) * a.orient + u * b.orient
    out.support = b.support if u > 0.5 else a.support
    keys = set(a.expression) | set(b.expression)
    out.expression = {k: (1.0 - u) * a.expression.get(k, 0.0) + u * b.expression.get(k, 0.0) for k in keys}
    return out


def sample_sequence(sequence: list[dict], time: float, gait: dict | None = None) -> BodyPose:
    if not sequence:
        return pose_idle(time)
    cursor = 0.0
    current = evaluate_clip(sequence[0].get("clip", "idle"), time, gait, contact_experiment=False)
    for i, item in enumerate(sequence):
        duration = float(item.get("duration", 1.0))
        blend = float(item.get("blend", 0.35))
        start = cursor
        end = cursor + duration
        local_t = time - start
        pose = evaluate_clip(item.get("clip", "idle"), max(0.0, local_t), gait, contact_experiment=False)
        if i == 0:
            current = pose
        else:
            prev = evaluate_clip(sequence[i - 1].get("clip", "idle"), max(0.0, time - (start - float(sequence[i - 1].get("duration", 1.0)))), gait, contact_experiment=False)
            if local_t < blend:
                current = blend_poses(prev, pose, local_t / max(blend, 1e-4))
            else:
                current = pose
        if start <= time < end or i == len(sequence) - 1:
            if time < end or i == len(sequence) - 1:
                # continue scanning so later windows win
                if time < end:
                    return current
        cursor = end
    return current


def pose_to_local_eulers(pose: BodyPose, joint_names: list[str]) -> np.ndarray:
    local = np.zeros((len(joint_names), 3), dtype=np.float32)
    index = {name: i for i, name in enumerate(joint_names)}
    for name, joint in pose.joints.items():
        if name not in index:
            continue
        sx, sy, sz = SIGN.get(name, (1.0, 1.0, 1.0))
        local[index[name]] = (
            _deg(joint.flex) * sx,
            _deg(joint.yaw) * sy,
            _deg(joint.roll) * sz,
        )
    return local


def pose_corrective_weights(pose: BodyPose) -> dict[str, float]:
    def flex(name: str, scale: float) -> float:
        return _clamp(pose.joints.get(name, JointPose()).flex / scale, 0.0, 1.0)

    crouch = 0.5 * (flex("left_knee", 120.0) + flex("right_knee", 120.0))
    crouch *= 0.5 * (flex("left_leg", 90.0) + flex("right_leg", 90.0) + 0.15)
    return {
        "flex_elbow_l": flex("left_elbow", 140.0),
        "flex_elbow_r": flex("right_elbow", 140.0),
        "flex_knee_l": flex("left_knee", 140.0),
        "flex_knee_r": flex("right_knee", 140.0),
        "raise_arm_l": flex("left_arm", 150.0),
        "raise_arm_r": flex("right_arm", 150.0),
        "crouch_compress": _clamp(crouch, 0.0, 1.0),
        "jaw_open": float(pose.expression.get("jaw_open", 0.0)),
        "smile": float(pose.expression.get("smile", 0.0)),
        "blink": float(pose.expression.get("blink", 0.0)),
    }


def balance_root(pose: BodyPose, posed_joints: np.ndarray, joint_names: list[str]) -> np.ndarray:
    index = {name: i for i, name in enumerate(joint_names)}
    masses = {
        "hips": 0.14,
        "spine_2": 0.16,
        "spine_3": 0.12,
        "head": 0.08,
        "left_arm": 0.03,
        "right_arm": 0.03,
        "left_leg": 0.1,
        "right_leg": 0.1,
    }
    com = np.zeros(3, dtype=np.float32)
    total = 0.0
    for name, mass in masses.items():
        if name in index:
            com += posed_joints[index[name]] * mass
            total += mass
    com /= max(total, 1e-6)
    support_names = {
        "stand": ["left_foot", "right_foot", "left_toe_base", "right_toe_base"],
        "walk": ["left_foot", "right_foot", "left_toe_base", "right_toe_base"],
        "run": ["left_foot", "right_foot", "left_toe_base", "right_toe_base"],
        "kneel": ["left_knee", "right_knee", "left_toe_base", "right_toe_base"],
        "sit": ["left_foot", "right_foot", "hips"],
        "lie": ["hips", "spine_2", "head"],
        "sleep": ["hips", "spine_2", "head"],
        "wake": ["hips", "left_foot", "right_foot"],
        "prostrate": ["left_knee", "right_knee", "head"],
    }.get(pose.support, ["left_foot", "right_foot"])
    pts = [posed_joints[index[n]] for n in support_names if n in index]
    if not pts:
        return pose.root
    support = np.mean(pts, axis=0)
    shift = pose.root.copy()
    shift[0] += float(support[0] - com[0]) * 0.35
    shift[2] += float(support[2] - com[2]) * 0.35
    return shift


def solve_pose(asset: dict, pose: BodyPose, *, overrides: dict | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, float]]:
    rig = asset["rig"]
    names = asset["manifest"]["jointNames"]
    pose = apply_spine_coupling(pose)
    pose = apply_scapulohumeral(
        pose, rig["scapulohumeral"]["onset_deg"], rig["scapulohumeral"]["ratio"],
        joint_names=names, bind=asset["joint_bind"], rom=rig["rom"], overrides=overrides,
    )
    pose = apply_rom(pose, rig["rom"])
    local = pose_to_local_eulers(pose, names)
    from .lbs import forward_kinematics

    joints, rots = forward_kinematics(asset["joint_bind"], asset["joint_parent"], local, pose.root)
    balanced = balance_root(pose, joints, names)
    if not np.allclose(balanced, pose.root):
        joints, rots = forward_kinematics(asset["joint_bind"], asset["joint_parent"], local, balanced)
        pose.root = balanced
    return joints, rots, local, pose_corrective_weights(pose)


# --- BVH -----------------------------------------------------------------


BVH_MAP = {
    "hips": "hips",
    "pelvis": "hips",
    "spine": "spine_1",
    "spine1": "spine_2",
    "spine2": "spine_3",
    "chest": "spine_3",
    "neck": "neck",
    "head": "head",
    "leftshoulder": "left_shoulder",
    "rightshoulder": "right_shoulder",
    "leftarm": "left_arm",
    "rightarm": "right_arm",
    "leftforearm": "left_elbow",
    "rightforearm": "right_elbow",
    "leftupleg": "left_leg",
    "rightupleg": "right_leg",
    "leftleg": "left_knee",
    "rightleg": "right_knee",
    "leftfoot": "left_foot",
    "rightfoot": "right_foot",
    "lshoulder": "left_shoulder",
    "rshoulder": "right_shoulder",
    "lupperarm": "left_arm",
    "rupperarm": "right_arm",
    "lforearm": "left_elbow",
    "rforearm": "right_elbow",
    "lthigh": "left_leg",
    "rthigh": "right_leg",
    "lshin": "left_knee",
    "rshin": "right_knee",
}


def _norm_name(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


@dataclass
class BvhClip:
    joints: list[str]
    frames: np.ndarray
    frame_time: float
    channels: list[list[str]]


def parse_bvh(text: str) -> BvhClip:
    tokens = text.replace("\n", " ").split()
    joints: list[str] = []
    channels: list[list[str]] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in {"ROOT", "JOINT"}:
            joints.append(tokens[i + 1])
            i += 2
            continue
        if tok == "CHANNELS":
            count = int(tokens[i + 1])
            channels.append(tokens[i + 2 : i + 2 + count])
            i += 2 + count
            continue
        if tok == "MOTION":
            break
        i += 1
    if "MOTION" not in tokens:
        raise ValueError("BVH missing MOTION section")
    m = tokens.index("MOTION")
    frames_n = int(tokens[m + 2])
    frame_time = float(tokens[m + 5])
    values = [float(x) for x in tokens[m + 6 :]]
    width = sum(len(ch) for ch in channels)
    if width <= 0 or len(values) < frames_n * width:
        raise ValueError("BVH motion data is truncated")
    frames = np.asarray(values[: frames_n * width], dtype=np.float32).reshape(frames_n, width)
    return BvhClip(joints=joints, frames=frames, frame_time=frame_time, channels=channels)


def sample_bvh(clip: BvhClip, time: float) -> BodyPose:
    if clip.frames.shape[0] == 0:
        return empty_pose()
    frame_f = time / max(clip.frame_time, 1e-5)
    i0 = int(math.floor(frame_f)) % clip.frames.shape[0]
    i1 = (i0 + 1) % clip.frames.shape[0]
    u = frame_f - math.floor(frame_f)
    row = (1.0 - u) * clip.frames[i0] + u * clip.frames[i1]
    pose = empty_pose()
    cursor = 0
    for joint, chans in zip(clip.joints, clip.channels):
        values = {chans[k]: float(row[cursor + k]) for k in range(len(chans))}
        cursor += len(chans)
        mapped = BVH_MAP.get(_norm_name(joint))
        if mapped is None:
            continue
        target = pose.joint(mapped)
        # BVH typically ZXY or XYZ degrees; take the three rotation channels in order.
        if any(c.endswith("rotation") for c in chans):
            target.flex = float(values.get("Xrotation", 0.0))
            target.yaw = float(values.get("Yrotation", 0.0))
            target.roll = float(values.get("Zrotation", 0.0))
        if "Xposition" in values and mapped == "hips":
            pose.root = np.array(
                [values.get("Xposition", 0.0) * 0.01, values.get("Yposition", 0.0) * 0.01, values.get("Zposition", 0.0) * 0.01],
                dtype=np.float32,
            )
    return pose


def load_bvh(path: str | Path) -> BvhClip:
    return parse_bvh(Path(path).read_text(encoding="utf-8", errors="replace"))


def sample_pose_keys(keys: list[dict], time: float) -> BodyPose | None:
    if not keys:
        return None
    ordered = sorted(keys, key=lambda item: float(item["t"]))
    if time <= float(ordered[0]["t"]):
        return _pose_from_key(ordered[0])
    if time >= float(ordered[-1]["t"]):
        return _pose_from_key(ordered[-1])
    for i in range(len(ordered) - 1):
        a = ordered[i]
        b = ordered[i + 1]
        if float(a["t"]) <= time <= float(b["t"]):
            u = (time - float(a["t"])) / max(1e-6, float(b["t"]) - float(a["t"]))
            return blend_poses(_pose_from_key(a), _pose_from_key(b), u)
    return _pose_from_key(ordered[-1])


def _pose_from_key(key: dict) -> BodyPose:
    pose = empty_pose()
    for name, angles in (key.get("joints") or {}).items():
        pose.joints[name] = JointPose(
            flex=float(angles.get("flex", 0.0)),
            yaw=float(angles.get("yaw", 0.0)),
            roll=float(angles.get("roll", 0.0)),
        )
    root = key.get("root") or [0, 0, 0]
    pose.root = np.asarray(root, dtype=np.float32)
    pose.orient = np.asarray(key.get("orient") or [0, 0, 0], dtype=np.float32)
    pose.support = key.get("support", "stand")
    return pose


def evaluate_animation(scene_anim: dict, time: float, motion_root: Path | None = None) -> BodyPose:
    keys = sample_pose_keys(scene_anim.get("pose_keys") or [], time)
    pose: BodyPose | None = keys
    if pose is None:
        source = scene_anim.get("motion_source")
        if source and motion_root is not None:
            path = Path(source)
            if not path.is_absolute():
                path = motion_root / path
            if path.suffix.lower() == ".bvh" and path.exists():
                pose = sample_bvh(load_bvh(path), time)
    if pose is None:
        sequence = scene_anim.get("sequence")
        if sequence:
            duration = sum(float(item.get("duration", 1.0)) for item in sequence)
            loop_t = time % duration if duration > 0 else time
            pose = sample_sequence(sequence, loop_t, scene_anim.get("gait"))
    if pose is None:
        pose = evaluate_clip(scene_anim.get("clip", "idle"), time, scene_anim.get("gait"))
    else:
        # A sequence or authored source has its own time origin. Do not use
        # the direct ordinary-walk contact history with its global clock.
        pose.continuous_contact = False
    pose = apply_posture(pose, scene_anim.get("posture"))
    pose = apply_joint_overrides(pose, scene_anim.get("pose"))
    jaw = scene_anim.get("jaw_open")
    return apply_life(pose, time, scene_anim.get("life"), None if jaw is None else float(jaw))
