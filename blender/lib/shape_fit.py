"""Opt-in sampled GNM skin-crossing preflight, not a clinical validity model.

The report does not modify shape, pose, animation, assets or production render
settings. It detects strict nonadjacent triangle intersections in selected
arm/torso and upper-arm/shoulder regions only.
"""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from .character import cast_members
from .gnm_io import apply_joint_morphs, apply_morphs
from .lbs import linear_blend_skin
from .meshgen import MORPH_NAMES
from .motion import evaluate_animation, solve_pose
from .scene import validate_scene_dict

ROOT = Path(__file__).resolve().parents[2]
CELL_M = .04
MAX_CELLS = 4096
MAX_SAMPLES = 120
EXAMPLES = 3
NO_CROSSING = "no_crossing_found_in_checked_scope"
INVALID = "invalid_in_checked_scope"


def _segment_hits(start, end, triangles):
    """Strict segment-to-interior crossing, in metres; vectorized both ways."""
    first, second = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    direction = end - start
    cross = np.cross(direction, second)
    det = np.einsum("ij,ij->i", first, cross)
    ok = np.abs(det) > 1e-12
    inv = np.divide(1., det, out=np.zeros_like(det), where=ok)
    offset = start - triangles[:, 0]
    u = np.einsum("ij,ij->i", offset, cross) * inv
    q = np.cross(offset, first)
    v = np.einsum("ij,ij->i", q, np.broadcast_to(direction, q.shape)) * inv
    t = np.einsum("ij,ij->i", second, q) * inv
    eps = 1e-6
    return ok & (u > eps) & (v > eps) & (u+v < 1-eps) & (t > eps) & (t < 1-eps)


def _cells(lower, upper):
    # Python ints avoid int64 overflow from unusually translated input.
    lo = tuple(math.floor(float(x) / CELL_M) for x in lower)
    hi = tuple(math.floor(float(x) / CELL_M) for x in upper)
    if math.prod(b-a+1 for a, b in zip(lo, hi)) > MAX_CELLS:
        return None
    return ((x, y, z) for x in range(lo[0], hi[0]+1)
            for y in range(lo[1], hi[1]+1) for z in range(lo[2], hi[2]+1))


def strict_crossing_pairs(body, triangles, first_mask, second_mask):
    """Canonical unique face-id pairs, excluding shared vertices and coplanar contact.

    Every overlapping closed AABB shares at least one bucket. Oversized
    triangles use exact AABB scanning, not a truncated spatial search.
    """
    body = np.asarray(body, dtype=np.float64)
    raw_triangles = np.asarray(triangles)
    if (body.ndim != 2 or body.shape[1] != 3 or not np.isfinite(body).all()
            or raw_triangles.ndim != 2 or raw_triangles.shape[1] != 3
            or raw_triangles.dtype.kind not in "iu" or np.any(raw_triangles < 0)
            or np.any(raw_triangles >= len(body))):
        raise ValueError("Invalid or non-finite skin geometry")
    triangles = raw_triangles.astype(np.int64, copy=False)
    first_mask, second_mask = np.asarray(first_mask, bool), np.asarray(second_mask, bool)
    if first_mask.shape != (len(triangles),) or second_mask.shape != first_mask.shape:
        raise ValueError("Face selection must match the skin topology")
    if not len(body):
        return []
    pos = body[triangles] - body[0]
    lower, upper = pos.min(axis=1), pos.max(axis=1)
    if not np.isfinite(lower).all() or not np.isfinite(upper).all():
        raise ValueError("Skin geometry outside numeric range")
    second_ids = np.flatnonzero(second_mask)
    buckets = defaultdict(list)
    oversized = []
    for face in second_ids:
        cells = _cells(lower[face], upper[face])
        if cells is None:
            oversized.append(int(face))
        else:
            for cell in cells:
                buckets[cell].append(int(face))

    pairs = set()
    for face in np.flatnonzero(first_mask):
        cells = _cells(lower[face], upper[face])
        if cells is None:
            candidates = second_ids
        else:
            ids = set(oversized)
            for cell in cells:
                ids.update(buckets.get(cell, ()))
            if not ids:
                continue
            candidates = np.fromiter(sorted(ids), dtype=np.int64)
        candidates = candidates[(lower[candidates] <= upper[face]).all(axis=1)
                                & (upper[candidates] >= lower[face]).all(axis=1)]
        candidates = candidates[~np.isin(triangles[candidates], triangles[face]).any(axis=1)]
        if not len(candidates):
            continue
        p, q = pos[face], pos[candidates]
        hits = np.zeros(len(candidates), bool)
        target = np.broadcast_to(p, q.shape)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            hits |= _segment_hits(p[a], p[b], q)
            hits |= _segment_hits(q[:, a], q[:, b], target)
        pairs.update(tuple(sorted((int(face), int(other)))) for other in candidates[hits])
    return sorted(pairs)


