"""Opt-in real local Blender test for facial grooming; never downloads assets.

Run in an authorized already-installed bpy environment with a verified local
GNM pack exported with --facial-groom-masks. Use --full for full-density sampled
root and color readback. This is not a full physical-contact/visual gate.
"""
from pathlib import Path
import argparse
import json
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from lib.scene import load_scene, validate_scene_dict
from lib.gnm_scene import GnmScene
from lib.hair_strands import srgb_to_linear, hex_to_rgb


def run(full=False):
    s = load_scene(ROOT / 'presets' / 'athletic_walk.json')
    s['render'].update(engine='cycles', format='png_seq', device='CPU')
    density = 1. if full else .15
    s['character'].update(facial_groom_detail='native_strands',
        facial_brows=dict(present=True, density=density, length_m=.006, color='#442200'),
        facial_jaw=dict(present=True, density=density, length_m=.016, color='#332211'),
        facial_mustache=dict(present=True, density=density, length_m=.012, color='#221100'), beard='full')
    s = validate_scene_dict(s)
    b = GnmScene(); b.build(s, 0.)
    def pointer():
        return {k:b.objects[k].as_pointer() for k in b._facial_runtime.states}
    def report(t):
        skin = b.objects['skin'].data.vertices
        xy = np.empty(len(skin)*3, np.float32); skin.foreach_get('co', xy); xy = xy.reshape(-1,3)
        results={}
        for key,state in b._facial_runtime.states.items():
            binding=state['binding']; obj=b.objects[key]
            points=np.empty(len(obj.data.points)*3,np.float32)
            obj.data.attributes['position'].data.foreach_get('vector',points)
            points=points.reshape(-1,8,3)
            expected=np.einsum('ni,nid->nd',binding.barycentric,xy[binding.cap[binding.faces[binding.root_faces]]])
            root_error=float(np.max(np.linalg.norm(points[:,0]-expected,axis=1)))
            assert root_error < 5e-7
            shader=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=='BSDF_HAIR_PRINCIPLED')
            color=tuple(shader.inputs['Color'].default_value)
            wanted=(*srgb_to_linear(hex_to_rgb(s['character'][key]['color'])),1.)
            assert np.allclose(color,wanted,atol=1e-6)
            requested=max(1,int(np.floor(binding.full_count*s['character'][key]['density']+.5)))
            assert len(obj.data.curves)==requested==len(binding.strand_ids)
            results[key]=dict(count=requested,root_error_m=root_error,actual_linear_color=color)
        print('FACIAL_NATIVE_ACTUAL',t,json.dumps({'readback':results,'diagnostics':b.facial_diagnostics}),flush=True)
    first=pointer(); assert len(first)==3 and 'beard' not in b.objects
    report(0.)
    if full:
        b.update(s,.125); assert pointer()==first;report(.125)
        return
    s['character']['facial_brows']['length_m']=.008;s['character']['facial_brows']['color']='#665544'
    s['character']['facial_mustache']['present']=False
    b.update(s,.125); second=pointer();assert set(second)=={'facial_brows','facial_jaw'} and all(second[k]==first[k] for k in second)
    report(.125)
    s['character']['facial_jaw']['density']=.3;b.update(s,.25);third=pointer()
    assert third['facial_jaw']!=second['facial_jaw'] and third['facial_brows']==second['facial_brows']
    report(.25)
    s['character']['facial_groom_detail']='legacy';b.update(s,.375)
    assert not b._facial_runtime.states and not any(o.name.startswith('MS_NativeFacial_') for o in bpy.data.objects)
    report(.375)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--full',action='store_true')
    run(parser.parse_args().full)
