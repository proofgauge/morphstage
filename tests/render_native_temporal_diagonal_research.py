"""Private paired native 120k diagnostic: same one pose, no production gate bypass.
Renders a rejected research bundle for failure inspection, never as a scene acceptance.
blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_temporal_diagonal_research.py -- FORMAL_PACK PRIVATE_OUTPUT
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
from lib.hair_strands import prepare_scalp_binding,srgb_to_linear,hex_to_rgb
from lib.native_position_refresh_research import make_native_refresh_object,drop_native_refresh_object
from lib.hair_temporal_diagonal_research import fixed_rest_guide
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("Authorized pack and private local output only")
pack,out=Path(args[0]),Path(args[1])
if hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()!="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf":raise ValueError("Wrong asset")
out.mkdir(exist_ok=True)
a=load_gnm_asset(pack);character._ASSET=a
full=prepare_scalp_binding(a,1.);assert len(full.strand_ids)==120000
old=hc._rest_guides
new,w,ears,D=fixed_rest_guide(hc,full,a["positions"],pack.parent.parent.parent/"morphstage-official-gnm"/"gnm_body.npz")
affected=(w[full.faces[full.root_faces]]>0).any(1)
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s["render"].update(engine="cycles",format="png_seq",device="CPU",width=720,height=720,samples=8)
s=validate_scene_dict(s);e=character.evaluate_character(s,0.)
assert hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()=="f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0"
background=deepcopy(s);background["character"]["hair_present"]=False
background=validate_scene_dict(background)
b=GnmScene();root,_,base=b.build(background,0.)
assert np.array_equal(e["body"],base["body"])
add_ground(s);lighting=s["lighting"];setup_lighting(lighting,None,float(lighting.get("hdri_strength",.6)),"photoreal");apply_view_grade(lighting)
v=e["body"][e["asset"]["masks"]["head"]];lo=v.min(0);hi=v.max(0);mid=(lo+hi)/2
target=Vector((float(mid[0]),float(-mid[2]),float(mid[1])));h=float(hi[1]-lo[1]);dist=max(.65,h*4.4)
camera_data=bpy.data.cameras.new("Audit fixed camera");camera_data.lens=58;camera_data.sensor_fit="VERTICAL";camera_data.sensor_height=24
camera=bpy.data.objects.new("Audit fixed camera",camera_data);bpy.context.collection.objects.link(camera);bpy.context.scene.camera=camera
configure_render(s,out);sc=bpy.context.scene;sc.render.threads_mode="FIXED";sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.seed=47
def bits(x,y):return np.array_equal(np.ascontiguousarray(x,np.float32).view(np.uint32),np.ascontiguousarray(y,np.float32).view(np.uint32))
def quant(x):return np.quantile(x,[0.,.5,.95,.99,1.]).tolist()
reference=None;arcs=None;radref=None;roots=None
for tag,fn in (("baseline",old),("temporal",new)):
    start=time.monotonic()
    hc._rest_guides=fn
    try:result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=full,wind=e["wind_force"])
    finally:hc._rest_guides=old
    obj,g=make_native_refresh_object("Diagnostic native scalp "+tag,result.bundle,e["colors"]["hair"]);obj.parent=root
    try:
        n=len(obj.data.curves);assert n==120000 and len(obj.data.points)==960000
        xyz=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",xyz)
        xyz=xyz.reshape(n,8,3);p=np.stack((xyz[:,:,0],xyz[:,:,2],-xyz[:,:,1]),axis=-1)
        radius=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",radius);radius=radius.reshape(n,8)
        assert bits(p,result.bundle.positions) and bits(radius,result.bundle.radii)
        shader=next(x for x in obj.data.materials[0].node_tree.nodes if x.type=="BSDF_HAIR_PRINCIPLED")
        color=tuple(shader.inputs["Color"].default_value)
        assert np.allclose(color,(*srgb_to_linear(hex_to_rgb(e["colors"]["hair"])),1.),atol=1e-6)
        ref=np.einsum("ni,nij->nj",full.barycentric.astype(float),e["body"][full.cap[full.faces[full.root_faces]]].astype(float))
        root_error=float(np.linalg.norm(p[:,0].astype(float)-ref,axis=1).max());assert root_error<=5.e-7
        arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=-1).sum(1)
        stat=dict(mode=tag,count=n,control_count=len(obj.data.points),root_error_um=root_error*1e6,color_linear=color,
                  original_ear_root_count=int(ears[full.cap[full.faces[full.root_faces]]].any(1).sum()),
                  old_discrete_gate=dict(guide_inside=result.guide_inside_count,child_radius_fail=result.child_radius_gap_failures,
                  guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio]),arc_mm=quant(arc*1000))
        if reference is None:
            reference=p.copy();arcs=arc.copy();roots=p[:,0].copy();radref=radius.copy()
        else:
            assert bits(roots,p[:,0]) and bits(radref,radius)
            stat.update(root_bits=True,radius_bits=True,unchanged_non_support_bits=bits(reference[~affected],p[~affected]),
                        change_count=int(np.any(p.view(np.uint32)!=reference.view(np.uint32),axis=(1,2)).sum()),
                        arc_ratio=quant(arc/arcs),arc_shape_bad=int(((arc/arcs<.98)|(arc/arcs>1.02)).sum()))
        print("FULL_NATIVE_VISUAL_BINDING",json.dumps(stat),flush=True)
        for name,angle in (("profile",90.),("rear_oblique",145.)):
            ang=math.radians(angle)
            camera.location=target+Vector((math.sin(ang)*dist,-math.cos(ang)*dist,.045))
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            sc.render.filepath=str(out/f"{tag}_{name}.png")
            print("PRIVATE_COMPARISON_RENDER",tag,name,flush=True)
            bpy.ops.render.render(write_still=True)
        print("PRIVATE_COMPARISON_DONE",tag,time.monotonic()-start,flush=True)
    finally:drop_native_refresh_object(obj,g)
print("PRIVATE_COMPARISON_REJECTED_RESEARCH_ONLY",flush=True)
