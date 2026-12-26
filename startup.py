"""Articulated arm lead-in for GNM point caches, in seconds at 24 Hz."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from actors import unit,soft
from wear import Form

def arc(a,b,t):
    v=np.cross(unit(a),unit(b))
    sn=np.linalg.norm(v)
    cs=float(np.clip(unit(a)@unit(b),-1.,1.))
    if sn<1.e-9 and cs>0:return np.eye(3)
    if sn<1.e-9:v=np.cross(a,np.eye(3)[np.argmin(abs(a))])
    i,j,k=unit(v)
    skew=np.array([[0.,-k,j],[k,0.,-i],[-j,i,0.]])
    theta=np.arctan2(sn,cs)*t
    return np.eye(3)+np.sin(theta)*skew+(1.-np.cos(theta))*(skew@skew)

def lead_in(w,body,scale,seconds=.9):
    # Solve bone motion backward from the first supplied frame. Rotations
    # are hierarchical so the child pivot follows the parent's arc.
    count=int(round(24*seconds))
    if count<1:return body
    first=body[0].astype(float)/scale
    f=Form(w,first)
    ids=w.a['skin_index']
    weights=w.a['skin_weight']
    lead=[]
    for frame in range(count):
        t=soft(0.,1.,(count-frame)/count)
        current=f.v.copy()
        for j,side in enumerate((-1,1)):
            arm=(9,33)[j]
            (sh,j0),(j1,wr)=f.sleeves[j]
            el=.5*(j0+j1)
            down=np.array([side*.47,-1.,-.065])
            target=np.array([side*.15,-1.,.21])
            a=arc(el-sh,down,t)
            b=arc(wr-el,arc(el-sh,down,1.).T@target,t)
            upper=(f.v-sh)@a.T+sh
            lower=(f.v-el)@(a@b).T+(a@(el-sh)+sh)
            wu=(weights*(ids==arm)).sum(1)[:,None]
            wl=(weights*((ids>arm)&(ids<arm+23))).sum(1)[:,None]
            current+=wu*(upper-f.v)+wl*(lower-f.v)
        lead.append((current@f.r.T+f.c)*scale)
    return np.concatenate([np.array(lead,dtype=body.dtype),body])
