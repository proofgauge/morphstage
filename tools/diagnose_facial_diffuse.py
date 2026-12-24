from pathlib import Path
import sys,numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'blender'))
import bpy
from lib.scene import load_scene
from lib.gnm_scene import GnmScene
from lib.facial_diffuse import DIFFUSE_RATIO_ATTR,DIFFUSE_COLOR_NODE,diffuse_ratio
scene=load_scene(root/'presets'/'athletic_walk.json')
scene['animation'].update(clip='idle',fps=24,duration=1.0)
scene['weather']={'rain_intensity':0.,'wetness':0.,'wetness_rate':.18}
b=GnmScene();_,_,e=b.build(scene,0)
obj=b.objects['skin'];mat=obj.data.materials[0]; attr=obj.data.attributes[DIFFUSE_RATIO_ATTR]
p=attr.data
def read():
 a=np.empty(len(p)*3,dtype=np.float32);p.foreach_get('vector',a);return a.reshape(-1,3)
a=read()
r=diffuse_ratio(e['asset']['positions'],e['asset']['parts']['skin'],e['asset']['masks']['head'],e['asset']['masks']['skin'])
assert np.array_equal(a,r)
print('real GNM ratio min/max',a.min(0).tolist(),a.max(0).tolist(),flush=True)
node=mat.node_tree.nodes[DIFFUSE_COLOR_NODE]
start=np.asarray(node.outputs[0].default_value).copy();p0=mat.as_pointer()
scene['weather']['wetness']=.6;b.update(scene,.125)
wet=np.asarray(node.outputs[0].default_value).copy()
assert not np.array_equal(start,wet) and np.array_equal(a,read()) and obj.data.materials[0].as_pointer()==p0
scene['weather']['wetness']=0;b.update(scene,.25)
assert np.array_equal(start,np.asarray(node.outputs[0].default_value)) and np.array_equal(a,read())
print('actual dry-wet-dry RGB and neutral attribute pointer PASS',flush=True)
