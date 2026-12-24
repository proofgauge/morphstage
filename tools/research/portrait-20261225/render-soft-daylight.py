"""Private exact matched extended daylight key only; research, not a skin fix."""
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

out=here/'soft-daylight-visual';out.mkdir(exist_ok=True);configure_render(s,out)
sc=bpy.context.scene;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
sun=bpy.data.objects.get('MS_Sun')
if sun is None or sun.data.type!='SUN':raise ValueError('Exact expected sun unavailable')
print('SUN_BASE',sun.data.angle,sun.data.energy,tuple(sun.rotation_euler),flush=True)
if abs(sun.data.angle-.009)>1e-6:raise ValueError('Unexpected baseline')
sun.data.angle=math.radians(12.)
sc.render.filepath=str(out/'extended_key.png')
bpy.ops.render.render(write_still=True)
print('SUN_CANDIDATE',sun.data.angle,sun.data.energy,tuple(sun.rotation_euler),flush=True)
