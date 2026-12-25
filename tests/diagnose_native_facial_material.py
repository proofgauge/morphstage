"""One fixed-scene actual native facial material comparison, no root/shape edits.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_material.py -- FORMAL_PACK OFFICIAL_WEIGHTS PRIVATE_OUTPUT
"""
from pathlib import Path
import sys,hashlib,json,time
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg
from lib.gnm_scene import GnmScene
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import srgb_to_linear,hex_to_rgb,set_native_hair_color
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
A_COLOR={"brows":"#442200","jaw":"#332211","mustache":"#221100"} # same prior control, not new desired palette
CANDIDATE_RADIAL=.60 # one authored roughness test value, not empirical physical calibration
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
print("FACIAL_MATERIAL_LOCK",json.dumps(dict(inputs=base,native={r:{k:v for k,v in z.items() if k!="ident"} for r,z in native0.items()},
 roots_physical_previous_HOLD=True,fixed_candidate_radial_roughness=CANDIDATE_RADIAL)),flush=True)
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
# Diagnostic AOVs, never connected to Surface. Same camera, opacity, material
# shader output, neither new mask geometry nor a changed material for isolation.
vl=bpy.context.view_layer
fc=vl.aovs.add();fc.name="FaceCoverageResearch";fc.type="COLOR"
sk=vl.aovs.add();sk.name="SkinCoverageResearch";sk.type="COLOR"
markers=[]
def add_marker(m,name,col):
 nd=m.node_tree.nodes.new("ShaderNodeOutputAOV");nd.aov_name=name;nd.inputs["Color"].default_value=(*col,1.);markers.append((m,nd))
for i,r in enumerate(REGIONS):
 _,m=shader(r);add_marker(m,fc.name,tuple(float(k==i) for k in range(3)))
skinmat=g.objects[g._prefix(member,"skin")].data.materials[0];add_marker(skinmat,sk.name,(1.,1.,1.))
for k in ("glossy_direct","glossy_indirect","glossy_color","transmission_direct","transmission_indirect","transmission_color"):
 setattr(vl,"use_pass_"+k,True)
bpy.context.view_layer.update()
sc.use_nodes=True;tree=sc.node_tree;tree.nodes.clear()
rl=tree.nodes.new("CompositorNodeRLayers");cl=tree.nodes.new("CompositorNodeComposite");tree.links.new(rl.outputs["Image"],cl.inputs["Image"])
channels={"linear":"Image","face":fc.name,"skin":sk.name,"gd":"GlossDir","gi":"GlossInd","gc":"GlossCol","td":"TransDir","ti":"TransInd","tc":"TransCol"}
fn=tree.nodes.new("CompositorNodeOutputFile");fn.base_path=str(out);fn.format.file_format="OPEN_EXR";fn.format.color_mode="RGB";fn.format.color_depth="32";fn.format.exr_codec="ZIP"
fn.file_slots.clear()
for name,socket in channels.items():
 if rl.outputs.get(socket) is None:raise ValueError("Missing required actual renderer pass "+socket)
 inp=fn.file_slots.new(name);tree.links.new(rl.outputs[socket],inp)
print("FACIAL_MATERIAL_RIG",json.dumps(dict(target=list(target),ortho_width=width,model="CHIANG",view=sc.view_settings.view_transform,exposure=sc.view_settings.exposure,gamma=sc.view_settings.gamma,
 material_AOV_only=True,channels=channels)),flush=True)
def image_pixels(path,*,display=False):
 im=bpy.data.images.load(str(path),check_existing=False)
 try:
  if display:im.colorspace_settings.name="Non-Color" # numerical stored display code, not luminance
  if tuple(im.size)!=(640,640):raise ValueError("Unexpected render dimensions")
  v=np.empty(640*640*4,np.float32);im.pixels.foreach_get(v);v=v.reshape(640,640,4)[:,:,:3].copy()
  if not np.isfinite(v).all():raise ValueError("Nonfinite render")
  return v
 finally:bpy.data.images.remove(im)
