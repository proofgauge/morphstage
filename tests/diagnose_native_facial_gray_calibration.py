"""Fixed-scene virtual grey-card exposure calibration and display-only audit.\nblender -b -t 2 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_gray_calibration.py -- FORMAL_PACK OFFICIAL_WEIGHTS PRIVATE_OUTPUT\n"""
from pathlib import Path
import sys,hashlib,json,time,math,resource
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg
from lib.gnm_scene import GnmScene
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=3:raise ValueError("Use authorized pack, weights and private output directory")
pack,weights,out=map(Path,args);out=out.resolve()
if not out.is_dir():raise ValueError("Authorize output first")
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];official=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(official)==set(fg.GROUPS) and all(np.array_equal(groups[k],official[k]) for k in groups)
character._ASSET=a
REGIONS=("brows","jaw","mustache")
B={"brows":(.006,"#694B36"),"jaw":(.004,"#614531"),"mustache":(.004,"#51371E")}
s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair_present=True,hair_detail="legacy",facial_groom_detail="native_strands",beard="full")
for reg in REGIONS:
 l,c=B[reg];s["character"]["facial_"+reg]=dict(present=True,density=1.,length_m=l,color=c)
s=validate_scene_dict(s);g=GnmScene();root,_,ev=g.build(s,0.)
assert ev["asset"] is a and len(ev["hair"])>0 and len(ev["beard"])==0
member=ev.get("id") or "hero";keys=g._face_keys(member)
def sha(v):return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
def file_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bits(x,y):return bool(np.array_equal(np.ascontiguousarray(x).view(np.uint8),np.ascontiguousarray(y).view(np.uint8)))
def mesh_state():
 result={}
 for k,obj in g.objects.items():
  if obj.type!="MESH":continue
  d=obj.data;v=np.empty(len(d.vertices)*3,np.float32);d.vertices.foreach_get("co",v)
  ix=np.empty(len(d.loops),np.int32);d.loops.foreach_get("vertex_index",ix)
  result[k]=dict(v=sha(v),indices=sha(ix),n=len(d.vertices),polys=len(d.polygons),
      id=(int(obj.as_pointer()),int(d.as_pointer()),*[int(m.as_pointer()) for m in d.materials]))
 return result
mesh0=mesh_state();assert g._prefix(member,"hair") in mesh0
def actual_native():
 result={}
 for reg in REGIONS:
  key=keys[reg];obj=g.objects[key];state=g._facial_runtime.states[key];b=state["binding"];n=len(b.strand_ids)
  p,r=pr.read_evaluated(obj,n);assert p.shape==(n,85,3) and r.shape==p.shape[:2]
  bundle=fg.build_facial_strands(a,ev["rest"],ev["body"],b,length_m=B[reg][0])
  assert bits(p[:,::12],bundle.positions) and bits(r[:,::12],bundle.radii)
  src=b.cap[b.faces[b.root_faces]];can=np.einsum("ni,nij->nj",b.barycentric.astype(float),ev["body"][src].astype(float))
  err=np.linalg.norm(p[:,0].astype(float)-can,axis=1);assert err.max()<=5e-7
  # Evaluated displayed material slot and original data both must reference actual original material.
  eo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
  assert len(obj.data.materials)==len(eo.data.materials)==1
  mat=obj.data.materials[0];em=eo.data.materials[0]
  assert (em.original if hasattr(em,"original") else em)==mat or em==mat
  stats=dict(n=n,position_sha=sha(p),radius_sha=sha(r),root_sha=sha(p[:,0]),source_faces_sha=sha(src.astype("<i4")),id_sha=sha(b.strand_ids.astype("<i4")),
       bary_sha=sha(b.barycentric),canonical_root_max_um=float(err.max()*1e6),
       same_evaluated_material=True,ident=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(mat.as_pointer()),int(obj.modifiers[0].as_pointer()),int(state["position_refresh"].as_pointer()),id(b)))
  result[reg]=stats
 return result
