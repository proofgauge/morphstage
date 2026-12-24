"""Sparse authentic walking side views; independent of numeric acceptance."""
from __future__ import annotations

import base64
import copy
import json

import numpy as np

from test_gnm_visual_diagnostic import ROOT, _meshes, _png, _project
from lib import character, motion, plant
from lib.scene import load_scene


def test_observe_legacy_and_candidate_walk_side_views(monkeypatch, capsys):
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "casual_tee_jeans"
    scene["character"]["id"] = "walk-recovery-visual"
    scene["character"]["placement"] = {"x": 0, "z": 0, "yaw_deg": 0}
    scene["character"]["wardrobe"] = {"modesty_mode": "youtube_safe", "fabric": "cotton"}
    scene["animation"].update({"clip": "walk", "fps": 24, "sequence": [], "pose_keys": []})
    scene["animation"].pop("motion_source", None)
    scene["wind"] = {"direction_deg": 0, "strength": 0, "gust": 0, "turbulence": 0}
    phases = (0.48, 0.62, 0.76)
    panels = []
    for legacy in (True, False):
        with monkeypatch.context() as patch:
            patch.setattr(character, "_WIND_STATE", {})
            patch.setattr(plant, "_STATE", {})
            if legacy:
                patch.setattr(motion, "_WALK_RECOVERY_LEG", motion._WALK_LEG)
                patch.setattr(motion, "_WALK_RECOVERY_KNEE", motion._WALK_KNEE)
            for phase in phases:
                observed = character.evaluate_character(copy.deepcopy(scene), motion.WALK_PERIOD * phase)
                assert observed["wardrobe"]["modesty_mode"] == "youtube_safe"
                assert {"top", "bottom"}.issubset({layer["name"] for layer in observed["layers"]})
                asset = observed["asset"]
                assert (asset["manifest"]["vertexCount"], asset["manifest"]["triangleCount"], asset["manifest"]["jointCount"]) == (37105, 74000, 64)
                hip = observed["joints"][asset["manifest"]["jointNames"].index("hips")].copy()
                hip[1] = 0
                positioned = [(label, verts - hip, indices, color)
                              for label, verts, indices, color in _meshes(observed)]
                panels.append(_project(positioned, 90))
    png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(png) <= 180_000
    with capsys.disabled():
        print("MORPHSTAGE_WALK_SIDE_SNAPSHOTS " + json.dumps({
            "status": "sparse_same_scene_observations_only",
            "panel_order": ["legacy"] * 3 + ["candidate"] * 3,
            "phases_in_each_group": phases,
            "limits": "Sparse plant sampling, pelvis-following horizontal camera, fixed ground and 2m aperture; no continuous motion or clinical acceptance.",
        }, separators=(",", ":")))
        print("MORPHSTAGE_WALK_SIDE_SNAPSHOTS_PNG " + png)
