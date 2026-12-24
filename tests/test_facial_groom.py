"""Isolated verified facial groom regression; official weights are opt-in local."""
from __future__ import annotations

import math
import os
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))

from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.facial_groom import (
    BODY_SHA256, PROFILES, _group, _triangle_hits, read_verified_facial_groups,
    facial_region_masks, prepare_facial_binding, build_facial_strands,
    eyebrow_eye_surface_check, oral_surface_centerline_check,
)
from lib.hair_strands import _native_arrays


def test_facial_archive_rejects_unverified_before_decode(tmp_path):
    fake=tmp_path/"bad.npz"
    fake.write_bytes(b"not the verified GNM archive")
    with pytest.raises(ValueError,match="hash mismatch"):
        read_verified_facial_groups(fake,{"manifest":{"sourceWeightsSha256":BODY_SHA256}})
    with pytest.raises(ValueError,match="exact verified"):
        read_verified_facial_groups(fake,{"manifest":{"sourceWeightsSha256":"unknown"}})


def test_triangle_intersection_oracle_detects_real_crossing():
    # Geometry primitive only, not a human model or synthetic eye evidence.
    triangle=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
    origins=np.array([[.25,.25,1.],[1.25,.25,1.],[.25,.25,1.]])
    direction=np.array([[0.,0.,-2.],[0.,0.,-2.],[0.,0.,-.5]])
    np.testing.assert_array_equal(_triangle_hits(origins,direction,triangle,segment=True),[1,0,0])


@pytest.fixture(scope="module")
def real_facial():
    # Existing canonical export does not contain the fine group masks. No
    # hidden network fallback or archive download from the unit tests.
    weights=os.getenv("GNM_FACIAL_WEIGHTS")
    if not weights:
        pytest.skip("Set GNM_FACIAL_WEIGHTS to the verified local official Body 4.0 NPZ")
    a=load_gnm_asset()
    return a,read_verified_facial_groups(weights,a)


def test_actual_facial_region_counts_and_independent_removal(real_facial):
    a,g=real_facial
    masks=facial_region_masks(a,g)
    assert not np.any(masks["brows"]&masks["jaw"])
    assert not np.any(masks["brows"]&masks["mustache"])
    assert not np.any(masks["jaw"]&masks["mustache"])
    excluded=_group(g,"mouth_sock","upper_lip","lower_lip","eyes","eye_sockets")
    for region,n in (("brows",761),("jaw",6315),("mustache",567)):
        b=prepare_facial_binding(a,g,region)
        assert b.full_count==n==len(b.strand_ids)
        assert np.all(masks[region][b.cap])
        assert not np.any(excluded[b.cap])
        assert np.all(a["masks"]["skin"][b.cap]&a["masks"]["head"][b.cap])
        smaller=prepare_facial_binding(a,g,region,density=.5)
        assert np.array_equal(smaller.strand_ids,b.strand_ids[:len(smaller.strand_ids)])
        assert np.array_equal(smaller.root_faces,b.root_faces[:len(smaller.strand_ids)])
        assert prepare_facial_binding(a,g,region,density=0.) is None
        assert prepare_facial_binding(a,g,region,present=False) is None
        assert build_facial_strands(a,a["positions"],a["positions"],None) is None
    assert not np.any(g["lower_lip_region"][masks["jaw"]])


def test_actual_face_morph_length_binding_and_eye_oral_diagnostic(real_facial):
    a,g=real_facial
    variants=(
        ({},{}),
        ({"height":1.,"age":1.,"gender":1.},{"smile":.75,"blink":1.,"jaw_open":.7}),
        ({"face_depth":1.,"brow_depth":1.,"height":1.},{"blink":1.}),
    )
    angle=.9
    rotation=np.array([[math.cos(angle),0.,math.sin(angle)],[0.,1.,0.],[-math.sin(angle),0.,math.cos(angle)]],np.float32)
    for region in PROFILES:
        b=prepare_facial_binding(a,g,region)
        tri=b.cap[b.faces[b.root_faces]]
        for morph,expr in variants:
            rest=apply_morphs(a,morph,expr)
            posed=rest@rotation.T+np.array([.2,.05,-.55],np.float32)
            bundle=build_facial_strands(a,rest,posed,b,length_m=PROFILES[region]["length"][1])
            assert len(bundle.positions)==b.full_count
            root=np.einsum("ni,nid->nd",b.barycentric,posed[tri])
            assert np.max(np.linalg.norm(bundle.positions[:,0]-root,axis=1))<5e-7
            assert len(np.unique(bundle.positions[:,0],axis=0))==b.full_count
            assert np.isfinite(bundle.positions).all() and np.isfinite(bundle.radii).all()
            assert np.all(bundle.radii>0)
            native,radius=_native_arrays(bundle)
            assert native.size==b.full_count*8*3 and radius.size==b.full_count*8
            short=build_facial_strands(a,rest,posed,b,length_m=PROFILES[region]["length"][0])
            ls=np.linalg.norm(np.diff(short.positions,axis=1),axis=2).sum(axis=1)
            ll=np.linalg.norm(np.diff(bundle.positions,axis=1),axis=2).sum(axis=1)
            assert np.median(ll)>np.median(ls)
            np.testing.assert_array_equal(short.positions[:,0],bundle.positions[:,0])
            if region=="brows":
                result=eyebrow_eye_surface_check(a,posed,bundle)
                assert result["roots_inside"]==0 and result["segments_intersecting"]==0
            else:
                default=build_facial_strands(a,rest,posed,b)
                assert oral_surface_centerline_check(a,g,posed,default)==0
                assert oral_surface_centerline_check(a,g,posed,bundle)==0
        with pytest.raises(ValueError,match="Invalid facial hair length"):
            build_facial_strands(a,rest,posed,b,length_m=float("inf"))
