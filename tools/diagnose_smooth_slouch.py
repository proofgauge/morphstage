"""Read-only C1 slouch geometry experiment on pinned real GNM Body 4.0.

This is an unadopted diagnostic, not a runtime change or an acceptance test.
Run on its verified old joint-aware pack.
No assets or generated arrays are written. Eye measurements are documented separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tests"), str(ROOT / "tools")]

from lib import character, plant
from lib.gnm_io import apply_joint_morphs, apply_morphs, load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.motion import solve_pose
from lib.scene import load_scene
from diagnose_joint_slouch import SkinFitProbe, foot_comparison
from skin_crossing_diagnostic import strict_crossing_pairs
from test_morph_joint_bind import pose_for, profiles
from test_cloth_collision import _assert_outside_body, _assert_layers

BODY_SHA = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"


def hard_endpoint(points):
    """Existing exporter float32 thoracic endpoint (not angle scaled at runtime)."""
    out = points.copy()
    mask = out[:, 1] > 1.05
    y = out[mask, 1] - 1.05
    z = out[mask, 2]
    cy, sy = np.cos(.28), np.sin(.28)
    out[mask, 1] = 1.05 + y * cy - z * sy
    out[mask, 2] = y * sy + z * cy
    return out


def smooth_delta(points, old_delta):
    """Preserve exact original float32 bytes outside neutral 1.05<y<1.35."""
    out = old_delta.copy()
    y = points[:, 1]
    mask = (y > 1.05) & (y < 1.35)
    u = ((y[mask] - 1.05) / .3).astype(np.float32)
    w = u * u * (3. - 2. * u)
    out[mask] = old_delta[mask] * w[:, None]
    assert np.array_equal(out[~mask], old_delta[~mask])
    return out


def make_candidates(A):
    if (A["manifest"].get("sourceWeightsSha256") != BODY_SHA
            or not A.get("joint_morphs") or "jointMorphSlouch" in A["manifest"]
            or np.count_nonzero(A["joint_morphs"]["posture_slouch"])):
        raise ValueError("Use the verified old unmarked joint-aware pack, no double endpoint")
    old_delta = A["morphs"]["posture_slouch"]
    reconstructed = hard_endpoint(A["positions"]) - A["positions"]
    if not np.array_equal(reconstructed, old_delta):
        raise ValueError("Actual old endpoint does not match the source formula")
    old_joint = hard_endpoint(A["joint_bind"]) - A["joint_bind"]
    B = {**A, "joint_morphs": {**A["joint_morphs"], "posture_slouch":
                             smooth_delta(A["joint_bind"], old_joint)},
         "morphs": {**A["morphs"], "posture_slouch":
                    smooth_delta(A["positions"], old_delta)}}
    print("ENDPOINT_EXACT",
          hashlib.sha256(B["morphs"]["posture_slouch"].tobytes()).hexdigest(),
          hashlib.sha256(B["joint_morphs"]["posture_slouch"].tobytes()).hexdigest(),
          flush=True)
    return B


def actual_profiles(A):
    states = profiles(A)
    states["athletic"] = load_scene(ROOT / "presets" / "athletic_walk.json")["character"]["morphs"]
    return states


def rest_geometry(A, B, ps):
    tris = A["parts"]["skin"].reshape(-1, 3)
    p = A["positions"]
    band = (p[:, 1] > 1.05) & (p[:, 1] < 1.35)
    scope = tris[band[tris].any(1)]
    edges = np.unique(np.sort(np.concatenate([scope[:, [0, 1]], scope[:, [1, 2]],
                                              scope[:, [2, 0]]]), axis=1), axis=0)
    controls = ("belly", "weight", "muscle", "shoulder", "hip", "waist_hip_ratio",
                "chest_volume", "bust_size", "pectoral_definition", "ribcage_width")
    assert all(A["morphs"][k] is B["morphs"][k] for k in controls)

    def metric(g, ref):
        g, ref = g.astype(np.float64), ref.astype(np.float64)
        ed = np.linalg.norm(g[edges[:, 1]] - g[edges[:, 0]], axis=1)
        e0 = np.linalg.norm(ref[edges[:, 1]] - ref[edges[:, 0]], axis=1)

        def cross(g):
            return np.cross(g[scope[:, 1]] - g[scope[:, 0]], g[scope[:, 2]] - g[scope[:, 0]])

        c, c0 = cross(g), cross(ref)
        a, a0 = np.linalg.norm(c, axis=1), np.linalg.norm(c0, axis=1)
        er = ed / np.maximum(e0, 1e-20)
        ar = a / np.maximum(a0, 1e-20)
        nd = np.sum(c*c0, axis=1) / np.maximum(a*a0, 1e-20)
        return [float(er.min()), float(er.max()), int(np.count_nonzero((er < .25) | (er > 2))),
                float(ar.min()), float(ar.max()), int(np.count_nonzero((ar < .15) | (ar > 3))),
                int(np.count_nonzero(nd < 0)), float(nd.min()),
                int(np.count_nonzero(e0 < 1e-12)), int(np.count_nonzero(a0 < 1e-16))]

    for label, m in {**ps, "belly_only": {**ps["neutral"], "belly": 1.}}.items():
        ref = apply_morphs(A, {**m, "posture_slouch": 0.})
        for v in (.04, .5, 1.):
            x, y = (apply_morphs(a, {**m, "posture_slouch": v}) for a in (A, B))
            assert np.array_equal(x[~band], y[~band])
            assert np.array_equal(y[p[:, 1] <= 1.05], ref[p[:, 1] <= 1.05])
            print("REST_GEOMETRY", label, v, json.dumps({
                "old": metric(x, ref), "new": metric(y, ref), "lower_belly_exact": True,
                "controls_exact": True, "max_change_mm": float(np.linalg.norm(x-y, axis=1).max()*1000)
            }), flush=True)


def pose_comparison(A, B, ps, clip):
    probe = SkinFitProbe(A)
    tris = probe.triangles
    allf = np.ones(len(tris), bool)
    p = A["positions"]
    wband = ((p[tris][:, :, 1] > 1.05) & (p[tris][:, :, 1] < 1.35)).any(1)
    pivot = (np.abs(p[tris][:, :, 1] - 1.05) < .025).any(1)
    scopes = {**probe.scopes, ("trunk", "slouch_pivot_band"): (pivot, allf),
              ("trunk", "transition_band"): (wband, allf)}
    union = np.logical_or.reduce([first for first, _ in scopes.values()])

    def collect(body):
        pairs = np.asarray(strict_crossing_pairs(body, tris, union, allf),
                           np.int32).reshape(-1, 2)
        return {"/".join(k): set(map(tuple, pairs[(f[pairs[:, 0]] & s[pairs[:, 1]]) |
                                                   (f[pairs[:, 1]] & s[pairs[:, 0]])]))
                for k, (f, s) in scopes.items()}

    def evalpose(a, m):
        pose = pose_for(clip, .36)
        bind = apply_joint_morphs(a, m)
        j, r, local, corr = solve_pose(a, pose, bind)
        rest = apply_morphs(a, m, corr)
        body = linear_blend_skin(rest, bind, a["skin_index"], a["skin_weight"], j, r)
        parent = a["joint_parent"][1:]
        np.testing.assert_allclose(np.linalg.norm(j[1:]-j[parent], axis=1),
                                   np.linalg.norm(bind[1:]-bind[parent], axis=1), atol=2e-6)
        return body, j, r, local, corr

    for n in ("neutral", "athletic", "tall_feminine", "default", "short_heavy", "broad_muscular"):
        for v in (0., .04, .5, 1.):
            m = {**ps[n], "posture_slouch": v}
            t0 = time.monotonic()
            x, y = apply_morphs(A, m), apply_morphs(B, m)
            assert np.array_equal(x[~((p[:, 1] > 1.05) & (p[:, 1] < 1.35))],
                                  y[~((p[:, 1] > 1.05) & (p[:, 1] < 1.35))])
            a0, b0 = evalpose(A, m), evalpose(B, m)
            assert np.array_equal(a0[2], b0[2]) and np.array_equal(a0[3], b0[3]) and a0[4] == b0[4]
            if not v:
                assert np.array_equal(a0[0], b0[0]) and np.array_equal(a0[1], b0[1])
                print("ZERO", n, clip, flush=True)
                continue
            old, new = collect(a0[0]), collect(b0[0])
            row = {"profile": n, "slouch": v, "clip": clip,
                   "scopes": {k: [len(old[k]), len(new[k]), len(new[k]-old[k]), len(old[k]-new[k])]
                              for k in old},
                   "introduced_examples": {k: [[int(z) for z in x] for x in sorted(new[k]-old[k])[:3]]
                                           for k in old if new[k]-old[k]},
                   "max_body_delta_mm": float(np.max(np.linalg.norm(a0[0]-b0[0], axis=1))*1000),
                   "elapsed": time.monotonic()-t0}
            print("SMOOTH_POSE", json.dumps(row), flush=True)


CLOTH_CASES = (
    ("athletic", "walk", 0.), ("athletic", "walk", .04), ("athletic", "pray_orans", .04),
    ("tall_feminine", "pray_orans", .04), ("short_heavy", "walk", .04),
    ("athletic", "walk", .5), ("athletic", "walk", 1.), ("short_heavy", "walk", 1.),
)


def cloth_comparison(A, B, ps, strict):
    def evaluate(scene, a):
        with patch.object(character, "get_asset", lambda: a), patch.object(character, "_WIND_STATE", {}), patch.object(plant, "_STATE", {}):
            return character.evaluate_character(scene, .36)

    def legacy(e):
        tests = {}
        for fn in (_assert_outside_body, _assert_layers):
            try:
                fn(e)
                tests[fn.__name__] = "PASS"
            except AssertionError as exc:
                tests[fn.__name__] = f"FAIL {exc}"
        return tests

    def garment_pairs(e):
        body = e["body"]
        skin = e["asset"]["parts"]["skin"].reshape(-1, 3)
        out = {}
        for layer in e["layers"]:
            if layer["name"] not in ("top", "bottom"):
                continue
            points = layer["posed"]
            garment = layer["indices"].reshape(-1, 3) + len(body)
            tris = np.concatenate([skin, garment])
            sel = np.arange(len(tris)) >= len(skin)
            out[layer["name"]] = set(strict_crossing_pairs(np.concatenate([body, points]), tris, sel, ~sel))
        return out

    for profile, clip, v in CLOTH_CASES:
        t0 = time.monotonic()
        s = load_scene(ROOT / "presets" / "athletic_walk.json")
        s["character"]["morphs"] = {**ps[profile], "posture_slouch": v}
        s["character"]["outfit"], s["character"]["wardrobe"] = "sport_set", {}
        s["animation"]["clip"] = clip
        s["wind"] = {"strength": .8, "direction_deg": 40, "gust": .35, "turbulence": .25}
        e0, e1 = evaluate(s, A), evaluate(s, B)
        l0, l1 = ({l["name"]: l for l in e["layers"]} for e in (e0, e1))
        same = set(l0) == set(l1) and all(
            np.array_equal(l0[k][x], l1[k][x]) for k in l0
            for x in ("indices", "sources", "skin_index", "skin_weight") if x in l0[k] and x in l1[k])
        row = {"profile": profile, "slouch": v, "outfit": "sport_set", "clip": clip,
               "source_topology_exact": same, "gates_legacy": [legacy(e0), legacy(e1)],
               "layer_sizes": [[k, len(l0[k]["posed"]), len(l1[k]["posed"])] for k in l0],
               "body_max_move_mm": float(np.linalg.norm(e1["body"]-e0["body"], axis=1).max()*1000)}
        if strict:
            if not same:
                raise ValueError("Pair IDs incomparable because garment topology changed")
            old, new = garment_pairs(e0), garment_pairs(e1)
            row["strict"] = {k: [len(old[k]), len(new[k]), len(new[k]-old[k]), len(old[k]-new[k])]
                             for k in old}
            row["introduced_examples"] = {k: [[int(z) for z in x] for x in sorted(new[k]-old[k])[:3]]
                                          for k in old if new[k]-old[k]}
        row["seconds"] = time.monotonic()-t0
        print("CLOTH", json.dumps(row), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("rest", "pose", "foot", "cloth", "strict-cloth"))
    parser.add_argument("--clip", default="walk", choices=("idle", "walk", "pray_orans"))
    parser.add_argument("--asset-dir", type=Path, default=ROOT / "assets" / "gnm")
    args = parser.parse_args()
    old = load_gnm_asset(args.asset_dir)
    new = make_candidates(old)
    states = actual_profiles(old)
    if args.mode == "rest":
        rest_geometry(old, new, states)
    elif args.mode == "pose":
        pose_comparison(old, new, states, args.clip)
    elif args.mode == "foot":
        foot_comparison(old, new)
    else:
        cloth_comparison(old, new, states, args.mode == "strict-cloth")


if __name__ == "__main__":
    main()
