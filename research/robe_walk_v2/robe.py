"""Fit the continuous tunic, sash and tails to Y-up GNM 4.0 body samples."""
import argparse
import sys
from pathlib import Path
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from weave import Dimensions, cloth_pass, pattern, Porter, FPS, actors
from garb import finish, sash, tail_pass, tunic_uv, surface


def check_motion(name,v,loop,scale):
    if not np.isfinite(v).all():
        t=np.where(~np.isfinite(v))[0][0]
        raise ValueError(f'{name} nonfinite point at frame {t}')
    if len(v)<3:
        return 0.
    peak=0.
    violations=[]
    for f in range(0 if loop else 1,len(v) if loop else len(v)-1):
        prev=v[f]-v[f-1]
        step=v[(f+1)%len(v)]-v[f]
        bend=.5*np.linalg.norm(step-prev,axis=-1)
        excess=.5*(np.linalg.norm(step,axis=-1)+np.linalg.norm(prev,axis=-1)-np.linalg.norm(prev+step,axis=-1))
        peak=max(peak,float(excess.max()))
        if excess.max()>.030*scale or bend.max()>.065*scale:
            violations.append((float(np.max(2*excess+bend)),f,float(excess.max()),float(bend.max())))
    if violations:
        # A corrupt point also affects the midpoint residual of its two
        # neighbours. Report the actual reversal, not the preceding pose.
        _,f,extra,offset=max(violations)
        raise ValueError(f'{name} one-frame jump at frame {f}, reversal {extra*1000:.2f} mm, residual {offset*1000:.2f} mm')
    return peak


def validate(body,w,parts,loop,scale):
    for key,(points,faces,uv) in parts.items():
        if points.shape[0]!=len(body) or faces.max()>=points.shape[1] or faces.min()<0:
            raise ValueError(f'Invalid {key} vertex layout')
        if not np.isfinite(uv).all() or uv.min()<0 or uv.max()>1 or uv.shape!=(*faces.shape,2):
            raise ValueError(f'Invalid {key} corner UVs')
        print(key,'peak reversal (mm)',round(check_motion(key,points,loop,scale)*1000,3),flush=True)
    results=[]
    for f,b in enumerate(body):
        tree=surface(b,w.faces)
        row=[]
        for name,(v,faces,uv) in parts.items():
            mesh=surface(v[f],faces)
            pairs=tree.overlap(mesh)
            if pairs:
                raise ValueError(f'Body crosses {name} at frame {f}, {len(pairs)} triangle pairs')
            row.append(len(pairs))
        results.append(row)
    return np.array(results,np.int32)


def collect(body,w,dim,loop,result):
    raw,p,r,origin,turn=result
    cloth=finish(body,raw,p,r,origin,turn,w,dim,loop)
    _,_,faces=pattern(dim)
    local,q,uv=sash(dim)
    belt=(np.array([local@a.T+x for x,a in zip(p,r)]),q,uv)
    tails=tail_pass(cloth,p,r,origin,turn,faces,belt,dim,loop)
    parts=dict(cloth=(cloth,faces,tunic_uv()),belt=belt,tails=tails)
    return {k:((v*dim.scale).astype(np.float32),q.astype(np.int32),uv.astype(np.float32)) for k,(v,q,uv) in parts.items()}


def save(dest,parts,counts,loop,secs):
    data={'fps':FPS,'loop':loop,'skin_hits':counts,'cpu_wall_seconds':secs}
    for name,(v,q,uv) in parts.items():
        data[name+'_vertices']=v
        data[name+'_faces']=q
        data[name+'_uv']=uv
    with dest.open('xb') as stream:
        np.savez_compressed(stream,**data)
    print(f'{dest.name}  {len(counts)} frames, {secs:.3f}s, {secs/len(counts):.3f}s/frame including lead-in and checks',flush=True)


def read_body(path):
    with np.load(path,allow_pickle=False) as data:
        keys=[key for key in ('body','vertices','points','arr_0') if key in data]
        if not keys:
            raise ValueError('Need a body array in GNM 4.0 point order')
        body=data[keys[0]]
        if body.ndim!=3 or body.shape[1:]!=(37105,3) or not len(body) or body.dtype.kind!='f':
            raise ValueError('Expected floating [frames,37105,3] positions, metres')
        if 'fps' in data and float(data['fps'])!=FPS:
            raise ValueError('Expected 24 fps')
    return body


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('body',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    parser.add_argument('--loop',action='store_true',help='repeat a complete in-place cycle without duplicate end frame')
    for k,default,help_text in [('width',.904,'flat width of a panel'),('drop',.764,'length below belt'),
                               ('waist',1.100,'circumference inside sash'),('scale',1.,'body scale from 1.70 m'),
                               ('opening',.718,'nominal arm opening circumference'),('weight',.32,'cloth mass setting')]:
        parser.add_argument('--'+k,type=float,default=default,help=help_text)
    args=parser.parse_args(argv)
    if args.output.exists():
        raise FileExistsError(args.output)
    started=time.perf_counter()
    actors.GNM_DIR=args.gnm
    body=read_body(args.body)
    w=Porter()
    dim=Dimensions(args.width,args.drop,args.waist,args.scale,args.opening,args.weight)
    check_motion('Body',body,args.loop,dim.scale)
    result=cloth_pass(body,w,dim,args.loop)
    parts=collect(body,w,dim,args.loop,result)
    counts=validate(body,w,parts,args.loop,dim.scale)
    save(args.output,parts,counts,args.loop,time.perf_counter()-started)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
