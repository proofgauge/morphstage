"""Full native short scalp projection and primary optical lobe diagnostic.
No production use; both physical and artistic HOLDs evaluated separately.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_cap_optics_research.py -- FORMAL_PACK PRIVATE_OUTPUT
"""
from pathlib import Path
from copy import deepcopy
import hashlib,math,sys,json,time
import bpy,numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.gnm_scene import GnmScene,add_ground
from lib.lighting import setup_lighting,apply_view_grade
from lib.render import configure_render
from lib.hair_strands import prepare_scalp_binding,srgb_to_linear,hex_to_rgb,set_native_hair_color
from lib.native_position_refresh_research import make_native_refresh_object,drop_native_refresh_object
from lib.hair_primary_glint_research import apply_primary_coat
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("Authorized pack and private local output only")
pack,out=Path(args[0]),Path(args[1])
if hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()!="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf":raise ValueError("Wrong asset")
official=pack.parent.parent.parent/"morphstage-official-gnm"/"gnm_body.npz"
with official.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
with np.load(official,allow_pickle=False) as z:
 ears0=z["vertex_groups"][list(z["vertex_group_names"]).index("ears")]
 assert ears0.shape==(37105,) and np.isin(ears0,[0,1]).all()
 ears=ears0.astype(bool)
out.mkdir(exist_ok=True)
a=load_gnm_asset(pack);character._ASSET=a;full=prepare_scalp_binding(a,1.);assert len(full.strand_ids)==120000
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s["render"].update(engine="cycles",format="png_seq",device="CPU",width=900,height=900,samples=16)
s=validate_scene_dict(s);e=character.evaluate_character(s,0.)
assert hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()=="f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0"
background=deepcopy(s);background["character"]["hair_present"]=False;background=validate_scene_dict(background)
b=GnmScene();root,_,base=b.build(background,0.);assert np.array_equal(e["body"],base["body"])
add_ground(s);lighting=s["lighting"];setup_lighting(lighting,None,float(lighting.get("hdri_strength",.6)),"photoreal");apply_view_grade(lighting)
v=e["body"][e["asset"]["masks"]["head"]];lo=v.min(0);hi=v.max(0);mid=(lo+hi)/2
target=Vector((float(mid[0]),float(-mid[2]),float(mid[1])));h=float(hi[1]-lo[1]);dist=max(.65,h*4.4)
camera_data=bpy.data.cameras.new("Audit fixed camera");camera_data.lens=58;camera_data.sensor_fit="VERTICAL";camera_data.sensor_height=24
camera=bpy.data.objects.new("Audit fixed camera",camera_data);bpy.context.collection.objects.link(camera);bpy.context.scene.camera=camera
configure_render(s,out);sc=bpy.context.scene;sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
sc.render.use_border=True;sc.render.use_crop_to_border=True
sc.render.border_min_x=.20;sc.render.border_max_x=.78;sc.render.border_min_y=.32;sc.render.border_max_y=.86
sc.render.dither_intensity=0.
result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=full,wind=e["wind_force"])
assert result.guide_inside_count==0 and result.child_radius_gap_failures==0 and .9<=result.guide_arc_min_ratio<=result.guide_arc_max_ratio<=1.18
obj,g=make_native_refresh_object("Diagnostic native scalp baseline",result.bundle,e["colors"]["hair"]);obj.parent=root
shader=next(x for x in obj.data.materials[0].node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED")
def bits(x,y):return np.array_equal(np.ascontiguousarray(x,np.float32).view(np.uint32),np.ascontiguousarray(y,np.float32).view(np.uint32))
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def quant(x):return np.quantile(x,[0.,.1,.5,.9,.95,.99,1.]).tolist()
def read():
 n=len(obj.data.curves);assert n==120000 and len(obj.data.points)==960000
 xyz=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",xyz);xyz=xyz.reshape(n,8,3)
 p=np.stack((xyz[:,:,0],xyz[:,:,2],-xyz[:,:,1]),axis=-1)
 radius=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",radius);radius=radius.reshape(n,8)
 assert bits(p,result.bundle.positions) and bits(radius,result.bundle.radii)
 return p,radius
p,r=read();old_hash=(digest(p),digest(r));identity=(obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer())
assert len(full.strand_ids)==120000 and len(np.unique(full.strand_ids))==120000
source=full.cap[full.faces];tri=np.asarray(a["positions"],float)[source]
area=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);assert np.all(area>0.)
counts=np.bincount(full.root_faces,minlength=len(source));assert counts.sum()==120000
edge=np.sort(np.stack((source[:,[0,1]],source[:,[1,2]],source[:,[2,0]]),axis=1).reshape(-1,2),axis=1)
u,rev,degree=np.unique(edge,axis=0,return_inverse=True,return_counts=True);boundary=(degree[rev].reshape(-1,3)==1).any(1)
touch=ears[source].any(1);strict_ear=ears[source].all(1);arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=-1).sum(1)
def region(mask):
 mask=np.asarray(mask,bool);ad=area[mask];cd=counts[mask];in_child=mask[full.root_faces];assert len(ad) and in_child.any()
 return dict(faces=int(mask.sum()),area_cm2=float(ad.sum()*1e4),roots=int(cd.sum()),roots_cm2=float(cd.sum()/(ad.sum()*1e4)),
             face_density_unweighted_quant=quant(cd/(ad*1e4)),zero_root_faces=int((cd==0).sum()),child_arc_mm=quant(arc[in_child]*1000.))
