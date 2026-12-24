"""Only synthetic cameras/selection tests; GNM images are local diagnostic."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_support_comparison import camera_contract, _camera_axes, _framing_margin, STILL_FRAMES
from lib.hold_support_transfer_diagnostic import FIRST,LAST


def test_camera_contract_identical_for_translated_root_with_same_yaw():
    root=np.tile([2.,.9,-3.],(LAST-FIRST+1,1))
    a=camera_contract(root,.6)
    b=camera_contract(root+[.2,.0,.3],.6)
    for k in a:
        np.testing.assert_allclose(np.array(b[k]["eye_yup"])-a[k]["eye_yup"],[.2,0.,.3])
        np.testing.assert_allclose(np.array(b[k]["target_yup"])-a[k]["target_yup"],[.2,0.,.3])
        assert a[k]["resolution"]==b[k]["resolution"]
        assert a[k]["orthographic_width_m"]==b[k]["orthographic_width_m"]


def test_fixed_camera_projection_reports_in_frame_and_out_of_frame_points():
    setup=camera_contract(np.zeros((LAST-FIRST+1,3)),0.)["feet"]
    target,right,up=_camera_axes(setup)
    p=np.array([target,target+.1*right,target-.1*up])
    assert min(_framing_margin(p,setup))>0
    assert min(_framing_margin(np.array([target+10.*right]),setup))<0


def test_camera_invalid_root_and_nonfinite_heading_fail():
    with pytest.raises(ValueError):camera_contract(np.zeros((3,3)),0)
    with pytest.raises(ValueError):camera_contract(np.zeros((LAST-FIRST+1,3)),np.inf)


def test_still_selection_preserves_exact_requested_source_frames():
    assert STILL_FRAMES==(2919,2925,2933,2946,2947)
    assert all(FIRST<=i<=LAST for i in STILL_FRAMES)
