"""Same metric coupon at two *camera distances*, exact fixed field and one transfer.
Perspective lens held at 1000mm; center sensor footprints 20/400 micrometres.
White-environment directional reflected radiance is an energy *proxy*, not
hemispherical integration for arbitrary normals or exact GGX convolution.
"""
from pathlib import Path
import argparse,runpy,sys,json,hashlib,time,math
import numpy as np
import bpy

P=argparse.ArgumentParser()
for key in ("field","driver","out"):P.add_argument("--"+key,type=Path,required=True)
a=P.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagnose_skin_normal_lod import apply_transfer,transfer,effective_m,endpoint_variance,FINE,COARSE,DELTA
def pinned(p,sha):
    s=p.read_bytes();h=hashlib.sha1(b"blob "+str(len(s)).encode()+b"\0"+s).hexdigest()
    if h!=sha:raise ValueError("Unexpected exact research dependency: "+p.name)
    return runpy.run_path(str(p),run_name="lod_dependency")
field=pinned(a.field,"bc4420d197c8ed718f831024cd5a881b64a7c4ab")
driver=pinned(a.driver,"cbdabd7e26d238a63c6c2d6bde48b5dec1e6b392")
bpy.ops.wm.read_factory_settings(use_empty=True)
size=.0128;res=640;lens=1000.;sensor=36.
coords=np.array([[-size/2,-size/2,0],[size/2,-size/2,0],[size/2,size/2,0],[-size/2,size/2,0]],dtype="<f4")
m=bpy.data.meshes.new("LocalMetricCoupon");m.from_pydata(coords.tolist(),[],[(0,1,2,3)]);m.update()
obj=bpy.data.objects.new("LocalMetricCoupon",m);bpy.context.collection.objects.link(obj)
r=m.attributes.new(field["REST"],type="FLOAT_VECTOR",domain="POINT");r.data.foreach_set("vector",coords.ravel())
w=np.ones(4,dtype="<f4");ma=m.attributes.new(field["MASK"],type="FLOAT",domain="POINT");ma.data.foreach_set("value",w)
r0=np.full(4,.56,dtype="<f4")
orig=bpy.data.materials.new("LodCouponOriginal");orig.use_nodes=True;m.materials.append(orig)
n,L=orig.node_tree.nodes,orig.node_tree.links;b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
b.inputs["IOR"].default_value=1.38;b.inputs["Specular IOR Level"].default_value=.5
# Actual skin-like deep RGB used only as synthetic dry coupon. No SSS
# (single plane has no enclosed volume), no coat, metallic, emission.
def lin(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
b.inputs["Base Color"].default_value=tuple(lin(v/255) for v in (0x5c,0x33,0x17))+(1.,)
b.inputs["Subsurface Weight"].default_value=0.;b.inputs["Coat Weight"].default_value=0.
at=n.new("ShaderNodeAttribute");at.attribute_name=field["REST"]
old=n.new("ShaderNodeBump");old.inputs["Strength"].default_value=0.;L.new(old.outputs["Normal"],b.inputs["Normal"])
dry=n.new("ShaderNodeValue");dry.outputs[0].default_value=float(r0[0]);L.new(dry.outputs[0],b.inputs["Roughness"])
wet=n.new("ShaderNodeValue");wet.name="MS_SkinWetness";wet.outputs[0].default_value=0.
assert apply_transfer(orig,m,None,None,None,0)["exact_noop"]
tr=orig.copy();field["apply_field"](tr,m,w,1.)
near=tr.copy();dnear=endpoint_variance(20e-6)
near_report=apply_transfer(near,m,w,r0,dnear,1.)
delta_near=np.empty(len(w),np.float32);m.attributes[DELTA].data.foreach_get("value",delta_near)
m.attributes.remove(m.attributes[DELTA])
far=tr.copy();dfar=endpoint_variance(400e-6)
far_report=apply_transfer(far,m,w,r0,dfar,1.)
delta_far=np.empty(len(w),np.float32);m.attributes[DELTA].data.foreach_get("value",delta_far)
print("LOD_BUDGET",json.dumps(dict(near=near_report,far=far_report),sort_keys=True),flush=True)
# Diagnostics on exact consumed Principled normal and roughness sockets.
for mat in (orig,near,far):driver["add_measurement"](mat,field["MASK"],False)
sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.use_denoising=False;sc.cycles.seed=47
sc.render.threads_mode="FIXED";sc.render.threads=2
sc.render.resolution_x=sc.render.resolution_y=res;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="OPEN_EXR";sc.render.image_settings.color_depth="32";sc.render.image_settings.color_mode="RGB"
sc.world=bpy.data.worlds.new("UniformProbeWorld");sc.world.use_nodes=True;world=sc.world.node_tree.nodes["Background"];world.inputs["Color"].default_value=(1,1,1,1);world.inputs["Strength"].default_value=1.
cd=bpy.data.cameras.new("MetricLodCamera");cd.type="PERSP";cd.lens=lens;cd.sensor_fit="HORIZONTAL";cd.sensor_width=sensor;cd.clip_start=.01;cd.clip_end=100.
cam=bpy.data.objects.new("MetricLodCamera",cd);bpy.context.collection.objects.link(cam);sc.camera=cam
com=driver["setup_compositor"](sc);read=driver["read_exr"]
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
LUMA=np.array([.2126,.7152,.0722])
# Exact center of plane remains normally visible. The near projection
# fills 640px, far projection 32px (same actual physical plane).
def center(a,k):
    off=(res-k)//2
    return a[off:off+k,off:off+k]
def render(tag,mode,foot,mat,delta):
    z=foot*res*lens/sensor;cam.location=(0.,0.,z)
    bpy.context.view_layer.update()
    assert abs(z*sensor/(lens*res)-foot)<1e-15
    sc.cycles.samples=16 if foot==20e-6 else 64
    m.materials[0]=mat
    m.attributes[DELTA].data.foreach_set("value",delta);m.update()
    arr=np.empty(4,np.float32);m.attributes[DELTA].data.foreach_get("value",arr);assert arr.tobytes()==delta.tobytes()
    folder=out/tag;folder.mkdir();com.base_path=str(folder)
    sc.render.filepath=str(folder/"beauty.exr")
    t=time.perf_counter();bpy.ops.render.render(write_still=True);seconds=time.perf_counter()-t
    k=560 if foot==20e-6 else 28
    A={q:center(read(folder,q,res),k) for q in ("RM_Mask","RM_Slope2","RM_Angle","RM_BadDot","RM_Rough","RM_N0","RM_N1","RM_Rest","RM_Height")}
    M=A["RM_Mask"][...,0];assert np.all(M>.99) and np.max(M)<1.0001
    diff=(center(read(folder,"DiffDir",res),k)+center(read(folder,"DiffInd",res),k))*center(read(folder,"DiffCol",res),k)
    gloss=(center(read(folder,"GlossDir",res),k)+center(read(folder,"GlossInd",res),k))*center(read(folder,"GlossCol",res),k)
    q=(diff+gloss)@LUMA;g=gloss@LUMA
    rough=A["RM_Rough"][...,0]/M
    variance=A["RM_Slope2"][...,0]/M
    sv=float(variance.mean());rv=float(rough.mean());budget=float(effective_m(np.array(rv))**2+sv)
    if np.any(A["RM_BadDot"]>1e-6):raise ValueError("Reversed actual shading normal")
    # One block corresponds to the same physical 400um square near/far.
    def block(x):
        if k==560:return x.reshape(28,20,28,20).mean((1,3))
        return x
    compact=dict(total=block(q),gloss=block(g))
    record=dict(footprint_um=foot*1e6,camera_distance_m=z,spp=sc.cycles.samples,mode=mode,seconds=seconds,
        actual_mean_slope2=sv,actual_mean_angle_deg=float(np.rad2deg((A["RM_Angle"][...,0]/M).mean())),
        actual_mean_roughness=rv,matched_m2_plus_slope_proxy=budget,
        white_or_key_directional_total_mean=float(q.mean()),directional_gloss_mean=float(g.mean()),
        normal_rms=float(math.sqrt(sv)),pixel_count=k*k)
    print("LOD_RENDER",tag,json.dumps(record,sort_keys=True),flush=True)
    return record,A,compact

Z=np.zeros(4,np.float32);data={};records={}
specs=[("near-original",20e-6,orig,Z),("near-reference",20e-6,near,delta_near),
       ("far-original",400e-6,orig,Z),("far-no-transfer-control",400e-6,near,delta_near),
       ("far-transferred",400e-6,far,delta_far)]
for tag,foot,mat,delta in specs:
    records[tag],A,blocks=render(tag,"white",foot,mat,delta)
    data[tag]=(A,blocks)
for name in ("RM_Mask","RM_Slope2","RM_Angle","RM_BadDot","RM_N0","RM_N1","RM_Rest","RM_Height"):
    assert np.array_equal(data["far-no-transfer-control"][0][name],data["far-transferred"][0][name]),name
# Independent same-camera sample checks vs the pre-existing orthographic
# calibration. This tests whether the perspective fixture is close enough;
# no candidate tuning from these outputs.
for key,want in (("near-reference",FINE),("far-transferred",COARSE)):
    got=records[key]["actual_mean_slope2"]
    if abs(got/want-1)>.15:raise RuntimeError("Actual pre-calibrated slope budget >15% mismatch: "+key)
def paired_stats(x,y):
    d=x-y;return dict(measured_delta=float(d.mean()),paired_block_se=float(d.std(ddof=1)/math.sqrt(d.size)),
        ref_mean=float(y.mean()),relative=float(d.mean()/y.mean()),
        rmse=float(np.sqrt(np.mean(d*d))))
def compare(key0,key1):
    a=data[key0][1];b=data[key1][1]
    return {n:paired_stats(a[n],b[n]) for n in ("total","gloss")}
energy={"near_reference_minus_original":compare("near-reference","near-original"),
        "far_transferred_minus_original":compare("far-transferred","far-original"),
        "coarse_control_minus_fine":compare("far-no-transfer-control","near-reference"),
        "coarse_transferred_minus_fine":compare("far-transferred","near-reference")}
print("LOD_WHITE_ENERGY_PROXY",json.dumps(energy,sort_keys=True),flush=True)
# Directional key is a different fixture, no claim of integrated energy.
# Same unchanged position/color/strength/angle within the near/far comparison.
world.inputs["Strength"].default_value=0.
sd=bpy.data.lights.new("FixedCouponKey","SUN");sd.energy=2.;sd.angle=math.radians(12.)
sun=bpy.data.objects.new("FixedCouponKey",sd);bpy.context.collection.objects.link(sun)
sun.rotation_euler=(0.,math.radians(26.),0.)
for tag,foot,mat,delta in (specs[1],specs[3],specs[4]):
    name="key-"+tag
    records[name],A,blocks=render(name,"key",foot,mat,delta);data[name]=(A,blocks)
for name in ("RM_Mask","RM_Slope2","RM_Angle","RM_BadDot","RM_N0","RM_N1","RM_Rest","RM_Height"):
    assert np.array_equal(data["key-far-no-transfer-control"][0][name],data["key-far-transferred"][0][name]),name
keycmp={"control_minus_fine":compare("key-far-no-transfer-control","key-near-reference"),
        "transfer_minus_fine":compare("key-far-transferred","key-near-reference")}
print("LOD_KEY_COMPARISON",json.dumps(keycmp,sort_keys=True),flush=True)
print("LOD_PROBE_DONE",json.dumps(dict(original_geometry_exact=np.array_equal(np.array([list(v.co) for v in m.vertices],dtype="<f4"),coords),
    comparison_footprints_um=[20,400],normal_aov_far_transfer_control_exact=True,source_candidate_not_retuned=True,
    total_render_seconds=sum(x["seconds"] for x in records.values())),sort_keys=True),flush=True)
