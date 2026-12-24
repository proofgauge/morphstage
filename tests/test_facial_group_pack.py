"""Optional semantic facial masks; format fixtures are not human assets."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))

from lib.gnm_io import FACIAL_GROUP_SPEC, _optional_facial_groups
from tools.export_gnm import facial_groom_group_arrays


def test_optional_groups_complete_binary_and_legacy_absence():
    names=FACIAL_GROUP_SPEC["groups"]
    prefix=FACIAL_GROUP_SPEC["prefix"]
    manifest={"facialGroomGroups":list(names),"sourceWeightsSha256":FACIAL_GROUP_SPEC["sourceWeightsSha256"]}
    masks={prefix+n:np.array([1,0,1],np.uint8) for n in names}
    assert _optional_facial_groups({}, {}, 3) is None
    actual=_optional_facial_groups(manifest,masks,3)
    assert list(actual)==names and all(mask.dtype==np.bool_ for mask in actual.values())
    for mask in actual.values():
        np.testing.assert_array_equal(mask,[True,False,True])
    with pytest.raises(ValueError,match="undeclared"):
        _optional_facial_groups({},masks,3)
    with pytest.raises(ValueError,match="Incomplete"):
        _optional_facial_groups(manifest,{k:v for k,v in masks.items() if k!=prefix+names[0]},3)
    with pytest.raises(ValueError,match="Incomplete"):
        _optional_facial_groups({**manifest,"sourceWeightsSha256":"wrong"},masks,3)
    with pytest.raises(ValueError,match="Invalid facial"):
        _optional_facial_groups(manifest,{**masks,prefix+names[0]:np.array([2,0,1],np.uint8)},3)
    with pytest.raises(ValueError,match="Invalid facial"):
        _optional_facial_groups(manifest,{**masks,prefix+names[0]:np.zeros(3,np.uint8)},3)
    with pytest.raises(ValueError,match="Invalid facial"):
        _optional_facial_groups(manifest,{**masks,prefix+names[0]:np.array([True,False,True])},3)


def test_exporter_uses_only_the_named_official_selection_api():
    # Unit-format stub, never persisted/rendered as GNM.
    class Model:
        num_vertices=3
        def __init__(self):
            self.called=[]
        def vertex_group_mask(self,name):
            self.called.append(name)
            return np.array([True,False,True])
    model=Model()
    masks=facial_groom_group_arrays(model)
    assert model.called==FACIAL_GROUP_SPEC["groups"]
    assert list(masks)==[FACIAL_GROUP_SPEC["prefix"]+n for n in model.called]
    assert all(v.dtype==np.uint8 and v.tolist()==[1,0,1] for v in masks.values())
    class Broken(Model):
        def vertex_group_mask(self,name):
            return np.zeros(3,bool)
    with pytest.raises(ValueError,match="Invalid official facial group"):
        facial_groom_group_arrays(Broken())
