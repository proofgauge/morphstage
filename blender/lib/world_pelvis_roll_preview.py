"""Isolated continuous support-clock pelvis roll diagnostic, not pose/gait."""
from __future__ import annotations
import math
import numpy as np

# Existing accepted _gait body-angle amplitude, not new physiology claim.
MAX_ROLL_DEG=4.2


def _smooth(u):
    u=max(0.,min(1.,u))
    return u**3*(10+u*(-15+6*u))


def _support_roll(swing_side):
    # GNM anatomical left is local +X. Negative roll lowers left attachment;
    # right swing -> left support. Body root center remains fixed.
    if swing_side=="right":return -MAX_ROLL_DEG
    if swing_side=="left":return MAX_ROLL_DEG
    raise ValueError("Unknown swing side")


def support_roll_deg(plan,time_s):
    """Continuous planned-support roll with smooth start/DS/terminal settle."""
    t=plan.route.at(time_s)["time_s"]
    last_land,previous_roll=0.,0.
    for i,event in enumerate(plan.events):
        target=_support_roll(event.side)
        lift,land=event.lift_time_s,event.land_time_s
        if t<lift:
            if lift<=last_land:
                raise ValueError("Missing double-support interval")
            return previous_roll+(target-previous_roll)*_smooth((t-last_land)/(lift-last_land))
        if t<land:
            if i==len(plan.events)-1:
                # Last swing returns smoothly toward centered stopped pelvis;
                # do not snap at final landing. Earlier swing intervals keep
                # old accepted support amplitude, not old time phase.
                return target*(1-_smooth((t-lift)/(land-lift)))
            return target
        last_land,previous_roll=land,target
    return 0.


def rolled_attachment(bind_hips,bind_leg,roll_deg):
    """Rotate actual bind attachment around pelvis center; no root Y change."""
    h=np.asarray(bind_hips,np.float64);q=np.asarray(bind_leg,np.float64)
    if h.shape!=(3,) or q.shape!=(3,) or not np.isfinite(h).all() or not np.isfinite(q).all():
        raise ValueError("Invalid actual hip attachment")
    if not math.isfinite(roll_deg) or abs(roll_deg)>MAX_ROLL_DEG+1e-9:
        raise ValueError("Pelvis roll exceeds existing amplitude")
    a=math.radians(roll_deg);c,s=math.cos(a),math.sin(a)
    r=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
    return h+r@(q-h)
