"""One explicit authored lateral pelvis transfer, never a source capture.

Keep the underlying route station, clock, footfall references and old
hold interval. Translate the pelvis laterally only as a separate authored
kinematic DOF. This does NOT model real human balance or prescribe ground
reaction forces. Remaining in the transferred pose after landing is
explicit: no hurried recentering or fake left load before landing.
"""
from __future__ import annotations

import numpy as np

START_S=.25
COMPLETE_S=.95
STANCE_X_M=-.1  # ours: exact existing right material anchor X


def lateral_offset(route,plan,times):
    """C2 rest-to-support transfer; fixed after lift and through terminal hold."""
    t=np.asarray(times,dtype=np.float64)
    e=plan.events
    if (route.duration_s!=2. or route.distance_m!=.25 or
            len(route.primitives)!=1 or route.primitives[0]["kind"]!="line" or
            tuple(route.primitives[0]["p0"])!=(0.,0.) or
            tuple(route.primitives[0]["p1"])!=(0.,.25) or
            len(e)!=1 or e[0].side!="left" or abs(e[0].lift_time_s-COMPLETE_S)>1e-12 or
            abs(e[0].land_time_s-1.75)>1e-12 or
            e[0].previous.position!=(.1,0.,0.) or e[0].target.position!=(.1,0.,.25) or
            plan.record()["initial"]["right"]["position"]!=(STANCE_X_M,0.,0.) or
            not np.array_equal(t,np.arange(241,dtype=np.float64)/120.)):
        raise ValueError("only the unchanged authored one-step test is supported")
    u=np.clip((t-START_S)/(COMPLETE_S-START_S),0.,1.)
    q=u**3*(10.+u*(-15.+6.*u))
    d=STANCE_X_M*q
    if not np.isfinite(d).all() or d.min()<STANCE_X_M-1e-14 or d.max()>1e-14:
        raise ValueError("nonfinite or out-of-domain authored lateral shift")
    return d
