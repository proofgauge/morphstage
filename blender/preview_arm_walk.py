#!/usr/bin/env python3
"""Explicit fixed-world baseline/arm-only/shoulder-rest-corrective comparison."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import morphstage_render as renderer  # noqa: E402
from lib import gnm_scene  # noqa: E402
from lib.camera import camera_location, look_height, sample_move  # noqa: E402
from lib.motion import locomotion_travel  # noqa: E402
from lib.walk_arm_preview import evaluate_arm_only_preview  # noqa: E402


def fixed_world_camera_pose(scene_doc, target_z=None):
    """One world pose for both variants, centered once at nominal mid-travel."""
    sample = sample_move(scene_doc["camera"]["move"], 0.0)
    height = look_height(scene_doc, 0.0)
    if target_z is None:
        anim = scene_doc["animation"]
        _, target_z = locomotion_travel(anim.get("clip") or "idle", float(anim["duration"]) / 2)
    target_z = float(target_z)
    if not math.isfinite(target_z):
        raise ValueError("Preview fixed world target must be finite")
    loc = camera_location(sample["orbit_deg"], sample["elevation_deg"], sample["distance"])
    # GNM +Z travel maps to Blender -Y, with height in Blender +Z.
    camera = (loc[0], loc[1] - target_z, loc[2] - 0.95 + height)
    target = (0.0, -target_z, height)
    return camera, target


def fixed_world_camera(cam_obj, scene_doc):
    # Called once, directly after camera creation. Do not keyframe camera,
    # target or lens. Initial authored orbit/elevation/distance only.
    center = os.environ.get("MORPHSTAGE_PREVIEW_TARGET_Z")
    camera, target = fixed_world_camera_pose(scene_doc, center)
    track = next((c for c in cam_obj.constraints if c.type == "TRACK_TO"), None)
    if track is None or track.target is None:
        raise RuntimeError("Comparison camera requires its authored track target")
    cam_obj.location = camera
    track.target.location = target
    cam_obj.data.lens = float(scene_doc["camera"]["focal_mm"])
    for item in (cam_obj, track.target, cam_obj.data):
        if item.animation_data is not None:
            raise RuntimeError("Fixed-world preview camera unexpectedly animated")
    print("MORPHSTAGE_PREVIEW_FIXED_CAMERA " + json.dumps({
        "camera": camera, "target": target, "lens_mm": cam_obj.data.lens,
    }, sort_keys=True))


def run():
    variant = os.environ.get("MORPHSTAGE_PREVIEW_VARIANT", "arm")
    if variant not in {"baseline", "arm", "shoulder"}:
        raise ValueError("Arm comparison variant must be baseline, arm or shoulder")
    # Camera setup is identical in both arms; baseline has no pose patch.
    with patch.object(renderer, "keyframe_camera", fixed_world_camera):
        if variant == "baseline":
            renderer.main()
            return
        angle = float(os.environ.get("MORPHSTAGE_PREVIEW_ARM_SPLAY", "8"))
        if not math.isfinite(angle) or not 0 <= angle <= 25:
            raise ValueError("Experimental arm splay must be in [0, 25] degrees")

        def preview(scene, time=0., character=None):
            result = evaluate_arm_only_preview(scene, time, character, splay_deg=angle,
                                               shoulder_corrective=variant == "shoulder")
            if variant == "shoulder":
                print("MORPHSTAGE_SHOULDER_PREVIEW_FRAME "+json.dumps({
                    "time":time, **result["shoulder_comparison"],
                }, allow_nan=False, separators=(",",":")))
            return result

        with patch.object(gnm_scene, "evaluate_character", preview):
            renderer.main()


if __name__ == "__main__":
    run()
