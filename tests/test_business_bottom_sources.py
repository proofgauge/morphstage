from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.wardrobe import build_wardrobe, resolve_wardrobe  # noqa: E402


def test_business_bottom_distinguishes_same_height_hand_and_leg_sources():
    # Coincident triangle patches: only rig influences (and one skin flag)
    # differ. This is a selector contract probe, not a substitute GNM asset.
    names = [
        "hips", "spine_3", "left_arm", "right_arm", "left_hand", "right_hand",
        "right_elbow", "left_hand_index_1", "left_leg", "left_elbow", "left_shoulder", "right_shoulder",
    ]
    influences = [
        [(8, 1.)],                        # leg
        [(5, 1.)],                        # hand
        [(6, .3), (7, .3), (0, .4)],      # summed upper .6, no dominant single joint
        [(7, .5), (0, .5)],               # upper/hips tie
        [(0, .75), (3, .25)],              # pelvis-dominated
        [(8, 1.)],                        # incomplete skin triangle
    ]
    count = 3 * len(influences)
    positions = np.tile(
        np.array([[.08, .60, .04], [.13, .60, .04], [.1, .63, .04]], dtype=np.float32),
        (len(influences), 1),
    )
    normals = np.tile(np.array([[0, 0, 1]], dtype=np.float32), (count, 1))
    skin_index = np.zeros((count, 4), dtype=np.uint16)
    skin_weight = np.zeros((count, 4), dtype=np.float32)
    skin = np.ones(count, dtype=bool)
    for face, entries in enumerate(influences):
        for i, (joint, weight) in enumerate(entries):
            skin_index[3 * face:3 * face + 3, i] = joint
            skin_weight[3 * face:3 * face + 3, i] = weight
    skin[-1] = False
    original_skin = skin.copy()
    bind = np.zeros((len(names), 3), dtype=np.float32)
    bind[0, 1], bind[1, 1] = 1.0, 1.3
    bind[2], bind[9], bind[4] = [.18,1.45,0], [.43,1.31,0], [.68,1.17,0]
    bind[3], bind[6], bind[5] = [-.18,1.45,0], [-.43,1.31,0], [-.68,1.17,0]
    bind[10], bind[11] = [.12,1.45,0], [-.12,1.45,0]
    asset = {
        "manifest": {"jointNames": names}, "joint_bind": bind, "positions": positions,
        "skin_index": skin_index, "skin_weight": skin_weight,
        "indices": np.arange(count, dtype=np.uint32),
        "masks": {"skin": skin}, "normals": normals,
    }

    def sources(outfit):
        layers = build_wardrobe(asset, positions, resolve_wardrobe({"outfit": outfit}))
        return next(layer["sources"] for layer in layers if layer["name"] == "bottom")

    np.testing.assert_array_equal(sources("business_suit"), [0, 1, 2, 12, 13, 14])
    np.testing.assert_array_equal(sources("casual_tee_jeans"), np.arange(15))
    np.testing.assert_array_equal(skin, original_skin)
