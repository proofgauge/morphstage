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
    with pytest.raises(ValueError):
        sample_root_velocity(lambda t: np.zeros(3), .4, np.array([1e308,0,0]))
    np.testing.assert_allclose(sample_root_velocity(lambda t: np.zeros(3), .4, np.array([1e306,0,0])), [3,0,0], atol=1e-6)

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


def test_real_gnm_hem_relative_wind_same_time_after_seek(monkeypatch, capsys):
    from lib import character, plant
    from lib.scene import load_scene
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "greek_chiton"
    scene["character"]["id"] = "relative-wind-real-observation"
    scene["character"]["wardrobe"] = {"modesty_mode":"youtube_safe","hem_length":.88}
    scene["character"]["placement"] = {"x":0,"z":0,"yaw_deg":0}
    scene["animation"].update({"clip":"walk","fps":24,"sequence":[],"pose_keys":[]})
    scene["animation"].pop("motion_source", None)
    scene["wind"] = {"strength":0,"gust":0,"turbulence":0,"direction_deg":0}
    scene["weather"] = {"rain_intensity":0,"wetness":0,"wetness_rate":0}
    with monkeypatch.context() as patch:
        patch.setattr(character,"_WIND_STATE",{})
        patch.setattr(plant,"_STATE",{})
        t = 98/120
        character.evaluate_character(scene,.65)
        sequential = character.evaluate_character(scene,t)
        character.evaluate_character(scene,.5)
        rewound = character.evaluate_character(scene,t)
        manifest=sequential["asset"]["manifest"]
        assert (manifest["vertexCount"],manifest["triangleCount"],manifest["jointCount"]) == (37105,74000,64)
        assert manifest["sourceWeightsSha256"] == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
        assert {"chiton","chiton_fold","belt"}.issubset({layer["name"] for layer in sequential["layers"]})
        assert np.linalg.norm(sequential["wind_force"]) > 0
        authored = dict(scene["animation"])
        for field in ("posture", "gait", "pose"):
            authored[field] = scene["character"].get(field)
        root_now = evaluate_animation(authored,t,motion_root=ROOT).root.astype(np.float64)
        root_prev = evaluate_animation(authored,t-1/120,motion_root=ROOT).root.astype(np.float64)
        expected_velocity = (root_now-root_prev)*120
        speed = float(np.linalg.norm(expected_velocity))
        if speed > 3:
            expected_velocity *= 3/speed
        np.testing.assert_allclose(sequential["wind_force"], -0.35*expected_velocity, atol=1e-6)
        np.testing.assert_array_equal(sequential["wind_force"], rewound["wind_force"])
        difference = np.linalg.norm(sequential["wind_force"] - rewound["wind_force"])
        with capsys.disabled():
            print("MORPHSTAGE_RELATIVE_WIND_REAL same_time_force_difference=", float(difference), "force=", sequential["wind_force"].tolist())
    # This only verifies the apparent force. Plant anchors, free-hem inertia,
    # actual shape equality, and continuous contacts are not established.
