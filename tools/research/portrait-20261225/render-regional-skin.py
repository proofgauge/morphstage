"""Actual matched GnmScene static blink phases from the exact validated fixed fixture."""
from pathlib import Path
import sys,math,hashlib
from unittest.mock import patch
import numpy as np,bpy
from mathutils import Vector
here=Path(__file__).resolve().parent;rt=here.parents[1];root=rt.parent;sys.path.insert(0,str(rt/'blender'))
from lib import character,plant
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.gnm_scene import GnmScene,add_ground,_update_mesh
from lib.lighting import setup_lighting,apply_view_grade
from lib.render import configure_render
asset=load_gnm_asset(root/'morphstage-eye-current-lab/assets/gnm')
with np.load(here/'private-current-blink-poses.npz',allow_pickle=False) as z:
    base=z['base'].copy();m=z['movable'].copy();phases={k:z['phase_'+k].copy() for k in ('0.0','0.5','1.0')}
s=load_scene(rt/'presets/athletic_walk.json');s['animation']['clip']='idle';s['render'].update(width=800,height=800,samples=24,format='png_seq',device='CPU')
original=character.evaluate_animation
def exact_gaze(*args,**kwargs):
    p=original(*args,**kwargs)
    for n in ('left_eye','right_eye'):p.joint(n).yaw=0;p.joint(n).flex=0
    return p
with patch.object(character,'get_asset',lambda:asset),patch.object(character,'evaluate_animation',exact_gaze),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
    b=GnmScene();_,_,e=b.build(s,0.)
assert np.array_equal(e['body'],base),('Actual base differs',np.linalg.norm(e['body']-base,axis=1).max())
print('BLINK_ACTUAL_SCENE_EXACT_BASE',base.shape,int(m.sum()),flush=True)
eye_before={}
for key in ('eye','cornea'):
    ob=b.objects.get(key)
    if ob is None:raise ValueError('Missing actual eye object')
    arr=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',arr);eye_before[key]=arr.tobytes()
for key in ('hair','beard'):
    if key in b.objects:b.objects[key].hide_render=True
add_ground(s);light=s['lighting'];setup_lighting(light,None,float(light.get('hdri_strength',.6)),'photoreal');apply_view_grade(light)
# Tight fixed portrait around the eye area; no new geometry/material for face.
head=e['body'][asset['masks']['head']];lo=head.min(0);hi=head.max(0);mid=(lo+hi)/2
eyes=e['body'][asset['masks']['eye']|asset['masks']['cornea']];em=eyes.mean(0)
target=Vector((float(em[0]),float(-em[2]),float(em[1]-.012)))
cd=bpy.data.cameras.new('BlinkAuditCamera');cd.lens=58;cd.sensor_fit='VERTICAL';cd.sensor_height=24;cam=bpy.data.objects.new('BlinkAuditCamera',cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
angle=math.radians(7);dist=.53;cam.location=target+Vector((math.sin(angle)*dist,-math.cos(angle)*dist,.005));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
sys.path.insert(0,str(here))
from probe_regional_skin_research import weights_for_source,DELTA
from colour_math_research import srgb_linear_hex,linear_to_lab,lab_to_linear
weights,report=weights_for_source(root/'morphstage-official-gnm/gnm_body.npz',asset)
base_color=srgb_linear_hex(e['colors']['skin']);lab=linear_to_lab(base_color);targets={}
for name,delta in DELTA.items():
    t=.65; rgb=lab_to_linear(lab+t*delta)
    if not np.all((rgb>=0)&(rgb<=1)):
        lo,hi=0.,t
        for _ in range(32):
            m=(lo+hi)/2;q=lab_to_linear(lab+m*delta)
            if np.all((q>=0)&(q<=1)):lo=m
            else:hi=m
        t=lo;rgb=lab_to_linear(lab+t*delta)
    targets[name]=rgb
    print('REGIONAL_COLOR_SOURCE',name,report[name],t,base_color.tolist(),rgb.tolist(),flush=True)
mat=b.objects['skin'].data.materials[0];nodes=mat.node_tree.nodes;links=mat.node_tree.links;bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED');assert not bsdf.inputs['Base Color'].is_linked and np.allclose(tuple(bsdf.inputs['Base Color'].default_value),(*base_color,1.),atol=1e-6)
mesh=b.objects['skin'].data;before=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',before)
out=here/'regional-skin-visual';out.mkdir(exist_ok=True);configure_render(s,out);sc=bpy.context.scene;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
for tag in ('baseline','regional_material'):
    if tag=='regional_material':
        prev=None
        for name,w in weights.items():
            at=mesh.attributes.new(name='MS_Regional_'+name,type='FLOAT',domain='POINT');at.data.foreach_set('value',w);readback=np.empty(len(w),np.float32);at.data.foreach_get('value',readback);assert readback.tobytes()==w.tobytes()
            attr=nodes.new('ShaderNodeAttribute');attr.attribute_name=at.name
            mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[1].default_value=(*base_color,1.);mix.inputs[2].default_value=(*targets[name],1.);links.new(attr.outputs['Fac'],mix.inputs[0])
            if prev is not None:links.new(prev,mix.inputs[1])
            prev=mix.outputs[0]
        links.new(prev,bsdf.inputs['Base Color'])
    actual=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',actual);assert before.tobytes()==actual.tobytes()
    sc.render.filepath=str(out/(tag+'.png'));bpy.ops.render.render(write_still=True)
    print('REGIONAL_SKIN_RENDERED',tag,flush=True)
