"""Data-free frozen DP boundary tests, no measured poses committed."""
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_support_extension_diagnostic import choose_frozen_neighbor,PRE,POST,BOUNDARY
from lib.constrained_retarget_prototype import axis_rotation
from lib.hold_support_transfer_diagnostic import FIRST,LAST


def _candidate(angle):
    return SimpleNamespace(hip_rotation=axis_rotation([1.,0.,0.],angle),
        knee_rotation=np.eye(3),foot_rotation=np.eye(3),source_deviation_rad=(0.,0.,0.))


@pytest.mark.parametrize("before",[True,False])
def test_frozen_neighbor_endpoint_anchors_same_existing_dp(before):
    a=_candidate(0.); b=_candidate(.5); core=_candidate(.48)
    seq=choose_frozen_neighbor([[a,b],[a,b]],core,.01,before)
    assert len(seq)==2 and all(c is b for c in seq)
    assert all(c is not core for c in seq)


def test_frozen_neighbor_infeasible_missing_tick_is_rejected():
    with pytest.raises(ValueError):
        choose_frozen_neighbor([[_candidate(0.)],[]],_candidate(0.),.01,True)


def test_prespecified_seam_samples_contiguous_and_not_overlap_core():
    assert PRE==tuple(range(2907,2913)) and POST==tuple(range(2949,2955))
    assert len(BOUNDARY)==6
    assert PRE[-1]+1==FIRST and POST[0]==LAST+1
    assert BOUNDARY[:3]==tuple(range(FIRST,FIRST+3))
    assert BOUNDARY[-3:]==tuple(range(LAST-2,LAST+1))
