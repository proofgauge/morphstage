"""Explicit real-pack CPU diagnostic; not another automatic full-suite run.

After the authorized official GNM preparation and pack checker succeed, run:
    python -m pytest tests/diagnose_real_collision_equivalence.py -q -s

The Roman toga / run / 0.36 s pre-solver geometry comes from the normal
character entry point. Only the tunica/toga pair is measured to isolate
the target collision work. This is not a substitute for any existing
full-scene real-body, layer, or raster-poke acceptance test.
"""
from __future__ import annotations

import copy
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
sys.path.insert(0, str(ROOT / "tests"))

from lib import character, collide, plant  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from test_collision_convergence import (  # noqa: E402
    _legacy_clear_triangle_interiors,
    _legacy_project_outside,
)


def _capture_pair(monkeypatch):
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "roman_toga"
    scene["animation"]["clip"] = "run"
    scene["wind"] = {"strength": 0.8, "direction_deg": 40, "gust": 0.35, "turbulence": 0.25}
    captured = []

    def capture(body, normals, skin, layers, joints, joint_names):
        pair = [layer for layer in layers if layer["name"] in {"tunica", "toga"}]
        assert {layer["name"] for layer in pair} == {"tunica", "toga"}
        assert len(pair) == 2 and all(layer["posed"].size for layer in pair)
        captured.append(copy.deepcopy((body, normals, skin, pair, joints, joint_names)))
        return layers

    # No solver is run during capture. Isolate sampled wind/stance history so
    # a previous test's character does not change the fixture.
    with monkeypatch.context() as patch:
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        patch.setattr(character, "resolve_garment_collisions", capture)
        fixture = character.evaluate_character(scene, 0.36)

    # The authorized preparation authenticates the weights. These assertions
    # only check that this diagnostic uses the intended runtime pack contract.
    manifest = fixture["asset"]["manifest"]
    assert (manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]) == (37105, 74000, 64)
    assert manifest.get("sourceWeightsSha256") == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    assert len(captured) == 1
    return captured[0]


def _solve(monkeypatch, snapshot, reference):
    inputs = copy.deepcopy(snapshot)
    queries = 0
    original_nearest = collide.SurfaceHash.nearest

    def counted(self, point, radius):
        nonlocal queries
        queries += 1
        return original_nearest(self, point, radius)

    with monkeypatch.context() as patch:
        patch.setattr(collide.SurfaceHash, "nearest", counted)
        if reference:
            patch.setattr(collide, "project_outside", _legacy_project_outside)
            patch.setattr(collide, "clear_triangle_interiors", _legacy_clear_triangle_interiors)

            # Restore the removed unused normal computations, without copying
            # the whole resolver or reintroducing them in production. In the
            # old code they ran at the end of each layer, before apron alignment
            # and hem seating. The resolved lower layers are not mutated
            # during resolution of later layers, and the normal/query functions
            # are pure, so replay over those same geometries counts the same
            # removed work. This diagnostic pair has no apron or hem.
            surfaces = []
            original_body_surface = collide.body_surface
            original_align = collide._align_apron_hem

            def watch_surface(body, normals, skin=None):
                surface = original_body_surface(body, normals, skin)
                surfaces.append(surface)
                return surface

            def old_tail(resolved):
                assert len(surfaces) == 1
                surface = surfaces[0]
                for layer in sorted(resolved, key=lambda item: collide.garment_rank(item.get("name", "")) or 0):
                    posed = layer["posed"]
                    if collide.garment_rank(layer.get("name", "")) is None or not len(posed):
                        continue
                    collide.orient_normals_outward(
                        posed, collide.recompute_normals(posed, np.asarray(layer["indices"])), surface,
                    )
                original_align(resolved)

            patch.setattr(collide, "body_surface", watch_surface)
            patch.setattr(collide, "_align_apron_hem", old_tail)

        start = time.perf_counter()
        resolved = collide.resolve_garment_collisions(*inputs)
        elapsed = time.perf_counter() - start
    return resolved, queries, elapsed


def test_real_tunica_toga_pre_solver_pair_byte_equivalence(monkeypatch):
    snapshot = _capture_pair(monkeypatch)
    expected, old_queries, old_seconds = _solve(monkeypatch, snapshot, reference=True)
    actual, new_queries, new_seconds = _solve(monkeypatch, snapshot, reference=False)

    assert [layer["name"] for layer in actual] == [layer["name"] for layer in expected]
    for got, want in zip(actual, expected, strict=True):
        assert got.keys() == want.keys()
        for key, value in want.items():
            if isinstance(value, np.ndarray):
                assert got[key].dtype == value.dtype, (want["name"], key)
                assert got[key].shape == value.shape, (want["name"], key)
                assert got[key].tobytes() == value.tobytes(), (want["name"], key)
            else:
                assert got[key] == value, (want["name"], key)

    assert 0 < new_queries < old_queries
    # This is a single sequential measurement, not a benchmark median,
    # a speed guarantee, or a layer-collision quality result.
    print(
        f"MORPHSTAGE_REAL_COLLISION_EQUIVALENCE old_queries={old_queries} "
        f"new_queries={new_queries} old_seconds={old_seconds:.6f} "
        f"new_seconds={new_seconds:.6f}"
    )
