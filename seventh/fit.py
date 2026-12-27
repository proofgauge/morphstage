"""Measure settled shoulder width and upper arm angles on exported reference takes."""
import argparse
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import actors
from .players import actor, pose, JOBS, HEIGHTS, FRAMES
from .run import write_csv


def local(m, points):
    return (points-m.p[1])@m.r[1]+[0,.097,0]


def span(m, points):
    x,y,_=local(m,points).T
    return np.ptp(x[(y>=.426)&(y<=.554)])*m.scale*1000


def clearance(m, mantle):
    # Surface-to-vertex distances bound nearest surface distances from above.
    # Sample the loaded strip across both shoulder crests, excluding the
    # neck opening and the fabric hanging off the arms.
    x,y,z=local(m,mantle).T
    patch=(abs(x)>.120)&(abs(x)<.211)&(y>.510)&(z>-.045)&(z<0)
    if min((patch&(s*x>0)).sum() for s in (-1,1)) < 24:
        raise ValueError('Empty shoulder patch')
    distances=cKDTree(m.body).query(mantle[patch])[0]
    return float(distances.max()*m.scale*1000)


def arm(m,j):
    dx,dy,dz=m.p[j+1]-m.p[j]
    return np.degrees(np.arctan2(np.hypot(dx,dz),-dy))


def read_mantle(root,label):
    with np.load(root/(label+'.npz'),allow_pickle=False) as z:
        v=z['mantle_vertices']
    if len(v)!=FRAMES or not np.isfinite(v).all():
        raise ValueError(label)
    return v


def standing(root,role,h):
    w=actor(role,h)
    a,index=('rise',79) if role=='bishop' else ('stand',0)
    m=pose(w,a,index)
    label=f'{role}-{a}-{h}'
    v=read_mantle(root,label)[index]/m.scale
    body,outer=span(m,m.body),span(m,v)
    right,left=arm(m,9),arm(m,33)
    return dict(clip=label,frame=index,body_mm=round(body,3),mantle_mm=round(outer,3),
                extra_mm=round(outer-body,3),right_deg=round(right,3),left_deg=round(left,3))


def gaps(root,h):
    w=actor('monk',h)
    for a in JOBS['monk']:
        label=f'monk-{a}-{h}'
        for suffix in (['','-lowered'] if a=='stand' else ['']):
            v=read_mantle(root,label+suffix)
            values=[clearance(pose(w,a,f),p/w.scale) for f,p in enumerate(v)]
            yield dict(clip=label+suffix,frames=len(v),worst_frame=int(np.argmax(values)),
                       gap_mm=round(max(values),3))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',type=Path,required=True)
    args=p.parse_args()
    actors.GNM_DIR=args.gnm
    rows=[standing(args.folder,r,h) for r in JOBS for h in HEIGHTS]
    write_csv(args.output/'fit.csv',rows)
    distances=[row for h in HEIGHTS for row in gaps(args.folder,h)]
    write_csv(args.output/'clearance.csv',distances)
    if any(not (60<=r['extra_mm']<=120 and 10<=r['left_deg']<=15 and
                10<=r['right_deg']<=15) for r in rows):
        raise ValueError('Shoulder fit or resting arm angle outside range')
    if any(r['gap_mm']>30 for r in distances):
        raise ValueError('Excess shoulder clearance')


if __name__=='__main__':
    main()
