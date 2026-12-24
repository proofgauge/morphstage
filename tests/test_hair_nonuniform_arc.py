"""Arc-knot sampling arithmetic only; actual groom validation is separate."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_rest_comb import _native_arc_samples
from lib.hair_strands import POINTS_PER_STRAND


def test_short_uses_original_uniform_storage():
    u=np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32)
    for length in (.01,.035,.04,.055):
        np.testing.assert_array_equal(_native_arc_samples("short_textured",length),u)


def test_long_root_intervals_are_denser_with_same_count_endpoints():
    for length in (.075,.10,.30):
        u=_native_arc_samples("short_textured",length)
        assert len(u)==POINTS_PER_STRAND and u.dtype==np.float32
        assert u[0]==0. and u[-1]==1. and np.all(np.diff(u)>0)
        assert u[1]<1./(POINTS_PER_STRAND-1)
    u=_native_arc_samples("short_textured",.10)
    np.testing.assert_allclose(u[:4],np.array([0,.035,.09,.18],np.float32),atol=1e-7)
