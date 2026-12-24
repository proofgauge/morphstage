from pathlib import Path
import sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
import bpy
from lib.gnm_scene import GnmScene
from lib.scene import load_scene
from lib.fabric_reflectance import fabric_surface_parameters
from lib.wardrobe import FABRICS
from lib.materials import hex_to_rgb,srgb_linear
scene=load_scene(root/'presets'/'athletic_walk.json')
scene['animation'].update(clip='idle',fps=24,duration=1)
scene['weather']={'rain_intensity':0.,'wetness':0.,'wetness_rate':.18}
b=GnmScene();_,_,e=b.build(scene,0)
top=next(l for l in e['layers'] if l['name']=='top')
obj=b.objects[b._prefix(e.get('id') or 'hero','top')]
mat=obj.data.materials[0]
matptr=mat.as_pointer()
def assert_surface(w):
 bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 p=fabric_surface_parameters(top['fabric'],FABRICS[top['fabric']],w)
 keys={'Roughness':'roughness','Metallic':'metalness','Specular IOR Level':'specular','Sheen Weight':'sheen',
       'Sheen Roughness':'sheen_roughness','Coat Weight':'coat','Coat Roughness':'coat_roughness'}
 for k,v in keys.items(): assert abs(bsdf.inputs[k].default_value-p[v])<1e-6,(k,bsdf.inputs[k].default_value,p[v])
 c=e['wardrobe']['primary']; x=tuple(v*(1-p['darken']) for v in hex_to_rgb(c))
 actual=np.array(bsdf.inputs['Base Color'].default_value)
 assert np.max(np.abs(actual-np.array((*srgb_linear(x),1))))<1e-6
 assert obj.data.materials[0].as_pointer()==matptr
 print(w,'color',actual.tolist(),'roughness',p['roughness'],'sheen',p['sheen'],'coat',p['coat'],flush=True)
assert_surface(0.)
scene['weather']['wetness']=.6;b.update(scene,.125);assert_surface(.6)
scene['weather']['wetness']=1.;b.update(scene,.25);assert_surface(1.)
scene['weather']['wetness']=0.;b.update(scene,.375);assert_surface(0.)
print('Actual native material pointer and values pass, wetness update/revert.')
