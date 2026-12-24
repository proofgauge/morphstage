"""Raw local comparison of baseline/control/one candidate; no image retouch."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
p=argparse.ArgumentParser();p.add_argument("renders",type=Path);a=p.parse_args();path=a.renders
names=("baseline","bump-off-control","candidate")
imgs=[Image.open(path/(n+".png")).convert("RGB") for n in names]
assert all(i.size==(640,640) for i in imgs)
rgb=[np.asarray(i,np.float64) for i in imgs]
regions={"forehead":(288,148,412,212),"lit_cheek":(412,350,488,412),"shadow_cheek":(164,356,232,420),"nose_bridge":(303,323,345,376),"background":(0,0,88,88)}
for k,x in zip(names[1:],rgb[1:]):
 d=x-rgb[0]
 def stats(q):
  return dict(mae=float(np.abs(q).mean()),p95_abs=float(np.quantile(np.abs(q),.95)),mean_rgb_shift=q.mean((0,1)).tolist())
 r={"full":stats(d)}
 for label,(x0,y0,x1,y1) in regions.items():r[label]=stats(d[y0:y1,x0:x1])
 print("SCALE_IMAGE_COMPARE",k,json.dumps(r,sort_keys=True),flush=True)
print("SCALE_RGB_SHA",json.dumps({n:hashlib.sha256(im.tobytes()).hexdigest() for n,im in zip(names,imgs)},sort_keys=True),flush=True)
sheet=Image.new("RGB",(640*3,640+34),(255,255,255));draw=ImageDraw.Draw(sheet)
for i,(n,im) in enumerate(zip(names,imgs)):
 title=("Baseline original material","Bump-off diagnostic only","One convex two-lobe candidate")[i]
 draw.text((640*i+8,9),title,fill=(15,15,15))
 sheet.paste(im,(640*i,34))
sheet.save(path.parent/"matched-raw-scale-comparison.png")