def render(tag,view):
 d=(0.,-.45,0.) if view=="front" else (.28,-.35,0.)
 cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
 for i,k in enumerate(channels):fn.file_slots[i].path=tag+"_"+k+"_"
 png=out/(tag+".png");sc.render.filepath=str(png);t=time.perf_counter()
 bpy.ops.render.render(write_still=True)
 paths={k:out/(tag+"_"+k+"_"+f"{sc.frame_current:04d}"+".exr") for k in channels}
 if not png.is_file() or not all(p.is_file() for p in paths.values()):raise ValueError("Missing actual render passes")
 data={k:image_pixels(p) for k,p in paths.items()};data["display"]=image_pixels(png,display=True)
 # AOV is a diagnostic surface coverage, not an exact geometry intersection.
 for k in ("face","skin"):
  x=data[k]
  if x.min()<-.001 or x.max()>1.001:raise ValueError("Invalid coverage AOV")
 if not np.all(data["face"].max(axis=(0,1))>.25) or data["skin"].max()<.5:raise ValueError("Actual native facial AOV not observed; HOLD")
 assert mesh0==mesh_state()
 print("FACIAL_MATERIAL_RENDER",json.dumps(dict(tag=tag,view=view,seconds=time.perf_counter()-t,png_sha=file_sha(png),
  pass_sha={k:file_sha(p) for k,p in paths.items()},coverage_max=data["face"].max(axis=(0,1)).tolist(),inputs={r:inputs(r) for r in REGIONS})),flush=True)
 return data
def set_state(radial,colors):
 for r in REGIONS:
  n,_=shader(r);n.inputs["Radial Roughness"].default_value=radial;set_native_hair_color(g.objects[keys[r]],colors[r])
  x=inputs(r);want=base[r].copy();want["Radial Roughness"]=radial;want["Color"]=list((*srgb_to_linear(hex_to_rgb(colors[r])),1.))
  assert x["model"]==want["model"] and x["parametrization"]==want["parametrization"]
  for k in x:
   if k=="random_color_available":assert x[k]==want[k]
   elif k not in ("model","parametrization"):
    assert np.max(np.abs(np.asarray(x[k])-np.asarray(want[k])))<1e-6
 bpy.context.view_layer.update()
 assert mesh0==mesh_state() and actual_native()==native0
B_COLOR={r:B[r][1] for r in REGIONS}
def Y(x):return np.einsum("...i,i->...",x,np.array([.2126,.7152,.0722]))
def quant(v):return np.quantile(v,[0,.25,.5,.75,.9,.95,1]).tolist() if len(v) else []
def dilate(m,n):
 for _ in range(n):
  p=np.pad(m,1,constant_values=False);m=np.logical_or.reduce([p[i:i+640,j:j+640] for i in range(3) for j in range(3)])
 return m
# Fixed AOV coverage thresholds and nearby-skin comparator derived from baseline.
# Intersect with paired coverage at same threshold, if not exact. No posthoc metric.
def metrics(d,i,m,skin):
 raw=d["linear"][m];display=d["display"][m];rawY=Y(raw);dispY=Y(display)
 gloss=Y((d["gd"][m]+d["gi"][m])*d["gc"][m]);trans=Y((d["td"][m]+d["ti"][m])*d["tc"][m])
 s=Y(d["linear"][skin]);sdisp=Y(d["display"][skin])
 def chroma(x):return (x.max(1)-x.min(1))/np.maximum(x.max(1),1e-9)
 return dict(n=int(m.sum()),skin_n=int(skin.sum()),linear_Y=quant(rawY),display_code_Yprime=quant(dispY),
  linear_rgb_channel_median=np.median(raw,axis=0).tolist() if len(raw) else [],
  display_rgb_channel_median=np.median(display,axis=0).tolist() if len(display) else [],
  linear_chroma=quant(chroma(raw)),display_chroma=quant(chroma(display)),
  linear_above_1_fraction=float((rawY>1.).mean()) if len(raw) else None,linear_above_4_fraction=float((rawY>4.).mean()) if len(raw) else None,
  skin_linear_Y=quant(s),skin_display_code_Yprime=quant(sdisp),
  median_linear_to_skin=float(np.median(rawY)/np.median(s)) if len(raw) and len(s) and np.median(s)>0 else None,
  median_display_to_skin=float(np.median(dispY)/np.median(sdisp)) if len(display) and len(sdisp) and np.median(sdisp)>0 else None,
  renderer_glossy_contribution_Y=quant(gloss),renderer_transmission_contribution_Y=quant(trans),
  glossy_ratio_to_combined=quant(gloss/np.maximum(rawY,1e-9)),trans_ratio_to_combined=quant(trans/np.maximum(rawY,1e-9)))