native0=actual_native();assert sum(v["n"] for v in native0.values())==7342
def shader(reg):
 m=g.objects[keys[reg]].data.materials[0];n=next(x for x in m.node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED")
 outputs=[x for x in m.node_tree.nodes if x.type=="OUTPUT_MATERIAL" and x.is_active_output]
 assert len(outputs)==1 and len(outputs[0].inputs["Surface"].links)==1 and outputs[0].inputs["Surface"].links[0].from_node==n
 assert n.model=="CHIANG" and n.parametrization=="COLOR" and not n.inputs["Color"].is_linked
 return n,m
def inputs(reg):
 n,_=shader(reg);o={"model":n.model,"parametrization":n.parametrization,"random_color_available":n.inputs.get("Random Color") is not None}
 for k in ("Color","Roughness","Radial Roughness","Coat","IOR","Offset","Random Roughness"):
  v=n.inputs[k].default_value;o[k]=[float(t) for t in v] if k=="Color" else float(v)
  assert not n.inputs[k].is_linked
 return o
base={r:inputs(r) for r in REGIONS}
for r,x in base.items():
 assert abs(x["Roughness"]-.38)<1e-6 and abs(x["Radial Roughness"]-.48)<1e-6 and abs(x["IOR"]-1.55)<1e-6 and x["Coat"]==0. and abs(x["Random Roughness"]-.12)<1e-6
 assert np.max(np.abs(np.asarray(x["Color"])-np.asarray((*srgb_to_linear(hex_to_rgb(B[r][1])),1.))))<=1e-6
print("GREY_CALIBRATION_ACTOR_LOCK",json.dumps(dict(inputs=base,native={r:{k:v for k,v in z.items() if k!="ident"} for r,z in native0.items()},roots_physical_previous_HOLD=True)),flush=True)
# Recreate the previous exact short B two-camera/light rig.
cap=np.concatenate([ev["body"][g._facial_runtime.states[keys[r]]["binding"].cap] for r in REGIONS]);center=cap.mean(0)
target=Vector((float((cap[:,0].min()+cap[:,0].max())*.5),float(-center[2]),float((cap[:,1].min()+cap[:,1].max())*.5)))
width=max(.20,float(np.ptp(cap[:,0]))*1.36,float(np.ptp(cap[:,1]))*1.40)
sc=bpy.context.scene;cd=bpy.data.cameras.new("Short facial audit camera");cam=bpy.data.objects.new("Short facial audit camera",cd);bpy.context.collection.objects.link(cam)
cd.type="ORTHO";cd.ortho_scale=width;cd.clip_start=.01;cd.clip_end=10.;sc.camera=cam
def area(name,offset,power,size,color):
 d=bpy.data.lights.new(name,"AREA");d.energy=power;d.shape="DISK";d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=target+Vector(offset);o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
area("Short facial key",(-.16,-.32,.20),50.,.25,(1.,.94,.86));area("Short facial fill",(.19,-.25,.06),18.,.22,(.88,.94,1.))
if sc.world is None:sc.world=bpy.data.worlds.new("Short facial neutral world")
sc.world.use_nodes=True;bg=sc.world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.18,.18,.18,1.);bg.inputs["Strength"].default_value=.35
sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=2718
sc.render.threads_mode="FIXED";sc.render.threads=2;sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.image_settings.color_depth="8";sc.render.image_settings.compression=15
sc.view_settings.view_transform="AgX"
# Complete input/link structure of actor-owned materials before markers.
def scalar(x):
 if x is None or isinstance(x,(bool,int,float,str)):return x
 if hasattr(x,"as_pointer"):return {"type":type(x).__name__,"name":getattr(x,"name",""),"identity":int(x.as_pointer())}
 try:return [scalar(v) for v in x]
 except TypeError:return str(x)
def material_sig(m):
 tree=m.node_tree
 if not m.use_nodes or tree is None:raise ValueError("Unverified actor shader")
 rows=[]
 for n in tree.nodes:
  sockets=[]
  for z in n.inputs:
   if hasattr(z,"default_value"):
    sockets.append((z.identifier,scalar(z.default_value),bool(z.is_linked)))
  rows.append((n.name,n.bl_idname,[(k,scalar(getattr(n,k))) for k in ("model","parametrization","distribution","subsurface_method","is_active_output","image") if hasattr(n,k)],sockets))
 links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links)
 values={"nodes":rows,"links":links,"diffuse":scalar(m.diffuse_color),"roughness":float(m.roughness),"metallic":float(m.metallic)}
 return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()
mats={int(m.as_pointer()):m for o in g.objects.values() if hasattr(o.data,"materials") for m in o.data.materials if m is not None}
material0={k:material_sig(m) for k,m in mats.items()}
vis0={k:bool(o.hide_render) for k,o in g.objects.items()}
assert actual_native()==native0 and mesh0==mesh_state()
def cpu():
 r=resource.getrusage(resource.RUSAGE_SELF);return r.ru_utime+r.ru_stime
