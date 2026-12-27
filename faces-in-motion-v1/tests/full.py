"""Check alignment on explicit GNM poses and a second principal cast."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from render import *

def check(k):
    a=Actor(k)
    p=a.local(Controls())
    if abs(p['skin']-a.neutral).max()>.001:raise ValueError('neutral geometry')
    b=a.b
    s=Controls()
    q=a.bind(s,b.rest.astype(float),p)
    raw=head.make(b,dict(casting(k),_sockets=a.c),body=b.rest,target=q['target'])
    err=np.linalg.norm(raw['skin']-q['skin'],axis=1).max()*1000
    if err>.001:raise ValueError(('reference shape',k,err))
    if np.max(np.abs(q['body'][b.seam]-b.rest[b.seam]))>1e-8:raise ValueError('neck')
    for state in [Controls(blink=1.),Controls(blink=1.,surprise=1.,eye_x=6.,eye_y=3.),Controls(eye_x=14.,eye_y=-15.),Controls(eye_x=-12.,eye_y=11.),
                  Controls(blink=.48,eye_x=-10.,eye_y=-7.)]:
        r=a.local(state)
        if abs(r['centres']-a.c).max()>1e-6:raise ValueError('globe wandered')
        mt=lidtest(a,r)
        if mt[:,3].sum() or (state.blink==1. and mt[:,0].sum()):raise ValueError((k,state,mt))
        pupil=r['eye'].reshape(2,-1,88,3)[:,0].mean(1)
        if np.linalg.norm(np.cross(pupil-r['centres'],r['axes']),axis=1).max()>.0001:raise ValueError('pupil')
    print(k,err,'ok',flush=True)
if __name__=='__main__':
    for k in (sys.argv[1] if len(sys.argv)>1 else 'BGK'):check(k)
