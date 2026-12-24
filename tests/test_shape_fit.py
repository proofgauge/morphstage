"""Shape-fit detection and unchanged requested shape/renderer semantics."""
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

from lib import character
from lib.gnm_io import apply_joint_morphs, load_gnm_asset
from lib.scene import load_scene
from lib.shape_fit import (
    INVALID, NO_CROSSING, SkinFitProbe, _posed_body, analyze_scene_shape,
    sample_times, strict_crossing_pairs,
)
from test_morph_joint_bind import profiles, segment_hits


def test_crossing_witness_strict_and_canonical():
    body = np.array([[0, 0, 0], [.10, 0, 0], [0, .10, 0],
                     [.02, .02, -.04], [.02, .02, .04], [.07, .02, .04]])
    tri = np.arange(6).reshape(2, 3)
    first, second = [True, False], [False, True]
    assert strict_crossing_pairs(body, tri, first, second) == [(0, 1)]
    assert strict_crossing_pairs(body, tri, second, first) == [(0, 1)]
    assert strict_crossing_pairs(body, tri, [True, True], [True, True]) == [(0, 1)]
    # Crossings at a grid boundary and with oversized AABB fallback.
    for scale in (1., 1000.):
        moved = body * scale + [.039, -.04, .08]
        assert strict_crossing_pairs(moved, tri, first, second) == [(0, 1)]
    # Shared vertices, coplanar overlap, touching an edge, separate triangles.
    shared = tri.copy(); shared[1, 2] = 0
    assert strict_crossing_pairs(body, shared, first, second) == []
    flat = body.copy(); flat[:, 2] = 0
    assert strict_crossing_pairs(flat, tri, first, second) == []
    edge = body.copy(); edge[3:, 1] = 0
    assert strict_crossing_pairs(edge, tri, first, second) == []
    apart = body.copy(); apart[3:, 2] += 1.
    assert strict_crossing_pairs(apart, tri, first, second) == []


def _brute(body, tri, first, second):
    p = body[tri]
    pairs = set()
    for a in np.flatnonzero(first):
        for b in np.flatnonzero(second):
            if np.isin(tri[a], tri[b]).any():
                continue
            if any(segment_hits(left[i], left[j], right[None])[0]
                   for left, right in ((p[a], p[b]), (p[b], p[a]))
                   for i, j in ((0, 1), (1, 2), (2, 0))):
                pairs.add(tuple(sorted((int(a), int(b)))))
    return sorted(pairs)


def test_acceleration_matches_brute_force():
    rng = np.random.default_rng(1234)
    body = rng.uniform(-.1, .1, size=(36, 3))
    tri = np.arange(36).reshape(12, 3)
    a, b = np.arange(12) < 7, np.arange(12) >= 5
    expected = _brute(body, tri, a, b)
    assert expected
    assert strict_crossing_pairs(body, tri, a, b) == expected
    assert strict_crossing_pairs(body + [.8, -.12, .119], tri, a, b) == expected


def test_invalid_geometry_is_error_not_clean_report():
    tri = np.arange(6).reshape(2, 3)
    bad = np.zeros((6, 3)); bad[0, 0] = np.nan
    with pytest.raises(ValueError, match="geometry"):
        strict_crossing_pairs(bad, tri, [True, False], [False, True])
    with pytest.raises(ValueError, match="geometry"):
        strict_crossing_pairs(np.zeros((6, 3)), tri + 1, [True, False], [False, True])


def test_sampling_and_bounds():
    animation = {"fps": 24, "duration": 1.}
    assert sample_times(animation, 5) == [0, 6/24, 12/24, 17/24, 23/24]
    assert sample_times(animation, 1) == [0.]
    assert sample_times({"fps": 24, "duration": .01}, 5) == [0.]
    assert sample_times(animation, times=[.36, 0, .36]) == [0, .36]
    for bad in ([1.], [float("nan")], [-.01], [], [0.]*121):
        with pytest.raises(ValueError):
            sample_times(animation, times=bad)
    with pytest.raises(ValueError):
        sample_times({"fps": 0, "duration": 1.})


@pytest.fixture(scope="module")
def real():
    asset = load_gnm_asset()
    # Legacy packs remain supported by the checker; exact corrected counts
    # below specifically exercise the separate official joint-aware candidate.
    if not asset["joint_morphs"]:
        pytest.skip("Re-export official joint-aware GNM pack to run fitted-shape regressions")
    return asset


