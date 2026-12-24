"""Expression-delta integrity: model-call math and a separate verified-pack check.

The small synthetic arrays below are independent numeric samples, never a
replacement GNM body or exported runtime pack.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "blender"))

import export_gnm  # noqa: E402
from lib.gnm_io import load_gnm_asset  # noqa: E402


class ExpressionSamples:
    """Local linear expression oracle over six arbitrary triples."""

    expression_names = [
        "lower_face_region_000", "lower_face_region_001", "lower_face_region_002",
        "left_eye_region_001", "right_eye_region_001",
    ]
    expression_dim = len(expression_names)

    def __init__(self):
        self.neutral = np.array([
            [0.20, 1.34, 0.06], [-0.11, 0.95, 0.02], [0.09, 0.50, 0.0],
            [0.04, 1.50, 0.08], [0.03, 1.63, 0.08], [-0.03, 1.63, 0.08],
        ], dtype=np.float32)
        self.deltas = np.zeros((self.expression_dim, len(self.neutral), 3), dtype=np.float32)
        self.deltas[0, 3] = (0, 0.002, 0.003)
        self.deltas[1, 3] = (0.001, 0.002, 0)
        self.deltas[2, 3] = (0, -0.004, 0.001)
        self.deltas[3, 4] = (0, -0.002, 0)
        self.deltas[4, 5] = (0, -0.003, 0)

    def __call__(self, *, identity=None, expression=None):
        if expression is None:
            expression = np.zeros(self.expression_dim, dtype=np.float32)
        return self.neutral + np.einsum("e,evc->vc", expression, self.deltas)


@pytest.mark.parametrize("supply_neutral", [True, False])
def test_expression_deltas_do_not_include_the_inverse_proportion_warp(supply_neutral):
    model = ExpressionSamples()
    defaults = {name: 0.0 for name in export_gnm.MORPH_NAMES}
    for name in export_gnm.TORSO_BIPOLAR:
        defaults[name] = 0.5
    # Exercise the actual export's proportion warp (not an identity transform).
    warped = export_gnm.apply_proportion_warp(model.neutral, defaults, {})
    assert float(np.abs(warped[:3] - model.neutral[:3]).max()) > 0.005
    normals = np.tile(np.array([0, 0, 1], dtype=np.float32), (len(warped), 1))
    anatomy = {name: np.zeros(len(warped), dtype=np.float32) for name in export_gnm.ANATOMY_CHANNELS}
    anatomy["biceps"][0] = 1
    kwargs = {"raw_neutral": model.neutral} if supply_neutral else {}

    correctives = export_gnm.build_pose_correctives(warped, normals, anatomy, model, **kwargs)
    assert list(correctives) == export_gnm.POSE_CORRECTIVES
    coefficients = {
        "smile": [2.2, 1.4, 0, 0, 0],
        "jaw_open": [0, 0, 2.4, 0, 0],
        "blink": [0, 0, 0, 2.6, 2.6],
    }
    for name, weights in coefficients.items():
        expression_vertices = model(expression=np.array(weights, dtype=np.float32))
        expected = expression_vertices - model.neutral
        # The former subtraction from warped would fail exactly on the
        # untouched samples, even though their input expression delta is zero.
        assert float(np.abs((expression_vertices - warped)[:3]).max()) > 0.005
        np.testing.assert_array_equal(correctives[name], expected)
        np.testing.assert_array_equal(correctives[name][:3], np.zeros((3, 3), dtype=np.float32))
        assert float(np.abs(correctives[name][3:]).max()) > 0.001

    # The independently generated pose corrective still uses the runtime
    # positions, normals and anatomy, not the unwarped expression reference.
    np.testing.assert_array_equal(correctives["flex_elbow_l"][0], np.array([0, 0, 0.01], dtype=np.float32))


def test_verified_body_pack_has_active_local_expression_correctives(capsys):
    # The same genuine runtime pack required by the existing geometry suite.
    # Missing files fail explicitly; there is no mock, download or skip here.
    asset = load_gnm_asset()
    head = asset["masks"]["head"]
    lower = (~head) & (asset["positions"][:, 1] < 1.20)
    assert int(head.sum()) > 1000
    assert int(lower.sum()) > 1000
    summary = []
    for name in ("jaw_open", "smile", "blink"):
        delta = asset["correctives"][name]
        magnitude = np.linalg.norm(delta, axis=1)
        leakage = float(magnitude[lower].max())
        active = float(magnitude[head].max())
        summary.append(f"{name}: outside-head lower max={leakage:.9f} m, head max={active:.9f} m")
        # Numerical tolerance allows float32 arithmetic but not millimetre-scale
        # neutral-warp leakage into the lower region or a dead face channel.
        assert leakage <= 2e-6, summary[-1]
        assert active > 1e-4, summary[-1]
    with capsys.disabled():
        print("GNM_EXPRESSION_INTEGRITY " + "; ".join(summary))
