"""Synthetic proof arithmetic; actual GNM branch audit is separate."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.authored_twist_audit import angular_trace,zero_branch_geometry_proof,DT
from lib.authored_root_height import hinge_distance_interval
from lib.constrained_retarget_prototype import axis_rotation


def test_single_grid_switch_has_exact_120hz_angular_jerk_signature():
    deg=np.array([0.,0.,1.,1.,1.])
    R=np.array([axis_rotation([0,0,1],np.deg2rad(x)) for x in deg])
    w,a,j=angular_trace(R)
    assert np.linalg.norm(w,axis=1).max()==pytest.approx(120.)
    assert np.linalg.norm(a,axis=1).max()==pytest.approx(14400.)
    assert np.linalg.norm(j,axis=1).max()==pytest.approx(3456000.)
    R0=np.tile(np.eye(3),(5,1,1))
    assert np.max(np.abs(angular_trace(R0)[2]))==0.


def test_geometry_proof_accepts_only_strict_monotone_nonsingular_branch():
    beta=np.deg2rad(5.)
    u=np.array([0.,-.4,0.]);v=np.array([0.,-.4*np.cos(beta),-.4*np.sin(beta)])
    n=np.array([1.,0.,0.]);limits=[0.,150.]
    interval=hinge_distance_interval(u,v,n,limits)
    side={"continuous_root_max_bound_floor_m":.9,"hinge_reach_distance_interval_m":list(interval)}
    height={"continuous_geometric_reach_certificate":True,"sides":{"left":side,"right":side}}
    q=zero_branch_geometry_proof(u,v,n,limits,hip_offset_y=-.02,goal_y_min=.09,side="left",height=height)
    with pytest.raises(ValueError):
        zero_branch_geometry_proof(u,v,np.zeros(3),limits,hip_offset_y=-.02,goal_y_min=.09,side="left",height=height)
    assert q["continuous_unique_nonsingular_geometric_branch"]
    assert q["D2_derivative_bound_m2_per_rad"][1]<0.
    assert q["continuous_neutral_resultant_Y_bound_m"][1]<0.
    # Opposite rest pre-bend makes reach first increase, then decrease;
    # cannot certify one inverse branch merely from a sampled solution.
    bad=v.copy();bad[2]*=-1
    q=zero_branch_geometry_proof(u,bad,n,limits,hip_offset_y=-.02,goal_y_min=.09,side="left",height=height)
    assert not q["continuous_unique_nonsingular_geometric_branch"]


def test_invalid_rotation_is_not_an_angular_increment():
    R=np.tile(np.eye(3),(4,1,1));R[1,0,0]=-1.
    with pytest.raises(ValueError):angular_trace(R)
