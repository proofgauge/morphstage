"""Standalone real-GNM business-sleeve diagnostic; never a production render or anatomical claim.

Run after preparing the verified official runtime pack:
    python tools/diagnose_business_sleeve.py --json /tmp/sleeves.json --png /tmp/sleeves.png
The default prints JSON without creating an image. This tool is not a pytest gate.
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
import lib.character as character  # noqa: E402
from lib import plant  # noqa: E402
from lib.collide import source_gaps  # noqa: E402
from lib.scene import load_scene  # noqa: E402

CLIPS = ("idle", "reach", "pray_orans")
SIDES = ("left", "right")
SECTION_TARGETS = (0.2, 0.5, 0.9)
SECTION_HALF_WIDTH = 0.08  # fixed diagnostic source bin; not a quality/anatomical tolerance
ROOT_LIMIT, CUFF_LIMIT = 0.2, 0.8
DOMINANCE = 0.5  # diagnostic skin-weight grouping only


def unit(vector):
    length = float(np.linalg.norm(vector))
    if not math.isfinite(length) or length < 1e-8:
        raise ValueError("Degenerate measured arm/torso axis")
    return np.asarray(vector, dtype=np.float64) / length


def arm_chain(joints, names, side):
    return np.asarray(
        [joints[names.index(f"{side}_{joint}")] for joint in ("arm", "elbow", "hand")],
        dtype=np.float64,
    )


def arm_progress(points, chain):
    """Stable source bins along the nearest neutral upper/forearm segment."""
    points = np.asarray(points, dtype=np.float64)
    spans = np.diff(chain, axis=0)
    lengths = np.linalg.norm(spans, axis=1)
    axes = np.stack([unit(span) for span in spans])
    progress, distances = [], []
    for index, axis in enumerate(axes):
        along = (points - chain[index]) @ axis
        clipped = np.clip(along, 0.0, lengths[index])
        closest = chain[index] + clipped[:, None] * axis
        distances.append(np.sum((points - closest) ** 2, axis=1))
        progress.append((along + lengths[:index].sum()) / lengths.sum())
    # Use the unbounded projection for diagnostics beyond shoulder/wrist.
    return np.where(distances[0] <= distances[1], progress[0], progress[1])


def top_layer(layers):
    matches = [layer for layer in layers if layer["name"] == "top"]
    if len(matches) != 1 or matches[0].get("sources") is None:
        raise ValueError("Expected one real business top layer with source mapping")
    return matches[0]


def record_layer(layer, key):
    return np.asarray(layer[key], dtype=np.float64).copy()


def evaluate_case(clip, time):
    """Exactly one genuine character evaluation; capture stage arrays without mutation."""
    scene = load_scene(ROOT / "presets" / "business_portrait.json")
    scene["animation"]["clip"] = clip
    scene["wind"] = {"direction_deg": 40, "strength": 0, "gust": 0, "turbulence": 0}
    scene["weather"] = {"rain_intensity": 0, "wetness": 0}
    if scene["character"].get("placement"):
        raise ValueError("The diagnostic requires the original unplaced business preset")
    observed = {}
    skin_original = character.skin_layer
    collision_original = character.resolve_garment_collisions

    def capture_skin(layer, bind, posed_joints, posed_rot):
        result = skin_original(layer, bind, posed_joints, posed_rot)
        if layer["name"] == "top":
            observed["sources"] = np.asarray(layer["sources"], dtype=np.int64).copy()
            observed["indices"] = np.asarray(layer["indices"], dtype=np.int64).copy()
            observed["rest"] = record_layer(layer, "positions")
            observed["skinned"] = np.asarray(result, dtype=np.float64).copy()
            observed["bind_joints"] = np.asarray(bind, dtype=np.float64).copy()
            observed["skinned_joints"] = np.asarray(posed_joints, dtype=np.float64).copy()
        return result

    def capture_collision(body, normals, skin, layers, joints, joint_names):
        layer = top_layer(layers)
        if not np.array_equal(layer["sources"], observed["sources"]):
            raise ValueError("Unexpected source remapping between skinning and collision")
        observed["precollision"] = record_layer(layer, "posed")
        observed["world_joints"] = np.asarray(joints, dtype=np.float64).copy()
        observed["body"] = np.asarray(body).copy()
        observed["normals"] = np.asarray(normals).copy()
        return collision_original(body, normals, skin, layers, joints, joint_names)

    # The solver uses these imported names. Both wrappers call the original
    # once; no second expensive evaluate_character and no replacement asset.
    with patch.object(character, "_WIND_STATE", {}), patch.object(plant, "_STATE", {}), patch.object(
        character, "skin_layer", capture_skin
    ), patch.object(character, "resolve_garment_collisions", capture_collision):
        evaluated = character.evaluate_character(scene, time)
    manifest = evaluated["asset"]["manifest"]
    if (manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]) != (37105, 74000, 64) or manifest.get("sourceWeightsSha256") != "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("The verified official GNM Body 4.0 runtime pack is required")
    final = top_layer(evaluated["layers"])
    ids = observed["sources"]
    if len(set(ids.tolist())) != len(ids) or not np.array_equal(final["sources"], ids):
        raise ValueError("Source correspondence failed inside a single evaluation")
    if not np.array_equal(final["indices"], observed["indices"]):
        raise ValueError("Topology changed inside a single evaluation")
    observed["final"] = record_layer(final, "posed")
    observed["stage_joints"] = {
        "rest": observed["bind_joints"],
        "skinned": observed["skinned_joints"],
        "precollision": observed["world_joints"],
        "final": observed["world_joints"],
    }
    for stage in observed["stage_joints"]:
        if observed[stage].shape != (len(ids), 3) or not np.isfinite(observed[stage]).all():
            raise ValueError(f"Invalid actual sleeve geometry at {clip}/{stage}")
    observed["positions_by_id"] = {int(source): index for index, source in enumerate(ids)}
    observed["evaluated"] = evaluated
    return observed


def source_edges(observed):
    tris = observed["sources"][observed["indices"].reshape(-1, 3)]
    pairs = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], axis=0)
    return {tuple(map(int, pair)) for pair in np.unique(np.sort(pairs, axis=1), axis=0) if pair[0] != pair[1]}


def positions_at(observed, stage, ids):
    return observed[stage][[observed["positions_by_id"][int(source)] for source in ids]]


def skin_group(asset, side):
    names = asset["manifest"]["jointNames"]
    hand_names = {name for name in names if name == f"{side}_hand" or name.startswith(f"{side}_hand_")}
    finger_names = hand_names - {f"{side}_hand"}
    arm_names = hand_names | {f"{side}_shoulder", f"{side}_arm", f"{side}_elbow"}
    indices, weights = asset["skin_index"], asset["skin_weight"]

    def total(group):
        return np.sum(np.where(np.isin(indices, [names.index(name) for name in group]), weights, 0.0), axis=1)
    return total(arm_names), total(hand_names), total(finger_names)


def shortest_track(edges, reference, roots, cuffs):
    """One neutral-topology path, reused for every pose/stage (not a new path per pose)."""
    if not len(roots) or not len(cuffs):
        return []
    graph = {}
    for a, b in edges:
        pa, pb = positions_at(reference, "rest", [a, b])
        length = float(np.linalg.norm(pb - pa))
        if length > 1e-9:
            graph.setdefault(a, []).append((b, length))
            graph.setdefault(b, []).append((a, length))
    roots = set(int(value) for value in roots)
    cuffs = set(int(value) for value in cuffs)
    queue = [(0.0, source) for source in sorted(roots)]
    heapq.heapify(queue)
    distance = {source: 0.0 for source in roots}
    previous = {}
    while queue:
        current, vertex = heapq.heappop(queue)
        if current > distance[vertex]:
            continue
        if vertex in cuffs:
            path = [vertex]
            while path[-1] not in roots:
                path.append(previous[path[-1]])
            return list(reversed(path))
        for other, length in sorted(graph.get(vertex, [])):
            candidate = current + length
            if candidate < distance.get(other, math.inf):
                distance[other] = candidate
                previous[other] = vertex
                heapq.heappush(queue, (candidate, other))
    return []


def track_mm(points):
    if len(points) < 2:
        return None
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum() * 1000)


def widths_mm(points, chain, target):
    if len(points) < 3:
        return None
    lengths = np.linalg.norm(np.diff(chain, axis=0), axis=1)
    index = 0 if target * lengths.sum() <= lengths[0] else 1
    axis = unit(chain[index + 1] - chain[index])
    centered = points - points.mean(axis=0)
    # Width in a plane normal to the actual local arm, not global screen X.
    projected = centered - (centered @ axis)[:, None] * axis
    _, _, vectors = np.linalg.svd(projected, full_matrices=False)
    return [float(value * 1000) for value in np.ptp(projected @ vectors[:2].T, axis=0)]


def stats(values, scale=1.0):
    values = np.asarray(values, dtype=np.float64)
    if not len(values):
        return None
    if not np.isfinite(values).all():
        raise ValueError("Non-finite diagnostic measurement")
    return {
        "samples": len(values),
        "min": float(values.min() * scale),
        "median": float(np.median(values) * scale),
        "p95": float(np.percentile(values, 95) * scale),
        "max": float(values.max() * scale),
    }


def contact_mm(observed, stage, ids):
    cloth = positions_at(observed, stage, ids)
    ids = np.asarray(ids, dtype=np.int32)
    gaps = source_gaps(cloth, observed["body"], observed["normals"], ids)
    displacement = cloth - observed["body"][ids]
    tangent = displacement - gaps[:, None] * observed["normals"][ids]
    return {
        "signed_source_gap": stats(gaps, scale=1000),
        "source_separation": stats(np.linalg.norm(displacement, axis=1), scale=1000),
        "tangential_source_displacement": stats(np.linalg.norm(tangent, axis=1), scale=1000),
    }


def rig_proxy(joints, names, side):
    torso_up = unit(joints[names.index("neck")] - joints[names.index("hips")])
    chain = arm_chain(joints, names, side)
    shoulder = joints[names.index(f"{side}_shoulder")]
    proxy_segment = chain[0] - shoulder
    proxy_length = float(np.linalg.norm(proxy_segment))
    proxy_elevation = math.degrees(math.asin(float(np.clip(
        np.dot(proxy_segment / proxy_length, torso_up), -1.0, 1.0
    )))) if proxy_length >= 1e-8 else None
    return {
        "humerus_elevation_from_torso_down_deg": math.degrees(math.acos(float(np.clip(
            np.dot(unit(chain[1] - chain[0]), -torso_up), -1.0, 1.0
        )))),
        "shoulder_to_arm_segment_elevation_deg_proxy": proxy_elevation,
        "shoulder_to_arm_segment_mm": proxy_length * 1000,
        "upper_arm_joint_distance_mm": float(np.linalg.norm(chain[1] - chain[0]) * 1000),
        "forearm_joint_distance_mm": float(np.linalg.norm(chain[2] - chain[1]) * 1000),
    }


def _same_numeric_bytes(a, b):
    return (isinstance(a, np.ndarray) and isinstance(b, np.ndarray)
            and a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes())


def require_asset_correspondence(cases):
    """One source pack and exactly the same actor bind in all measured poses.

    An ocular-morph actor can be a shallow runtime view of the shared source
    pack. Require identity of EVERY non-bind source object; equal names, counts
    or checksums alone cannot authorize measurements against a different pack.
    Also check the captured bind snapshots, so neither changed body/eye pivots
    nor an in-place bind edit between poses can masquerade as correspondence.
    """
    reference = cases["idle"]
    source = reference["evaluated"]["asset"]
    reference_bind = source["joint_bind"]
    expected_capture = np.asarray(reference_bind, dtype=np.float64)
    for case in cases.values():
        asset = case["evaluated"]["asset"]
        if (set(source) != set(asset)
                or any(source[key] is not asset[key] for key in source if key != "joint_bind")
                or not _same_numeric_bytes(reference_bind, asset["joint_bind"])
                or not _same_numeric_bytes(expected_capture, case["bind_joints"])):
            raise ValueError("Asset correspondence across poses is not established")
    return source


def summarize(cases, time):
    reference = cases["idle"]
    asset = require_asset_correspondence(cases)
    names = asset["manifest"]["jointNames"]
    source_sets = {clip: set(case["sources"].tolist()) for clip, case in cases.items()}
    edge_sets = {clip: source_edges(case) for clip, case in cases.items()}
    common_ids = np.asarray(sorted(set.intersection(*source_sets.values())), dtype=np.int64)
    common_edges = set.intersection(*edge_sets.values())
    result = {
        "preset": "business_portrait.json",
        "time_seconds": time,
        "clips": list(CLIPS),
        "wind_strength_gust_turbulence": [0, 0, 0],
        "source_ids_equal_across_all_poses": all(values == source_sets["idle"] for values in source_sets.values()),
        "source_edges_equal_across_all_poses": all(values == edge_sets["idle"] for values in edge_sets.values()),
        "common_top_source_count": len(common_ids),
        "common_top_edge_count": len(common_edges),
        "per_pose": {},
        "sides": {},
        "measurement_notes": [
            "One actual GNM evaluation per pose; no replacement asset.",
            "Neutral source coordinates and skin-weight groups define fixed measurement correspondence.",
            "Skin-weight dominance and section bins are diagnostic choices, not anatomy or pass thresholds.",
            "The shoulder-to-arm segment is a rig proxy, not measured scapular or clavicular anatomy.",
            "These poses are not a time-sequenced raising/lowering trajectory or a production render.",
        ],
    }
    for clip, observed in cases.items():
        ids = np.asarray(sorted(source_sets[clip]), dtype="<i8")
        result["per_pose"][clip] = {
            "top_source_count": len(ids),
            "sorted_source_id_sha256": hashlib.sha256(ids.tobytes()).hexdigest(),
            "top_edge_count": len(edge_sets[clip]),
            "sources_added_vs_idle": len(source_sets[clip] - source_sets["idle"]),
            "sources_missing_vs_idle": len(source_sets["idle"] - source_sets[clip]),
            "rig": {side: rig_proxy(observed["world_joints"], names, side) for side in SIDES},
            "local_pose_deg": {
                name: {axis: float(getattr(joint, axis)) for axis in ("flex", "yaw", "roll")}
                for name, joint in observed["evaluated"]["pose"].joints.items()
                if name in {f"{side}_{part}" for side in SIDES for part in ("shoulder", "arm", "elbow", "hand")}
            },
        }
    for side in SIDES:
        arm_w, hand_w, finger_w = skin_group(asset, side)
        eligible = common_ids[(arm_w[common_ids] >= DOMINANCE) & (hand_w[common_ids] < DOMINANCE)]
        # Fixed source-space arc bins, unaffected by current pose/correctives.
        progress = arm_progress(asset["positions"][eligible], arm_chain(asset["joint_bind"], names, side))
        ids_set = set(eligible.tolist())
        arm_edges = sorted(pair for pair in common_edges if pair[0] in ids_set and pair[1] in ids_set)
        roots = eligible[progress <= ROOT_LIMIT]
        cuffs = eligible[(progress >= CUFF_LIMIT) & (progress <= 1.0)]
        sections = {
            str(target): eligible[np.abs(progress - target) <= SECTION_HALF_WIDTH] for target in SECTION_TARGETS
        }
        path = shortest_track(arm_edges, reference, roots, cuffs)
        side_report = {
            "common_arm_non_hand_source_count": len(eligible),
            "root_bin_count": len(roots),
            "cuff_bin_count": len(cuffs),
            "common_arm_edges": len(arm_edges),
            "fixed_source_track": path or None,
            "sections": {target: len(ids) for target, ids in sections.items()},
            "poses": {},
        }
        edge_a = [pair[0] for pair in arm_edges]
        edge_b = [pair[1] for pair in arm_edges]
        for clip, observed in cases.items():
            sorted_ids = np.asarray(sorted(source_sets[clip]), dtype=np.int64)
            pose_report = {
                "hand_dominant_top_sources": int(np.count_nonzero(hand_w[sorted_ids] >= DOMINANCE)),
                "finger_dominant_top_sources": int(np.count_nonzero(finger_w[sorted_ids] >= DOMINANCE)),
                "stages": {},
            }
            rest_edges = np.linalg.norm(
                positions_at(observed, "rest", edge_a) - positions_at(observed, "rest", edge_b), axis=1
            )
            nonzero = rest_edges > 1e-8
            for stage, stage_joints in observed["stage_joints"].items():
                chain = arm_chain(stage_joints, names, side)
                length = np.linalg.norm(
                    positions_at(observed, stage, edge_a) - positions_at(observed, stage, edge_b), axis=1
                )
                measurements = {
                    "track_arc_length_mm": track_mm(positions_at(observed, stage, path)) if path else None,
                    "common_edge_length_ratio_to_same_pose_rest": stats(length[nonzero] / rest_edges[nonzero]),
                    "section_widths_mm": {
                        target: widths_mm(positions_at(observed, stage, ids), chain, float(target))
                        for target, ids in sections.items()
                    },
                }
                if stage in {"precollision", "final"}:
                    measurements["root_contact_mm"] = contact_mm(observed, stage, roots)
                    measurements["cuff_contact_mm"] = contact_mm(observed, stage, cuffs)
                pose_report["stages"][stage] = measurements
            side_report["poses"][clip] = pose_report
        result["sides"][side] = side_report
    return result


def write_contact_sheet(cases, path):
    # Reuse the existing real-mesh diagnostic projection, not a second
    # production renderer; the evaluated arrays are exactly those measured.
    sys.path.insert(0, str(ROOT / "tests"))
    from test_gnm_visual_diagnostic import _meshes, _png, _project

    rows = []
    for clip in CLIPS:
        meshes = _meshes(cases[clip]["evaluated"])
        rows.append(np.concatenate([_project(meshes, yaw) for yaw in (0, 45)], axis=1))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(_png(np.concatenate(rows, axis=0)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", type=float, default=0.36)
    parser.add_argument("--json", type=Path, help="Optional exact JSON output file")
    parser.add_argument("--png", type=Path, help="Optional same-scale front/45-degree contact sheet")
    args = parser.parse_args()
    if not math.isfinite(args.time) or args.time < 0:
        parser.error("time must be finite and nonnegative")
    outputs = [path for path in (args.json, args.png) if path is not None]
    if len({path.resolve() for path in outputs}) != len(outputs):
        parser.error("JSON and PNG outputs must be distinct")
    if any(path.exists() or path.is_symlink() for path in outputs):
        parser.error("refusing to overwrite an existing output")
    cases = {clip: evaluate_case(clip, args.time) for clip in CLIPS}
    report = summarize(cases, args.time)
    if args.png:
        write_contact_sheet(cases, args.png)
    encoded = json.dumps(report, indent=2, allow_nan=False)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        with args.json.open("x", encoding="utf-8") as stream:
            stream.write(encoded + "\n")
    print(encoded)


if __name__ == "__main__":
    main()
