"""Audit lossless proof frames. This measures changes, not human perception."""
import argparse, sys, csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image

def image(path,shape):
    with Image.open(path) as im:
        if im.size!=shape:raise ValueError((path,im.size))
        return np.asarray(im.convert('RGB'),np.int16)

def relative(series):
    e=np.zeros_like(series)
    e[1:-1]=series[1:-1]/np.maximum(.5,np.maximum(series[:-2],series[2:]))
    return e

def residuals(folder,series,first,expected,raster):
    rows=[]
    for k in series:
        images=series[k]
        assert len(images)==72
        step=np.array([np.abs(a-b).mean() for a,b in zip(images,images[1:])])
        hold=max(np.abs(images[0]-img).max() for img in images[:first+1]+images[expected:])
        if hold:raise ValueError((k,'stationary frames',hold))
        # Independent of direction. A single aberrant frame differs from
        # both neighbours even when the neighbours look alike.
        bounce=[]
        for a,b,c in zip(images,images[1:],images[2:]):
            jump=.5*(np.abs(a-b).mean()+np.abs(c-b).mean())
            bounce.append(max(0.,jump-np.abs(c-a).mean()))
        rows.append([folder,k,72,int(hold),round(float(step.mean()),4),round(float(step.max()),4),
                     round(float(relative(step).max()),4),round(float(max(bounce)),4),int(np.argmax(bounce))+1,
                     raster[k] if raster else ''])
    return rows

def audit(path,render,out):
    rows=[]
    for k in 'AD':
        folder=path/k
        crops=[image(folder/('frame%03d.png'%t),(512,576))[30:500,75:445] for t in range(72)]
        rows+=residuals('close',{k:crops},3 if k=='A' else 2,66 if k=='A' else 69,None)
    if render:
        seq={k:[] for k in 'ABCDEFGH'}
        sides={k:0 for k in seq}
        dx=abs(np.arange(240)-120)
        for t in range(72):
            frame=image(render/('far%03d.png'%t),(1920,540))
            for i,k in enumerate(seq):
                face=frame[:,i*240:(i+1)*240]
                seq[k].append(face[103:284,52:188].copy())
                # Calibrated ONLY for this neutral shawl and this exact camera.
                # Flags warm spots well to the sides of the head. Not a collision test.
                strip=face[240:312,(dx>66)&(dx<104)]
                count=int(np.sum(strip[:,:,0]-strip[:,:,2]>28))
                if count:raise ValueError(('shoulder',t,k,count))
                sides[k]+=count
        rows+=residuals('field',seq,4,67,sides)
    with out.open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp)
        w.writerow(['shot','id','frames','hold_max_rgb','mean_rgb_step','max_rgb_step','peak_step_ratio','peak_reversal_rgb','peak_reversal_frame','warm_shoulder_pixels'])
        w.writerows(rows)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('video',type=Path,help='A and D subfolders of original PNGs')
    ap.add_argument('--field',type=Path,help='far000.png through far071.png')
    ap.add_argument('--out',type=Path,default=Path('frames.csv'))
    a=ap.parse_args()
    audit(a.video,a.field,a.out)
