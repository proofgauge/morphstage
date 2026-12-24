"""Isolated deterministic foot-contact / two-bone experiment; not the renderer."""
from __future__ import annotations

import math

import numpy as np

FLOOR = 0.012
PERIOD = 1.08
STEP = 0.56
TOE_OFF = 0.60
HEEL_FLAT = 0.10
HEEL_RISE = 0.42
CLEARANCE = 0.045
MAX_KNEE = 150.0


def _unit(v):
    n = float(np.linalg.norm(v))
    if not math.isfinite(n) or n <= 1e-9:
        raise ValueError("Degenerate IK direction")
    return np.asarray(v, dtype=np.float64) / n


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t**3 * (10.0 + t * (-15.0 + 6.0 * t))


def _rx(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])


def _align(source, target):
    a, b = _unit(source), _unit(target)
    dot = float(np.clip(a @ b, -1, 1))
    if dot < -1.0 + 1e-8:
        axis = _unit(np.cross(a, np.eye(3)[int(np.argmin(np.abs(a)))]))
        return 2 * np.outer(axis, axis) - np.eye(3)
    x, y, z = np.cross(a, b)
    k = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    return np.eye(3) + k + k @ k / (1.0 + dot)


def solve_two_bone(hip, ankle, upper_length, lower_length, pole=(0., 0., 1.), max_flex=MAX_KNEE):
    """Exact sphere intersection in a deterministic, explicit forward bend plane."""
    hip, ankle = (np.asarray(v, dtype=np.float64) for v in (hip, ankle))
    a, b = float(upper_length), float(lower_length)
    if not np.isfinite([*hip, *ankle, a, b, max_flex]).all() or min(a, b) <= 0 or not 0 < max_flex < 180:
        raise ValueError("Invalid IK geometry or knee range")
    d = ankle - hip
    length = float(np.linalg.norm(d))
    min_length = math.sqrt(max(0., a*a + b*b + 2*a*b*math.cos(math.radians(max_flex))))
    if not min_length - 1e-8 <= length <= a + b + 1e-8 or length <= 1e-9:
        raise ValueError("Unreachable ankle target within knee range")
    axis = d / length
    pole = np.asarray(pole, dtype=np.float64)
    plane = _unit(pole - axis * float(pole @ axis))
    along = (a*a - b*b + length*length) / (2*length)
    height = math.sqrt(max(0., a*a - along*along))
    knee = hip + axis * along + plane * height
    flex = math.degrees(math.acos(float(np.clip((length*length - a*a - b*b)/(2*a*b), -1, 1))))
    if flex > max_flex + 1e-6:
        raise ValueError("Knee range exceeded")
    return knee, flex


def foot_geometry(hip, knee, ankle, toe, heel, forefoot, toe_tip):
    vals = [np.asarray(v, dtype=np.float64) for v in (hip, knee, ankle, toe, heel, forefoot, toe_tip)]
    if any(v.shape != (3,) or not np.isfinite(v).all() for v in vals):
        raise ValueError("Invalid bind landmarks")
    h, k, a, t, he, fore, tip = vals
    lengths = (float(np.linalg.norm(k-h)), float(np.linalg.norm(a-k)))
    if min(lengths) <= 1e-6 or tip[2] - he[2] <= 1e-6 or (t[2] - a[2]) <= 1e-6:
        raise ValueError("Invalid leg/forward foot landmarks")
    flat = math.atan2(float(tip[1] - he[1]), float(tip[2] - he[2]))
    return {"hip": h, "knee": k, "ankle": a, "toe": t, "heel": he,
            "forefoot": fore, "toe_tip": tip, "lengths": lengths, "flat": flat}


def _foot_points(g, angle, toe_angle):
    r, tr = _rx(angle), _rx(angle + toe_angle)
    toe = r @ (g["toe"] - g["ankle"])
    heel = r @ (g["heel"] - g["ankle"])
    front = r @ (g["forefoot"] - g["ankle"])
    tip = toe + tr @ (g["toe_tip"] - g["toe"])
    return r, tr, toe, {"heel": heel, "forefoot": front, "toe": tip}