class SkinFitProbe:
    """Skin face IDs and checks remain fixed across shape/pose changes."""

    def __init__(self, asset):
        self.triangles = asset["parts"]["skin"].reshape(-1, 3)
        names = asset["manifest"]["jointNames"]
        weights = asset["skin_weight"]
        indices = asset["skin_index"]

        def face_weight(group):
            joints = [names.index(name) for name in group]
            vertex_weight = np.sum(np.where(np.isin(indices, joints), weights, 0.), axis=1)
            return vertex_weight[self.triangles].mean(axis=1)

        side_x = asset["positions"][self.triangles].mean(axis=1)[:, 0]
        core = face_weight(("hips", "spine_1", "spine_2", "spine_3"))
        self.scopes = {}
        for side, sign in (("left", 1), ("right", -1)):
            same_side = side_x * sign >= 0
            limb = face_weight((side+"_arm", side+"_elbow"))
            upper = face_weight((side+"_arm",))
            shoulder = face_weight((side+"_shoulder",))
            arm = (limb >= .5) & same_side
            torso = (core >= .5) & (limb < .15) & same_side
            mixed_shoulder = (upper < .99) & (shoulder > .25) & (upper > .15) & same_side
            upper_arm = (upper >= .99) & same_side
            self.scopes[(side, "arm_torso")] = arm, torso
            self.scopes[(side, "upper_arm_shoulder")] = upper_arm, mixed_shoulder
        if any(not a.any() or not b.any() for a, b in self.scopes.values()):
            raise ValueError("Skin pack does not provide the required checked regions")

    def check(self, body):
        result = {}
        for (side, region), (a, b) in self.scopes.items():
            pairs = strict_crossing_pairs(body, self.triangles, a, b)
            result.setdefault(side, {})[region] = {
                "crossing_pairs": len(pairs),
                "face_examples": [list(pair) for pair in pairs[:EXAMPLES]],
            }
        return result


def _validated_scene(scene):
    """Do not let renderer's normalizer hide invalid numeric cast overrides."""
    if not isinstance(scene, dict):
        raise ValueError("Scene must be an object")
    primary = scene.get("character")
    overrides = scene.get("characters") or []
    if not isinstance(primary, dict) or not isinstance(overrides, list):
        raise ValueError("Invalid character or cast")
    ignored = set()
    for member in [primary, *overrides]:
        if not isinstance(member, dict):
            raise ValueError("Invalid cast member")
        controls = member.get("morphs", {})
        if controls is None and member is not primary:
            controls = {}
        if not isinstance(controls, dict):
            raise ValueError("Invalid morph controls")
        for name, value in controls.items():
            if not isinstance(name, str):
                raise ValueError("Morph names must be strings")
            if name not in MORPH_NAMES:
                ignored.add(name)
            elif type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"Morph {name} must be finite and in [0, 1]; not clamped")
    return validate_scene_dict(scene), ignored


