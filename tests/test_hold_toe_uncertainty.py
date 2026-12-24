"""Data-free tests; these cannot establish physical ground contact or toe ROM."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_toe_uncertainty_diagnostic import marker_votes, geometry_to_native, _frame, _selection


def test_floor_disagreement_remains_an_ambiguous_low_speed_marker():
    pts = np.zeros((8, 4, 3))
    pts[:, 0, 2] = .025
    pts[:, 1, 2] = .5
    votes = marker_votes(pts, .01, 1., .02)
    np.testing.assert_array_equal(votes[:, 0], 8)  # 1/3 heights on 0; 3/3 on .02
    np.testing.assert_array_equal(votes[:, 1], 0)
    np.testing.assert_array_equal(votes[:, 2:], 10)


def test_fast_markers_are_not_promoted_to_stance():
    pts = np.zeros((8, 4, 3)); pts[:, 2, 0] = np.arange(8)*.1
    votes = marker_votes(pts, .02, 1., 0.)
    np.testing.assert_array_equal(votes[:, 2], 0)
    np.testing.assert_array_equal(votes[:, [0,1,3]], 12)


def test_no_marker_windows_are_explicit_not_flight():
    votes = np.zeros((3004, 4), dtype=np.uint8)
    votes[2860:2998, 2] = 1
    summary = _selection(votes, .01)
    assert summary["no_marker_passes_any_ranges"] == [[2859,2859], [2998,3003]]
    assert summary["no_marker_passes_all_12_frames"] == 145


@pytest.mark.parametrize("dt,length,floor", [(0.,1.,0.), (.01,-1.,0.), (.01,1.,np.inf)])
def test_malformed_marker_metadata_fails(dt, length, floor):
    with pytest.raises(ValueError):
        marker_votes(np.zeros((8,4,3)), dt, length, floor)


def test_native_basis_does_not_assume_an_identical_or_mirrored_x_axis():
    T = _frame(np.array([1.,0.,0.]), np.array([0.,1.,0.]), np.array([.2,0.,1.]))
    b = .4; a = -.32
    B = np.array([[0.,-1.,0.], [np.cos(b),0.,-np.sin(b)], [np.sin(b),0.,np.cos(b)]])
    D = np.array([[1.,0.,0.],[0.,np.cos(a),-np.sin(a)],[0.,np.sin(a),np.cos(a)]])
    actual, error = geometry_to_native(D, T, B)
    assert error < 1e-12
    assert not np.allclose(actual, B@D@B.T)
    np.testing.assert_allclose(actual@T[:,0], T[:,0], atol=1e-12)
    np.testing.assert_allclose(actual@T[:,1], np.cos(a)*T[:,1] + np.sin(a)*T[:,2], atol=1e-12)


def test_reflection_and_degenerate_geometry_fail_closed():
    with pytest.raises(ValueError):
        geometry_to_native(np.diag([1.,1.,-1.]), np.eye(3), np.eye(3))
    with pytest.raises(ValueError):
        _frame(np.array([1.,0.,0.]), np.array([0.,1.,0.]), np.array([1.,0.,0.]))


def test_first_point_can_fail_while_another_id_can_pass_both_bands():
    from lib.hold_toe_uncertainty_diagnostic import fixed_point_bands
    first, result = fixed_point_bands([[0., .15, 1.], [.8, .20, .0]], .11)
    assert first == 0
    assert not result["first_lowest_can_hit_exact_floor_all_ticks"]
    assert result["fixed_points_can_hit_exact_floor_and_minimum_band_all_ticks"] == 0
    assert result["fixed_points_can_meet_both_bands_all_ticks"] == 1
    assert result["least_achievable_worst_error_over_all_single_points_m"] == pytest.approx(.1)


def test_translation_bound_is_invariant_to_each_frame_origin():
    from lib.hold_toe_uncertainty_diagnostic import fixed_point_bands
    a = np.array([[2., 1., 0.], [5., 1., .5], [1., 3., -.5]], dtype=float)
    one = fixed_point_bands(a, .01)
    two = fixed_point_bands(a + np.array([[.25], [2.], [-1.]]), .01)
    assert one == two
    assert one[1]["first_lowest_stays_exactly_lowest_ticks_1nm"] == 3
    assert one[1]["fixed_points_can_hit_exact_floor_and_minimum_band_all_ticks"] == 1


def test_translation_bound_refuses_nan_negative_tolerance_and_empty_set():
    from lib.hold_toe_uncertainty_diagnostic import fixed_point_bands
    for h,t in [([[np.nan,1.]], .1), ([[0., 1.]], -.1), ([], .1)]:
        with pytest.raises(ValueError):
            fixed_point_bands(h, t)
