"""Independent metric coupon of the exact candidate's procedural field.
No face assets and no skin images, no material or geometry adoption."""
from pathlib import Path
import argparse,runpy,sys,json
import numpy as np
import bpy
p=argparse.ArgumentParser()
p.add_argument("--driver",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
p.add_argument("--resolution",type=int,default=640);p.add_argument("--spp",type=int,default=4)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
sys.path.insert(0,str(a.driver.resolve().parent))
from diagnose_skin_normal_field import apply_field,MASK,REST,PREFIX,SCALE,WIDTH,HEIGHT,MAX_SLOPE
ns=runpy.run_path(str(a.driver),run_name="coupon_driver")
# Identity metric plane, separate synthetic diagnostic, no face loading.
bpy.ops.wm.read_factory_settings(use_empty=True)
size=.0128;res=a.resolution;pitch=size/res
if res not in (32,640) or a.spp not in (4,16):raise ValueError("Use specified diagnostic footprint/sample count")
coords=np.array([[-size/2,-size/2,0],[size/2,-size/2,0],[size/2,size/2,0],[-size/2,size/2,0]],dtype="<f4")
m=bpy.data.meshes.new("LocalMetricCoupon");m.from_pydata(coords.tolist(),[],[(0,1,2,3)])
m.update();o=bpy.data.objects.new("LocalMetricCoupon",m);bpy.context.collection.objects.link(o)
r=m.attributes.new(REST,type="FLOAT_VECTOR",domain="POINT");r.data.foreach_set("vector",coords.ravel())
w=np.ones(4,dtype="<f4");ma=m.attributes.new(MASK,type="FLOAT",domain="POINT");ma.data.foreach_set("value",w)
mat=bpy.data.materials.new("LocalDiagnostic");mat.use_nodes=True;m.materials.append(mat)
n,L=mat.node_tree.nodes,mat.node_tree.links;b=next(x for x in n if x.type=="BSDF_PRINCIPLED")
out=next(x for x in n if x.type=="OUTPUT_MATERIAL")
at=n.new("ShaderNodeAttribute");at.attribute_name=REST
old=n.new("ShaderNodeBump");old.inputs["Strength"].default_value=0.;L.new(old.outputs["Normal"],b.inputs["Normal"])
dry=n.new("ShaderNodeValue");dry.outputs[0].default_value=.56;L.new(dry.outputs[0],b.inputs["Roughness"])
wet=n.new("ShaderNodeValue");wet.name="MS_SkinWetness";wet.outputs[0].default_value=0.
result=apply_field(mat,m,w,1.)
# The actual material field, not any source photograph or generated image.
ns["add_measurement"](mat,MASK,False)
em=n.new("ShaderNodeEmission");L.new(n[PREFIX+"SmoothFurrow"].outputs["Result"],em.inputs["Color"]);L.new(em.outputs[0],out.inputs["Surface"])
cd=bpy.data.cameras.new("CouponCamera");cd.type="ORTHO";cd.ortho_scale=size
cam=bpy.data.objects.new("CouponCamera",cd);bpy.context.collection.objects.link(cam);cam.location=(0,0,.1)
sc=bpy.context.scene;sc.camera=cam;sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=a.spp;sc.cycles.use_denoising=False;sc.cycles.seed=47
sc.render.threads_mode="FIXED";sc.render.threads=2
sc.render.resolution_x=sc.render.resolution_y=res;sc.render.resolution_percentage=100
folder=a.out.resolve();folder.mkdir(parents=True,exist_ok=False)
com=ns["setup_compositor"](sc);com.base_path=str(folder)
sc.render.image_settings.file_format="OPEN_EXR";sc.render.image_settings.color_depth="32";sc.render.filepath=str(folder/"metric-coupon.exr")
bpy.ops.render.render(write_still=True)
read=ns["read_exr"];M=read(folder,"RM_Mask",res)[...,0];H=read(folder,"RM_Height",res)[...,0];S=read(folder,"RM_Slope2",res)[...,0]
pad=min(8,res//16)
assert np.all(M[pad:-pad,pad:-pad]>.99)
h=H[pad:-pad,pad:-pad];s=S[pad:-pad,pad:-pad]
# Spatial derivative and normalized autocorrelation of sampled height field
# in exact coupon meters. A random cell field has broad spectrum, not a
# unique measured biological wavelength. Ignore edge, report dominant band.
z=h-h.mean();win=np.hanning(len(h));power=np.abs(np.fft.fftshift(np.fft.fft2(z*win[:,None]*win[None,:])))**2
f=np.fft.fftshift(np.fft.fftfreq(len(h),pitch))/1000  # cycles/mm
rad=np.sqrt(f[:,None]**2+f[None,:]**2)
edges=np.arange(0,26,.125);weight=np.histogram(rad,bins=edges,weights=power)[0];centers=(edges[:-1]+edges[1:])*.5
cum=np.cumsum(weight)/weight.sum()
q=[float(centers[np.searchsorted(cum,v)]) for v in (.1,.5,.9)]
corr=[]
for off in range(1,min(41,len(h))):
    ah=z[:,off:];bh=z[:,:-off]
    r=float(np.sum(ah*bh)/np.sqrt(np.sum(ah*ah)*np.sum(bh*bh)))
    corr.append(r)
half=next((i+1 for i,v in enumerate(corr) if v<=.5),None)
print("NORMAL_METRIC_COUPON",json.dumps(dict(size_mm=size*1000,pixel_um=pitch*1e6,spp=a.spp,
    field_ideal_height_um=HEIGHT*1e6,actual_height_01_range=[float(h.min()),float(h.max())],actual_height_01_std=float(h.std()),
    radial_power_quantiles_cycles_per_mm=q,corr_first_half_mm=None if half is None else half*pitch*1000,
    corr_steps_1_4_8_16_32=[corr[k-1] if k<=len(corr) else None for k in (1,4,8,16,32)],
    mean_sample_slope2=float(np.mean(s)),rms_sample_tangent_slope=float(np.sqrt(np.mean(s))),ideal_gradient_cap=MAX_SLOPE,
    shader_settings=result),sort_keys=True),flush=True)
