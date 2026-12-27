"""Track the projected order of short transverse edges near the centre of the lips."""
import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from anatomy import Base,HOME,shape,pose_values
from acting import mix,VISEMES
from landmarks import sheet_rows

def pairs(b):
    f=b.faces
    a,c=f.ravel(),np.roll(f,-1,axis=1).ravel()
    x,y,z=b.p.T
    mid=(abs(x-.25)<8.)&(y<-58.)&(y>-82.)&(z>28.)
    q=(x[c]-x[a]>.30)&(x[c]-x[a]>abs(y[c]-y[a]))&mid[a]&mid[c]
    return a[q],c[q]
def audit(b):
    a,c=pairs(b)
    minimum=10.;n=0;failed=[]
    for d in sheet_rows():
        rest=shape(b,d,pose_values('quiet'))[0][:,0]
        span=rest[c]-rest[a]
        if np.any(span<=0.):raise ValueError(('neutral order',d['id']))
        for t in VISEMES:
            v=shape(b,dict(d,_mouth=mix(t)),pose_values('speech',talk=1.))[0]
            keep=(v[c,0]-v[a,0])/span
            if (keep<=0.).any():failed.append((d['id'],t))
            minimum=min(minimum,keep.min());n+=1
    print('poses, edges sampled per pose, minimum relative width, reversals',n,len(a),minimum,len(failed))
    if failed:raise ValueError(failed[:8])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    audit(Base(p.parse_args().gnm))
