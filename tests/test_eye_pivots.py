"""Numbers only: these synthetic pivot fixtures are not a body or visual evidence."""
import numpy as np
from blender.lib.gnm_io import actor_eye_asset


def test_legacy_identity_and_nonaccumulating_actor_eye_bind():
    base = np.arange(12, dtype=np.float32).reshape(4, 3)
    cache = {"joint_bind": base, "manifest": {"morphs": ["height", "face_depth"]}}
    assert actor_eye_asset(cache, {"height": 1}) is cache
    delta = np.arange(1, 13, dtype=np.float32).reshape(2, 2, 3)
    cache["eye_bind"] = ([3, 1], delta, base)
    actor = actor_eye_asset(cache, {"height": .5, "face_depth": .25})
    assert np.array_equal(actor["joint_bind"], [[0, 1, 2], [0, 1, 2], [6, 7, 8], [6, 7, 8]])
    assert np.array_equal(actor_eye_asset(actor, {})["joint_bind"], base)
    assert np.array_equal(actor_eye_asset(actor, {"height": .5, "face_depth": .25})["joint_bind"], actor["joint_bind"])
    assert np.array_equal(cache["joint_bind"], np.arange(12).reshape(4, 3))
