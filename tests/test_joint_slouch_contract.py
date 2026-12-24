from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.joint_morph_contract import slouch_endpoint, validate_joint_slouch


def test_full_endpoint_is_existing_float32_mesh_math():
    points = np.array([[.1, 1.049, .22], [-.1, 1.05, -.33],
                       [.2, 1.051, .21], [0., 1.6, -.08]], np.float32)
    prior = points.copy()
    mask = prior[:, 1] > 1.05
    y, z = prior[mask, 1] - 1.05, prior[mask, 2]
    cy, sy = np.cos(.28), np.sin(.28)
    prior[mask, 1] = 1.05 + y * cy - z * sy
    prior[mask, 2] = y * sy + z * cy
    np.testing.assert_array_equal(slouch_endpoint(points), prior)
    np.testing.assert_array_equal(slouch_endpoint(points)[:2], points[:2])
    assert not np.array_equal(prior, points)


def test_marker_is_opt_in_and_requires_the_correct_endpoint():
    bind = np.array([[0., .95, .1], [.1, 1.55, -.1]], np.float32)
    d = slouch_endpoint(bind) - bind
    old = {"posture_slouch": np.zeros_like(bind)}
    validate_joint_slouch({}, bind, old)
    validate_joint_slouch({"jointMorphSlouch": "mesh-full-endpoint-v1"}, bind, {"posture_slouch": d})
    for manifest, table in (({"jointMorphSlouch": "unknown"}, {"posture_slouch": d}),
                            ({"jointMorphSlouch": "mesh-full-endpoint-v1"}, {}),
                            ({"jointMorphSlouch": "mesh-full-endpoint-v1"}, old)):
        with pytest.raises(ValueError, match="slouch endpoint"):
            validate_joint_slouch(manifest, bind, table)