def plan_foot(g, time, side, *, period=PERIOD, step=STEP, floor=FLOOR, clearance=CLEARANCE, toe_roll_deg=20.):
    """Fixed world stance anchors and a C1 swing envelope, independent of prior frames."""
    if side not in ("left", "right") or not all(math.isfinite(v) for v in (time, period, step, floor, clearance, toe_roll_deg)) or time < 0 or min(period, step, clearance) <= 0 or not 0 < toe_roll_deg <= 60:
        raise ValueError("Invalid direct walk time or parameters")
    offset = 0.0 if side == "left" else 0.5
    absolute = time / period + offset
    slot = math.floor(absolute + 1e-10)
    phase = max(0., absolute - slot)
    neutral = g["flat"]
    _, _, _, flat_points = _foot_points(g, neutral, 0.)

    def stance(cycle, u):
        if u <= HEEL_FLAT:
            tilt, toe_tilt, anchor = math.radians(-12) * (1-_smooth(u/HEEL_FLAT)), 0., "heel"
        elif u < HEEL_RISE:
            tilt, toe_tilt, anchor = 0., 0., "heel"
        else:
            tilt = math.radians(toe_roll_deg) * _smooth((u-HEEL_RISE)/(TOE_OFF-HEEL_RISE))
            toe_tilt, anchor = -tilt, "toe"
        angle = neutral + tilt
        r, tr, toe, points = _foot_points(g, angle, toe_tilt)
        target = g["ankle"] + np.array([0., 0., 2*step*(cycle-offset) + step/2]) + flat_points[anchor]
        target[1] = floor
        ankle = target - points[anchor]
        return ankle, angle, toe_tilt, anchor, target, r, tr, toe, points

    if phase <= TOE_OFF + 1e-10:
        ankle, angle, toe_angle, contact, target, r, tr, toe, points = stance(slot, min(phase, TOE_OFF))
    else:
        a, angle_a, toe_a, *_ = stance(slot, TOE_OFF)
        b, angle_b, toe_b, *_ = stance(slot + 1, 0.)
        u = (phase - TOE_OFF) / (1.0 - TOE_OFF)
        w = _smooth(u)
        angle, toe_angle = angle_a + w*(angle_b-angle_a), toe_a + w*(toe_b-toe_a)
        r, tr, toe, points = _foot_points(g, angle, toe_angle)
        ankle = a + (b-a)*w
        # A positive swing envelope relative to the rotated rigid sole proxies.
        # Actual weighted GNM vertex clearance is separately required.
        rise = clearance * 16*u*u*(1-u)*(1-u)
        ankle[1] = max(a[1] + w*(b[1]-a[1]), floor-min(v[1] for v in points.values())) + rise
        contact, target = None, None
    return {
        "phase": phase, "ankle": ankle, "foot_rotation": r, "toe_rotation": tr,
        "toe_joint": ankle + toe, "contact": contact, "target": target,
        "landmarks": {name: ankle + point for name, point in points.items()},
        "foot_angle": angle, "toe_relative_angle": toe_angle,
    }


def solve_walk_targets(legs, time, plans, ankles, *, period=PERIOD, step=STEP):
    """Solve both chains against specified world ankle targets and one pelvis."""
    if not all(np.asarray(ankles[side]).shape == (3,) and np.isfinite(ankles[side]).all()
               for side in ("left", "right")):
        raise ValueError("Invalid adjusted ankle target")
    phase = (time / period) % 1.0
    root = np.array([-0.018*math.sin(math.tau*phase + math.pi/6), 0., 2*step*time/period])
    lower, upper = -math.inf, math.inf
    for side, plan in plans.items():
        g = legs[side]
        h = g["hip"] + root
        ankle = np.asarray(ankles[side], dtype=np.float64)
        horizontal2 = float((h[0]-ankle[0])**2 + (h[2]-ankle[2])**2)
        a, b = g["lengths"]
        max_d = a+b-0.002
        min_d2 = a*a + b*b + 2*a*b*math.cos(math.radians(MAX_KNEE))
        if horizontal2 > max_d**2:
            raise ValueError("Unreachable simultaneous contact: horizontal leg reach")
        lower = max(lower, ankle[1]-h[1]+math.sqrt(max(0., min_d2-horizontal2)))
        upper = min(upper, ankle[1]-h[1]+math.sqrt(max(0., max_d**2-horizontal2)))
    if lower > upper:
        raise ValueError("Unreachable simultaneous contact: incompatible hip-height interval")
    desired = -0.015 + 0.018*(0.5-0.5*math.cos(2*math.tau*phase))
    root[1] = min(upper, max(lower, desired))
    result = {}
    for side, plan in plans.items():
        g = legs[side]
        h = g["hip"] + root
        ankle = np.asarray(ankles[side], dtype=np.float64)
        a, b = g["lengths"]
        knee, flex = solve_two_bone(h, ankle, a, b)
        shift = ankle - plan["ankle"]
        result[side] = {
            **plan, "ankle": ankle, "toe_joint": plan["toe_joint"] + shift,
            "landmarks": {name: point + shift for name, point in plan["landmarks"].items()},
            "hip": h, "knee": knee, "knee_flex": flex,
            "upper_rotation": _align(g["knee"]-g["hip"], knee-h),
            "lower_rotation": _align(g["ankle"]-g["knee"], ankle-knee),
        }
    return root, result


def solve_walk(legs, time, *, period=PERIOD, step=STEP, floor=FLOOR, clearance=CLEARANCE, toe_roll_deg=20.):
    """Solve the original rigid landmark target experiment."""
    plans = {side: plan_foot(legs[side], time, side, period=period, step=step,
                             floor=floor, clearance=clearance, toe_roll_deg=toe_roll_deg) for side in ("left", "right")}
    return solve_walk_targets(legs, time, plans, {side: plan["ankle"] for side, plan in plans.items()},
                              period=period, step=step)
