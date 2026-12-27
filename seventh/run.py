"""Fit and validate complete shots. Run as python -m seventh.run from the project root."""
from pathlib import Path
import argparse
import csv
import concurrent.futures as futures
import time
import numpy as np
from scipy.ndimage import gaussian_filter1d
import actors
from wear import put
from wardrobe import temporal
from .art import attributes, rgb, swatch
from .players import actor, pose, JOBS, FRAMES, HEIGHTS
from .vestments import garments
from .check import Audit, seat


def simulations(role, action, height, lowered=False):
    w=actor(role,height)
    playback=[]
    traces={}
    for f in range(FRAMES):
        m=pose(w,action,f)
        playback.append(m)
        pieces=garments(m,False if lowered else None)
        if f and pieces.keys()!=traces.keys():
            raise ValueError(f'inconsistent layers at frame {f}')
        for name,(v,faces,uv) in pieces.items():
            if f==0:
                if uv.shape!=(*faces.shape,2) or not np.isfinite(uv).all() or uv.min()<0 or uv.max()>1:
                    raise ValueError(f'{name} bad UV')
                traces[name]=(np.empty((FRAMES,*v.shape),np.float32),faces,uv)
            points,q,t=traces[name]
            if not np.array_equal(q,faces) or not np.array_equal(t,uv):
                raise ValueError(f'{name} changed topology at frame {f}')
            points[f]=v*w.scale
    # Symmetric damping in material coordinates, with linear continuation
    # at the ends. Do not smooth or edit the actor or the rigid shoes.
    for name,(points,_,_) in traces.items():
        if name=='shoes' or action not in ('walk','rise'):
            continue
        sigma=1.28 if action=='rise' else .94
        padded=np.pad(points,((4,4),(0,0),(0,0)),mode='reflect',reflect_type='odd')
        points[:]=gaussian_filter1d(padded,sigma,axis=0,truncate=3.)[4:-4]
    return playback,traces


def inspect(playback,traces):
    m=playback[0]
    checker=Audit()
    errors=[]
    body=np.array([frame.body*m.scale for frame in playback],np.float32)
    body_faces=np.vstack((m.w.faces,m.w.a['parts']['cornea'].reshape(-1,3)))
    layers={'body':(body,body_faces,None)}
    if m.action in ('write','lookup','sit','rise'):
        v,q,t=seat(m.chair)
        layers['seat']=(np.broadcast_to(v*m.scale,(len(body),*v.shape)),q,t)
    layers.update(traces)
    tab={}
    for name,(v,q,t) in layers.items():
        reversal,midpoint=temporal(v,False).T*1000
        tab[name+'_reversal_mm']=reversal
        tab[name+'_midpoint_mm']=midpoint
        for key,values,limit in [('reversal',reversal,10.),('midpoint',midpoint,25.)]:
            for idx in np.flatnonzero(values>limit*m.scale):
                errors.append((int(idx),name+' '+key,round(float(values[idx]),4)))
    for f in range(len(body)):
        row=checker.frame({key:(v[f],q,t) for key,(v,q,t) in layers.items()})
        for key,value in row.items():
            if key not in tab:
                tab[key]=np.zeros(len(body),np.int32 if key.endswith('_pairs') else np.float64)
            tab[key][f]=value
            if value<0 or (key.endswith('_pairs') and value!=0):
                errors.append((f,key,value))
    return tab,sorted(errors)


def write_csv(path,rows):
    with path.open('x',encoding='utf-8',newline='') as stream:
        out=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def fit(job):
    root,gnm,role,action,h,lowered,save_body=job
    started=time.monotonic()
    actors.GNM_DIR=gnm
    label=f'{role}-{action}-{h}'+('-lowered' if lowered else '')
    npz=root/(label+'.npz')
    if npz.exists():
        raise FileExistsError(npz)
    playback,traces=simulations(role,action,h,lowered)
    tab,errors=inspect(playback,traces)
    rows=[dict(frame=i,**{k:round(float(v[i]),5) if v.dtype.kind=='f' else int(v[i]) for k,v in tab.items()})
          for i in range(FRAMES)]
    if errors:
        print(label,'FAILED',len(errors),errors[:15],flush=True)
        write_csv(root/(label+'.rejected.csv'),rows)
        return False
    meta=dict(fps=24,loop=False,height_m=h/100.,role=role,motion=action,units='m',up='+Y',front='+Z')
    for key,(v,q,t) in traces.items():
        dye,attr,mat=attributes(role,key,(v[0],q,t))
        meta[key+'_rgb']=rgb(swatch(role,key)).astype('f')
        meta[key+'_vertex_rgb']=dye
        meta[key+'_material']=mat
        meta[key+'_yarn']=attr
    put(npz,traces,**meta,**tab)
    # Verify the saved array payload, including all contacts and topology.
    with np.load(npz,allow_pickle=False) as data:
        for key,triplet in traces.items():
            for suffix,value in zip(('vertices','faces','uv'),triplet):
                if not np.array_equal(value,data[key+'_'+suffix]):
                    raise ValueError(f'{key} {suffix} did not round-trip')
        for key,value in tab.items():
            if not np.array_equal(data[key],value):
                raise ValueError(key)
    if save_body:
        path=root/(label+'-body.npz')
        with path.open('xb') as out:
            np.savez(out,body=np.stack([m.body*m.scale for m in playback]),fps=24)
    write_csv(root/(label+'.csv'),rows)
    print(label,'ok',round(time.monotonic()-started,1),'s',flush=True)
    return True


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',type=Path,default=actors.GNM_DIR)
    p.add_argument('--role',choices=JOBS)
    p.add_argument('--action')
    p.add_argument('--height',type=int,choices=HEIGHTS)
    p.add_argument('--lowered',action='store_true',help='Additional unhooded standing shot of the monk')
    p.add_argument('--write-body',action='store_true',help='Save matching private body arrays locally')
    p.add_argument('--jobs',type=int,default=1)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    jobs=[(args.output,args.gnm,r,a,h,args.lowered,args.write_body)
          for r,actions in JOBS.items() for a in actions for h in HEIGHTS
          if (not args.role or args.role==r) and (not args.action or args.action==a)
          and (not args.height or args.height==h) and (not args.lowered or (r,a)==('monk','stand'))]
    if not jobs:
        p.error('No such shot')
    with futures.ProcessPoolExecutor(args.jobs) as pool:
        results=list(pool.map(fit,jobs))
    if not all(results):
        raise SystemExit('Export blocked for failed shots. See *.rejected.csv.')


if __name__=='__main__':
    main()
