"""Synthetic sparse-replay checks; actual geometry proof is a separate run."""
from pathlib import Path
import sys
from dataclasses import replace
from types import SimpleNamespace
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_strands import StrandBundle,POINTS_PER_STRAND
from lib import hair_contact_certificate as cache


def fixture():
    p=np.array([[0,0,0],[1,0,0],[0,1,0]],dtype=np.float32)
    asset={"positions":p,"indices":np.array([[0,1,2]],dtype=np.int32),
           "masks":{"head":np.ones(3,bool),"skin":np.ones(3,bool)}}
    b=SimpleNamespace(cap=np.arange(3,dtype=np.int32),faces=asset["indices"],
        neighbour=np.array([1,2,0],dtype=np.int32),front=np.zeros(3,np.float32),
        rear=np.zeros(3,np.float32),edge=np.zeros(3,np.float32),area_m2=.5,
        strand_ids=np.arange(2,dtype=np.int32),root_faces=np.zeros(2,np.int32),
        barycentric=np.array([[1,0,0],[0,1,0]],np.float32),radius=np.full(2,.00003,np.float32),
        vertex_count=3,source_positions_id=id(p))
    x=np.zeros((2,POINTS_PER_STRAND,3),np.float32)
    x[1,:,0]=1.
    x[:,:,2]=np.linspace(0,.01,POINTS_PER_STRAND)
    r=np.full(x.shape[:2],.00003,np.float32)
    v=StrandBundle(x,r,b,3)
    comb=SimpleNamespace(bundle=v,guide_inside_count=0,child_radius_gap_failures=0,
        guide_arc_min_ratio=1.,guide_arc_max_ratio=1.,guide_paths=x.copy(),guide_lengths_m=np.full(2,.01))
    return asset,p.copy(),comb


def fake_success(a,p,v):
    x=v.positions.copy();x[0,1:,1]+=.0001
    return SimpleNamespace(accepted=True,bundle=StrandBundle(x,v.radii,v.binding,v.guide_count),changed_strands=1)


def test_sparse_replay_identical_input_only(monkeypatch):
    asset,posed,comb=fixture()
    monkeypatch.setattr(cache,"correct_native_triangle_contact",fake_success)
    cert,r=cache.certify_native_contact(asset,posed,comb)
    assert cert.rows.tolist()==[0] and cert.sparse_bytes<comb.bundle.positions.nbytes
    fixed=cache.replay_verified_contact(asset,posed.copy(),comb,cert)
    np.testing.assert_array_equal(fixed.positions.view(np.uint32),r.bundle.positions.view(np.uint32))
    np.testing.assert_array_equal(fixed.radii.view(np.uint32),r.bundle.radii.view(np.uint32))
    # A tiny actual pose change is a cache miss, not a tolerance.
    other=posed.copy();other[0,0]=np.nextafter(np.float32(0),np.float32(1))
    with pytest.raises(ValueError,match="different actual geometry"):
        cache.replay_verified_contact(asset,other,comb,cert)
    radius=comb.bundle.radii.copy();radius[0,1]=np.nextafter(radius[0,1],np.float32(1))
    changed=SimpleNamespace(**vars(comb));changed.bundle=replace(comb.bundle,radii=radius)
    with pytest.raises(ValueError,match="different actual geometry"):
        cache.replay_verified_contact(asset,posed,changed,cert)
    # The original guide gate is checked again even for an exact cache hit.
    changed=SimpleNamespace(**vars(comb));changed.guide_inside_count=1
    with pytest.raises(ValueError,match="original guide"):
        cache.replay_verified_contact(asset,posed,changed,cert)
    # A damaged sparse replacement cannot validate the stored output digest.
    p=cert.points.copy();p[0,1,1]+=.00001
    with pytest.raises(ValueError,match="output no longer matches"):
        cache.replay_verified_contact(asset,posed,comb,replace(cert,points=p))


def test_failed_full_gate_cannot_issue_proof(monkeypatch):
    asset,posed,comb=fixture()
    monkeypatch.setattr(cache,"correct_native_triangle_contact",lambda *a:SimpleNamespace(accepted=False))
    with pytest.raises(ValueError,match="no certificate"):
        cache.certify_native_contact(asset,posed,comb)
