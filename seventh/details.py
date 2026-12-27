"""Check props against actors and saved clothes. Measure the lap and strap motion."""
from pathlib import Path
import argparse
import numpy as np
import actors
from .players import JOBS, FRAMES, HEIGHTS, pose, actor
from .props import furniture
from .check import Surface
from .cut import pattern, N, BAND, SKIRT
from .run import write_csv


def measurements(root,r,a,h):
    label=f'{r}-{a}-{h}'
    w=actor(r,h)
    with np.load(root/(label+'.npz'),allow_pickle=False) as data:
        parts={k[:-9]:(data[k],Surface(data[k[:-9]+'_faces'])) for k in data.files
               if k.endswith('_vertices')}
    body=Surface(np.vstack((w.faces,w.a['parts']['cornea'].reshape(-1,3))))
    rows=[]
    keep=pattern()[1]
    knee=np.searchsorted(keep,N*(BAND+round(.544*SKIRT))+np.array([N-8,0,8]))
    props=[]
    for f in range(FRAMES):
        m=pose(w,a,f)
        geos=list(furniture(m))
        if not props:
            props=[Surface(q) for v,q,_ in geos]
        surfaces={'body':body.update(m.body*w.scale)}
        surfaces.update({name:tree.update(v[f]) for name,(v,tree) in parts.items()})
        hits=[]
        for i,((points,_,_),mesh) in enumerate(zip(geos,props)):
            mesh.update(points*w.scale)
            for key,tree in surfaces.items():
                count=mesh.hits(tree)[0]
                if count:
                    hits.append((i,key,count))
        if hits:
            print(label,f,hits,flush=True)
        lap=tilt=''
        if r=='monk' and a in ('lookup','write'):
            l,c,rhs=parts['robe'][0][f,knee,1]
            lap=round(float((.5*(l+rhs)-c)*1000),3)
        if r=='monk' and a=='walk':
            ends=parts['tail'][0][f].reshape(-1,7,3).mean(1)
            x,y,z=ends[-1]-ends[0]
            tilt=round(float(np.degrees(np.arctan2(x,-y))),3)
        rows.append(dict(clip=label,frame=f,prop_pairs=sum(v for i,k,v in hits),
                         lap_drop_mm=lap,strap_angle_deg=tilt))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('table',type=Path)
    p.add_argument('--gnm',type=Path,default=actors.GNM_DIR)
    args=p.parse_args()
    actors.GNM_DIR=args.gnm
    rows=[]
    for r,actions in JOBS.items():
        for a in actions:
            if a in ('stand','walk') and not (r=='monk' and a=='walk'):
                continue
            for h in HEIGHTS:
                rows.extend(measurements(args.folder,r,a,h))
                print(r,a,h,flush=True)
    write_csv(args.table,rows)
    if any(x['prop_pairs'] for x in rows):
        raise SystemExit('Prop contact detected')


if __name__=='__main__':
    main()
