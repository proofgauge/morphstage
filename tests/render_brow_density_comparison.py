"""Matched authentic actor front brow density comparison; diagnostic only.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/render_brow_density_comparison.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS OUTPUT_DIR
"""
from pathlib import Path
import hashlib,json,sys,time
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg,facial_runtime as fr
from lib.gnm_scene import GnmScene
from lib.scene import load_scene,validate_scene_dict
from lib.brow_density_research import prepare_brow_density_binding
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=3:raise ValueError("Pass authorized local formal pack, official local weights, and comparison output directory")
pack,weights,out=map(Path,args)
if not out.is_dir():raise ValueError("Output directory must already be authorized")
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);official=fg.read_verified_facial_groups(weights,a)
groups=a["facial_groom_groups"];assert set(official)==set(groups) and all(np.array_equal(official[k],groups[k]) for k in groups)
character._ASSET=a
s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair_present=False,facial_groom_detail="native_strands",beard="full")
s["character"]["facial_brows"]=dict(length_m=.008,color="#694B36",density=1.,present=True)
s["character"]["facial_jaw"]=dict(length_m=.016,color="#332211",density=1.,present=False)
s["character"]["facial_mustache"]=dict(length_m=.012,color="#332211",density=1.,present=False)
s=validate_scene_dict(s)
g=GnmScene();root,objs,e=g.build(s,0.)
key="facial_brows";assert key in g.objects and len(g.objects[key].data.curves)==761
assert "hair" not in g.objects and "beard" not in g.objects
b0=g._facial_runtime.states[key]["binding"]
cap=e["body"][b0.cap]
center=np.mean(cap,axis=0);target=Vector((float((cap[:,0].min()+cap[:,0].max())*.5),float(-center[2]),float((cap[:,1].min()+cap[:,1].max())*.5-.018)))
width=max(.14,float(np.ptp(cap[:,0]))*1.25)
scene=bpy.context.scene
data=bpy.data.cameras.new("Matched frontal brow camera");cam=bpy.data.objects.new("Matched frontal brow camera",data);bpy.context.collection.objects.link(cam)
cam.location=target+Vector((0.,-.45,0.));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
data.type="ORTHO";data.ortho_scale=width;data.clip_start=.01;data.clip_end=10.;scene.camera=cam
def area(name,offset,power,size,color):
 d=bpy.data.lights.new(name,"AREA");d.energy=power;d.shape="DISK";d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o)
 o.location=target+Vector(offset);o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
area("Matched soft key",(-.13,-.30,.16),45.,.24,(1.,.94,.86))
area("Matched soft fill",(.16,-.25,.055),18.,.22,(.88,.94,1.))
if scene.world is None:scene.world=bpy.data.worlds.new("Matched neutral world")
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.15,.15,.15,1.);bg.inputs["Strength"].default_value=.3
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=64;scene.cycles.use_denoising=False;scene.cycles.seed=314159
scene.render.threads_mode="FIXED";scene.render.threads=1;scene.render.resolution_x=1440;scene.render.resolution_y=860;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB";scene.render.image_settings.color_depth="8";scene.render.image_settings.compression=15
scene.view_settings.view_transform="AgX"
def render(tag):
 f=out/(tag+".png");scene.render.filepath=str(f);t=time.perf_counter();bpy.ops.render.render(write_still=True)
 if not f.is_file():raise ValueError("Comparison render did not write the requested PNG")
 print("RENDER",json.dumps(dict(tag=tag,file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size,
       seconds=time.perf_counter()-t,width=1440,height=860,samples=64,one_cpu=True)),flush=True)
print("MATCHED_VIEW",json.dumps(dict(target=list(target),camera=list(cam.location),ortho_width=width,pose="idle t0",brow_length_m=.008,source_count=761,skin=e["colors"]["skin"])),flush=True)
render("brows-before")
old=fr.prepare_facial_binding
try:
 g._facial_runtime.drop(key,g.objects);fr.prepare_facial_binding=prepare_brow_density_binding;g._sync_face(e)
 b1=g._facial_runtime.states[key]["binding"]
 assert len(g.objects[key].data.curves)==761 and np.array_equal(b0.strand_ids,b1.strand_ids)
 assert np.count_nonzero(b0.root_faces!=b1.root_faces)==13
 render("brows-after")
finally:fr.prepare_facial_binding=old
print("MATCHED_RENDER_COMPLETE_PHYSICAL_HOLD",flush=True)
