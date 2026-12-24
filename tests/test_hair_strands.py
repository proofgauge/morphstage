"""Actual GNM scalp hair count, length and source surface binding."""

from __future__ import annotations

import math
import hashlib
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import apply_morphs, load_gnm_asset
from lib.hair_strands import (
    FULL_COUNT, POINTS_PER_STRAND, ROOT_RADIUS_MIN_M, ROOT_RADIUS_MAX_M,
    build_scalp_strands, prepare_scalp_binding, _native_arrays, update_native_hair_object,
)


def _lengths(bundle):
    return np.linalg.norm(np.diff(bundle.positions, axis=1), axis=2).sum(axis=1)


def _check_roots(bundle, posed):
    b = bundle.binding
    triangles = b.cap[b.faces[b.root_faces]]
    expected = np.einsum("ni,nid->nd", b.barycentric, posed[triangles])
    assert np.max(np.linalg.norm(bundle.positions[:, 0]-expected, axis=1)) < 5e-7
    assert len(np.unique(bundle.positions[:, 0], axis=0)) == bundle.strand_count
    assert np.isfinite(bundle.positions).all() and np.isfinite(bundle.radii).all()
    assert np.all(bundle.radii > 0) and np.all(_lengths(bundle) > 0)
    assert np.all(bundle.radii[:, -1] < bundle.radii[:, 0])


def test_genuine_scalp_hair_count_area_roots_and_density():
    a = load_gnm_asset()
    assert a["manifest"]["sourceWeightsSha256"] == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    p = a["positions"]
    b = prepare_scalp_binding(a)
    assert len(b.strand_ids) == FULL_COUNT == 120_000
    assert len(b.cap) < 3000 and len(b.faces) < 6000
    assert not b.barycentric.flags.writeable
    assert np.all((b.barycentric > 0) & (b.barycentric < 1))
    np.testing.assert_allclose(b.barycentric.sum(axis=1), 1., atol=1e-6)
    head = a["manifest"]["jointNames"].index("head")
    head_w = (a["skin_weight"]*(a["skin_index"] == head)).sum(axis=1)
    assert np.all(a["masks"]["skin"][b.cap] & a["masks"]["head"][b.cap])
    assert np.min(head_w[b.cap]) >= .75
    # Source head restoration changes the *actual* scalp area but not the
    # source topology, strand budget or old density gate. Recognize only the
    # two independently measured verified position arrays; unknown geometry
    # needs its own measured baseline rather than a wider tolerance.
    source_positions = hashlib.sha256(np.ascontiguousarray(p).tobytes()).hexdigest()
    measured_density = {
        "a524b40b35564311732d2b637fb20614ed49a4ee5154f2129dcce7a42987a625": 193.74047161278858,
        "9f22cdeea22ea7f23a720da763594a162f11d3367cef2b12c529d46b82e84b12": 195.47335835510856,
    }
    assert source_positions in measured_density, "Unrecognized source scalp positions; measure and verify the source"
    assert len(b.cap) == 2463 and len(b.faces) == 4720
    cap_tri = p[b.cap[b.faces]].astype(np.float64)
    independent_area = float(np.linalg.norm(np.cross(cap_tri[:,1]-cap_tri[:,0],cap_tri[:,2]-cap_tri[:,0]),axis=1).sum()/2)
    assert b.area_m2 == pytest.approx(independent_area, abs=1e-12)
    assert FULL_COUNT/(b.area_m2*10000.) == pytest.approx(measured_density[source_positions], abs=.05)
    # Stratification: every authentic scalp face sampled in the full pool,
    # and count per triangle differs from its area-proportional target by <2.
    assert len(np.unique(b.root_faces)) == len(b.faces)
    tri = p[b.cap[b.faces]].astype(np.float64)
    areas = .5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]), axis=1)
    expected = areas*FULL_COUNT/b.area_m2
    assert np.max(np.abs(np.bincount(b.root_faces, minlength=len(b.faces))-expected)) < 2.
    v = build_scalp_strands(a, p, p, binding=b)
    _check_roots(v, p)
    assert v.positions.shape == (FULL_COUNT, POINTS_PER_STRAND, 3)
    assert v.positions.nbytes + v.radii.nbytes <= 16_000_000
    assert ROOT_RADIUS_MIN_M <= float(v.radii[:, 0].min())
    assert float(v.radii[:, 0].max()) <= ROOT_RADIUS_MAX_M
    assert v.guide_count == len(b.cap)
    half = prepare_scalp_binding(a, .5)
    assert len(half.strand_ids) == FULL_COUNT//2
    np.testing.assert_array_equal(half.strand_ids, b.strand_ids[:FULL_COUNT//2])
    np.testing.assert_array_equal(half.root_faces, b.root_faces[:FULL_COUNT//2])
    np.testing.assert_array_equal(half.barycentric, b.barycentric[:FULL_COUNT//2])


def test_length_pose_and_same_frame_native_coordinates():
    a = load_gnm_asset()
    b = prepare_scalp_binding(a)
    # Independently transformed real morphed geometry; no mock head.
    rest = apply_morphs(a, {"height": 1., "gender": 1., "age": 1.}, {"smile": .75, "blink": .5})
    angle = math.radians(42.)
    rotation = np.array([[math.cos(angle),0.,math.sin(angle)],[0.,1.,0.],[-math.sin(angle),0.,math.cos(angle)]],np.float32)
    posed = rest@rotation.T + np.array([.16,.075,-.82], np.float32)
    medians = []
    for length in (.01,.10,.30):
        v = build_scalp_strands(a, rest, posed, binding=b, length_m=length)
        _check_roots(v, posed)
        medians.append(float(np.median(_lengths(v))))
        assert np.max(_lengths(v)) < length*1.42
    assert .008 < medians[0] < .014
    assert .08 < medians[1] < .14
    assert .24 < medians[2] < .39
    assert medians[0] < medians[1] < medians[2]
    calm = build_scalp_strands(a, rest, posed, binding=b, length_m=.035)
    windy = build_scalp_strands(a, rest, posed, binding=b, length_m=.035, wind=(.2,.03,.1))
    np.testing.assert_array_equal(calm.positions[:,0], windy.positions[:,0])
    assert not np.array_equal(calm.positions[:, -1], windy.positions[:,-1])
    next_pose = posed + np.array([.01,.05,.12],np.float32)
    nxt = build_scalp_strands(a, rest, next_pose, binding=b, length_m=.035)
    expected = nxt.positions[:,0]
    np.testing.assert_allclose(expected-calm.positions[:,0], np.broadcast_to([.01,.05,.12],expected.shape), atol=6e-7, rtol=0)
    native, radius = _native_arrays(nxt)
    assert len(native)==FULL_COUNT*POINTS_PER_STRAND*3 and len(radius)==FULL_COUNT*POINTS_PER_STRAND
    np.testing.assert_array_equal(native.reshape(-1,3)[::POINTS_PER_STRAND], expected[:, [0,2,1]]*[1,-1,1])
    with pytest.raises(ValueError, match="topology changed"):
        class Wrong:
            curves = []
            points = []
        class Obj:
            data = Wrong()
        update_native_hair_object(Obj(), nxt)
    for invalid in (float("nan"),.009,.301):
        with pytest.raises(ValueError, match="Hair length"):
            build_scalp_strands(a, rest, posed, binding=b, length_m=invalid)
    with pytest.raises(ValueError, match="Density changed"):
        build_scalp_strands(a, rest, posed, binding=b, density=.5)
    with pytest.raises(ValueError, match="Invalid strand wind"):
        build_scalp_strands(a, rest, posed, binding=b, wind=(float("inf"),0,0))
