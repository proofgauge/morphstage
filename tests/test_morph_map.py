from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.character import evaluate_character  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.looks import LOOKS, apply_look, canonical_look  # noqa: E402
from lib.motion import apply_posture, evaluate_clip, pose_limp, pose_walk_cane  # noqa: E402
from lib.scene import load_scene  # noqa: E402

SPEC = json.loads((ROOT / "schema" / "morphs.json").read_text(encoding="utf-8"))
LOOK_SPEC = json.loads((ROOT / "schema" / "looks.json").read_text(encoding="utf-8"))


def test_python_tables_match_schema():
    assert SPEC["morphs"]
    assert LOOK_SPEC["looks"] == list(LOOKS)
    morphs_ts = (ROOT / "packages" / "studio" / "src" / "humanoid" / "morphs.ts").read_text(encoding="utf-8")
    assert "schema/looks.json" in morphs_ts
    for name in SPEC["morphs"]:
        assert name in morphs_ts


def test_gnm_morphs_move_vertices():
    asset = load_gnm_asset()
    rest = asset["positions"]
    for name in SPEC["morphs"]:
        posed = apply_morphs(asset, {name: 1.0})
        delta = float(np.linalg.norm(posed - rest))
        assert delta > 0.05, name


def test_posture_and_limp_are_asymmetric():
    idle = evaluate_clip("idle", 0.0)
    bent = apply_posture(idle, {"lumbar_bend": 0.8, "thoracic_stoop": 0.5, "knee_flex_l": 0.4, "knee_flex_r": 0.1})
    assert bent.joint("spine_1").flex > idle.joint("spine_1").flex + 10
    assert bent.joint("left_knee").flex > bent.joint("right_knee").flex
    limp = pose_limp(0.2, {"limp_side": "right", "limp_bias": 0.7, "hip_drop": 0.6, "stride_compensation": 0.6})
    assert abs(limp.joint("left_leg").flex - limp.joint("right_leg").flex) > 1.0
    assert abs(limp.joint("left_knee").flex - limp.joint("right_knee").flex) > 1.0
    cane = pose_walk_cane(0.2, {"cane_hand": "left"})
    assert cane.joint("left_arm").flex > 10


def test_cane_character_builds_grounded_prop():
    scene = load_scene(ROOT / "presets" / "elderly_cane_walk.json")
    evaluated = evaluate_character(scene, 0.2)
    names = [layer["name"] for layer in evaluated["layers"]]
    assert "cane" in names
    cane = next(layer for layer in evaluated["layers"] if layer["name"] == "cane")
    assert float(cane["posed"][:, 1].min()) < 0.08


def test_anatomy_maps_include_clavicle_and_sternum():
    asset = load_gnm_asset()
    assert float(asset["anatomy"]["clavicle"].max()) > 0.2
    assert float(asset["anatomy"]["sternum"].max()) > 0.2
    assert float((asset["anatomy"]["muscle"] > 0.05).mean()) > 0.08


def test_hair_stays_off_the_face_and_repeated_eval_is_stable():
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    first = evaluate_character(scene, 0.0)
    second = evaluate_character(scene, 0.0)
    assert first["hair"].shape[0] > 0
    assert float(first["hair"][:, 2].max()) < 0.22
    assert float(np.linalg.norm(second["hair"] - first["hair"])) < 1e-4


def test_looks_change_pixels():
    image = np.zeros((32, 32, 3), dtype=np.float32)
    image[..., 0] = 0.62
    image[..., 1] = 0.46
    image[..., 2] = 0.34
    image[8:24, 8:24] = (0.78, 0.62, 0.48)
    for look in ("byzantine_icon", "byzantine_mosaic", "fresco", "stained_glass", "baroque", "ukiyoe"):
        out = apply_look(image, look)
        assert out.shape == image.shape
        assert float(np.mean(np.abs(out - image))) > 0.02, look
    assert canonical_look("sacred") == "byzantine_icon"
    assert canonical_look("church") == "fresco"
    studio = np.zeros((48, 48, 3), dtype=np.float32)
    studio[..., 0] = 0.09
    studio[..., 1] = 0.10
    studio[..., 2] = 0.13
    studio[12:40, 18:30] = (0.66, 0.44, 0.31)
    mosaic = apply_look(studio, "byzantine_mosaic")
    assert float(mosaic[2, 2, 0]) > float(mosaic[2, 2, 2]) + 0.15
    assert float(np.mean(np.abs(mosaic[24, 24] - mosaic[2, 2]))) > 0.08
    fresco = apply_look(studio, "fresco")
    assert float(fresco[-2, 2].mean()) > 0.62
    baroque = apply_look(studio, "baroque")
    assert float(baroque[24, 24].mean()) > 0.08


def test_presets_load_through_blender_scene_module():
    for preset in (ROOT / "presets").glob("*.json"):
        scene = load_scene(preset)
        assert scene["character"]["resolved_skin"].startswith("#")


def test_docs_list_all_morphs_and_church_looks():
    docs = (ROOT / "docs" / "parameters.md").read_text(encoding="utf-8")
    looks = (ROOT / "docs" / "looks.md").read_text(encoding="utf-8")
    for name in SPEC["morphs"]:
        assert re.search(rf"\b{name}\b", docs)
    for look in ("byzantine_icon", "fresco", "stained_glass", "lumbar_bend", "walk_cane"):
        assert look in docs or look in looks
