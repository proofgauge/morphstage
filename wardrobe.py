"""Headless clothing and strict per-frame QA for GNM Body 4.0."""
import argparse,csv,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors as ac
from wear import build,surf,put
from cloth import fabric,metadata

def style(sheet,k):
    with Path(sheet).open('r',encoding='utf-8-sig',newline='') as f:
        a=next(i for i in csv.DictReader(f) if int(i['id'])==int(k))
    for key,value in a.items():
        if key.endswith('_rgb'):
            a[key]=np.array([int(value[j:j+2],16)/255 for j in (0,2,4)])**2.2
        else:
            a[key]=float(value)
            if not np.isfinite(a[key]):raise ValueError(key)
    for key in ('width','drop','weight','scale','belt','pull','sleeve','outer_width','outer_drop'):
        if a[key]<=0.:raise ValueError(key)
    if not 0.<=a.get('wrist',0.)<=1. or a.get('cuff',1.)<=0:raise ValueError('wrist/cuff')
    if a.get('belt_width',0.)<0 or a.get('knot',0) not in (0,1,2,3):raise ValueError('belt_width/knot')
    if a['outer'] not in (0.,1.,2.):raise ValueError('unknown outer layer')
    fabric(a);fabric(a,True)
    return a

def read(source):
    with np.load(source,allow_pickle=False) as z:
        key=next(k for k in ['body','points','vertices','arr_0'] if k in z.files)
        b=z[key]
        if 'fps' in z and float(z['fps'])!=24:raise ValueError('Expected 24 fps')
    if b.ndim!=3 or not len(b) or b.shape[1:]!=(37105,3) or b.dtype.kind!='f':
        raise ValueError('Expected floating [frames,37105,3] positions in metres')
    bad=np.where(~np.isfinite(b).all(axis=(1,2)))[0]
    if len(bad):raise ValueError(f'nonfinite body at frame {bad[0]}')
    return b

