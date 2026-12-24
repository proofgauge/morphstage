"""One non-native legacy regression at the same PR18 real actor idle t0.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_legacy.py -- FORMAL_PACK baseline|candidate
"""
from pathlib import Path
import hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset
from lib import character
from lib.gnm_scene import GnmScene
from lib.scene import load_scene,validate_scene_dict
from lib.materials import hex_to_rgb
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2 or args[1] not in ("baseline","candidate"):raise ValueError("Pass authorized official local pack and baseline|candidate")
pack,mode=Path(args[0]),args[1]
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);character._ASSET=a
def scene(color,present=True):
 s=load_scene(ROOT/"presets/athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair="short_textured",hair_present=present,hair_density=.5,hair_detail="legacy",
   hair_color=color,facial_groom_detail="legacy",beard="full" if present else "none",beard_density=.7,beard_color="#221100")
 return validate_scene_dict(s)
e0=character.evaluate_character(scene("#1e1510"),0.);e1=character.evaluate_character(scene("#694b36"),0.)
assert e0["asset"] is a is e1["asset"] and np.array_equal(e0["body"],e1["body"]) and np.array_equal(e0["rest"],e1["rest"])
g=GnmScene();g._root=bpy.data.objects.new("Legacy audit actor root",None);bpy.context.collection.objects.link(g._root)
def resources():
 return dict(objects=len(bpy.data.objects),meshes=len(bpy.data.meshes),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resources()
def sync(e):
 g._sync_scalp(e);g._sync_face(e)
def ident():
 return {k:(int(o.as_pointer()),int(o.data.as_pointer()),int(o.data.materials[0].as_pointer())) for k,o in g.objects.items()}
def digest(x,d):return hashlib.sha256(np.ascontiguousarray(x,dtype=d).tobytes()).hexdigest()
def snap(e):
 assert set(g.objects)=={"hair","beard"} and not g._facial_runtime.states
 out={}
 for key,obj in g.objects.items():
  assert obj.type=="MESH" and len(obj.modifiers)==0 and obj.parent==g._root and obj.pass_index==1
  m=obj.data;v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",v);v=v.reshape(-1,3)
  want=e[key];want=np.stack((want[:,0],-want[:,2],want[:,1]),axis=-1)
  assert np.array_equal(v.view(np.uint32),want.astype(np.float32).view(np.uint32))
  idx=np.empty(len(m.polygons)*3,np.int32);m.polygons.foreach_get("vertices",idx)
  assert np.array_equal(idx,e[key+"_indices"])
  bsdf=next(n for n in m.materials[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
  props={name:(list(bsdf.inputs[name].default_value) if name=="Base Color" else float(bsdf.inputs[name].default_value)) for name in ("Base Color","Roughness","Metallic","Coat Weight")}
  assert np.max(np.abs(np.array(props["Base Color"])-np.array((*hex_to_rgb(e["colors"][key]),1.))))<1.e-6
  out[key]=dict(vertices=len(v),triangles=len(m.polygons),vertices_sha256=digest(v,"<f4"),indices_sha256=digest(idx,"<i4"),shader=props)
 return out
sync(e0);old=snap(e0);ids=ident();active=resources()
assert active["groups"]==initial["groups"] and active["curves"]==initial["curves"]
sync(e1);new=snap(e1)
assert ident()==ids and resources()==active
assert old["hair"]["vertices_sha256"]==new["hair"]["vertices_sha256"] and old["hair"]["indices_sha256"]==new["hair"]["indices_sha256"]
assert old["hair"]["shader"]["Base Color"]!=new["hair"]["shader"]["Base Color"] and old["beard"]==new["beard"]
off=character.evaluate_character(scene("#694b36",False),0.);sync(off)
assert not g.objects and not g._facial_runtime.states and resources()==initial
print("LEGACY_EXACT",json.dumps(dict(mode=mode,old=old,new=new,same_object_data_material=True,resources_initial=initial,resources_active=active,resources_final=resources(),native_groups_never_created=True)),flush=True)