def stopwatch():return time.perf_counter(),cpu()
def stopclock(t):return dict(wall_s=time.perf_counter()-t[0],process_cpu_s=cpu()-t[1])
start=stopwatch()
# Same actual rig. Measurement plane faces the front camera at the existing
# face center, not an alteration to the actor. 90mm square projects to >15%
# of this image, with fixed central 64x64 sampling window.
sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
sc.camera=cam
def camera(view):
 d=(0.,-.45,0.) if view=="front" else (.28,-.35,0.)
 cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
camera("front")
vl=bpy.context.view_layer
# Record only the exact 32-bit linear render and three AOV coverage channels.
# No AOV participates in the Surface shader.
aovnames=("FaceCoverageGrayAudit","SkinCoverageGrayAudit","OtherCoverageGrayAudit")
aovs={}
for name in aovnames:
 z=vl.aovs.add();z.name=name;z.type="COLOR";aovs[name]=z
markers=[];marked={}
def mark(m,name,col):
 # Fail if a shared material would receive different semantic tags.
 key=(int(m.as_pointer()),name);col=tuple(col)
 if key in marked:
  if marked[key]!=col:raise ValueError("Shared material crosses audit masking groups")
  return
 n=m.node_tree.nodes.new("ShaderNodeOutputAOV");n.aov_name=name;n.inputs["Color"].default_value=(*col,1.)
 markers.append((m,n));marked[key]=col
for i,r in enumerate(REGIONS):
 _,m=shader(r);mark(m,aovnames[0],tuple(float(k==i) for k in range(3)))
for m in g.objects[g._prefix(member,"skin")].data.materials:mark(m,aovnames[1],(1.,1.,1.))
for index,objects in enumerate((("eye","cornea"),("hair",),("top","bottom"))):
 for k in objects:
  o=g.objects.get(g._prefix(member,k))
  if o is not None:
   for m in o.data.materials:
    mark(m,aovnames[2],tuple(float(j==index) for j in range(3)))
bpy.context.view_layer.update()
sc.use_nodes=True;tree=sc.node_tree;tree.nodes.clear();rl=tree.nodes.new("CompositorNodeRLayers")
cl=tree.nodes.new("CompositorNodeComposite");tree.links.new(rl.outputs["Image"],cl.inputs["Image"])
channels={"linear":"Image","face":aovnames[0],"skin":aovnames[1],"other":aovnames[2]}
fn=tree.nodes.new("CompositorNodeOutputFile");fn.base_path=str(out);fn.format.file_format="OPEN_EXR";fn.format.color_mode="RGB";fn.format.color_depth="32";fn.format.exr_codec="ZIP";fn.file_slots.clear()
for k,socket in channels.items():
 if rl.outputs.get(socket) is None:raise ValueError("Required camera output not available")
 inp=fn.file_slots.new(k);tree.links.new(rl.outputs[socket],inp)
def read(path,display=False):
 im=bpy.data.images.load(str(path),check_existing=False)
 try:
  if display:im.colorspace_settings.name="Non-Color"
  if tuple(im.size)!=(640,640):raise ValueError("Unexpected image size")
  p=np.empty(640*640*4,np.float32);im.pixels.foreach_get(p);p=p.reshape(640,640,4)[:,:,:3].copy()
  if not np.isfinite(p).all():raise ValueError("Nonfinite image")
  return p
 finally:bpy.data.images.remove(im)
def render(tag):
 for i,k in enumerate(channels):fn.file_slots[i].path=tag+"_"+k+"_"
 png=out/(tag+".png");sc.render.filepath=str(png);tm=stopwatch();bpy.ops.render.render(write_still=True)
 paths={k:out/(tag+"_"+k+"_"+f"{sc.frame_current:04d}"+".exr") for k in channels}
 assert png.is_file() and all(z.is_file() for z in paths.values())
 result={k:read(p) for k,p in paths.items()};result["display_original"]=read(png,True)
 for k in ("face","skin","other"):
  if result[k].min()<-.001 or result[k].max()>1.001:raise ValueError("Invalid AOV coverage")
 print("GREY_RENDER",json.dumps(dict(tag=tag,**stopclock(tm),png_sha=file_sha(png),exr_hash={k:file_sha(p) for k,p in paths.items()},
  exposure=sc.view_settings.exposure,rig_same=True)),flush=True)
 return result,paths["linear"]
