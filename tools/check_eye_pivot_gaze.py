"""Read-only actual-pack comparison: neutral legacy and opt-in --eye-pivots.

No downloads, writes or image generation. Use local official Body 4.0 packs from
the SAME exporter. This checks pivot anatomy, not eyelid closure or art quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.gnm_io import actor_eye_asset, apply_morphs, load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.motion import evaluate_animation, solve_pose
from lib.scene import load_scene
from check_gnm_pack import OFFICIAL_WEIGHTS_SHA256, check_pack

GAZE = ((0, 0), (5, 3), (-5, -3), (8, -8), (-8, 8))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_original_files(legacy: Path, candidate: Path):
    """Require the only pack diff to be the append-only f32 extension."""
    for directory in (legacy, candidate):
        _, errors = check_pack(directory)
        require(not errors, "; ".join(errors))
    for name in ("parts.bin", "rig.json", "gnm_body.glb", "LICENSE.GNM.txt"):
        require((legacy / name).read_bytes() == (candidate / name).read_bytes(), f"{name} changed")
    old, new = (json.loads((d / "body.json").read_text(encoding="utf-8")) for d in (legacy, candidate))
    require(old.get("sourceWeightsSha256") == OFFICIAL_WEIGHTS_SHA256, "Not the pinned official pack")
    spec = new["chunks"].pop("eyeBindDeltas")
    require(old == new, "Existing manifest or original chunk layouts changed")
    prefix = (legacy / "body.bin").read_bytes()
    data = (candidate / "body.bin").read_bytes()
    padding = (-len(prefix)) % 4
    require(data.startswith(prefix + bytes(padding)) and spec["offset"] == len(prefix) + padding
            and len(data) == spec["offset"] + spec["bytes"], "Not an append-only extension")


def center(points):
    points = np.asarray(points, dtype=np.float64)
    avg = points.mean(axis=0)
    q = points - avg
    radii2 = np.sum(q * q, axis=1)
    return avg + np.linalg.lstsq(2 * q, radii2 - radii2.mean(), rcond=None)[0]


def posed_body(asset, state, animation, time):
    pose = evaluate_animation(animation, time)
    for name in ("left_eye", "right_eye"):
        wanted = animation["pose"][name]
        require(pose.joint(name).yaw == wanted["yaw"] and pose.joint(name).flex == wanted["flex"],
                f"{name} scripted gaze was overwritten before posing")
    joints, rotations, local, extras = solve_pose(asset, pose)
    for name in ("left_eye", "right_eye"):
        i = asset["manifest"]["jointNames"].index(name)
        wanted = animation["pose"][name]
        expected = np.deg2rad([wanted["flex"], wanted["yaw"]]).astype(np.float32)
        require(np.allclose(local[i, :2], expected, atol=1e-7, rtol=0),
                f"{name} actual FK angles differ from requested gaze")
    body = linear_blend_skin(apply_morphs(asset, state, extras), asset["joint_bind"],
                             asset["skin_index"], asset["skin_weight"], joints, rotations)
    return body, joints, rotations


def moving_pivot_check(base, new, profiles, anim, ids, sides, nonocular, other):
    # The fitted centre is not the absolute world position of a walking head.
    # Express its offset in the ocular joint's rotating frame before comparison.
    for label in ("athletic", "tall"):
        state = profiles[label]
        actor = actor_eye_asset(new, state)
        for clip in ("walk", "run"):
            reference = None
            residual = offset = 0.
            for frame in range(49):
                t = frame / 24
                angle = np.pi * t
                eyes = {"yaw": 8 * np.sin(angle), "flex": 5 * np.sin(2 * angle - .35)}
                animation = {**anim, "clip": clip, "pose": {
                    "neck": {"yaw": 14 * np.sin(angle + .5)},
                    "head": {"yaw": 15 * np.cos(angle - .2), "flex": 7 * np.sin(angle)},
                    "left_eye": eyes, "right_eye": eyes,
                }}
                body, joints, rotations = posed_body(actor, state, animation, t)
                oldbody, oldj, _ = posed_body(base, state, animation, t)
                require(np.array_equal(body[nonocular], oldbody[nonocular])
                        and np.array_equal(joints[other], oldj[other]), "Changed nonocular motion")
                diff = np.array([center(body[vertices]) for vertices in sides]) - joints[ids]
                local = np.einsum("nij,ni->nj", rotations[ids], diff)
                if reference is None:
                    reference = local
                offset = max(offset, float(np.linalg.norm(diff, axis=1).max()) * 1000)
                residual = max(residual, float(np.linalg.norm(local - reference, axis=1).max()) * 1000)
            print(f"{label}/{clip}: 49 frames, pivot offset <= {offset:.4f} mm, local drift <= {residual:.6f} mm")
            require(offset < .4 and residual < .0002, "Eye rigid-transport check failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--legacy", type=Path, required=True)
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--studio", action="store_true", help="Also check the real Studio loader and bind, with Node 22.18+")
    ap.add_argument("--motion", action="store_true", help="Check two seconds of animated head/gaze during walk and run")
    args = ap.parse_args()
    check_original_files(args.legacy, args.candidate)
    base, new = (load_gnm_asset(d) for d in (args.legacy, args.candidate))
    ids = new["eye_bind"][0]
    other = np.ones(len(base["joint_bind"]), bool)
    other[ids] = False
    nonocular = ~(new["masks"]["eye"] | new["masks"]["cornea"])
    tris = new["parts"]["cornea"].reshape(-1, 3)
    sides = [np.unique(tris[(new["positions"][tris, 0] * s > 0).all(1)]) for s in (1, -1)]
    pupils = [np.flatnonzero(new["masks"]["pupil"] & (new["positions"][:, 0] * s > 0)) for s in (1, -1)]
    require(all(len(vertices) for vertices in pupils), "Need both official pupil groups")
    scene = load_scene(ROOT / "presets/athletic_walk.json")
    ch = scene["character"]
    w = ch["morphs"]
    profiles = {
        "neutral": {}, "athletic": w, "tall": {**w, "height": 1, "limb_length": 1},
        "heavy": {**w, "weight": .8, "belly": .65}, "aged": {**w, "age": .7},
        "highmuscle": {**w, "muscle": 1}, "slouch1": {**w, "posture_slouch": 1},
        "face65": {**w, "face_depth": .65, "brow_depth": .65, "nose_projection": .65},
    }
    # Animation life is applied after joint overrides. Disable the automatic
    # saccade so the requested fixed / animated audit angles reach the rig.
    anim = {**scene["animation"], "clip": "idle", "posture": ch.get("posture"), "gait": ch.get("gait"),
            "life": {**scene["animation"].get("life", {}), "saccade": False}}
    expected = {}
    for label, state in profiles.items():
        actor = actor_eye_asset(new, state)
        expected[label] = hashlib.sha256(actor["joint_bind"].tobytes()).hexdigest()
        require(np.array_equal(actor["joint_bind"][other], base["joint_bind"][other]), "Nonocular bind changed")

        reference = pupil_ref = None
        offset = travel = excursion = 0.
        for yaw, flex in GAZE:
            fixed = {**anim, "pose": {name: {"yaw": yaw, "flex": flex} for name in ("left_eye", "right_eye")}}
            oldbody, oldj, _ = posed_body(base, state, fixed, 0.)
            body, joints, _ = posed_body(actor, state, fixed, 0.)
            require(np.array_equal(oldbody[nonocular], body[nonocular])
                    and np.array_equal(oldj[other], joints[other]), "Changed nonocular geometry")
            centres = np.array([center(body[vertices]) for vertices in sides])
            direction = np.array([body[vertices].mean(axis=0, dtype=np.float64) for vertices in pupils]) - centres
            direction /= np.linalg.norm(direction, axis=1, keepdims=True)
            if reference is None:
                reference = centres
                pupil_ref = direction
            angle = np.rad2deg(np.arccos(np.clip(np.sum(direction * pupil_ref, axis=1), -1, 1)))
            excursion = max(excursion, float(np.min(angle)))
            offset = max(offset, float(np.linalg.norm(centres - joints[ids], axis=1).max()) * 1000)
            travel = max(travel, float(np.linalg.norm(centres - reference, axis=1).max()) * 1000)
        print(f"{label}: pivot offset <= {offset:.4f} mm; center travel <= {travel:.4f} mm; "
              f"both pupils turned >= {excursion:.2f} degrees")
        require(excursion > 7.0, "A stable center is insufficient: both eyes must actually look away")
        require(offset < .4 and travel < .09, f"Ocular centre gate failed: {label}")
    if args.motion:
        moving_pivot_check(base, new, profiles, anim, ids, sides, nonocular, other)
    if args.studio:
        # Only slider values and hashes cross this local pipe, never model arrays.
        subprocess.run(["node", "--experimental-strip-types", str(ROOT / "tools/check_eye_pivot_studio.mjs"),
                        str(args.candidate.resolve())], input=json.dumps({"profiles": profiles, "expected": expected}),
                       text=True, check=True)
    print("PASS: eight real profiles, five gaze samples; not a blink, animation, or visual acceptance.")


if __name__ == "__main__":
    main()