ref=np.einsum("ni,nij->nj",full.barycentric.astype(float),e["body"][source[full.root_faces]].astype(float));err=float(np.linalg.norm(p[:,0].astype(float)-ref,axis=1).max());assert err<=5.e-7
print("CAP_ROOT_REGION",json.dumps(dict(count=120000,points=960000,root_error_um=err*1e6,root_source_hash=digest(source[full.root_faces]),positions_sha=old_hash[0],radii_sha=old_hash[1],
 cap=region(np.ones(len(source),bool)),boundary=region(boundary),interior=region(~boundary),ear_touch=region(touch),ear_all=region(strict_ear),non_ear=region(~touch),boundary_edge_count=int((degree==1).sum()),ear_guides=int(ears[full.cap].sum()))),flush=True)
def camera_set(angle):
 ang=math.radians(angle)
 camera.location=target+Vector((math.sin(ang)*dist,-math.cos(ang)*dist,.045))
 camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
def shot(name,angle):
 camera_set(angle);sc.render.filepath=str(out/(name+".png"))
 print("NATIVE_CAP_RENDER",name,flush=True);start=time.monotonic();bpy.ops.render.render(write_still=True)
 print("NATIVE_CAP_RENDERED",name,time.monotonic()-start,flush=True)
def socket_state():
 o={}
 for x in shader.inputs:
  val=getattr(x,"default_value",None)
  if isinstance(val,(float,int,str,bool)) or val is None:o[x.name]=val
  else:o[x.name]=tuple(val)
 return o
before=socket_state();assert np.allclose(before["Color"],(*srgb_to_linear(hex_to_rgb(e["colors"]["hair"])),1.),atol=1e-6)
assert shader.model=="CHIANG" and shader.parametrization=="COLOR"
views=(("profile",90.),("rear",145.))
for seed in (47,48):
 sc.cycles.seed=seed
 for vname,angle in views:shot("baseline_"+str(seed)+"_"+vname,angle)
