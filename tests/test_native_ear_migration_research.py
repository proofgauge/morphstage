"""Asset-free source allocation research checks; actual intake has a separate diagnostic."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.native_ear_migration_research import allocate_counts


def test_preserve_prior_and_stable_tie_break():
    prior=np.array([3,3,2],dtype=np.int64)
    target=np.array([4.,4.,4.])
    a=allocate_counts(prior,target,12)
    assert np.array_equal(a,[4,4,4])
    assert np.array_equal(a,allocate_counts(prior.copy(),target.copy(),12))
    assert np.array_equal(prior,[3,3,2])
    assert np.all(a>=prior) and np.max(np.abs(a-target))<2.


def test_exact_two_error_is_not_permitted_and_keep_every_face():
    prior=np.array([2,0,0],dtype=np.int64)
    target=np.array([3.,1.5,1.5])
    a=allocate_counts(prior,target,6)
    assert np.all(a>=prior) and np.all(a>0) and a.sum()==6
    assert np.max(np.abs(a-target))<2.


@pytest.mark.parametrize("prior,target,total",[
    ([8,0],[4.,4.],8), # infeasible: keeping 8 on face exceeds strict bound
    ([0,0],[1.,1.],1), # bad total
    ([-1,2],[2.,2.],4),
    ([1,1],[float("nan"),4.],4),
    ([1,1],[0.,4.],4),
    ([1.,1.],[2.,2.],4),
    ([1,1],[2.,2.],True),
    ([1,1],[2.,2.],120001),
])
def test_bad_or_infeasible_input_fails_closed(prior,target,total):
    with pytest.raises(ValueError):
        allocate_counts(np.asarray(prior),np.asarray(target),total)
