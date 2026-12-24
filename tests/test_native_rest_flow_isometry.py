"""Geometry tests only: cannot establish authentic skin contact or artistic quality."""
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_rest_flow_isometry import _style_native_rest_flow

def style_native_rest_flow(a,xyz,b,*,part="left"):
    class EmptySurface:
        def query(self,p):
            return SimpleNamespace(near=np.zeros(len(p),bool),signed=np.full(len(p),np.inf))
    return _style_native_rest_flow(a,xyz,b,EmptySurface(),part=part).bundle
from lib.hair_strands import StrandBundle

def fixture():
    xs=np.linspace(-.075,.075,9)
    zs=np.linspace(-.095,.05,8)
    x,z=np.meshgrid(xs,zs,indexing="ij")
    y=.125-.050*(x/.075)**2-.025*((z+.015)/.08)**2
    cap=np.stack((x,y,z),axis=-1).reshape(-1,3)
    eye=np.array([[.03,0.,.075],[-.03,0.,.075]])
    xyz=np.vstack((cap,eye)).astype(np.float32)
    fi=[]
    for ix in range(len(xs)-1):
        for iz in range(len(zs)-1):
            j=ix*len(zs)+iz
            fi.extend(([j,j+1,j+len(zs)],[j+1,j+len(zs)+1,j+len(zs)]))
    fi=np.array(fi)
    pick=np.arange(len(fi))
    bary=np.broadcast_to(np.array([.2,.35,.45],np.float32),(len(pick),3))
    rt=np.einsum("ni,nij->nj",bary.astype(float),xyz[fi].astype(float)).astype(np.float32)
    offsets=np.array([[0,0,0],[.0003,.0008,-.0033],[0,.0005,-.009],[.005,-.006,-.019],[.008,-.021,-.022],[.015,-.042,-.026],[.019,-.062,-.027],[.021,-.075,-.029]])
    points=(rt[:,None,:]+offsets).astype(np.float32)
    mask=np.arange(len(xyz))>=len(cap)
    asset=dict(positions=xyz,manifest=dict(jointNames=["left_eye","right_eye"]),joint_bind=eye,masks=dict(eye=mask,cornea=mask))
    bind=SimpleNamespace(source_positions_id=id(xyz),vertex_count=len(xyz),cap=np.arange(len(cap)),faces=fi,root_faces=pick,barycentric=bary,strand_ids=pick)
    return asset,xyz,StrandBundle(points,np.ones(points.shape[:2],np.float32)*3e-5,bind,len(cap))

def test_canonical_roots_alternate_modes_arclength_and_first_knot():
    a,xyz,b=fixture()
    left=style_native_rest_flow(a,xyz,b,part="left")
    right=style_native_rest_flow(a,xyz,b,part="right")
    for res in (left,right):
        assert res.binding is b.binding and res.radii is b.radii
        np.testing.assert_array_equal(res.positions[:,:2],b.positions[:,:2])
        assert np.isfinite(res.positions).all()
        np.testing.assert_allclose(np.linalg.norm(np.diff(res.positions,axis=1),axis=2),
            np.linalg.norm(np.diff(b.positions,axis=1),axis=2),rtol=0.,atol=2e-8)
    assert np.max(np.abs(left.positions-right.positions))>1e-5

def test_rotation_translation_covariance_and_detached_input_refusal():
    a,xyz,b=fixture()
    result=style_native_rest_flow(a,xyz,b)
    yaw=.6; pitch=.28
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch)
    R=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]])
    xyz2=xyz@R.T+np.array([.2,.5,-.4])
    p2=(b.positions@R.T+np.array([.2,.5,-.4])).astype(np.float32)
    rotated=style_native_rest_flow(a,xyz2,StrandBundle(p2,b.radii,b.binding,b.guide_count))
    np.testing.assert_allclose(rotated.positions,result.positions@R.T+np.array([.2,.5,-.4]),rtol=0.,atol=2e-7)
    bad=b.positions.copy();bad[15,0,1]+=.002
    with pytest.raises(ValueError,match="posed scalp face"):
        style_native_rest_flow(a,xyz,StrandBundle(bad,b.radii,b.binding,b.guide_count))

def test_contact_limited_shafts_are_retained_and_counted_without_stretching():
    a,xyz,b=fixture()
    class OnlyOriginal:
        def query(self,p):
            original=b.positions[:,2:].reshape(-1,3)
            # Deliberately harsh synthetic proxy allowing the original inputs only.
            near=np.ones(len(p),bool)
            allowed=(np.asarray(p)[:,None,:]==original[None,:,:]).all(axis=-1).any(axis=1)
            return SimpleNamespace(near=near,signed=np.where(allowed,1.,-1.))
    out=_style_native_rest_flow(a,xyz,b,OnlyOriginal())
    assert 0<out.retained_original_shafts<=out.limited_strands<=len(b.positions)
    np.testing.assert_array_equal(out.bundle.positions,b.positions)
