"""Explicit scalp controls and replacement lifecycle (no fake renderer claim)."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.groom_controls import resolve_hair_controls,validate_hair_render,native_strand_count
from lib.scene import validate_scene_dict, default_scene
from lib import gnm_scene
from lib.character import cast_members
from lib.gnm_io import actor_eye_asset


def test_legacy_defaults_and_explicit_native_count_presence():
    legacy=resolve_hair_controls({})
    assert legacy=={"detail":"legacy","present":True,"density":1.,"length_m":None}
    assert native_strand_count(legacy)==0
    n=resolve_hair_controls({"hair_detail":"native_strands","hair_density":0.,"hair_length_m":.10})
    assert native_strand_count(n)==54000
    assert native_strand_count(resolve_hair_controls({"hair_detail":"native_strands","hair_density":.5}))==60000
    assert native_strand_count(resolve_hair_controls({"hair_detail":"native_strands"}))==120000
    absent=resolve_hair_controls({"hair_detail":"native_strands","hair_present":False})
    assert native_strand_count(absent)==0
    validate_hair_render(n,{"engine":"cycles","format":"mp4"})
    validate_hair_render(absent,{"engine":"eevee","format":"glb"})
    with pytest.raises(ValueError,match="Cycles PNG"):
        validate_hair_render(n,{"engine":"eevee","format":"png_seq"})
    with pytest.raises(ValueError,match="Cycles PNG"):
        validate_hair_render(n,{"engine":"cycles","format":"glb"})
    for invalid in ({"hair_density":float("nan")},{"hair_present":"false"},{"hair_length_m":.10},{"hair_detail":"native_strands","hair_length_m":.31}):
        with pytest.raises(ValueError):
            resolve_hair_controls(invalid)


def test_primary_cast_native_override_and_legacy_length_absence():
    d=default_scene()
    d["character"].update(hair_detail="native_strands",hair_length_m=.10,hair_density=.5)
    d["characters"]=[{"id":"native"},{"id":"legacy","hair_detail":"legacy"},{"id":"absent","hair_present":False}]
    parsed=validate_scene_dict(d)
    # Inherited optional controls remain absent in saved members.
    assert "hair_length_m" not in parsed["characters"][0]
    assert "hair_detail" not in parsed["characters"][0]
    assert "hair_length_m" not in parsed["characters"][1]
    assert not parsed["characters"][2]["hair_present"]
    resolved=cast_members(parsed)
    assert resolved[0]["hair_length_m"]==.10
    assert "hair_length_m" not in resolved[1]
    assert native_strand_count(resolve_hair_controls(resolved[0]))==60000
    parsed["character"].update(hair_length_m=.12,hair_density=.8,hair_present=False)
    checked_again=validate_scene_dict(parsed)
    resolved=cast_members(checked_again)
    assert resolved[0]["hair_length_m"]==.12 and resolved[0]["hair_density"]==.8
    assert not resolved[0]["hair_present"]
    assert "hair_length_m" not in resolved[1] and resolved[1]["hair_detail"]=="legacy"
    assert resolved[2]["hair_present"] is False
    # A real explicit override still takes precedence.
    checked_again["characters"][0]["hair_present"]=True
    checked_again["characters"][0]["hair_length_m"]=.08
    assert resolve_hair_controls(cast_members(checked_again)[0])["length_m"]==.08
    assert native_strand_count(resolve_hair_controls(cast_members(checked_again)[0]))==96000

def test_cast_schema_bound_and_object_shape():
    for invalid in (None, [], [{}]*9, {}, [None]):
        d=default_scene();d["characters"]=invalid
        with pytest.raises(ValueError,match="1–8 objects"):
            validate_scene_dict(d)
        with pytest.raises(ValueError,match="1–8 objects"):
            cast_members(d)
    d=default_scene();d["characters"]=[{"id":str(i)} for i in range(8)]
    assert len(cast_members(validate_scene_dict(d)))==8


def test_native_groom_update_rebuild_density_and_remove(monkeypatch):
    """Only orchestration test: actual Blender curve update is a separate gate."""
    builder=gnm_scene.GnmScene()
    builder.cast=[{"id":"hero"}]
    neutral=np.zeros((3,3),dtype=np.float32)
    asset={"positions":np.zeros((3,3)), "joint_bind":neutral, "manifest":{"morphs":["height"]},
           "eye_bind":([1,2],np.ones((1,2,3),dtype=np.float32),neutral)}
    base={"id":"hero","source_asset":asset, "asset":asset,"rest":asset["positions"],"body":asset["positions"],
          "hair":np.empty((0,3)),"hair_indices":np.empty(0,dtype=np.uint32),"hair_style":"short_textured",
          "colors":{"hair":"#223344"},"hair_authored_color":"#223344","wind_force":np.zeros(3)}
    calls=[]
    def binding(a,density):
        assert a is asset
        count=int(max(.45,density)*120000+.5)
        calls.append(("binding",count))
        return SimpleNamespace(strand_ids=np.empty(count),source_positions_id=id(a["positions"]))
    def comb(a,rest,body,**kwargs):
        assert a is asset
        b=kwargs["binding"];calls.append(("comb",len(b.strand_ids),kwargs["length_m"]))
        return SimpleNamespace(bundle=b,guide_inside_count=0,child_radius_gap_failures=0,child_near_count=10,guide_arc_min_ratio=1.,guide_arc_max_ratio=1.,guide_repaired_points=0)
    def make(name,b,color):
        n=len(b.strand_ids);calls.append(("make",n))
        return SimpleNamespace(data=SimpleNamespace(curves=range(n),points=range(n*8)))
    def drop(key):
        if key in builder.objects:calls.append(("drop",len(builder.objects[key].data.curves)))
        builder.objects.pop(key,None);builder._hair_modes.pop(key,None);builder._hair_bindings.pop(key,None);builder._hair_sources.pop(key,None);builder._hair_colors.pop(key,None)
    monkeypatch.setattr(gnm_scene,"prepare_scalp_binding",binding)
    monkeypatch.setattr(gnm_scene,"build_scalp_rest_comb",comb)
    monkeypatch.setattr(gnm_scene,"make_native_hair_object",make)
    monkeypatch.setattr(gnm_scene,"update_native_hair_object",lambda obj,b:calls.append(("update",len(b.strand_ids))))
    monkeypatch.setattr(gnm_scene,"set_native_hair_color",lambda obj,color:calls.append(("color",color)))
    monkeypatch.setattr(builder,"_drop_scalp",drop)
    def run(density,length,present=True,color="#223344"):
        e={**base,"asset":actor_eye_asset(asset,{"height":.8}),"hair_controls":resolve_hair_controls({"hair_detail":"native_strands","hair_density":density,"hair_length_m":length,"hair_present":present}),"colors":{"hair":color}}
        builder._sync_scalp(e)
    run(0.,.035)
    first=builder.objects["hair"]
    assert builder.hair_diagnostics["hair"]["native_strands"]==54000
    run(0.,.10,color="#112233")
    assert builder.objects["hair"] is first
    assert ("update",54000) in calls and ("color","#112233") in calls
    run(.5,.10)
    assert builder.objects["hair"] is not first
    assert ("drop",54000) in calls and builder.hair_diagnostics["hair"]["native_strands"]==60000
    run(.5,.10,False)
    assert "hair" not in builder.objects and builder.hair_diagnostics["hair"]["native_strands"]==0
    monkeypatch.setattr(gnm_scene,"build_scalp_rest_comb",lambda *a,**kw:SimpleNamespace(guide_inside_count=1,child_radius_gap_failures=0,guide_arc_min_ratio=1.,guide_arc_max_ratio=1.))
    with pytest.raises(ValueError,match="control-point check"):
        run(.5,.10)
    assert "hair" not in builder.objects
