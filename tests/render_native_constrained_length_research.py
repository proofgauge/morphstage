"""Full native constrained old-length child trajectory, fixed new scalp source.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_constrained_length_research.py -- FORMAL_PACK PRIVATE_OUTPUT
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
from lib.gnm_scene import GnmScene,add_ground,_update_mesh
from lib.lighting import setup_lighting,apply_view_grade
from lib.render import configure_render
from lib.hair_strands import srgb_to_linear,hex_to_rgb
from lib.native_position_refresh_research import make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object
from lib.hair_static_density_research import prepare_transition,check_transition,root_source,binding_digest,digest
from lib.native_spline_lengths_research import read_lengths_and_endpoints
from lib.hair_constrained_length_research import control_arc,select_fixed,constrained_child_bundle
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("Authorized pack and private local output only")
pack,out=Path(args[0]),Path(args[1]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
official=pack.parent.parent.parent/"morphstage-official-gnm"/"gnm_body.npz"
out.mkdir(exist_ok=True)
a=load_gnm_asset(pack);character._ASSET=a
transition,report=prepare_transition(a,official);new_binding=check_transition(a,transition,official);old_binding=transition.old_binding
assert len(new_binding.strand_ids)==len(old_binding.strand_ids)==120000
assert np.array_equal(transition.changed_kind==0,transition.retained_mask)
print("STATIC_ROOT_DESIGN_LOCK",json.dumps(report),flush=True)
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s["render"].update(engine="cycles",format="png_seq",device="CPU",width=900,height=900,samples=16)
s=validate_scene_dict(s);e=character.evaluate_character(s,0.)
expected_body=("f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0","cd9b6d7c8046e93b470060b9f56cdd325f6a0d4c510563cfea7dee4947a45210","52f89a9bcd3a0cd8612397ba69fe8c9d89e43da59f6394931225eaa390f9c022","2058ea42e640a58e4a8c93a085daddda9fe28aa65ef8857e312d4ab099c0b3eb")
def bodyhash(e):return hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()
assert bodyhash(e)==expected_body[0]
background=deepcopy(s);background["character"]["hair_present"]=False;background=validate_scene_dict(background)
b=GnmScene();root,_,base=b.build(background,0.);assert np.array_equal(e["body"],base["body"])
add_ground(s);lighting=s["lighting"];setup_lighting(lighting,None,float(lighting.get("hdri_strength",.6)),"photoreal");apply_view_grade(lighting)
v=e["body"][e["asset"]["masks"]["head"]];lo=v.min(0);hi=v.max(0);mid=(lo+hi)/2
target=Vector((float(mid[0]),float(-mid[2]),float(mid[1])));h=float(hi[1]-lo[1]);dist=max(.65,h*4.4)
camdata=bpy.data.cameras.new("Audit fixed camera");camdata.lens=58;camdata.sensor_fit="VERTICAL";camdata.sensor_height=24
camera=bpy.data.objects.new("Audit fixed camera",camdata);bpy.context.collection.objects.link(camera);bpy.context.scene.camera=camera
configure_render(s,out);sc=bpy.context.scene;sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
sc.render.use_border=True;sc.render.use_crop_to_border=True
sc.render.border_min_x=.20;sc.render.border_max_x=.78;sc.render.border_min_y=.32;sc.render.border_max_y=.86;sc.render.dither_intensity=0.
def bits(x,y):return np.array_equal(np.ascontiguousarray(x,np.float32).view(np.uint32),np.ascontiguousarray(y,np.float32).view(np.uint32))
def quant(x):return np.quantile(x,[0.,.1,.5,.9,.95,.99,1.]).tolist()
def native_read(obj,bundle,e):
    n=len(obj.data.curves);assert n==120000 and len(obj.data.points)==960000
    z=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",z);z=z.reshape(n,8,3)
    p=np.stack((z[:,:,0],z[:,:,2],-z[:,:,1]),axis=-1)
    rr=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",rr);rr=rr.reshape(n,8)
    assert bits(p,bundle.positions) and bits(rr,bundle.radii)
    L,ep,er=read_lengths_and_endpoints(obj,n)
    assert bits(ep[:,0],p[:,0]) and bits(er[:,0],rr[:,0]) and bits(ep[:,1],p[:,-1]) and bits(er[:,1],rr[:,-1])
    skin_data=b.objects["skin"].data.vertices
    x=np.empty(len(skin_data)*3,np.float32);skin_data.foreach_get("co",x);x=x.reshape(-1,3)
    skin=np.stack((x[:,0],x[:,2],-x[:,1]),axis=-1);assert bits(skin,e["body"])
    bnd=bundle.binding
    can=np.einsum("ni,nij->nj",bnd.barycentric.astype(float),skin[root_source(bnd)].astype(float))
    err=np.linalg.norm(ep[:,0].astype(float)-can,axis=1);assert err.max()<=5.e-7
    shader=next(x for x in obj.data.materials[0].node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED")
    color=tuple(shader.inputs["Color"].default_value)
    assert shader.inputs["Coat"].default_value==0. and np.allclose(color,(*srgb_to_linear(hex_to_rgb(e["colors"]["hair"])),1.),atol=1e-6)
    return dict(L=L,C=control_arc(p),p=p,r=rr,roots=ep[:,0],can=can,err=err,color=color)
def identity(o,g):return(o.as_pointer(),o.data.as_pointer(),o.modifiers[0].as_pointer(),g.as_pointer(),o.data.materials[0].as_pointer())
def make_result(binding,e):
 return hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=binding,wind=e["wind_force"])
def shot(name,angle):
 a0=math.radians(angle);camera.location=target+Vector((math.sin(a0)*dist,-math.cos(a0)*dist,.045))
 camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();sc.render.filepath=str(out/(name+".png"))
 start=time.monotonic();print("CONSTRAINED_LENGTH_RENDER",name,flush=True);bpy.ops.render.render(write_still=True)
 print("CONSTRAINED_LENGTH_RENDERED",name,time.monotonic()-start,flush=True)
def nominal_gate(x):
 return dict(guide_inside=x.guide_inside_count,radius_fail=x.child_radius_gap_failures,guide_arc=[x.guide_arc_min_ratio,x.guide_arc_max_ratio])
def turn(p):
 d=np.diff(p.astype(float),axis=1);u=d/np.linalg.norm(d,axis=2,keepdims=True)
 return np.degrees(np.arctan2(np.linalg.norm(np.cross(u[:,:-1],u[:,1:]),axis=2),np.sum(u[:,:-1]*u[:,1:],axis=2)))
def failure_by_kind(ratio,mask):
 result={}
 for k in range(4):
  m=transition.changed_kind==k
  result[str(k)]={"n":int(m.sum()),"ratio":quant(ratio[m]),"fail":int((mask[m]).sum())}
 return result
views=(("front",15.),("profile",90.),("rear",145.))
# Reference from original actual source at t0 (geometry evaluated, not
# a guessed control-length proxy). Freeze targets and selection once.
old=make_result(old_binding,e);obj,g=make_native_refresh_object("Original full native length reference",old.bundle,e["colors"]["hair"]);obj.parent=root
old_ref=native_read(obj,old.bundle,e);drop_native_refresh_object(obj,g)
print("CONSTRAINED_LENGTH_OLD_REFERENCE",json.dumps(dict(native_mm=quant(old_ref["L"].astype(float)*1e3),control_mm=quant(old_ref["C"]*1e3),
      native_sha=digest(old_ref["L"]),control_sha=digest(old_ref["C"]),root_error_um=float(old_ref["err"].max()*1e6),old_gate=nominal_gate(old))),flush=True)
unscaled=make_result(new_binding,e);obj,g=make_native_refresh_object("Diagnostic full new scalp",unscaled.bundle,e["colors"]["hair"]);obj.parent=root
ref=identity(obj,g);before=native_read(obj,unscaled.bundle,e)
assert bits(before["r"],old_ref["r"]) and bits(before["roots"][transition.retained_mask],old_ref["roots"][transition.retained_mask])
fixed=select_fixed(old_ref["L"],before["L"],old_ref["C"],before["C"]);assert fixed.any()
contract=out/"length_contract.npz"
# Only scalar IDs/lengths/selection and binding hash for reproducible
# same-ID sample verification, never raw model geometry.
np.savez_compressed(contract,ids=new_binding.strand_ids,old_native=old_ref["L"],old_control=old_ref["C"],
                    unscaled_native=before["L"],unscaled_control=before["C"],selected=fixed,binding_hash=np.array(transition.content))
with contract.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
print("CONSTRAINED_LENGTH_FROZEN_CONTRACT",json.dumps(dict(sha256=sha,binding_hash=transition.content,selected=int(fixed.sum()),ids_sha=digest(new_binding.strand_ids),
 old_native_sha=digest(old_ref["L"]),old_control_sha=digest(old_ref["C"]),selection_sha=digest(fixed),
 selected_by_kind={str(k):int((fixed&(transition.changed_kind==k)).sum()) for k in range(4)},
 unscaled_native_ratio=failure_by_kind(before["L"].astype(float)/old_ref["L"],(before["L"].astype(float)/old_ref["L"]<.98)|(before["L"].astype(float)/old_ref["L"]>1.02)),
 unscaled_control_ratio=failure_by_kind(before["C"]/old_ref["C"],(before["C"]/old_ref["C"]<.98)|(before["C"]/old_ref["C"]>1.02)),
 old_gate=nominal_gate(unscaled))),flush=True)
for name,angle in views:shot("unscaled_"+name,angle)
target0=old_ref["L"].copy();target0.setflags(write=False);fixed.setflags(write=False)
candidate,info=constrained_child_bundle(a,e["body"],unscaled.bundle,target0,fixed,e["wind_force"])
update_native_refresh_object(obj,g,candidate,e["colors"]["hair"])
actual=native_read(obj,candidate,e);assert identity(obj,g)==ref and bits(actual["roots"],before["roots"]) and bits(actual["r"],before["r"]) and bits(actual["p"][~fixed],before["p"][~fixed])
r=actual["L"].astype(float)/old_ref["L"];c=actual["C"]/old_ref["C"]
ang_old=(turn(actual["p"])-turn(old_ref["p"])).max(1);ang_base=(turn(actual["p"])-turn(before["p"])).max(1)
stats=dict(frame=0,native_arc_ratio=failure_by_kind(r,(r<.98)|(r>1.02)),control_arc_ratio=failure_by_kind(c,(c<.98)|(c>1.02)),
 added_turn_old_kind={str(k):int(((ang_old>12.)&(transition.changed_kind==k)).sum()) for k in range(4)},
 added_turn_unscaled_kind={str(k):int(((ang_base>12.)&(transition.changed_kind==k)).sum()) for k in range(4)},
 roots=120000,root_error_um=float(actual["err"].max()*1e6),actual_endpoint_bits=True,source_root_map_fixed=True,root_radii_bits=True,unselected_bits_same=True,
 baseline_old_guide_gate=nominal_gate(unscaled),postconstraint=info,color=actual["color"])
print("CONSTRAINED_LENGTH_FULL_FRAME",json.dumps(stats),flush=True)
for name,angle in views:shot("constrained_"+name,angle)
previous=(actual["roots"].copy(),actual["can"].copy());initial_r=actual["r"].copy()
# A single static per-ID target and selection, no reclassification or
# threshold-driven switches during the motion. No new root attachment.
try:
 for frame in range(1,4):
  e1=character.evaluate_character(s,frame/24.);assert bodyhash(e1)==expected_body[frame]
  assert binding_digest(new_binding)==transition.content
  _update_mesh(b.objects["skin"],e1["body"])
  base=make_result(new_binding,e1);b1,info1=constrained_child_bundle(a,e1["body"],base.bundle,target0,fixed,e1["wind_force"])
  update_native_refresh_object(obj,g,b1,e1["colors"]["hair"]);z=native_read(obj,b1,e1)
  assert identity(obj,g)==ref and bits(initial_r,z["r"]) and bits(z["p"][~fixed],base.bundle.positions[~fixed])
  delta=z["roots"].astype(float)-previous[0].astype(float);want=z["can"]-previous[1]
  residual=np.linalg.norm(delta-want,axis=1);assert residual.max()<=1.e-6
  r=z["L"].astype(float)/target0;c=z["C"]/old_ref["C"]
  ang=(turn(z["p"])-turn(base.bundle.positions)).max(1)
  stat=dict(frame=frame,native_arc_ratio=failure_by_kind(r,(r<.98)|(r>1.02)),control_arc_ratio=failure_by_kind(c,(c<.98)|(c>1.02)),
    added_turn_unscaled_kind={str(k):int(((ang>12.)&(transition.changed_kind==k)).sum()) for k in range(4)},roots=120000,
    root_error_um=float(z["err"].max()*1e6),root_motion_residual_um=float(residual.max()*1e6),
    actual_endpoint_bits=True,source_root_map_fixed=True,root_radii_bits=True,unselected_bits_same=True,
    baseline_old_guide_gate=nominal_gate(base),postconstraint=info1,color=z["color"],same_object=True)
  print("CONSTRAINED_LENGTH_FULL_FRAME",json.dumps(stat),flush=True)
  previous=(z["roots"].copy(),z["can"].copy())
finally:drop_native_refresh_object(obj,g)
print("CONSTRAINED_LENGTH_FULL_RESEARCH_DONE",flush=True)
