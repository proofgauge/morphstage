"""Full 120k native static source-density candidate and root attachment motion.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_static_density_research.py -- FORMAL_PACK PRIVATE_OUTPUT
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
from lib.native_endpoints_research import read_endpoints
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
def check_identity(obj,g):return (obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer(),obj.data.materials[0].as_pointer())
def read(obj,result,binding,e):
 n=len(obj.data.curves);assert n==120000 and len(obj.data.points)==960000
 xyz=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",xyz);xyz=xyz.reshape(n,8,3)
 p=np.stack((xyz[:,:,0],xyz[:,:,2],-xyz[:,:,1]),axis=-1)
 radius=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",radius);radius=radius.reshape(n,8)
 assert bits(p,result.bundle.positions) and bits(radius,result.bundle.radii)
 # Actual native evaluated curve sampled at two endpoints, not just stored
 # controls; verify first root exactly and report tip numerical check.
 evp,evr=read_endpoints(obj,n)
 assert evp.shape==(n,2,3) and evr.shape==(n,2)
 assert bits(evp[:,0],p[:,0]) and bits(evr[:,0],radius[:,0])
 tiperr=float(np.linalg.norm(evp[:,1].astype(float)-p[:,-1].astype(float),axis=1).max())
 tiprerr=float(np.abs(evr[:,1].astype(float)-radius[:,-1].astype(float)).max())
 assert tiperr<=5.e-7 and tiprerr<=5.e-7
 sv=b.objects["skin"].data.vertices;z=np.empty(len(sv)*3,np.float32);sv.foreach_get("co",z);z=z.reshape(-1,3)
 skin=np.stack((z[:,0],z[:,2],-z[:,1]),axis=-1)
 assert bits(skin,e["body"])
 can=np.einsum("ni,nij->nj",binding.barycentric.astype(float),skin[root_source(binding)].astype(float))
 err=np.linalg.norm(evp[:,0].astype(float)-can,axis=1);assert err.max()<=5.e-7
 shader=next(x for x in obj.data.materials[0].node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED")
 color=tuple(shader.inputs["Color"].default_value)
 assert shader.inputs["Coat"].default_value==0. and np.allclose(color,(*srgb_to_linear(hex_to_rgb(e["colors"]["hair"])),1.),atol=1e-6)
 arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=-1).sum(1)
 stats=dict(count=n,points=960000,actual_root_count=n,root_bits=True,root_radii_bits=True,canonical_max_um=float(err.max()*1e6),
            canonical_per_kind_um={str(k):float(err[transition.changed_kind==k].max()*1e6) for k in range(4)},
            tip_max_um=tiperr*1e6,tip_radius_max_um=tiprerr*1e6,color_linear=color,arc_mm=quant(arc*1000),
            old_gate=dict(guide_inside=result.guide_inside_count,child_radius_failures=result.child_radius_gap_failures,
                          guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio]))
 stats["old_gate"]["pass"]=bool(not stats["old_gate"]["guide_inside"] and not stats["old_gate"]["child_radius_failures"] and .90<=stats["old_gate"]["guide_arc"][0]<=stats["old_gate"]["guide_arc"][1]<=1.18)
 return p,radius,can,evp,arc,stats
def make_result(binding,e):
 return hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=binding,wind=e["wind_force"])
def shot(name,angle):
 a0=math.radians(angle);camera.location=target+Vector((math.sin(a0)*dist,-math.cos(a0)*dist,.045))
 camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
 sc.render.filepath=str(out/(name+".png"));start=time.monotonic();print("STATIC_DENSITY_RENDER",name,flush=True)
 bpy.ops.render.render(write_still=True);print("STATIC_DENSITY_RENDERED",name,time.monotonic()-start,flush=True)
views=(("front",15.),("profile",90.),("rear",145.))
old=make_result(old_binding,e);old_obj,old_group=make_native_refresh_object("Diagnostic native scalp baseline",old.bundle,e["colors"]["hair"]);old_obj.parent=root
op,orr,oc,oe,oa,stat=read(old_obj,old,old_binding,e)
print("STATIC_DENSITY_BASELINE",json.dumps(stat),flush=True)
for name,angle in views:shot("baseline_"+name,angle)
drop_native_refresh_object(old_obj,old_group)
new=make_result(new_binding,e);obj,g=make_native_refresh_object("Diagnostic native scalp candidate",new.bundle,e["colors"]["hair"]);obj.parent=root
np0,nr,nc,ne,na,stat=read(obj,new,new_binding,e);ref=check_identity(obj,g)
assert bits(orr,nr) and bits(op[transition.retained_mask,0],np0[transition.retained_mask,0])
ratio=na/oa;old_edges=np.diff(op.astype(float),axis=1);new_edges=np.diff(np0.astype(float),axis=1)
def adjacent(x):
 u=x/np.linalg.norm(x,axis=2,keepdims=True)
 return np.degrees(np.arctan2(np.linalg.norm(np.cross(u[:,:-1],u[:,1:]),axis=2),np.sum(u[:,:-1]*u[:,1:],axis=2)))
added=np.max(adjacent(new_edges)-adjacent(old_edges),axis=1)
def shape(k):
 m=transition.changed_kind==k;r=ratio[m]
 return dict(children=int(m.sum()),arc_ratio=quant(r),arc_ratio_fail=int(((r<.98)|(r>1.02)).sum()),added_turn_over12=int((added[m]>12.).sum()),max_added_turn_deg=float(added[m].max()),
             actual_root_displacement_mm=quant(np.linalg.norm(np0[m,0].astype(float)-op[m,0].astype(float),axis=1)*1000.))
stat.update(radius_bits_same=True,retained_root_bits_same=True,original_control_arc_contract="same nominal .035m, compare actual length and bend separately",shape_by_kind={str(k):shape(k) for k in range(4)})
print("STATIC_DENSITY_T0_CANDIDATE",json.dumps(stat),flush=True)
for name,angle in views:shot("new_"+name,angle)
previous=(ne[:,0].copy(),nc.copy());previous_controls=np0.copy()
try:
 for frame in range(1,4):
    e1=character.evaluate_character(s,frame/24.);assert bodyhash(e1)==expected_body[frame]
    assert binding_digest(new_binding)==transition.content
    _update_mesh(b.objects["skin"],e1["body"])
    result=make_result(new_binding,e1)
    update_native_refresh_object(obj,g,result.bundle,e1["colors"]["hair"])
    p1,r1,can,ev1,arc,info=read(obj,result,new_binding,e1)
    assert check_identity(obj,g)==ref and bits(r1,nr)
    delta=ev1[:,0].astype(float)-previous[0].astype(float);wanted=can-previous[1]
    residual=np.linalg.norm(delta-wanted,axis=1);assert residual.max()<=1.e-6
    info.update(frame=frame,root_binding_immutable=True,object_identity=True,radius_bits_same=True,root_motion_residual_um=float(residual.max()*1e6),
       root_motion_by_kind_um={str(k):float(residual[transition.changed_kind==k].max()*1e6) for k in range(4)},
       maximum_root_motion_mm=float(np.linalg.norm(delta,axis=1).max()*1000.),maximum_control_motion_mm=float(np.linalg.norm(p1.astype(float)-previous_controls.astype(float),axis=2).max()*1000.))
    print("STATIC_DENSITY_ACTUAL_ROOT_FRAME",json.dumps(info),flush=True)
    previous=(ev1[:,0].copy(),can.copy());previous_controls=p1.copy()
finally:drop_native_refresh_object(obj,g)
print("STATIC_DENSITY_RESEARCH_COMPLETE",flush=True)