def test_actual_valid_and_invalid_cast_without_edit(real):
    asset = real
    p = profiles(asset)
    scene = load_scene(ROOT / "presets/studio_turntable.json")
    scene["character"]["morphs"] = p["default"]
    scene["characters"] = [
        {"id": "short", "morphs": p["short_heavy"]},
        {"id": "tall", "morphs": p["tall_feminine"]},
        {"id": "broad", "morphs": p["broad_muscular"]},
        {"id": "heavy_without_belly", "morphs": {**p["short_heavy"], "belly": 0.}},
    ]
    scene["animation"]["clip"] = "walk"
    before = deepcopy(scene)
    body_before = asset["positions"].copy()
    report = analyze_scene_shape(scene, asset, times=[.36], motion_root=ROOT)
    assert report["status"] == INVALID
    assert report["joint_binding"] == "morph_aware"
    assert scene == before
    np.testing.assert_array_equal(asset["positions"], body_before)
    short, tall, broad, heavy = report["members"]
    assert short["morphs"] == p["short_heavy"]
    assert tall["morphs"] == p["tall_feminine"]
    assert [x["id"] for x in (short, tall, broad, heavy)] == ["short", "tall", "broad", "heavy_without_belly"]
    rest, walk = short["observations"]
    assert rest["phase"] == "bind_rest" and rest["time_s"] is None
    assert walk["time_s"] == .36 and walk["phase"] == "animation"
    assert rest["regions"]["left"]["arm_torso"]["crossing_pairs"] == 53
    assert walk["regions"]["left"]["arm_torso"]["crossing_pairs"] == 57
    assert walk["regions"]["right"]["arm_torso"]["crossing_pairs"] == 51
    assert walk["regions"]["left"]["upper_arm_shoulder"]["crossing_pairs"] == 19
    assert broad["observations"][1]["regions"]["right"]["arm_torso"]["crossing_pairs"] == 39
    assert broad["observations"][1]["regions"]["right"]["upper_arm_shoulder"]["crossing_pairs"] == 2
    assert len(walk["regions"]["left"]["arm_torso"]["face_examples"]) == 3
    assert all(o["status"] == NO_CROSSING for c in (tall, heavy) for o in c["observations"])
    # Pick a valid raised posture of the invalid bind shape. A clear pose
    # must not conceal the rest-shape problem or imply all motion is valid.
    scene["characters"] = [{"id": "short", "morphs": p["short_heavy"]}]
    scene["animation"]["clip"] = "pray_orans"
    report = analyze_scene_shape(scene, asset, times=[.36], motion_root=ROOT)
    assert report["status"] == INVALID
    assert [o["status"] for o in report["members"][0]["observations"]] == [INVALID, NO_CROSSING]


def test_no_silent_invalid_cast_clamp(real):
    scene = load_scene(ROOT / "presets/studio_turntable.json")
    scene["characters"] = [{"id": "bad", "morphs": {"weight": 1.1}}]
    with pytest.raises(ValueError, match="not clamped"):
        analyze_scene_shape(scene, real, times=[0.])
    scene["characters"][0]["morphs"]["weight"] = float("nan")
    with pytest.raises(ValueError, match="not clamped"):
        analyze_scene_shape(scene, real, times=[0.])


def test_exact_body_path_matches_renderer_before_orientation(real):
    class Capture(Exception):
        pass

    scene = load_scene(ROOT / "presets/studio_turntable.json")
    scene["character"]["morphs"] = profiles(real)["tall_feminine"]
    scene["animation"]["clip"] = "pray_orans"
    morphs = scene["character"]["morphs"]
    animation = {**scene["animation"], **{key: scene["character"].get(key) for key in ("posture", "pose", "gait")}}
    original = character.linear_blend_skin

    def capture(*args, **kwargs):
        raise Capture(original(*args, **kwargs))

    with patch.object(character, "get_asset", lambda: real), patch.object(character, "linear_blend_skin", capture):
        with pytest.raises(Capture) as captured:
            character.evaluate_character(scene, .36)
    actual = _posed_body(real, morphs, apply_joint_morphs(real, morphs), animation, .36, ROOT)
    np.testing.assert_array_equal(actual, captured.value.args[0])
