"""Same orthographic scale in all five panels. Score physical lag and support."""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from .motions import actor,pose,HEIGHTS
from .wrap import garments
from .show import frame_scene,strip,draw
from .run import save

def lineup(folder):
    images=[]
    for role in HEIGHTS:
        m=pose(actor(role),'stand',0)
        v,*rest=frame_scene(m)
        scene=(v*m.scale,*rest)
        images.append(draw(scene,20,(0,.938,0),2.04,452,888,.07))
    strip(images).save(folder/'scale.jpg',quality=94,subsampling=0)


def follow(folder):
    w=actor('woman')
    rows=[]
    for i in range(72):
        m=pose(w,'walk',i)
        parts=garments(m)
        veil=parts['hood'][0].reshape(89,113,3)
        tail=parts['tail'][0].reshape(36,7,3)
        factor=m.scale*1000
        a=pose(w,'adjust',i)
        edge=garments(a)['hood'][0]
        gap=np.linalg.norm(edge[[-113,-1]]-a.body[[18853,9268]],axis=1)*factor
        if gap.max()>4:raise ValueError('hand contact lost')
        noble=pose(actor('noble'),'stand',i)
        wrap=garments(noble)
        left=wrap['robe'][0][-1600:]
        tip=wrap['mantle'][0].reshape(81,209,3)[:28,-32:]
        distance=cKDTree(left).query(tip)[0].min()*noble.scale*1000
        if distance>18:raise ValueError('left support lost')
        rows.append(dict(frame=i,body_x_mm=m.p[0,0]*factor,
                         veil_back_x_mm=(veil[-1,56,0]-m.p[0,0])*factor,
                         tail_start_mm=(tail[0,3,0]-m.p[0,0])*factor,
                         tail_end_mm=(tail[-1,3,0]-m.p[0,0])*factor,
                         corner_minus_x_mm=gap[0],corner_plus_x_mm=gap[1],arm_mm=distance))
    save(folder/'support.csv',[{k:round(float(v),4) if k!='frame' else v for k,v in r.items()}
                                 for r in rows])

if __name__=='__main__':
    folder=Path(sys.argv[1])
    lineup(folder)
    follow(folder)