optics=apply_primary_coat(shader);after=socket_state()
assert [k for k in before if before[k]!=after[k]]==["Coat"]
assert tuple(after["Color"])==tuple(before["Color"])
# Confirm existing color control remains usable and coat unaffected; restore.
set_native_hair_color(obj,"#785332")
assert np.allclose(shader.inputs["Color"].default_value,(*srgb_to_linear(hex_to_rgb("#785332")),1.),atol=1e-6)
assert shader.inputs["Coat"].default_value==optics["stored_coat"]
set_native_hair_color(obj,e["colors"]["hair"]);assert socket_state()==after
post=read();assert bits(post[0],p) and bits(post[1],r)
assert (obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer())==identity
print("CAP_COAT_CANDIDATE",json.dumps(dict(optics=optics,changed_inputs=["Coat"],geometry_bits=True,identity=True,
color_control_roundtrip=True,old_color=before["Color"],new_color=after["Color"],old_gate={"guide_inside":result.guide_inside_count,"child_radius":result.child_radius_gap_failures,
"arc":[result.guide_arc_min_ratio,result.guide_arc_max_ratio]})),flush=True)
sc.cycles.seed=47
for vname,angle in views:shot("coat_47_"+vname,angle)
after2=read();assert bits(after2[0],p) and bits(after2[1],r)
# Actual ray projection, independent of shade. Red=native shaft coverage,
# green=original cap source triangle, blue=only all-ear source triangles.
# Emission flat masks are private diagnostic views, never appearance assets.
def em(name,RGB):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear()
 src=n.new("ShaderNodeEmission");src.inputs["Color"].default_value=(*RGB,1.);src.inputs["Strength"].default_value=1.
 dst=n.new("ShaderNodeOutputMaterial");l.new(src.outputs[0],dst.inputs["Surface"]);return m
black=em("Diag black",(0.,0.,0.));hair_m=em("Diag hair R",(1.,0.,0.))
semantic=[black,em("Diag cap G",(0.,1.,0.)),em("Diag ear B",(0.,0.,1.)),em("Diag cap ear GB",(0.,1.,1.))]
# Set only material slots, not source geometry. All other objects occlude
# exactly as before but contribute zero to these three mask channels.
skin=b.objects["skin"]
for ob in list(bpy.context.scene.objects):
 if ob.type=="MESH" and ob!=skin:
  ob.data.materials.clear();ob.data.materials.append(black)
skin.data.materials.clear()
for m in semantic:skin.data.materials.append(m)
faces=np.empty(len(skin.data.polygons)*3,np.int32);skin.data.polygons.foreach_get("vertices",faces);faces=faces.reshape(-1,3)
assert len(skin.data.vertices)==len(a["positions"]) and faces.max()<len(a["positions"])
capfaces=set(map(tuple,np.sort(source,axis=1).tolist()))
is_cap=np.array([tuple(t) in capfaces for t in np.sort(faces,axis=1)],bool)
is_ear=ears[faces].all(1)
assert is_cap.sum()==len(source) and is_ear.any()
skin.data.polygons.foreach_set("material_index",(is_cap.astype(np.int32)+2*is_ear.astype(np.int32)))
obj.data.materials[0]=hair_m
sc.world=bpy.data.worlds.new("Diagnostic black world");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(0,0,0,1)
sc.render.film_transparent=False;sc.view_settings.view_transform="Raw";sc.view_settings.look="None";sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
sc.render.image_settings.color_mode="RGB";sc.render.image_settings.color_depth="16"
sc.cycles.samples=8;sc.cycles.max_bounces=0;sc.cycles.seed=47
print("CAP_PROJECTION_MASK",json.dumps(dict(cap_faces=int(is_cap.sum()),strict_ear_faces=int(is_ear.sum()),cap_ear_faces=int((is_cap&is_ear).sum()),resolution=900,
 crop=[.20,.78,.32,.86],raw_RGB="R hair, G cap, B all-three-ear; no emission contributes elsewhere; all other objects occlude",samples=8)),flush=True)
for present in (False,True):
 obj.hide_render=not present
 for name,angle in views:shot(("mask_on_" if present else "mask_off_")+name,angle)
obj.hide_render=False
end=read();assert bits(end[0],p) and bits(end[1],r)
print("CAP_PROJECTION_GEOMETRY_STILL_EXACT",digest(end[0]),digest(end[1]),flush=True)
print("CAP_OPTICS_RESEARCH_DONE",flush=True)
