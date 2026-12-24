"""Curvature sampling arithmetic; actual contact remains an independent gate."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_rest_comb import _adaptive_native_samples,_curve_samples
from lib.hair_strands import POINTS_PER_STRAND


def curved_guides():
    t=np.linspace(0.,1.,22)
    # Two distinct bend locations; no template-only allocation.
    curves=[]
    for j in (8,16):
        split=t[j]
        curves.append(np.stack((np.maximum(t-split,0.),np.zeros_like(t),np.minimum(t,split)),axis=1)*.1)
    return np.asarray(curves,dtype=np.float32)


def error(curves,tip,u):
    grid=np.broadcast_to(np.linspace(0.,1.,211),(len(curves),211))
    path=_curve_samples(curves,tip,grid);knots=_curve_samples(curves,tip,u)
    idx=np.clip(np.sum(grid[:,:,None]>=u[:,None,:],axis=2)-1,0,u.shape[1]-2)
    row=np.arange(len(curves))[:,None]
    p=knots[row,idx];q=knots[row,idx+1];d=q-p;v=path-p
    w=np.clip(np.sum(v*d,axis=2)/np.maximum(np.sum(d*d,axis=2),1e-18),0.,1.)
    return np.max(np.linalg.norm(v-d*w[:,:,None],axis=2),axis=1)


def test_short_remains_exact_uniform():
    curves=curved_guides();tip=np.ones(2,np.float32)
    uniform=np.broadcast_to(np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32),(2,POINTS_PER_STRAND))
    np.testing.assert_array_equal(_adaptive_native_samples(curves,tip,"short_textured",.035),uniform)


def test_long_retains_root_and_adapts_each_curve():
    curves=curved_guides();tip=np.ones(2,np.float32)
    uniform=np.broadcast_to(np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32),(2,POINTS_PER_STRAND))
    u=_adaptive_native_samples(curves,tip,"short_textured",.1)
    assert u.shape==uniform.shape and np.all(u[:,0]==0.) and np.all(u[:,-1]==1.)
    assert np.all(np.diff(u,axis=1)>0) and not np.array_equal(u[0],u[1])
    np.testing.assert_allclose(u[:,1],.035,atol=1e-7)
    assert np.all(error(curves,tip,u)<error(curves,tip,uniform))
    for i,k in enumerate((8,16)):
        assert np.any(np.isclose(u[i],k/21,atol=1e-6))
