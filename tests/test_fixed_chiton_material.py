"""Fixed identity material reference without changing the original neutral fit."""
from pathlib import Path
import sys
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tests")]

from lib import wardrobe
from lib.gnm_io import load_gnm_asset,apply_morphs,apply_joint_morphs
from lib.motion import evaluate_animation,solve_pose
from lib.scene import load_scene
from test_morph_joint_bind import profiles

def by(layers,name):
    return next(l for l in layers if l["name"]==name)

def equal_layer(a,b):
    assert a["name"]==b["name"]
    for k in ("positions","indices","skin_index","skin_weight","sources"):
        assert (k in a)==(k in b)
        if k in a:np.testing.assert_array_equal(a[k],b[k])

def test_fixed_chiton_identity_pattern_is_only_lower():
    a=load_gnm_asset()
    if not a["joint_morphs"]:pytest.skip("Verified morph-aware pack required")
    s=load_scene(ROOT/"presets"/"athletic_walk.json")
    cases=[s["character"]["morphs"],profiles(a)["tall_feminine"]]
    w=wardrobe.resolve_wardrobe({**s["character"],"outfit":"greek_chiton","wardrobe":{"modesty_mode":"youtube_safe"}})
    original_reference=None
    for morph in cases:
        bind=apply_joint_morphs(a,morph);identity=apply_morphs(a,morph)
        neutral=wardrobe.build_wardrobe(a,identity,w,bind_joints=bind)
        fixed=wardrobe.build_wardrobe(a,identity,w,bind_joints=bind,chiton_material_rest=identity)
        for p,q in zip(neutral,fixed,strict=True):equal_layer(p,q)
        ref=by(neutral,"chiton_lower")
        if original_reference is not None:assert not np.array_equal(ref["positions"],original_reference)
        original_reference=ref["positions"].copy()
        changed=[]
        for t in (20/24,0.,13/24,2/24,20/24):
            pose=evaluate_animation({"clip":"walk_cycle"},t,motion_root=ROOT)
            _,_,_,weights=solve_pose(a,pose,bind)
            corrective_rest=apply_morphs(a,morph,weights)
            legacy=wardrobe.build_wardrobe(a,corrective_rest,w,bind_joints=bind)
            fixed=wardrobe.build_wardrobe(a,corrective_rest,w,bind_joints=bind,chiton_material_rest=identity)
            equal_layer(by(fixed,"chiton_lower"),ref)
            for p,q in zip(legacy,fixed,strict=True):
                if p["name"]!="chiton_lower":equal_layer(p,q)
            changed.append(np.any(by(legacy,"chiton_lower")["positions"]!=ref["positions"]))
        assert any(changed), "Real corrective should reproduce the old reference defect"
        other_length={**w,"hem_length":.5}
        short=wardrobe.build_wardrobe(a,identity,other_length,bind_joints=bind,chiton_material_rest=identity)
        assert not np.array_equal(by(short,"chiton_lower")["positions"],ref["positions"])
    # Non-target call explicitly supplied identity does not create a
    # lower chiton or alter another outfit's authored geometry.
    for outfit in ("sport_set","roman_tunica","business_suit"):
        style=wardrobe.resolve_wardrobe({**s["character"],"outfit":outfit,"wardrobe":{}})
        old=wardrobe.build_wardrobe(a,corrective_rest,style,bind_joints=bind)
        new=wardrobe.build_wardrobe(a,corrective_rest,style,bind_joints=bind,chiton_material_rest=identity)
        for p,q in zip(old,new,strict=True):equal_layer(p,q)