def sample_times(animation, samples=5, times=None):
    fps, duration = animation.get("fps"), animation.get("duration")
    if (type(fps) not in (int, float) or not math.isfinite(fps) or fps != int(fps)
            or fps < 1 or type(duration) not in (int, float)
            or not math.isfinite(duration) or duration <= 0
            or not math.isfinite(duration * fps)):
        raise ValueError("Scene animation must have positive finite duration and integer fps")
    frames = max(1, int(round(duration*fps)))
    if times is not None:
        times = list(times)
        if not 1 <= len(times) <= MAX_SAMPLES or any(
            type(t) not in (int, float) or not math.isfinite(t) or not 0 <= t < duration
            for t in times
        ):
            raise ValueError(f"Time samples must be between zero (inclusive) and duration (exclusive); 1–{MAX_SAMPLES} samples")
        return sorted(set(float(t) for t in times))
    if type(samples) is not int or not 1 <= samples <= MAX_SAMPLES:
        raise ValueError(f"Samples must be in [1, {MAX_SAMPLES}]")
    count = min(samples, frames)
    if count == 1:
        return [0.]
    return [round(i * (frames-1)/(count-1))/fps for i in range(count)]


def _posed_body(asset, morphs, bind, animation, time, motion_root):
    # Same body FK, correctives and LBS as evaluate_character, before rigid
    # root orientation/plant/placement. No clothing, wind or plant state touched.
    pose = evaluate_animation(animation, time, motion_root=motion_root)
    joints, rotations, _, correctives = solve_pose(asset, pose, bind)
    rest = apply_morphs(asset, morphs, correctives)
    return linear_blend_skin(rest, bind, asset["skin_index"], asset["skin_weight"], joints, rotations)


def analyze_scene_shape(scene, asset, *, samples=5, times=None, motion_root=ROOT):
    """Return a JSON-ready report on actual renderer body shape and sampled pose.

    Invalid means a confirmed strict crossing here. A clean result is NOT a
    whole-body, continuous-time, cloth, foot support or medical certification.
    """
    scene, ignored = _validated_scene(scene)
    animation = scene["animation"]
    times = sample_times(animation, samples, times)
    probe = SkinFitProbe(asset)
    warnings = [
        "Only same-side arm/torso and upper-arm/mixed-shoulder nonadjacent skin-face crossings are checked.",
        "Coplanar, edge and vertex contacts, degenerate triangles, enclosed skin without a crossing, other body regions, garment/hair/ground/other actors, and unsampled frames are not checked.",
        "Audio-driven jaw motion is not evaluated.",
    ]
    if ignored:
        warnings.append("Renderer ignores unknown base morph controls: " + ", ".join(sorted(ignored)))
    if animation.get("morph_keys"):
        warnings.append("Current GNM renderer does not apply animation.morph_keys; only the loaded base morphs are checked.")
    if animation.get("motion_source") and not animation.get("pose_keys"):
        source = Path(animation["motion_source"])
        if not source.is_absolute():
            source = Path(motion_root) / source
        if source.suffix.lower() != ".bvh" or not source.exists():
            warnings.append("Local BVH motion source unavailable/unsupported; renderer fallback motion is checked instead.")
    joint_mode = "morph_aware" if asset.get("joint_morphs") else "legacy_fixed_bind"
    if joint_mode == "legacy_fixed_bind":
        warnings.append("Legacy fixed bind pack: result applies to this pack, not a morph-aware joint export.")
    members = []
    invalid = False
    for index, member in enumerate(cast_members(scene)):
        morphs = member["morphs"]
        bind = apply_joint_morphs(asset, morphs)
        member_anim = {**animation, **{key: member.get(key) for key in ("pose", "gait", "posture")}}
        observations = []
        # Rest is a separate bind-shape observation, not an extra animation frame.
        for t in [None, *times]:
            body = (apply_morphs(asset, morphs) if t is None
                    else _posed_body(asset, morphs, bind, member_anim, t, motion_root))
            regions = probe.check(body)
            has_crossing = any(region["crossing_pairs"] for side in regions.values() for region in side.values())
            invalid |= has_crossing
            observations.append({"phase": "bind_rest" if t is None else "animation",
                                 "time_s": t, "status": INVALID if has_crossing else NO_CROSSING,
                                 "regions": regions})
        members.append({"index": index, "id": str(member.get("id") or f"cast_{index}"),
                        "morphs": morphs, "observations": observations})
    return {
        "schema": "morphstage.shape-fit.v1", "status": INVALID if invalid else NO_CROSSING,
        "joint_binding": joint_mode,
        "source_weights_sha256_declared": asset["manifest"].get("sourceWeightsSha256"),
        "clip": animation.get("clip"), "sample_times_s": times, "warnings": warnings, "members": members,
    }
