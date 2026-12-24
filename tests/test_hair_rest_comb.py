"""Actual GNM rest-comb numeric regression, not artistic/dynamic acceptance."""
from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))

from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.hair_strands import prepare_scalp_binding,build_scalp_strands
from lib.hair_rest_comb import HeadSurface,SEARCH,build_scalp_rest_comb


def test_batched_head_neighbour_query_matches_brute_force():
    a=load_gnm_asset()
    p=a["positions"]
    binding=prepare_scalp_binding(a)
    field=HeadSurface(a,p,binding.cap)
    check=p[binding.cap[::43]].astype(np.float64)+np.array([.003,-.005,.004])
    hit=field.query(check)
    brute=np.linalg.norm(check[:,None,:]-field.positions[None,:,:],axis=2)
    idx=np.argmin(brute,axis=1)
    d=brute[np.arange(len(check)),idx]
    np.testing.assert_array_equal(hit.near,d<=SEARCH)
    np.testing.assert_allclose(hit.distance[hit.near],d[hit.near],atol=1e-10)
    normals=field.normals[idx[hit.near]]
    expected=((check[hit.near]-field.positions[idx[hit.near]])*normals).sum(axis=1)
    np.testing.assert_allclose(hit.signed[hit.near],expected,atol=1e-10)


def test_real_comb_keeps_roots_count_length_and_bounded_head_gap():
    a=load_gnm_asset()
    assert a["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    b=prepare_scalp_binding(a)
    rest=apply_morphs(a,{"height":.62,"muscle":.78,"weight":.32,"age":.22,"gender":.18},{})
    root=np.einsum("ni,nid->nd",b.barycentric,rest[b.cap[b.faces[b.root_faces]]])
    max_head_y=float(rest[b.cap,1].max())
    medians=[]
    for length in (.035,.10,.30):
        legacy=build_scalp_strands(a,rest,rest,binding=b,length_m=length)
        comb=build_scalp_rest_comb(a,rest,rest,binding=b,length_m=length)
        v=comb.bundle
        assert v.strand_count==120_000
        np.testing.assert_array_equal(v.binding.strand_ids,b.strand_ids)
        np.testing.assert_array_equal(v.radii,legacy.radii)
        assert float(np.max(np.linalg.norm(v.positions[:,0]-root,axis=1)))<5e-7
        assert len(np.unique(v.positions[:,0],axis=0))==120_000
        arc=np.linalg.norm(np.diff(v.positions,axis=1),axis=2).sum(axis=1)
        old_arc=np.linalg.norm(np.diff(legacy.positions,axis=1),axis=2).sum(axis=1)
        assert float(np.median(arc))>0.94*float(np.median(old_arc))
        assert float(np.median(arc))<1.04*float(np.median(old_arc))
        medians.append(float(np.median(arc)))
        assert np.isfinite(v.positions).all()
        # Actual checked near-head control points and guide paths. This is
        # deliberately not a finite triangle/curve/contact acceptance gate.
        assert comb.guide_near_count>0 and comb.guide_inside_count==0
        assert comb.child_near_count>600_000 and comb.child_inside_count==0
        assert comb.child_radius_gap_failures==0
        assert comb.child_min_signed_m is not None and comb.child_min_signed_m>0.
        assert comb.sample_inside_count==0
        assert comb.child_projected_points>0
        # No electric-looking crown rise for this fixed actual comb profile.
        assert float(v.positions[:,:,1].max())-max_head_y<.012
        if length==.10:
            assert np.median(v.positions[:,-1,1]-v.positions[:,0,1])<-.06
            assert float(legacy.positions[:,:,1].max())-max_head_y>.04
    assert medians[0]<medians[1]<medians[2]
    with pytest.raises(ValueError,match="Invalid rest-comb body"):
        build_scalp_rest_comb(a,rest,rest*np.nan,binding=b)
