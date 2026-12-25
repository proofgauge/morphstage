"""Existing calibration reference images, display-only exports, no rerender.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/export_native_facial_gray_reference_display.py -- PRIVATE_OUTPUT
"""
from pathlib import Path
import bpy,sys,json,numpy as np,math,hashlib,time,resource
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Use existing authorized private calibration folder")
p=Path(args[0]).resolve()
label="GREY_CARD_CALIBRATION "
records=[json.loads(l[len(label):]) for l in (p/"run.log").read_text().splitlines() if l.startswith(label)]
assert len(records)==1
c=records[0];E=math.log2(.18/c["reference"]["gray_18"]["median_Y"]);assert abs(E-c["calibrated_EV"])<1e-12
sc=bpy.context.scene;sc.view_settings.view_transform="AgX";sc.view_settings.gamma=1.;sc.view_settings.exposure=E
sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB";sc.render.image_settings.color_depth="8";sc.render.image_settings.compression=15
def sha(a):return hashlib.sha256(a).hexdigest()
def cpu():
 x=resource.getrusage(resource.RUSAGE_SELF);return x.ru_utime+x.ru_stime
t0=time.perf_counter();c0=cpu()
for tag in ("black_03","gray_18","white_90"):
 path=p/("reference_"+tag+"_linear_0001.exr");assert sha(path.read_bytes())==c["reference"][tag]["raw_path_sha"]
 im=bpy.data.images.load(str(path),check_existing=False);before=np.empty(640*640*4,np.float32);im.pixels.foreach_get(before)
 f=p/("reference_"+tag+"_display_calibrated.png");im.save_render(filepath=str(f),scene=sc)
 after=np.empty_like(before);im.pixels.foreach_get(after);assert np.array_equal(before.view(np.uint32),after.view(np.uint32));bpy.data.images.remove(im)
 im=bpy.data.images.load(str(f),check_existing=False);im.colorspace_settings.name="Non-Color";v=np.empty_like(before);im.pixels.foreach_get(v);bpy.data.images.remove(im)
 rgb=v.reshape(640,640,4)[288:352,288:352,:3].reshape(-1,3);Y=rgb@np.array([.2126,.7152,.0722])
 print("GREY_REFERENCE_DISPLAY",json.dumps(dict(tag=tag,EV=E,raw_pixels_sha=sha(before.tobytes()),png_sha=sha(f.read_bytes()),roi_display_RGB_median=np.median(rgb,axis=0).tolist(),
  roi_display_Yprime_median=float(np.median(Y)),roi_any_channel_254_255=float((rgb.max(1)>=254/255).mean()),roi_all_channels_1_255=float((rgb.max(1)<=1/255).mean()))),flush=True)
print("GREY_REFERENCE_DISPLAY_DONE",json.dumps(dict(wall_s=time.perf_counter()-t0,process_cpu_s=cpu()-c0)),flush=True)
