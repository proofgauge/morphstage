"""Private raw-image comparisons; no modifications to original renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
import hashlib,json
import sys
p=Path(sys.argv[1])
# Declared before viewing candidate (actual baseline camera positions).
roi={
7:{"forehead":(360,185,515,265),"lit_cheek":(515,437,610,515),"shadow_cheek":(205,445,290,525),"nose_bridge":(379,404,431,471),"background":(0,0,110,110)},
30:{"forehead":(465,160,630,245),"lit_cheek":(553,410,680,505),"shadow_cheek":(250,438,310,510),"nose_bridge":(343,398,400,467),"background":(0,0,105,105)},
}
def luminance(rgb):return rgb@np.array([.2126,.7152,.0722])
def smooth(im,r=2):
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)),np.float64)
def stats(a,b):
    d=b-a
    return dict(mae=float(np.abs(d).mean()),p95_abs=float(np.quantile(np.abs(d),.95)),
        mean_rgb_shift=d.mean((0,1)).tolist(),luma_rms_diff=float(np.sqrt(np.mean(luminance(d)**2))))
sheet=Image.new("RGB",(1600,2*(800+34)),(255,255,255));draw=ImageDraw.Draw(sheet)
for row,yaw in enumerate((7,30)):
    im0=Image.open(p/"renders"/f"baseline-{yaw}.png").convert("RGB")
    im1=Image.open(p/"renders"/f"candidate-{yaw}.png").convert("RGB")
    assert im0.size==im1.size==(800,800)
    a,b=np.asarray(im0,np.float64),np.asarray(im1,np.float64)
    sa,sb=smooth(im0),smooth(im1)
    report={"full":stats(a,b),"baseline_rgb_sha":hashlib.sha256(im0.tobytes()).hexdigest(),"candidate_rgb_sha":hashlib.sha256(im1.tobytes()).hexdigest()}
    for name,(x0,y0,x1,y1) in roi[yaw].items():
        yy,xx=slice(y0,y1),slice(x0,x1)
        q0,q1=a[yy,xx],b[yy,xx]
        v=stats(q0,q1);v["blur2_luma_difference_rms"]=float(np.sqrt(np.mean(luminance(sb[yy,xx]-sa[yy,xx])**2)))
        v["highpass_luma_std_baseline_candidate"]=[float(np.std(luminance(z[yy,xx]-s[yy,xx]))) for z,s in ((a,sa),(b,sb))]
        report[name]=v
    print("MICRO_IMAGE_DIFFERENCE",yaw,json.dumps(report,sort_keys=True),flush=True)
    y=row*(800+34)
    draw.text((8,y+9),f"{yaw} deg - old material (12 deg daylight)",fill=(15,15,15))
    draw.text((808,y+9),f"{yaw} deg - candidate color / roughness only",fill=(15,15,15))
    sheet.paste(im0,(0,y+34));sheet.paste(im1,(800,y+34))
# Full raw images only, no retouch/filtering of either image, no resampling.
sheet.save(p/"matched-raw-comparison.png")