def compare(tag,d0,d1):
 result={}
 for i,r in enumerate(REGIONS):
  group={}
  z=d0["face"][:,:,i];w=d1["face"][:,:,i]
  for th in (.25,.50):
   a0=z>=th;a1=w>=th;m=a0&a1
   skirt=dilate(a0,8)&~dilate(a0,2);skin=skirt&(d0["skin"][:,:,0]>=.9)&(d1["skin"][:,:,0]>=.9)&(d0["face"].max(2)<.01)&(d1["face"].max(2)<.01)
   q0=metrics(d0,i,m,skin);q1=metrics(d1,i,m,skin)
   group[str(th)]=dict(mask_baseline_n=int(a0.sum()),mask_other_n=int(a1.sum()),intersection_n=int(m.sum()),baseline=q0,other=q1)
  group["coverage_max_abs_delta"]=float(np.abs(z-w).max());group["coverage_sum_baseline"]=float(z.sum());group["coverage_sum_other"]=float(w.sum())
  result[r]=group
 print("FACIAL_MATERIAL_COMPARISON",json.dumps(dict(tag=tag,regions=result)),flush=True)
 return result
# One material candidate. Prior dark palette is a controlled pigment perturb,
# same B geometry, not a proposed workaround or a second candidate.
try:
 set_state(.48,B_COLOR);oldf=render("baseline_front","front");oldo=render("baseline_oblique","oblique")
 set_state(.48,A_COLOR);old_dark=render("baseline_dark_control_front","front")
 compare("baseline_pigment_control",oldf,old_dark)
 set_state(CANDIDATE_RADIAL,B_COLOR);candf=render("candidate_front","front");cando=render("candidate_oblique","oblique")
 front=compare("material_only_front",oldf,candf);oblique=compare("material_only_oblique",oldo,cando)
 set_state(CANDIDATE_RADIAL,A_COLOR);cand_dark=render("candidate_dark_control_front","front")
 compare("candidate_pigment_control",candf,cand_dark)
 # Predeclared .25 coverage quantitative requirement: lower linear central
 # and 90th percentile in every nonempty region/view, no appreciable mask
 # coverage loss. Art remains independently judged.
 numeric_ok=True
 for region in REGIONS:
  for result in (front,oblique):
   z=result[region]["0.25"];q=z["baseline"]["linear_Y"];r=z["other"]["linear_Y"]
   numeric_ok &= bool(z["intersection_n"]>0 and q and r and r[2]<q[2] and r[4]<q[4] and abs(result[region]["coverage_sum_other"]-result[region]["coverage_sum_baseline"])/max(1.,result[region]["coverage_sum_baseline"])<.01)
 print("FACIAL_MATERIAL_NUMERIC_VERDICT",json.dumps(dict(pass_all_region_lower_linear_median_p90=bool(numeric_ok),visual_decision_pending=True,whole_physical_HOLD=True)),flush=True)
finally:
 set_state(.48,B_COLOR)
 for m,n in markers:m.node_tree.nodes.remove(n)
 vl.aovs.remove(fc);vl.aovs.remove(sk)
 assert actual_native()==native0 and mesh0==mesh_state() and {r:inputs(r) for r in REGIONS}==base
print("FACIAL_MATERIAL_GEOMETRY_UNCHANGED_AND_STATE_RESTORED",flush=True)
