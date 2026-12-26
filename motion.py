"""Stable 24 fps shot. Save a numeric audit even if no renderer is available."""
import argparse, sys, csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from anatomy import actor,Base,HOME,ease
from head import make

def script(i,key="A"):
    def step(a,b):return float(ease(a,b,float(i)))
    if key=='D':
        look=step(2,12)-step(38,54)
        turn=step(7,31)-step(38,69)
        smile=step(19,38)-step(43,67)
        blink=step(8,12)-step(14,18)+step(43,47)-step(49,55)
        nod=step(23,35)-step(42,60)
        return dict(mood='joy',amount=smile*.76,blink=blink,pitch=6.5*nod,
                    yaw=-26*turn,roll=0.,target=(-.62*look,1.61-.28*nod,1.39))
    look=step(3,10)-step(42,57)
    turn=step(9,29)-step(42,66)
    smile=step(21,38)-step(40,62)
    blink=step(12,15)-step(16,20)+step(45,48)-step(49,54)
    nod=step(27,39)-step(45,57)
    return dict(mood='joy',amount=smile*.89,blink=blink,pitch=10*nod,
        yaw=25*turn,roll=0.,
        target=(.53*look,1.61-.38*nod,1.31))
def check_roots(obj):
    tri=obj['skin_faces'][obj['root_faces']]
    attached=np.einsum('nij,ni->nj',obj['skin'][tri],obj['root_bary'])
    return np.linalg.norm(attached-obj['strands'][:,0],axis=1).max()*1000.
def sequence(gnm,out,key='A',far=False,save=True):
    base=Base(gnm);d=actor(key)
    folder=Path(out)/key;folder.mkdir(parents=True,exist_ok=True)
    history=[];result=[]
    for i in range(72):
        kwargs=script(i,key)
        obj=make(base,d,far=far,**kwargs)
        if not i:
            ids=obj['root_faces'];w=obj['root_bary'];first=obj['strands']
        fixed=np.array_equal(ids,obj['root_faces']) and np.array_equal(w,obj['root_bary'])
        err=check_roots(obj)
        if not fixed or not np.isfinite(obj['strands']).all() or err>.001:raise ValueError((key,i,'root',err))
        # Measure changes in head space separately from the intended rigid motion.
        q=(obj['strands']-obj['origin'])@obj['rotation'].T*1000.
        g=q-q[:,0:1,:]
        residual=0. if not history else np.max(np.linalg.norm(g-history[-1][1],axis=2))
        jump=0. if len(history)<2 else np.linalg.norm(q-2*history[-1][0]+history[-2][0],axis=2).max()
        if residual>.002:raise ValueError((key,i,'unexpected length or orientation change',residual))
        history=(history+[(q,g)])[-2:]
        result.append([key,i,f'{i/24:.5f}',round(kwargs['yaw'],3),round(kwargs['blink'],3),int(fixed),f'{err:.7f}',f'{residual:.7f}',f'{jump:.5f}'])
        if save:np.savez(folder/('frame%03d.npz'%i),**obj)
    if not np.array_equal(first,obj['strands']):raise ValueError('loop mismatch')
    with (folder/'motion.csv').open('w',newline='',encoding='utf8') as fp:
        writer=csv.writer(fp)
        writer.writerow(['id','frame','time_s','yaw_deg','blink','anchors_same','root_error_mm','relative_tip_max_mm','max_second_difference_mm'])
        writer.writerows(result)
    print(key,len(result),max(float(q[-1]) for q in result))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--actor',default='A')
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--far',action='store_true')
    ap.add_argument('--audit-only',action='store_true')
    a=ap.parse_args()
    sequence(a.gnm,a.out,a.actor,a.far,not a.audit_only)
