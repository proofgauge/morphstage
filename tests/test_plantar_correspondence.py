"""Data-free exact material clipping and no invented temporal patch."""
from types import SimpleNamespace
import numpy as np
import pytest
from diagnose_plantar_correspondence import joint_band_fraction,medial_partition

def test_two_affine_slab_intersection_exact_fraction():
    assert joint_band_fraction([[0.,0.,1.]],0.,.5)==pytest.approx(.75)
    assert joint_band_fraction([[0.,0.,1.],[1.,0.,0.]],0.,.5)==pytest.approx(.5)
    assert joint_band_fraction([[0.,0.,0.],[0.,0.,0.]],0.,0.)==pytest.approx(1.)

def test_disjoint_actual_material_patches_not_stitched():
    assert joint_band_fraction([[0.,1.,1.],[1.,0.,1.]],0.,.2)==0.

def test_nonfinite_or_inverted_temporal_band_refused():
    with pytest.raises(ValueError):joint_band_fraction([[0.,np.nan,1.]],0.,.2)
    with pytest.raises(ValueError):joint_band_fraction([[0.,0.,1.]],.2,0.)

def test_left_right_midfoot_material_area_conserved():
    p=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,0.,1.]])
    g=SimpleNamespace(ids=np.arange(3),axis=np.array([0.,0.,1.]),ankle=0,
        ref=np.array([[0,1,2]]),weight=np.eye(3)[None],region=np.array([1]),material_down=np.array([True]),
        along=np.array([.2,.3,.4]),bounds=np.array([0.,.1,.5,.8,1.]))
    b=np.zeros((1,3))
    for s in ("left","right"):
        q=medial_partition(g,p,b,s)
        assert q["raw_neutral_area_conservation_m2"]<1e-12
        A=np.bincount(q["region"],weights=q["mat_area"],minlength=5)
        assert A==pytest.approx([0.,.5,.5,0.,0.])
        assert q["vertex_region"][0]==(2 if s=="left" else 1)
        assert q["vertex_region"][1]==(1 if s=="left" else 2)