Yw=np.array([.2126,.7152,.0722])
def y(x):return np.einsum("...i,i->...",x,Yw)
def quant(x):return np.quantile(x,[0,.05,.25,.5,.75,.9,.95,.99,1]).tolist() if len(x) else []
# 3/18/90% physical sample targets (Kodak Gray Card Plus). The made-in-code
# ideal Lambertian plane and .18 scene-linear mapping are our calibration
# choices. Hide actor solely for this incident-light reference, never for
# actor output. Not a measured image of actual painted hardware.
half=.045;x,yc,zc=map(float,target)
vertices=[(x-half,yc,zc-half),(x+half,yc,zc-half),(x+half,yc,zc+half),(x-half,yc,zc+half)]
m=bpy.data.meshes.new("Temporary virtual grey reference");m.from_pydata(vertices,[],[(0,1,2,3)]);m.update()
card=bpy.data.objects.new("Temporary virtual grey reference",m);bpy.context.collection.objects.link(card)
mat=bpy.data.materials.new("Virtual neutral Lambertian reference");mat.use_nodes=True;n=mat.node_tree.nodes;n.clear()
bs=n.new("ShaderNodeBsdfDiffuse");bs.inputs["Roughness"].default_value=0.;outn=n.new("ShaderNodeOutputMaterial");mat.node_tree.links.new(bs.outputs["BSDF"],outn.inputs["Surface"]);m.materials.append(mat)
ref={}
try:
 for o in g.objects.values():o.hide_render=True
 for rho,label in ((.03,"black_03"),(.18,"gray_18"),(.90,"white_90")):
  bs.inputs["Color"].default_value=(rho,rho,rho,1.)
  q,path=render("reference_"+label)
  rgb=q["linear"][288:352,288:352,:].reshape(-1,3);assert np.all(rgb>0)
  assert max(q["face"].max(),q["skin"].max(),q["other"].max())<1e-6
  ref[label]=dict(physical_reflectance=rho,roi_size=64,median_Y=float(np.median(y(rgb))),mean_Y=float(np.mean(y(rgb))),
    quantile_Y=quant(y(rgb)),median_RGB=np.median(rgb,axis=0).tolist(),raw_path_sha=file_sha(path))
finally:
 for k,o in g.objects.items():o.hide_render=vis0[k]
 bpy.data.objects.remove(card,do_unlink=True)
 if m.users==0:bpy.data.meshes.remove(m)
 if mat.users==0:bpy.data.materials.remove(mat)
assert all(bool(o.hide_render)==vis0[k] for k,o in g.objects.items())
assert mesh_state()==mesh0 and actual_native()==native0
g0=ref["gray_18"]["median_Y"];black_ratio=ref["black_03"]["median_Y"]/g0;white_ratio=ref["white_90"]["median_Y"]/g0
black_error=abs(black_ratio/(.03/.18)-1.);white_error=abs(white_ratio/(.90/.18)-1.)
if not (g0>0 and black_error<.005 and white_error<.005):raise ValueError("Virtual chart linearity not confirmed; HOLD")
E=math.log2(.18/g0);scale=2.**E
assert np.isfinite(E) and abs(scale*g0-.18)<1e-12
print("GREY_CARD_CALIBRATION",json.dumps(dict(reference=ref,card_center=list(target),plane_normal=[0.,-1.,0.],plane_width_m=.09,
 projected_frame_area_fraction=(.09/width)**2,original_EV=0.,calibrated_EV=E,scale=scale,gray_exposed_Y=g0*scale,
 black_exposed_Y=ref["black_03"]["median_Y"]*scale,white_exposed_Y=ref["white_90"]["median_Y"]*scale,
 black_ratio_error=black_error,white_ratio_error=white_error,actor_hidden_for_reference_only=True,
 mapping_target_scene_linear=.18,physical_reference_reflectances=[.03,.18,.90],rgb_white_balance_changed=False)),flush=True)
def save_display(path,tag,exp):
 # Same original scene-linear buffer exported with unchanged AgX and only EV.
 im=bpy.data.images.load(str(path),check_existing=False);tm=stopwatch()
 try:
  pix=np.empty(640*640*4,np.float32);im.pixels.foreach_get(pix);digest=sha(pix)
  sc.view_settings.exposure=exp
  f=out/(tag+".png");im.save_render(filepath=str(f),scene=sc)
  after=np.empty_like(pix);im.pixels.foreach_get(after);assert bits(pix,after)
  print("GREY_DISPLAY_ONLY",json.dumps(dict(tag=tag,exposure=exp,linear_pixels_sha=digest,raw_file_sha=file_sha(path),png_sha=file_sha(f),
     **stopclock(tm),view=sc.view_settings.view_transform,gamma=sc.view_settings.gamma)),flush=True)
  return read(f,True),digest
 finally:
  bpy.data.images.remove(im);sc.view_settings.exposure=0.
