"""Data-free opposite-road geometry, not a mirrored gait."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_curved_support_ik import illustrative_curve
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix


def test_only_road_direction_changes_same_radius_length_and_speed_limit():
    positive,a=illustrative_curve()
    negative,b=illustrative_curve(-1)
    assert b["sign"]==-a["sign"]
    assert a["radius_m"]==b["radius_m"]==1.5
    assert a["cap"]==b["cap"]
    assert a["length_m"]==b["length_m"]
    assert positive.settings==negative.settings
    for d in (0.,.1,.3,1.):
        p=positive.at_distance(a["s0"]+d)
        n=negative.at_distance(b["s0"]+d)
        np.testing.assert_allclose(n["position"],np.array(p["position"])*[-1.,1.,1.],atol=1e-14)
        assert n["heading_rad"]==pytest.approx(-p["heading_rad"])
        # Both tangent placements are proper yaw rotations, neither
        # reflects or exchanges the actor's physical left/right.
        assert np.linalg.det(_yaw_matrix(n["heading_rad"]))==pytest.approx(1.)


@pytest.mark.parametrize("invalid",[0,2,False,"left"])
def test_invalid_road_direction_cannot_silently_choose_a_new_case(invalid):
    with pytest.raises(ValueError):illustrative_curve(invalid)
