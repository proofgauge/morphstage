"""Data-free tests of the one pitch correction, no human source required."""
import math
import numpy as np
import pytest
from diagnose_heel_chord_pitch import elevation,chord_rotation


def test_full_pitch_follows_source_without_changing_horizontal_heading():
    v=np.array([.17,-.032,.29])
    desired=math.radians(-.7)
    R,delta=chord_rotation(v,desired,1.)
    assert elevation(R@v)==pytest.approx(desired,abs=1e-12)
    assert delta==pytest.approx(desired-elevation(v),abs=1e-12)
    assert np.linalg.norm(R@v)==pytest.approx(np.linalg.norm(v),abs=1e-12)
    np.testing.assert_allclose(R.T@R,np.eye(3),atol=1e-12)
    assert np.linalg.det(R)==pytest.approx(1.,abs=1e-12)


def test_zero_phase_byte_exact_identity_and_partial_angle_not_flattened():
    v=np.array([.1,-.05,.27]);target=.11
    R,d=chord_rotation(v,target,0.);np.testing.assert_array_equal(R,np.eye(3));assert d==0.
    R,d=chord_rotation(v,target,.35)
    assert elevation(R@v)==pytest.approx(elevation(v)+.35*(target-elevation(v)),abs=1e-12)


def test_negative_source_angle_remains_negative_no_heel_strike_assumption():
    v=np.array([.0,-.02,.18]);target=-.003
    R,d=chord_rotation(v,target,1.)
    assert elevation(R@v)<0
    assert elevation(R@v)==pytest.approx(target,abs=1e-12)


def test_invalid_or_ambiguous_angle_rejects_without_clamp():
    for v,t,b in (([0.,2.,0.],0.,1.),([0.,0.,1.],float('nan'),1.),
                   ([0.,0.,1.],0.,1.1),([0.,-1.,.001],math.radians(80.),1.),
                   ([0.,0.,1.],math.pi/2,1.)):
        with pytest.raises(ValueError):chord_rotation(v,t,b)
