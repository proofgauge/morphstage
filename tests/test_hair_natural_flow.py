"""Geometry-relative natural flow arithmetic, not actual collision acceptance."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_rest_comb import _natural_flow_vectors


def fixture():
    theta,phi=np.meshgrid(np.linspace(.08,1.45,16),np.linspace(0.,2*np.pi,48,endpoint=False))
    theta,phi=theta.ravel(),phi.ravel()
    semiaxes=np.array([.075,.10,.082])
    roots=np.stack((np.sin(theta)*np.cos(phi),np.cos(theta),np.sin(theta)*np.sin(phi)),axis=1)*semiaxes
    n=roots/(semiaxes*semiaxes);n/=np.linalg.norm(n,axis=1,keepdims=True)
    back=np.array([0.,0.,-1.]);xaxis=np.array([1.,0.,0.]);up=np.array([0.,1.,0.])
    base=back[None,:]-n*(n@back)[:,None]
    base/=np.maximum(np.linalg.norm(base,axis=1,keepdims=True),1e-12)
    front=np.clip((roots[:,2]/semiaxes[2]+1.)*.5,0.,1.)
    edge=np.clip(roots[:,1]/semiaxes[1],0.,1.)
    sides=np.clip((np.abs(roots[:,0])/semiaxes[0]-.45)/.55,0.,1.)
    return roots,n,base,front,edge,xaxis,back,up,sides


def test_soft_part_flow_is_unit_outward_and_selectable():
    r,n,b,f,e,x,z,y,s=fixture()
    left=_natural_flow_vectors(r,n,b,f,e,np.zeros(3),x,z,y,s,1.,1.)
    right=_natural_flow_vectors(r,n,b,f,e,np.zeros(3),x,z,y,s,1.,-1.)
    d,scale,lateral,rear,free=left
    np.testing.assert_allclose(np.linalg.norm(d,axis=1),1.,atol=1e-10)
    assert np.all(np.sum(d*n,axis=1)>0.)
    assert np.isfinite(scale).all() and np.min(scale)>.8 and np.max(scale)<1.2
    assert np.all((lateral>=0)&(lateral<=1.))
    np.testing.assert_allclose(np.linalg.norm(free,axis=1),1.,atol=1e-10)
    assert not np.allclose(d,right[0])


def test_flow_is_covariant_under_actual_head_yaw_and_translation():
    r,n,b,f,e,x,z,y,s=fixture()
    old=_natural_flow_vectors(r,n,b,f,e,np.zeros(3),x,z,y,s,1.,1.)
    a=.73
    rot=np.array([[np.cos(a),0.,np.sin(a)],[0.,1.,0.],[-np.sin(a),0.,np.cos(a)]])
    shift=np.array([1.,.25,-.4])
    new=_natural_flow_vectors(r@rot.T+shift,n@rot.T,b@rot.T,f,e,shift,
                              rot@x,rot@z,rot@y,s,1.,1.)
    for i in (0,4):
        np.testing.assert_allclose(new[i],old[i]@rot.T,atol=1e-10)
    np.testing.assert_allclose(new[3],rot@old[3],atol=1e-10)
    for i in (1,2):
        np.testing.assert_allclose(new[i],old[i],atol=1e-10)
