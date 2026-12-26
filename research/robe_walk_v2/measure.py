"""Geometry measurements in metres. Report all phases including the loop seam."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from loom import at, pattern, edges, HEM, HALF, SLIT, SIDES, PERIOD
from walk import STEP


def length(path):
    return np.linalg.norm(np.diff(path,axis=1),axis=-1).sum(axis=1)


def samples(w,cloth):
    sheet,_,_=pattern()
    body=[]
    joint=[]
    for f in range(PERIOD):
        p,r=at(w,f)
        body.append(w.skin(p,r))
        joint.append(p)
    body=np.array(body,dtype=float)
    joint=np.array(joint)
    values={}
    for side,leg,arm in SIDES:
        name='R' if side<0 else 'L'
        foot=body[:,np.isin(w.labels,(leg+2,leg+3))]
        height=foot[:,:,1].min(axis=1)
        phase=(np.arange(PERIOD)+(PERIOD//2 if side>0 else 0))%PERIOD
        moving=phase>=16
        drift=np.zeros(PERIOD)
        for i in np.where(~moving)[0]:
            # During roll the support vertex changes. Follow the actual
            # lowest vertex from this frame into the next, in world space.
            idx=int(foot[i,:,1].argmin())
            delta=(foot[(i+1)%PERIOD,idx]-foot[i,idx])[[0,2]]
            delta[1]+=2*STEP/PERIOD
            drift[i]=np.linalg.norm(delta)
        values[name+'_phase']=phase
        values[name+'_sole']=height
        values[name+'_slip']=drift
        values[name+'_knee']=joint[:,leg+1,2]
        ids=sheet[0,-1,:HALF+1] if side<0 else sheet[0,-1,HALF:]
        values[name+'_hem']=cloth[:,ids,2].max(axis=1)
        seam=sheet[0,0,:HALF-SLIT+1] if side<0 else sheet[0,0,HALF+SLIT:]
        values[name+'_seam']=length(cloth[:,seam])
        loop=list(edges(sheet))[1 if side<0 else 2]
        values[name+'_opening']=length(cloth[:,np.r_[loop,loop[0]]])
    for name,v in [('body',body),('robe',cloth)]:
        delta=np.roll(v,-1,axis=0)-v
        deviation=(delta-np.roll(delta,1,axis=0))/2
        values[name+'_step']=np.linalg.norm(delta,axis=-1).max(axis=1)
        values[name+'_offset']=np.linalg.norm(deviation,axis=-1).max(axis=1)
        # Isolated out-and-back: extra distance relative to a direct path.
        prev=np.roll(delta,1,axis=0)
        extra=np.linalg.norm(delta,axis=-1)+np.linalg.norm(prev,axis=-1)-np.linalg.norm(prev+delta,axis=-1)
        values[name+'_return']=extra.max(axis=1)*.5
    return values


def report(values):
    for key,column in values.items():
        if key.endswith('phase'):
            continue
        if key.endswith('sole'):
            column=column[values[key[0]+'_phase']<=16]
        print(key,'min / max mm',np.round(np.array([column.min(),column.max()])*1000,3),
              'peak index',np.argmax(column))
    for side in 'RL':
        print(side,'peak knee -> hem',*[np.argmax(values[side+k]) for k in ('_knee','_hem')])
