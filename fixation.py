"""Measure binocular convergence from exported pupil geometry, with eyelids checked separately."""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import Base,actor,HOME,EMOTIONS,ZERO,pose_values,shape,unit
from people import keys
from optics import eyes
from inspect_heads import visible
import numpy as np

def audit(gnm,out):
    b=Base(gnm); rows=[]
    def metres(q):return (ZERO+q*.001).astype('f').astype(float)
    for sheet in ['cast.csv','people.csv']:
        for k in keys(HOME/sheet):
            d=actor(k,HOME/sheet)
            _,sockets=shape(b,d,pose_values('quiet'))
            v,c=shape(b,d,pose_values('quiet',blink=1.))
            e=eyes(c,d,np.array([160.,6.,1288.]))
            views=visible(dict(eye=metres(e['eye']),eye_faces=e['eye_faces'],skin=metres(v[b.ix]),skin_faces=b.f,centres=metres(c)))
            if max(views):raise ValueError(('closed lid',k,views))
            for mood in EMOTIONS:
                opt=dict(d,_sockets=sockets) if mood in ('fear','surprise') else d
                # Gaze elevation drives the lids after the socket origin is fixed.
                _,c=shape(b,opt,pose_values(mood))
                if mood in ('fear','surprise') and not np.allclose(c,sockets):raise ValueError('mobile socket')
                for x in [-360,0,360]:
                    for y in [-280,0,280]:
                        T=np.array([x,y,1200.])
                        for far,n in [(False,88),(True,40)]:
                            out_eye=eyes(c,opt,T,far)
                            pupils=metres(out_eye['eye'].reshape(2,-1,3)[:,:n]).mean(1)
                            centres=metres(c)
                            ray=unit(pupils-centres)
                            target=ZERO+T*.001
                            error=np.degrees(np.arccos(np.clip((ray*unit(target-centres)).sum(1),-1.,1.)))
                            hit=centres+ray*((target-centres)[:,2:]/ray[:,2:])
                            off=np.linalg.norm(hit-target,axis=1)*1000.
                            split=np.linalg.norm(hit[0]-hit[1])*1000.
                            if not np.isfinite(hit).all() or error.max()>.01 or off.max()>.25 or split>.25:raise ValueError((k,mood,x,y,far))
                            rows.append([k,mood,x,y,1200,'far' if far else 'near',*np.round([*error,*off,split],7)])
    with out.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['id','expression','dx_mm','dy_mm','dz_mm','lod','R_deg','L_deg','R_miss_mm','L_miss_mm','pair_mm']);w.writerows(rows)
    print(len(rows),np.array([row[-5:] for row in rows]).max(0))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--out',type=Path,default=Path('fixation.csv'))
    a=p.parse_args();audit(a.gnm,a.out)