def slab(floor,height):
    corners=[(-.245,-.69),(.245,-.69),(.245,-.300),(-.245,-.300)]
    return surf(np.array([[x,y,z] for y in (floor,height) for x,z in corners]),
                np.array([(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]))

def temporal(v,loop):
    out=np.zeros((len(v),2))
    if len(v)>2:
        for i in range(0 if loop else 1,len(v) if loop else len(v)-1):
            a=v[i]-v[i-1]
            b=v[(i+1)%len(v)]-v[i]
            length=lambda z:np.sqrt((z*z).sum(1))
            out[i]=[.5*np.max(length(a)+length(b)-length(a+b)),.5*length(b-a).max()]
    return out

def check(w,b,parts,scale,floor,seat,loop):
    layers={'body':(b,w.faces,None),**parts}
    table={}
    bench=slab(floor,seat) if seat>floor else None
    hits=[]
    for name,(v,q,t) in layers.items():
        if len(v)!=len(b) or q.min()<0 or q.max()>=v.shape[1]:raise ValueError('Bad topology '+name)
        if t is not None and (t.shape!=(*q.shape,2) or t.min()<0 or t.max()>1 or not np.isfinite(t).all()):
            raise ValueError('Bad UV layout '+name)
        if not np.isfinite(v).all():raise ValueError(f'{name} nonfinite at frame {np.where(~np.isfinite(v))[0][0]}')
        jump,bend=temporal(v,loop).T
        table[name+'_reversal_mm']=1000*jump
        table[name+'_midpoint_mm']=1000*bend
        table[name+'_floor_m']=v[:,:,1].min(1)-floor
        for i in np.where((jump>.030*scale)|(bend>.065*scale))[0]:
            hits.append((int(i),name+' one-frame jump'))
        for i in np.where(table[name+'_floor_m']<0)[0]:
            hits.append((int(i),name+' floor'))
    for i in range(len(b)):
        trees={}
        for name,(v,q,_) in layers.items():
            surface=surf(v[i],q)
            pairs=list(trees.items())
            if name!='body':pairs.append((name,surface))
            if bench is not None:pairs.append(('seat',bench))
            for other,mesh in pairs:
                count=len(surface.overlap(mesh))
                if name==other:count=(count+1)//2
                key=name+'_'+other+'_pairs'
                if key not in table:table[key]=np.zeros(len(b),int)
                table[key][i]=count
                if count:hits.append((i,key+' '+str(count)))
            trees[name]=surface
    return table,sorted(hits)

def clothes(w,b,d,floor,seat,loop):
    scale=d['scale']
    local=b if floor==0. and scale==1. else (b-np.array([0.,floor,0.]))/scale
    dims={**d,'width':d['width']/scale,'drop':d['drop']/scale,'hem':d['hem']/scale}
    if dims.get('belt_width',0.)>0:dims['belt_width']/=scale
    else:dims.pop('belt_width',None)
    inner=build(w,local,dims,0.,(seat-floor)/scale if seat>floor else 0.)
    from contact import fit
    fit(w,local,inner,(seat-floor)/scale if seat>floor else 0.)
    parts={k:((v*scale+np.array([0.,floor,0.])).astype(np.float32),q,t) for k,(v,q,t) in inner.items()}
    from loom import Fabric
    guides=parts
    parts=Fabric(parts,d).integrate(w,b,parts,floor,seat,loop)
    stats={}
    if d['outer']:
        from sheet import wrap
        parts,stats=wrap(w,b,guides,parts,d,floor,seat,loop)
    return parts,stats

def audit(w,b,parts,d,floor,seat,loop,stats):
    tab,errors=check(w,b,parts,d['scale'],floor,seat,loop)
    if stats:
        for j,label in enumerate(('width','drop')):
            col=stats['flat_error_percent'][:,j]
            tab[label+'_error_percent']=col
            for i in np.where((abs(col)>=5.)|~np.isfinite(col))[0]:
                errors.append((int(i),label+' outside 5 percent'))
        tab['width_ratio']=stats['width_ratio']
        if d['outer']==1:
            for i in np.where((stats['width_ratio']>=1.35)|~np.isfinite(stats['width_ratio']))[0]:
                errors.append((int(i),'mantle frontal width'))
    return tab,sorted(errors)

def solve(w,b,d,floor=0.,seat=0.,loop=False,lead=0.):
    if lead<0. or not np.isfinite(lead):raise ValueError('lead seconds')
    if lead:
        from startup import lead_in
        warm=lead_in(w,b[:1],d['scale'],lead)
        outfit,meas=clothes(w,warm,d,floor,seat,False)
        _,bad=audit(w,warm,outfit,d,floor,seat,False,meas)
        if bad:
            i,key=bad[0]
            raise ValueError(f'{key} at lead frame {i-len(warm)+1}')
    parts,stats=clothes(w,b,d,floor,seat,loop)
    tab,errors=audit(w,b,parts,d,floor,seat,loop,stats)
    return parts,stats,tab,errors

def run(args):
    ac.GNM_DIR=args.gnm
    start=time.perf_counter()
    if args.seat is None:args.seat=args.floor
    if not np.isfinite([args.floor,args.seat]).all() or args.seat<args.floor:raise ValueError('Check floor and seat height')
    d=style(args.sheet,args.look)
    b=read(args.body)
    w=ac.Playback()
    if args.output.exists():raise FileExistsError(args.output)
    parts,stats,tab,errors=solve(w,b,d,args.floor,args.seat,args.loop,args.lead)
    if args.report:
        with args.report.open('x',encoding='ascii',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['frame',*tab])
            for i,row in enumerate(zip(*tab.values())):
                writer.writerow([i,*[round(float(x),7) for x in row]])
    if errors:
        i,key=errors[0]
        raise ValueError(f'{key} at frame {i} ({len(errors)} failed checks)')
    elapsed=time.perf_counter()-start
    colors={k+'_rgb':d['outer_rgb' if k in ('mantle','veil') else k+'_rgb'] for k in parts}
    put(args.output,parts,**{**stats,**colors,**tab,**metadata(d)},fps=24,loop=args.loop,cpu_wall_seconds=elapsed)
    print(args.output.name,len(b),'frames',round(elapsed/len(b),4),'seconds/frame')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('body','sheet','output'):p.add_argument(k,type=Path)
    p.add_argument('--look',type=int,default=1)
    p.add_argument('--floor',type=float,default=0.)
    p.add_argument('--seat',type=float)
    p.add_argument('--loop',action='store_true')
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    p.add_argument('--lead',type=float,default=0.,help='Seconds to check the articulated arm transition before frame 0')
    p.add_argument('--report',type=Path)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
