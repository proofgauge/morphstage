from __future__ import annotations
import math
import sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.wind import sample_root_velocity, wind_vector, resolve_wind, ROOT_VELOCITY_STEP
from lib.motion import evaluate_animation

@pytest.mark.parametrize("time", [0.0, 0.001, 0.4, 1.0])
def test_fixed_interval_authored_root_velocity(time):
    root = lambda t: np.array([0.2*t, 0.1*t, 1.2*t], dtype=np.float64)
    np.testing.assert_allclose(sample_root_velocity(root, time, root(time)), [0.2, 0.1, 1.2], atol=1e-6)
    still = resolve_wind({"wind": {"strength": 0, "turbulence": 0.8}})
    np.testing.assert_allclose(wind_vector(still, time, sample_root_velocity(root,time,root(time))), [-.07,-.035,-.42], atol=1e-6)
    np.testing.assert_array_equal(wind_vector(still, time), np.zeros(3, dtype=np.float32))

def test_speed_clamp_and_invalid_root():
    root = lambda t: np.array([0, 0, 12*t], dtype=np.float64)
    np.testing.assert_allclose(sample_root_velocity(root, .4, root(.4)), [0,0,3], atol=1e-6)
    with pytest.raises(ValueError):
        sample_root_velocity(root, -.1, root(0))
    with pytest.raises(ValueError):
        sample_root_velocity(lambda t: np.array([0,0,np.nan]), .4, root(.4))

def test_same_time_relative_wind_walk_seek_and_frame_sampling():
    animation = {"clip": "walk"}
    root = lambda t: evaluate_animation(animation, t).root
    wind = resolve_wind({"wind": {"direction_deg":40, "strength":.4,"gust":.3,"turbulence":.25}})
    def force(t):
        return wind_vector(wind, t, sample_root_velocity(root, t, root(t)))
    reference = force(.5)
    assert np.linalg.norm(reference) > 0
    for fps in (24,30,60):
        for i in range(fps):
            force(i/fps)
        np.testing.assert_array_equal(force(.5), reference)
        np.testing.assert_array_equal(force(.5), reference)

def test_wind_formula_reference():
    wind = resolve_wind({"wind":{"strength":.4,"gust":.3,"turbulence":.25,"direction_deg":40}})
    t=.7
    velocity=np.array([.2,.1,1.2],dtype=np.float32)
    gust=.3*(.55+.45*math.sin(t*1.7)+.2*math.sin(t*3.3+.8))
    strength=.4*(.65+gust)
    expected=np.array([math.sin(math.radians(40))*strength-.07, .08*.25*math.sin(t*2.4)*strength-.035, math.cos(math.radians(40))*strength-.42])
    np.testing.assert_allclose(wind_vector(wind,t,velocity), expected, atol=1e-6)
