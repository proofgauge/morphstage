"""Research-only color and fail-closed intake controls; no official asset needed."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from probe_lip_appearance import DELTA_LAB, linear_to_lab, opacity_for_source, relative_lip_linear


@pytest.mark.parametrize("skin", [
    "#f1c7a8", "#c68642", "#5c3317", "#000", "#fff", "#f00", "#00f", "#000001", "#fffeff", "#a14",
])
def test_bounded_direction_and_disabled_exact(skin):
    base, target, actual = relative_lip_linear(skin, .65)
    assert 0. <= actual <= .65
    assert np.isfinite(target).all() and np.all((target >= 0.) & (target <= 1.))
    np.testing.assert_allclose(linear_to_lab(target)-linear_to_lab(base), actual*DELTA_LAB, atol=2.e-5)
    original, disabled, amount = relative_lip_linear(skin, 0.)
    assert original.tobytes() == disabled.tobytes() == base.tobytes() and amount == 0.


@pytest.mark.parametrize("skin", ["bad", "ffffff", "#zzzzzz", "#abcde", "#abcd", "#aabbccdd", True])
def test_bad_skin(skin):
    with pytest.raises(ValueError):
        relative_lip_linear(skin)


@pytest.mark.parametrize("strength", [float("nan"), float("inf"), -1., 1.01, True, "0.5"])
def test_bad_strength(strength):
    with pytest.raises(ValueError):
        relative_lip_linear("#abc", strength)


def test_unverified_source_rejected_before_load(tmp_path):
    p = tmp_path / "not-official.npz"
    p.write_bytes(b"not the pinned archive")
    with pytest.raises(ValueError, match="Unverified"):
        opacity_for_source(p)
