"""Local-only actual GNM chiton pose-envelope evidence, no cloth simulation.

Explicit diagnostic. Never upload the derived cache (or source model weights).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tests")]
from lib import character  # noqa: E402
from lib.chiton_lower import SPEC, LOWER_JOINTS  # noqa: E402
from lib.chiton_dynamics_experiment import ChitonCloth, DT, STRETCH, SHEAR, MAX_ACTIVE_STRETCH  # noqa: E402
from lib.collide import BODY_CLEARANCE  # noqa: E402
import diagnose_chiton_dynamics as diagnostic  # noqa: E402

OFFICIAL_SHA = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
# Predeclared actual poses; independent resets, not a cloth playback sequence.
POSE_TIMES = (0., .27, .36, .55, .65, 98 / 120, .95, 1.08)
ANCHOR_TIME = .55
TOL = 1e-10


def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def array_description(x):
    x = np.ascontiguousarray(x)
    if x.dtype.hasobject:
        raise ValueError("Object arrays are forbidden")
    return {"shape": list(x.shape), "dtype": x.dtype.str,
            "sha256": hashlib.sha256(x.tobytes()).hexdigest()}


def exact(a, b, name):
    left, right = array_description(a), array_description(b)
    if left != right:
        raise RuntimeError(f"Same-state full/pre mismatch: {name}")
    return left


def collect(time_s, full):
    """Use the existing actual fixture and identical private-state reset.

    Capture real resolver inputs. In pre-only mode the resolver's downstream
    garment corrections are not evaluated; this does NOT change the body
    production path upstream. The full vs pre test below proves the concrete
    same-state contract before collecting any range samples.
    """
    captured = []
    original = character.resolve_garment_collisions

    def observe(body, normals, skin, layers, joints, names):
        if len(captured):
            raise RuntimeError("Expected one actual resolver call")
        lower = next(q for q in layers if q["name"] == "chiton_lower")
        captured.append({"body": body.copy(), "normals": normals.copy(),
                         "skin": np.asarray(skin).astype(bool).copy(),
                         "joints": joints.copy(), "pre": lower["posed"].copy(),
                         "rest": lower["positions"].copy(), "indices": lower["indices"].copy()})
        return original(body, normals, skin, layers, joints, names) if full else layers

    started = time.perf_counter()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(diagnostic, "ORIGIN_S", time_s)
        mp.setattr(character, "resolve_garment_collisions", observe)
        inputs, frames, results = diagnostic._record_actual(mp, 0, {0})
    if len(captured) != 1:
        raise RuntimeError("Missing actual resolver inputs")
    data = captured[0]
    result = results[0]
    frame = frames[0]
    rest, indices, initial, pins = inputs
    exact(rest, data["rest"], "actual rest input")
    exact(indices, data["indices"], "actual lower topology")
    # Identity placement arithmetic can normalize signed zero; compare the
    # returned body full/pre bytes separately, not returned vs resolver input.
    np.testing.assert_array_equal(result["body"], data["body"])
    data["returned_body"] = result["body"].copy()
    if not np.array_equal(np.asarray(result["pose"].orient), np.zeros(3)):
        raise RuntimeError("This upright pelvis section diagnostic excludes extra root orientation")
    asset = result["asset"]
    manifest = asset["manifest"]
    if (manifest.get("sourceWeightsSha256") != OFFICIAL_SHA or
            (manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]) != (37105, 74000, 64)):
        raise RuntimeError("Actual official body identity mismatch")
    data.update(time_s=time_s, seconds=time.perf_counter() - started, asset=asset,
                hip=frame.hip, rotation=frame.hip_rotation, pins=pins,
                anchors=frame.anchored_positions, post=initial,
                pose_root=result["pose"].root.copy(), pose_support=result["pose"].support,
                wind_force=result["wind_force"].copy())
    return data


def verify_full_pre(full, fast):
    compared = {}
    for key in ("body", "returned_body", "normals", "skin", "joints", "rest", "indices", "pre", "hip", "rotation", "pins", "pose_root", "wind_force"):
        compared[key] = exact(full[key], fast[key], key)
    if full["pose_support"] != fast["pose_support"]:
        raise RuntimeError("Same-state full/pre support mismatch")
    compared["pose_support"] = full["pose_support"]
    compared["post_full_waist_vs_pre_fast"] = exact(full["anchors"], fast["anchors"], "post full / pre fast waist")
    np.testing.assert_array_equal(fast["pre"], fast["post"])
    compared["fast_lower_output"] = array_description(fast["post"])
    return compared


def local(points, data):
    return (np.asarray(points, dtype=np.float64) - data["hip"]) @ data["rotation"]


def convex_hull(points):
    """Planar monotonic chain; no new numerical/geometric dependency."""
    unique = sorted(set((float(x), float(z)) for x, z in points))
    if len(unique) < 3:
        return np.asarray(unique, dtype=np.float64).reshape(-1, 2)

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def half(vertices):
        out = []
        for q in vertices:
            while len(out) >= 2 and cross(out[-2], out[-1], q) <= 0:
                out.pop()
            out.append(q)
        return out

    return np.asarray(half(unique)[:-1] + half(reversed(unique))[:-1], dtype=np.float64)


def perimeter(points):
    if len(points) < 2:
        return 0.
    points = np.asarray(points, dtype=np.float64)
    return float(np.linalg.norm(points - np.roll(points, -1, axis=0), axis=1).sum())


def section_edges(body, triangles, level_y):
    """Actual triangle-edge intersections with a pelvis-local horizontal plane.

    Return only projected crossing points and original source edge IDs.
    Exact coplanar edges yield both endpoints. No artificial fallback ring.
    """
    ys = body[triangles, 1]
    relevant = triangles[(ys.min(axis=1) <= level_y + TOL) & (ys.max(axis=1) >= level_y - TOL)]
    if not len(relevant):
        return np.zeros((0, 2), dtype=np.float64), np.zeros((0, 2), dtype=np.int32)
    edges = np.concatenate([relevant[:, [0, 1]], relevant[:, [1, 2]], relevant[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    a, b = body[edges[:, 0]], body[edges[:, 1]]
    ya, yb = a[:, 1] - level_y, b[:, 1] - level_y
    coplanar = (np.abs(ya) <= TOL) & (np.abs(yb) <= TOL)
    crosses = (((ya <= TOL) & (yb >= -TOL)) | ((yb <= TOL) & (ya >= -TOL))) & ~coplanar
    crosses &= np.abs(yb - ya) > TOL
    selected = np.flatnonzero(crosses)
    u = np.clip(-ya[selected] / (yb[selected] - ya[selected]), 0, 1)
    crossing = a[selected] + (b[selected] - a[selected]) * u[:, None]
    points = np.concatenate((crossing[:, [0, 2]], a[coplanar][:, [0, 2]], b[coplanar][:, [0, 2]]))
    source_edges = np.concatenate((edges[selected], edges[coplanar], edges[coplanar]))
    return points.astype(np.float64, copy=False), source_edges.astype(np.int32, copy=False)


def row_diagnostic(rest_row, pre_row, sections, directions):
    """Conditional horizontal-section material diagnostic, not cloth feasibility."""
    material = perimeter(rest_row)
    if not math.isfinite(material) or material <= TOL:
        raise ValueError("Invalid material row circumference")
    pre_xz = pre_row[:, [0, 2]]
    hull = convex_hull(sections)
    report = {"row_plane_y_m": float(np.median(pre_row[:, 1])),
              "pre_row_y_span_m": float(np.ptp(pre_row[:, 1])),
              "material_row_perimeter_m": material,
              "material_allowed_1_08_m": MAX_ACTIVE_STRETCH * material,
              "pre_3d_perimeter_m": perimeter(pre_row),
              "pre_xz_perimeter_m": perimeter(pre_xz),
              "section_points": len(sections), "hull_points": len(hull)}
    if len(hull) < 3:
        report.update(status="insufficient_section", cleared_hull_perimeter_m=None,
                      required_over_material=None, remaining_allowance_m=None,
                      max_directional_deficit_m=None, max_deficit_direction_rad=None)
        return report
    # Perimeter of a convex hull expanded isotropically by r = P + 2*pi*r.
    required = perimeter(hull) + 2 * math.pi * BODY_CLEARANCE
    deficit = (hull @ directions.T).max(axis=0) + BODY_CLEARANCE - (pre_xz @ directions.T).max(axis=0)
    k = int(np.argmax(deficit))
    slack = MAX_ACTIVE_STRETCH * material - required
    report.update(status="conditional_plane_deficit" if slack < 0 else "conditional_length_bound_satisfied",
                  cleared_hull_perimeter_m=required, required_over_material=required / material,
                  remaining_allowance_m=slack, max_directional_deficit_m=float(deficit[k]),
                  max_deficit_direction_rad=float(math.atan2(directions[k, 1], directions[k, 0])))
    return report


def collect_sections(data, reference_rest, directions):
    asset, skin = data["asset"], data["skin"]
    names = asset["manifest"]["jointNames"]
    ids = [names.index(name) for name in LOWER_JOINTS if name in names]
    lower = (asset["skin_weight"] * np.isin(asset["skin_index"], ids)).sum(axis=1) >= SPEC["lower_weight_min"]
    # Include skin triangles with any lower-tagged vertex to preserve mixed
    # boundary triangles. Do not accidentally include the hanging hands.
    original = asset["indices"].reshape(-1, 3)
    triangles = original[skin[original].all(axis=1) & lower[original].any(axis=1)]
    actual = local(data["body"], data)
    pre = local(data["pre"], data)
    n = SPEC["segments"]
    rr = reference_rest.reshape(SPEC["stacks"] + 1, n, 3)
    pr = pre.reshape(rr.shape)
    points, edges, reports = [], [], []
    for row, (rest_row, pre_row) in enumerate(zip(rr, pr, strict=True)):
        y = float(np.median(pre_row[:, 1]))
        section, edge = section_edges(actual, triangles, y)
        report = row_diagnostic(rest_row, pre_row, section, directions)
        reports.append({"row": row, **report})
        points.append(section)
        edges.append(edge)
    return pre, points, edges, reports, len(triangles)


def write_cache(out: Path):
    full = collect(ANCHOR_TIME, True)
    fast = collect(ANCHOR_TIME, False)
    equivalence = verify_full_pre(full, fast)
    print(json.dumps({"same_state_full_pre_exact": True, "full_seconds": full["seconds"],
                      "pre_seconds": fast["seconds"], "waist_pins": len(full["pins"])}, separators=(",", ":")), flush=True)
    rest, indices, pins = full["rest"], full["indices"], full["pins"]
    graph = ChitonCloth(rest, indices, full["pre"], pins)
    tracked = np.isin(graph.alpha, [STRETCH / (DT * DT), SHEAR / (DT * DT)])
    tri = indices.reshape(-1, 3)
    rest64 = rest.astype(np.float64)
    triangle_lengths = np.linalg.norm(rest64[tri] - rest64[np.roll(tri, -1, axis=1)], axis=2)
    angle = np.arange(72, dtype=np.float64) * (2 * math.pi / 72)
    directions = np.stack((np.cos(angle), np.sin(angle)), axis=1)
    pre_shapes, point_blocks, edge_blocks, rows, timings, reports = [], [], [], [], [], []
    offsets = [0]
    for pose_time in POSE_TIMES:
        data = fast if pose_time == ANCHOR_TIME else collect(pose_time, False)
        exact(indices, data["indices"], "range lower topology")
        # Each pose's pre geometry may vary with pose correctives. The
        # reference material stays the original verified 0.55s rest.
        pre, points, edges, report, lower_tris = collect_sections(data, rest, directions)
        pre_shapes.append(pre)
        point_blocks.extend(points)
        edge_blocks.extend(edges)
        for section in points:
            offsets.append(offsets[-1] + len(section))
        rows.append([q["row_plane_y_m"] for q in report])
        timings.append({"time_s": pose_time, "pre_seconds": data["seconds"], "lower_tagged_skin_triangles": lower_tris})
        reports.append({"time_s": pose_time, "rows": report})
    worst = []
    for row in range(SPEC["stacks"] + 1):
        candidates = [(p["time_s"], p["rows"][row]) for p in reports if p["rows"][row]["required_over_material"] is not None]
        if candidates:
            source, q = max(candidates, key=lambda item: item[1]["required_over_material"])
            worst.append({"row": row, "time_s": source, "required_over_material": q["required_over_material"],
                          "remaining_allowance_m": q["remaining_allowance_m"],
                          "status": q["status"], "max_directional_deficit_m": q["max_directional_deficit_m"]})
        else:
            worst.append({"row": row, "status": "insufficient_section"})
    arrays = {
        "pose_times_s": np.asarray(POSE_TIMES, dtype=np.float64),
        "reference_rest_lower": rest,
        "lower_triangles": tri,
        "reference_triangle_edge_lengths_m": triangle_lengths,
        "reference_material_links": np.stack((graph.i[tracked], graph.j[tracked]), axis=1),
        "reference_material_link_lengths_m": graph.length[tracked],
        "waist_pins": pins,
        "anchor_pose_waist_pre_local": local(full["pre"][pins], full),
        "anchor_pose_waist_post_local": local(full["anchors"], full),
        "anchor_pose_post_lower_local": local(full["post"], full),
        "pose_pre_lower_local": np.stack(pre_shapes),
        "pose_row_plane_y_m": np.asarray(rows),
        "section_offsets": np.asarray(offsets, dtype=np.int64),
        "section_points_xz": np.concatenate(point_blocks),
        "section_edge_source_ids": np.concatenate(edge_blocks),
        "support_directions_xz": directions,
    }
    descriptors = {k: array_description(v) for k, v in arrays.items()}
    # Exclusive new files outside the repo. No raw model or complete body
    # asset in the derived cache; numeric arrays only, pickle disabled.
    with out.open("xb") as f:
        np.savez_compressed(f, **arrays)
    with np.load(out, allow_pickle=False) as check:
        if set(check.files) != set(arrays):
            raise RuntimeError("Unexpected cache array inventory")
        for key in arrays:
            exact(arrays[key], check[key], key)
    source_files = ("blender/lib/character.py", "blender/lib/gnm_io.py", "blender/lib/chiton_lower.py",
                    "blender/lib/collide.py", "tests/diagnose_chiton_dynamics.py",
                    "tools/diagnose_chiton_pose_envelope.py")
    pack_files = ("body.json", "body.bin", "parts.bin", "rig.json", "LICENSE.GNM.txt")
    metadata = {
        "version": 1, "local_only": True,
        "repo_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "official_source_weights_sha256": OFFICIAL_SHA,
        "source_file_sha256": {name: file_sha(ROOT / name) for name in source_files},
        "pack_file_sha256": {name: file_sha(ROOT / "assets" / "gnm" / name) for name in pack_files},
        "cache_sha256": file_sha(out), "arrays": descriptors,
        "anchor_pose_s": ANCHOR_TIME, "pose_times_s": POSE_TIMES,
        "same_state_full_pre_exact": equivalence,
        "full_anchor_pose_seconds": full["seconds"],
        "pre_pose_timings": timings,
        "row_reports": reports, "worst_conditional_rows": worst,
        "section_definition": "pelvis-local median pre-row plane, actual skin triangles with at least one lower-weight-tag vertex; raw model/whole body not stored",
        "limits": "independent fresh-state pose cross sections; only anchor full/pre equivalence proven; a convex isotropic clearance perimeter is a conditional horizontal-section bound, not global fabric feasibility or collision proof",
    }
    sidecar = out.with_suffix(".json")
    with sidecar.open("x", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, allow_nan=False)
        f.write("\n")
    print("MORPHSTAGE_CHITON_ENVELOPE_SUMMARY " + json.dumps(
        {"cache_sha256": metadata["cache_sha256"], "metadata_sha256": file_sha(sidecar),
         "full_seconds": full["seconds"], "pre_seconds": [t["pre_seconds"] for t in timings],
         "worst_rows": worst}, allow_nan=False, separators=(",", ":")), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="New .npz cache path outside repository")
    p.add_argument("--local-only", action="store_true", help="Acknowledge derived geometry stays local")
    args = p.parse_args()
    out = args.out.resolve()
    if not args.local_only or out.suffix != ".npz" or out == ROOT or ROOT in out.parents:
        p.error("Require --local-only and a new .npz cache outside the repository")
    if not out.parent.is_dir() or out.exists() or out.with_suffix(".json").exists():
        p.error("Pre-create the authorized output directory; never overwrite a cache")
    write_cache(out)


if __name__ == "__main__":
    main()
