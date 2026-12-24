"""Shared contract checks; no model files required."""
import copy
import json
import math
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
from lib.facial_controls import REGIONS, SPEC, facial_active, resolve_facial_controls, validate_facial_render
from lib.scene import validate_scene_dict, SceneError
from lib.character import cast_members


def scene():
    return json.loads((ROOT/'presets/athletic_walk.json').read_text())


def test_defaults_regions_and_render_contract():
    controls = resolve_facial_controls({})
    assert controls['detail']=='legacy'
    assert all(not facial_active(controls,r) for r in REGIONS)
    c = resolve_facial_controls({'facial_groom_detail':'native_strands','facial_brows':{'present':True,'color':'#42ABCD'},'facial_jaw':{'present':True,'density':0},'facial_mustache':{'present':True,'length_m':.04}})
    assert [facial_active(c,r) for r in REGIONS]==[True,False,True]
    assert c['regions']['brows']['color']=='#42abcd'
    assert c['regions']['brows']['length_m']==.006
    validate_facial_render(c,{'engine':'cycles','format':'png_seq'})
    for engine,format_ in [('eevee','mp4'),('cycles','glb')]:
        with pytest.raises(ValueError):validate_facial_render(c,{'engine':engine,'format':format_})
    validate_facial_render(resolve_facial_controls({'facial_groom_detail':'native_strands'}),{'engine':'eevee','format':'glb'})


@pytest.mark.parametrize('bad',[None,[],{'present':1},{'density':True},{'density':float('nan')},{'length_m':.0121},{'color':'#123'},{'color':'#112233x'},{'extra':1}])
def test_reject_malformed_fields(bad):
    with pytest.raises(ValueError):resolve_facial_controls({'facial_brows':bad})


def test_schema_profile_alignment():
    schema=json.loads((ROOT/'schema/scene.schema.json').read_text())
    for props in (schema['properties']['character']['properties'],schema['$defs']['castMember']['properties']):
        for region in REGIONS:
            value=props['facial_'+region]; profile=SPEC['regions'][region]
            assert not value['additionalProperties']
            assert value['properties']['length_m']['minimum']==profile['minimum']
            assert value['properties']['length_m']['maximum']==profile['maximum']
            assert value['properties']['color']['pattern']=='^#[0-9a-fA-F]{6}$'


def test_cast_whole_object_and_dynamic_inheritance():
    s=scene();s['character'].update(facial_groom_detail='native_strands',facial_brows={'present':True,'color':'#112233','density':.5});s['characters']=[{'id':'inherited'},{'id':'override','facial_brows':{'present':True}}]
    checked=validate_scene_dict(s)
    assert 'facial_brows' not in checked['characters'][0]
    assert 'facial_groom_detail' not in checked['characters'][0]
    members=cast_members(checked)
    assert resolve_facial_controls(members[0])['regions']['brows']['density']==.5
    assert resolve_facial_controls(members[1])['regions']['brows']['density']==1
    assert resolve_facial_controls(members[1])['regions']['brows']['color']=='#1b1410'
    checked['character']['facial_brows']['color']='#ff0000'
    assert resolve_facial_controls(cast_members(checked)[0])['regions']['brows']['color']=='#ff0000'
    s['render']['format']='glb'
    with pytest.raises(SceneError):validate_scene_dict(s)


def test_native_lifecycle_orchestration_and_no_stale_fallback(monkeypatch):
    from types import SimpleNamespace
    from lib import facial_runtime as mod
    from lib.gnm_io import actor_eye_asset
    import numpy as np
    rt = mod.FacialRuntime(); objects={}; keys={r:r for r in REGIONS}
    neutral=np.zeros((3,3),dtype=np.float32)
    asset={'facial_groom_groups':{},'joint_bind':neutral,'manifest':{'morphs':['height']},
           'eye_bind':([1,2],np.ones((1,2,3),dtype=np.float32),neutral)}
    counters={'make':0,'update':0,'color':[]}
    def drop(key,objs):
        rt.states.pop(key,None);rt.diagnostics.pop(key,None);objs.pop(key,None)
    monkeypatch.setattr(rt,'drop',drop)
    def bind(a,g,r,*,density,present):
        assert a is asset
        return SimpleNamespace(n=round(100*density))
    monkeypatch.setattr(mod,'prepare_facial_binding',bind)
    monkeypatch.setattr(mod,'build_facial_strands',lambda a,r,p,b,*,length_m:SimpleNamespace(strand_count=b.n,length=length_m))
    monkeypatch.setattr(mod,'eyebrow_eye_surface_check',lambda *args:{'roots_inside':0,'segments_intersecting':0})
    monkeypatch.setattr(mod,'oral_surface_centerline_check',lambda *args:0)
    def make(name,bundle,color):
        counters['make']+=1
        return SimpleNamespace(data=SimpleNamespace(curves=range(bundle.strand_count),points=range(8*bundle.strand_count)))
    monkeypatch.setattr(mod,'make_native_hair_object',make)
    monkeypatch.setattr(mod,'update_native_hair_object',lambda *args:counters.__setitem__('update',counters['update']+1))
    monkeypatch.setattr(mod,'set_native_hair_color',lambda obj,color:counters['color'].append(color))
    authored={'facial_groom_detail':'native_strands',**{f'facial_{r}':{'present':True} for r in REGIONS}}
    def sync():
        rt.sync(dict(source_asset=asset,asset=actor_eye_asset(asset,{"height":.8}),rest=None,body=None,facial_controls=resolve_facial_controls(authored)),keys=keys,objects=objects,root=None)
    sync(); refs=objects.copy();assert counters['make']==3
    authored['facial_brows']['color']='#abcdef';authored['facial_brows']['length_m']=.009;authored['facial_mustache']['present']=False;sync()
    assert set(objects)=={'brows','jaw'} and all(objects[k] is refs[k] for k in objects)
    assert '#abcdef' in counters['color']
    authored['facial_jaw']['density']=.5;sync();assert objects['jaw'] is not refs['jaw'] and rt.diagnostics['jaw']['native_strands']==50
    monkeypatch.setattr(mod,'oral_surface_centerline_check',lambda *args:1)
    with pytest.raises(ValueError,match='no fallback'):sync()
    assert not objects and not rt.states and not rt.diagnostics
