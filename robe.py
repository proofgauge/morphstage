"""GNM tunic entry point with separate cloth, belt and tails arrays."""
import sys, time, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth import switches,select,metadata
from wardrobe import ac,read as read_body,solve,style,put,check
from wear import N

def split(outfit):
    points,faces,uv=outfit['belt']
    band=13*N
    seam=12*N
    assert faces[:seam].max()<band<=faces[seam:].min()
    return dict(cloth=outfit['robe'],belt=(points[:,:band],faces[:seam],uv[:seam]),
                tails=(points[:,band:],faces[seam:]-band,uv[seam:]))

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('body','output'):p.add_argument(k,type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    p.add_argument('--loop',action='store_true')
    for k,val in [('width',None),('drop',None),('waist',None),('opening',.718),('weight',.32),
                  ('scale',1.),('wrist',0.),('cuff',1.),('belt-width',.04),('pull',3.4),
                  ('lead',.9),('floor',0.),('seat',None)]:
        p.add_argument('--'+k,type=float,default=val)
    p.add_argument('--knot',type=int,choices=(1,2,3),default=1)
    switches(p)
    args=p.parse_args(argv)
    if args.output.exists():raise FileExistsError(args.output)
    started=time.perf_counter()
    ac.GNM_DIR=args.gnm
    b=read_body(args.body)
    w=ac.Playback()
    s=args.scale
    if not np.isfinite(s) or s<=0:raise ValueError('scale must be positive')
    seat=args.floor if args.seat is None else args.seat
    d=style(Path(__file__).with_name('wardrobe.csv'),13)
    select(d,args,False)
    d.update(scale=s,width=.904*s if args.width is None else args.width,
             drop=.764*s if args.drop is None else args.drop,hem=.017*s,weight=args.weight,
             sleeve=args.opening/.718,cuff=args.cuff,wrist=args.wrist,
             pull=args.pull if args.waist is None else args.pull*1.1*s/args.waist,
             knot=args.knot,belt_width=args.belt_width)
    for k in ('width','drop','weight','sleeve','cuff','pull','belt_width'):
        if not np.isfinite(d[k]) or d[k]<=0:raise ValueError('Check '+k)
    if not 0<=args.wrist<=1 or seat<args.floor or not np.isfinite([seat,args.floor]).all():
        raise ValueError('Check wrist fraction or seat height')
    parts,_,_,errors=solve(w,b,d,args.floor,seat,args.loop,args.lead)
    if errors:raise ValueError(f'{errors[0][1]} at frame {errors[0][0]}')
    separated=split(parts)
    tab,errors=check(w,b,separated,s,args.floor,seat,args.loop)
    if errors:raise ValueError(f'{errors[0][1]} at frame {errors[0][0]}')
    skin=np.stack([tab[k+'_body_pairs'] for k in separated],1).astype(np.int32)
    secs=time.perf_counter()-started
    put(args.output,separated,skin_hits=skin,loop=args.loop,fps=24,cpu_wall_seconds=secs,**metadata(d),**tab)
    print(args.output.name,len(b),'frames',round(secs/len(b),4),'seconds/frame including lead and checks')

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
