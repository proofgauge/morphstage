"""Compare matched raw renders only; no generated visual retouching."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
p=argparse.ArgumentParser();p.add_argument("renders",type=Path);a=p.parse_args();path=a.renders
names=[f"{tag}-{yaw}" for yaw in (7,30) for tag in ("baseline","candidate")]
imgs={n:Image.open(path/(n+".png")).convert("RGB") for n in names}
assert all(i.size==(640,640) for i in imgs.values())
regions_7={"forehead":(288,148,412,212),"lit_cheek":(412,350,488,412),"shadow_cheek":(164,356,232,420),"nose_bridge":(303,323,345,376)}
# Rectangles for matched 30-degree view are display coordinates, not
# anatomical segmentation. Background corner is identical in both views.
regions_30={}
for yaw,regions in ((7,regions_7),(30,regions_30)):
    b=np.asarray(imgs[f"baseline-{yaw}"],np.float64);c=np.asarray(imgs[f"candidate-{yaw}"],np.float64);d=c-b
    def stats(q):
        return dict(mae=float(np.abs(q).mean()),p95_abs=float(np.quantile(np.abs(q),.95)),mean_rgb_shift=q.mean((0,1)).tolist())
    r={"full":stats(d),"background_corner":stats(d[:80,:80])}
    for label,(x0,y0,x1,y1) in regions.items():r[label]=stats(d[y0:y1,x0:x1])
    print("NORMAL_IMAGE_COMPARE",yaw,json.dumps(r,sort_keys=True),flush=True)
print("NORMAL_RGB_SHA",json.dumps({n:hashlib.sha256(im.tobytes()).hexdigest() for n,im in imgs.items()},sort_keys=True),flush=True)
sheet=Image.new("RGB",(1280,1348),(255,255,255));draw=ImageDraw.Draw(sheet)
for i,(n,im) in enumerate(imgs.items()):
    col=i%2;row=i//2;x=640*col;y=674*row
    draw.text((x+8,y+10),n+" (raw)",fill=(15,15,15));sheet.paste(im,(x,y+34))
sheet.save(path.parent/"matched-raw-normal-comparison.png")
