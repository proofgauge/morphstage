"""Synthetic triangulation/height-fraction oracles: no human data."""
import numpy as np
import pytest
from diagnose_plantar_area import (area_fraction_below, band_fraction, split_material_triangles)


def test_height_cdf_triangle_fraction_and_equal_heights():
    t=np.array([[0.,1.,2.],[0.,0.,2.],[0.,2.,2.],[1.,1.,1.]])
    np.testing.assert_allclose(area_fraction_below(t,1.),[.5,.75,.25,1.],atol=1e-14)
    np.testing.assert_array_equal(area_fraction_below(t,-1),np.zeros(4))
    np.testing.assert_array_equal(area_fraction_below(t,2),np.ones(4))


def test_non_coplanar_vertex_and_edge_have_zero_area():
    t=np.array([[0.,1.,2.],[0.,0.,2.],[0.,0.,0.]])
    np.testing.assert_array_equal(band_fraction(t,0.,0.),[0.,0.,1.])
    np.testing.assert_allclose(band_fraction(t,0.,1.),[.5,.75,1.],atol=1e-14)


def test_cut_partition_conserves_area_with_shared_boundary():
    p=np.array([[0.,0,0],[4.,-1.,0],[2.,1.,2]])
    tri=np.array([[0,1,2]]);field=p[:,0]
    refs,w,region,source=split_material_triangles(tri,field,np.arange(5,dtype=float))
    sub=np.einsum('fij,fjk->fik',w,p[refs])
    assert set(region)=={0,1,2,3}
    assert np.all(source==0)
    assert np.allclose(w.sum(axis=2),1.) and np.all(w>=-1e-15)
    areas=.5*np.abs(np.cross(sub[:,1]-sub[:,0],sub[:,2]-sub[:,0])[:,1])
    np.testing.assert_allclose(np.bincount(region,weights=areas,minlength=4),[.5,1.5,1.5,.5],atol=1e-14)
    assert np.sum(np.linalg.det(w))==pytest.approx(1.)


def test_triangle_on_exact_cut_not_double_counted():
    ids=np.array([[0,1,2]]);s=np.ones(3)
    _,w,r,_=split_material_triangles(ids,s,np.arange(5,dtype=float))
    np.testing.assert_array_equal(r,[1])
    np.testing.assert_array_equal(w[0],np.eye(3))


def test_invalid_nonfinite_order_and_geometries_rejected():
    with pytest.raises(ValueError):area_fraction_below(np.array([[2.,1.,0.]]),.5)
    with pytest.raises(ValueError):area_fraction_below(np.array([[0.,0.,np.nan]]),.5)
    with pytest.raises(ValueError):band_fraction(np.array([[0.,1.,2.]]),2.,1.)
    with pytest.raises(ValueError):split_material_triangles(np.array([[0,1,3]]),np.zeros(3),np.arange(5.))
    with pytest.raises(ValueError):split_material_triangles(np.array([[0,1,2]]),np.array([-1.,0.,1.]),np.arange(5.))
