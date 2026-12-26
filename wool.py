"""Outer cloth over either separated v2-style garments or wardrobe.py archives."""
import sys, time, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth import switches,select,metadata
from wardrobe import ac,read,style,audit
from outer import IDS,ROWS,COLS

def layers(path,n):
    with np.load(path,allow_pickle=False) as z:
        if int(z['fps'])!=24:raise ValueError('Expected 24 fps')
        def part(k):return tuple(z[k+'_'+suffix] for suffix in ('vertices','faces','uv'))
        robe=part('robe' if 'robe_vertices' in z else 'cloth')
        v,q,t=part('belt')
        if 'tails_vertices' in z:
            x,y,u=part('tails')
            v,q,t=np.concatenate([v,x],1),np.vstack([q,y+v.shape[1]]),np.vstack([t,u])
        if len(v)!=n or len(robe[0])!=n:raise ValueError('Garment length')
        return dict(robe=robe,belt=(v,q,t)),bool(z['loop'])

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('body','garment','output'):p.add_argument(k,type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    p.add_argument('--head',type=Path,help='Optional local visible head with vertices and triangle faces')
    p.add_argument('--style',choices=('wrap','veil'),default='wrap')
    for k,v in [('scale',1.),('width',None),('drop',None),('offset',0.),('pin',.36),('wind',0.),('floor',0.),('seat',None)]:
        p.add_argument('--'+k,type=float,default=v)
    switches(p)
    args=p.parse_args(argv)
    if args.output.exists():raise FileExistsError(args.output)
    start=time.perf_counter()
    ac.GNM_DIR=args.gnm
    w=ac.Playback()
    b=read(args.body)
    layers0,loop=layers(args.garment,len(b))
    d=style(Path(__file__).with_name('wardrobe.csv'),12 if args.style=='veil' else 11)
    select(d,args,True)
    size=[d['outer_'+k]*args.scale if getattr(args,k) is None else getattr(args,k) for k in ('width','drop')]
    seat=args.floor if args.seat is None else args.seat
    if not np.isfinite([*size,args.floor,seat,args.scale,args.pin,args.offset,args.wind]).all() or min(*size,args.scale)<=0 or seat<args.floor:
        raise ValueError('Invalid measurements')
    d.update(scale=args.scale,outer_width=size[0],outer_drop=size[1],offset=args.offset,pin=args.pin,wind=args.wind)
    from sheet import wrap
    fitted,stats=wrap(w,b,layers0,layers0,d,args.floor,seat,loop)
    name='veil' if args.style=='veil' else 'mantle'
    layer=fitted[name]
    tab,errors=audit(w,b,{**layers0,name:layer},d,args.floor,seat,loop,stats)
    if args.head:
        from wear import surf
        with np.load(args.head,allow_pickle=False) as mesh:
            hv=mesh['head_v'] if 'head_v' in mesh else mesh['vertices']
            hf=mesh['head_f'] if 'head_f' in mesh else mesh['faces']
        if hv.ndim==2:hv=hv[None]
        if len(hv)!=len(b) or hv.shape[-1]!=3 or not np.isfinite(hv).all() or hf.min()<0 or hf.max()>=hv.shape[1]:
            raise ValueError('Check head mesh length or topology')
        tab[name+'_head_pairs']=np.zeros(len(b),int)
        for i,h in enumerate(hv):
            n=len(surf(h,hf).overlap(surf(layer[0][i],layer[1])))
            if n:errors.append((i,name+' visible head '+str(n)))
            tab[name+'_head_pairs'][i]=n
        errors.sort()
    if errors:raise ValueError(f'{errors[0][1]} at frame {errors[0][0]}')
    cols=['robe_body','belt_body','belt_robe']+[name+'_'+s for s in ('body','robe','belt',name)]
    hits=np.stack([tab[k+'_pairs'] for k in cols],1).astype(np.int32)
    v,q,t=layer
    edges=np.stack([IDS[0],IDS[-1],*[np.pad(IDS[:,j],(0,COLS-ROWS),constant_values=-1) for j in (0,-1)]])
    secs=time.perf_counter()-start
    with args.output.open('xb') as f:
        np.savez_compressed(f,vertices=v,faces=q.astype(np.int32),uv=t.astype(np.float32),selvedges=edges,
                            size=size,overlap=hits,fps=24,loop=loop,cpu_wall_seconds=secs,**{**tab,**stats,**metadata(d)})
    print(args.output.name,len(b),'frames',round(secs/len(b),4),'seconds/frame')

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
