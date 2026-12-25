"""Display only, existing scene-linear EXR; no rerender, geometry or material edits.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_display_exposure.py -- PRIVATE_OUTPUT
"""
from pathlib import Path
import sys,bpy, numpy as np, hashlib,json
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Pass existing private diagnostic folder")
p=Path(args[0]).resolve()
sc=bpy.context.scene;sc.view_settings.view_transform="AgX";sc.view_settings.gamma=1.
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.image_settings.color_depth="8";sc.render.image_settings.compression=15
im=bpy.data.images.load(str((p/"baseline_front_linear_0001.exr").resolve()),check_existing=False)
v=np.empty(640*640*4,np.float32);im.pixels.foreach_get(v);h=hashlib.sha256(v.tobytes()).hexdigest()
for exp in (0.,-2.):
 sc.view_settings.exposure=exp
 f=p/("baseline_samebuffer_exposure_"+str(int(exp))+".png");im.save_render(filepath=str(f.resolve()),scene=sc)
 z=np.empty_like(v);im.pixels.foreach_get(z);assert hashlib.sha256(z.tobytes()).hexdigest()==h
 print("DISPLAY_EXPOSURE_ONLY",json.dumps(dict(exposure=exp,scene_linear_pixels_sha=h,rendered_png_sha=hashlib.sha256(f.read_bytes()).hexdigest(),output=f.name,view="AgX",gamma=1.,input_colorspace=im.colorspace_settings.name)),flush=True)
def read(name,noncolor=False):
 im=bpy.data.images.load(str(p/name),check_existing=False)
 if noncolor:im.colorspace_settings.name="Non-Color"
 x=np.empty(640*640*4,np.float32);im.pixels.foreach_get(x);bpy.data.images.remove(im)
 return x.reshape(640,640,4)[:,:,:3]
m=read("baseline_front_face_0001.exr")
v0=read("baseline_samebuffer_exposure_0.png",True);v2=read("baseline_samebuffer_exposure_-2.png",True)
out={}
for i,r in enumerate(("brows","jaw","mustache")):
 hit=m[:,:,i]>=.5;X=[v[hit] for v in (v0,v2)]
 out[r]=dict(n=int(hit.sum()),display_Yprime_med=[float(np.median(z@np.array([.2126,.7152,.0722]))) for z in X],
   display_chroma_med=[float(np.median((z.max(1)-z.min(1))/np.maximum(z.max(1),1e-9))) for z in X])
print("EXPOSURE_ONLY_MASKED",json.dumps(out),flush=True)