def dilate(m,n):
 for _ in range(n):
  p=np.pad(m,1,constant_values=False);m=np.logical_or.reduce([p[i:i+640,j:j+640] for i in range(3) for j in range(3)])
 return m
def stats(raw,q0,q1,mask):
 L=y(raw[mask]);x0=q0[mask];x1=q1[mask]
 def dc(x):return (x.max(1)-x.min(1))/np.maximum(x.max(1),1e-9)
 def show(x):
  if not len(x):return dict(Yprime=[],chroma=[],max_channel_quantile=[],fraction_any_ge_254_255=None,fraction_all_le_1_255=None,p99_minus_p95_Yprime=None)
  Q=quant(y(x));return dict(Yprime=Q,chroma=quant(dc(x)),max_channel_quantile=quant(x.max(1)),fraction_any_ge_254_255=float((x.max(1)>=254/255).mean()),
    fraction_all_le_1_255=float((x.max(1)<=1/255).mean()),p99_minus_p95_Yprime=float(Q[7]-Q[6]))
 return dict(n=int(mask.sum()),raw_linear_Y=quant(L),exposure_scaled_Y=quant(L*scale),raw_Y_gt_1=float((L>1).mean()) if len(L) else None,
     exposure_scaled_Y_gt_1=float((L*scale>1).mean()) if len(L) else None,old_display=show(x0),calibrated_display=show(x1))
try:
 for view in ("front","oblique"):
  camera(view);q,path=render("actor_"+view)
  before,h0=save_display(path,"actor_"+view+"_display_0",0.)
  after,h1=save_display(path,"actor_"+view+"_display_calibrated",E)
  assert h0==h1
  if not np.all(q["face"].max(axis=(0,1))>.5) or q["skin"].max()<.5 or q["other"][:,:,0].max()<.5:raise ValueError("Required actual coverage missing")
  result={}
  for i,name in enumerate(REGIONS):
   mask=q["face"][:,:,i]>=.5;result[name]=stats(q["linear"],before,after,mask)
   skirt=dilate(mask,8)&~dilate(mask,2)
   skin=skirt&(q["skin"][:,:,0]>=.9)&(q["face"].max(2)<.01)
   l0=y(q["linear"][mask]);l1=y(q["linear"][skin])
   if len(l0) and len(l1) and np.median(l1)>0.:
    k=float(np.median(l0)/np.median(l1));k1=float(np.median(l0*scale)/np.median(l1*scale));assert abs(k-k1)<1e-12
    result[name]["nearby_skin_linear_median_ratio_before_after"]=[k,k1]
    result[name]["nearby_skin"]=stats(q["linear"],before,after,skin)
  result["skin"]=stats(q["linear"],before,after,(q["skin"][:,:,0]>=.9)&(q["face"].max(2)<.01)&(q["other"].max(2)<.01))
  for i,name in enumerate(("eyes_including_cornea","legacy_scalp","visible_garments")):
   result[name]=stats(q["linear"],before,after,q["other"][:,:,i]>=.5)
  assert mesh_state()==mesh0 and actual_native()==native0 and {r:inputs(r) for r in REGIONS}==base
  print("GREY_ACTOR_COMPARISON",json.dumps(dict(view=view,regions=result,raw_buffer_unchanged=True,all_material_input_geometry_same=True,
     physical_HOLD_unchanged=True)),flush=True)
finally:
 for m,n in markers:m.node_tree.nodes.remove(n)
 for u in aovs.values():vl.aovs.remove(u)
 sc.view_settings.exposure=0.
 assert {k:material_sig(m) for k,m in mats.items()}==material0
 assert actual_native()==native0 and mesh_state()==mesh0 and {r:inputs(r) for r in REGIONS}==base
 assert all(bool(o.hide_render)==vis0[k] for k,o in g.objects.items())
print("GREY_CALIBRATION_COMPLETE",json.dumps(dict(actor_geometry_material_state_restored=True,old_contact_HOLD=True,art_decision_pending=True,**stopclock(start))),flush=True)
