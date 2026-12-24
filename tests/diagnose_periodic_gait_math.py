"""Synthetic periodic lattice/geometry math only, no actual human input."""
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from diagnose_periodic_gait_preview import periodic_command,root_grid,root_options,euler_xyz_degrees,PERIOD_S,STRIDE_M,STEP_M,CADENCE_HZ


def test_reference_periodic_anchor_and_sole_command():
    assert .60<=STEP_M<=.74 and 1.70<=CADENCE_HZ<=2.07
    def off(p,t):return np.array([.01,.08,.02]),"test"
    for side in ("left","right"):
        for t in (0.,.13,.46,.82,PERIOD_S):
            a=periodic_command(t,side,off,0.,.1)
            b=periodic_command(t+PERIOD_S,side,off,0.,.1)
            assert a["mode"]==b["mode"]
            np.testing.assert_allclose(b["origin"]-a["origin"],[0.,0.,STRIDE_M],atol=1e-10)
            np.testing.assert_allclose(b["ankle"]-a["ankle"],[0.,0.,STRIDE_M],atol=1e-10)
            np.testing.assert_allclose(b["foot_rotation"],a["foot_rotation"],atol=1e-10)


def test_two_leg_root_reach_endpoint_and_local_angle():
    g={"left":{"hip":np.array([.1,.8,0.]),"lengths":(.4,.4)},
       "right":{"hip":np.array([-.1,.8,0.]),"lengths":(.4,.4)}}
    grid,hips=root_grid(g,np.array([0.,.85,0.]),(-.04,.0))
    commands={"left":{"ankle":np.array([.1,.1,.1])},"right":{"ankle":np.array([-.1,.1,-.1])}}
    result=root_options(grid,hips,g,commands,0.)
    assert result is not None and result["root"][2]==0.
    commands["right"]["ankle"][2]=-2.
    assert root_options(grid,hips,g,commands,0.) is None
    np.testing.assert_allclose(euler_xyz_degrees(np.eye(3)),[0,0,0])
