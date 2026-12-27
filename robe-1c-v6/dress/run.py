"""Generate only from verified body data. No body mesh is included with the results."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import numpy as np
from .motions import actor,pose,CLIPS,HEIGHTS,FRAMES
from .wrap import garments
from .check import Audit,seat,triangles
from .art import attributes
from wardrobe import temporal
from wear import put


def frame_parts(m):
    parts=garments(m)
    if set(parts)!=({'robe','belt','tail'}|({'mantle'} if m.role=='noble' else
                                          {'hood'} if m.role=='woman' else set())):
        raise ValueError('wrong garment layers')
    body_faces=np.vstack((m.w.faces,m.w.a['parts']['cornea'].reshape(-1,3)))
    all_parts=dict(body=(m.body,body_faces,None))
    if m.action in ('sit','rise'):
        all_parts.update(seat=seat(m.chair))
    return {k:((v*m.scale).astype('f'),q,t) for k,(v,q,t) in {**all_parts,**parts}.items()}


def audit_motion(points,scale):
    if not np.isfinite(points).all():
        raise ValueError('nonfinite motion')
    reversal,mid=temporal(points,False).T*1000
    bad=np.flatnonzero((reversal>10*scale)|(mid>25*scale))
    if len(bad):
        raise ValueError(f'temporal discontinuity at {bad.tolist()}')
    return reversal,mid


def chatter(points):
    """Adjacent returns on the same vertex, after rejecting submillimetre noise."""
    result=np.zeros(len(points),dtype=int)
    prev=np.zeros(points.shape[1],bool)
    for j in range(1,len(points)-1):
        a=points[j]-points[j-1]
        b=points[j+1]-points[j]
        mag=lambda v:np.sqrt(np.sum(v*v,axis=1))
        length_a,length_b=mag(a),mag(b)
        flip=((a*b).sum(axis=1)<-.8*length_a*length_b)&(np.minimum(length_a,length_b)>.0003)
        result[j]=np.count_nonzero(flip&prev)
        prev=flip
    return result


def verify(frame,checker):
    stats=checker.frame(frame)
    bad={name:val for name,val in stats.items() if val<0 or
         (name.endswith('_pairs') and val!=0)}
    if bad:
        raise ValueError(bad)
    return stats


def save(path,rows):
    with path.open('x',encoding='utf-8',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),
                              lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def simulate(job):
    path,action,save_mesh=job
    still=action in HEIGHTS
    role=action if still else CLIPS[action]
    w=actor(role)
    count=1 if still else FRAMES
    checker=Audit()
    traces={}
    rows=[]
    metadata=dict(fps=24,role=role,height_cm=HEIGHTS[role],scale=w.scale)
    for i in range(count):
        m=pose(w,'stand' if still else action,i)
        pieces=frame_parts(m)
        for name,(v,q,t) in pieces.items():
            if i==0:
                if t is not None:
                    if t.shape!=(*q.shape,2) or not np.isfinite(t).all() or t.min()<0 or t.max()>1:
                        raise ValueError(f'bad UV {action}/{name}')
                    dye,attr,mat=attributes(role,name,(v,q,t))
                    metadata[name+'_rgb']=dye
                    metadata[name+'_material']=mat
                traces[name]=(np.empty((count,*v.shape),'f'),q,t)
            points,faces,uv=traces[name]
            if not np.array_equal(q,faces) or not np.array_equal(t,uv):
                raise ValueError(f'topology change {action}/{name}/{i}')
            points[i]=v
        try:
            stats=verify(pieces,checker)
        except ValueError as err:
            raise ValueError(f'{action} {i}: {err}') from err
        rows.append(dict(action=action,role=role,frame=i,**stats))
    for name,(points,q,t) in traces.items():
        try:
            rev,mid=audit_motion(points,w.scale)
        except ValueError as err:
            raise ValueError(f'{action} {name}: {err}') from err
        repeat=chatter(points)
        if repeat.any():
            raise ValueError(f'{action}/{name} chatter at {np.flatnonzero(repeat).tolist()}')
        for j,row in enumerate(rows):
            row[name+'_repeated_returns']=repeat[j]
            row[name+'_reversal_mm']=round(rev[j],5)
            row[name+'_midpoint_mm']=round(mid[j],5)
    cloth={key:v for key,v in traces.items() if key not in ('body','seat')}
    if save_mesh:
        put(path/(action+'.npz'),cloth,**metadata)
    result=dict(action=action,role=role,frames=count,
                faces=sum(len(triangles(part[1])) for part in cloth.values()),
                min_hem_mm=min(r['robe_floor_mm'] for r in rows),
                pairs=sum(v for r in rows for k,v in r.items() if k.endswith('_pairs')),
                jumps=0,repeated_returns=sum(v for r in rows for k,v in r.items()
                                             if k.endswith('_repeated_returns')),
                max_reversal_mm=max(v for r in rows for k,v in r.items() if k.endswith('_reversal_mm')),
                max_midpoint_mm=max(v for r in rows for k,v in r.items() if k.endswith('_midpoint_mm')),
                scale=round(w.scale,6))
    print(*result.values(),flush=True)
    return result,rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('clips',nargs='*')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--mesh',action='store_true',help='save graded garments in metres')
    args=p.parse_args()
    todo=args.clips or list(CLIPS)+list(HEIGHTS)
    if not set(todo)<=set(CLIPS)|set(HEIGHTS):p.error('unknown action')
    args.out.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(args.jobs) as pool:
        measures=list(pool.map(simulate,[(args.out,a,args.mesh) for a in todo]))
    save(args.out/'results.csv',[m for m,r in measures])
    save(args.out/'frames.csv',[frame for _,rows in measures for frame in rows])

if __name__=='__main__':
    main()
