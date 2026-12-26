"""Fit and check world-space guides against matching v5 frames. Run in Blender."""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from head import Base,actor,make,HOME,ease
from motion import check_roots
from settle import support,transport
from strandfit import exterior,apply,lift,comb,free_strip
from mathutils.bvhtree import BVHTree
import numpy as np

def tree(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=f.shape[1]==3)

def gaze(i):
    def ramp(a,b):return float(ease(a,b,i))
    bow=ramp(6,27)-ramp(35,61)
    side=ramp(36,63)
    blink=ramp(10,13)-ramp(14,17)+ramp(38,41)-ramp(42,46)
    lower=ramp(1,14)-ramp(30,48)
    glance=ramp(31,45)
    return dict(pitch=26*bow,yaw=36*side,roll=1.2*bow,blink=blink,
                target=(.12+1.18*glance,1.61-.89*lower,1.48),neck_motion=True)

def solve(base,d,poses,clothes,idx,angles,out,strict=True,save=True):
    extended=base.f[base.canonical[base.f,1].min(1)<-96.]
    neck=base.f[base.canonical[base.f,1].max(1)<-141]
    out.mkdir(exist_ok=True,parents=True)
    inertia={};past=None;speed=None;active=None;original=None
    with (out/'fit.csv').open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp)
        w.writerow(['id','frame','body_frame','pitch','yaw','bent_guides','lag_mm','root_error_mm','robe_pairs','torso_pairs','neck_pairs','veil_pairs','belt_pairs','mantle_pairs','skin_veil_pairs','jaw_nape_pairs','draw_neck_pairs','draw_jaw_pairs','draw_veil_pairs','speed_mm','second_diff_mm','reversal_mm'])
        for i,j in enumerate(idx):
            body=poses[j]
            kw=angles[i]
            if j!=active:
                active=j
                front=support(base,body,clothes,j)
                back=support(base,body,clothes,j,True) if d['hair']=='shoulder' else None
                trees={key:tree(clothes[key+'_vertices'][j],clothes[key+'_faces']) for key in ('robe','belt','mantle','veil') if key+'_vertices' in clothes}
                trees['torso']=tree(body,base.skin[~base.keep])
            m=make(base,d,body=body,**kw)
            if original is None:mask=exterior(base,m)
            apply(m,mask)
            if original is None:original=[m[k] for k in ('root_faces','root_bary','kind')]
            if any(not np.array_equal(v,m[k]) for k,v in zip(('root_faces','root_bary','kind'),original)):
                raise ValueError((i,'changing strand identity'))
            transport(m,front,inertia,back)
            lift(base,m)
            if back is not None:comb(base,m)
            now=m['strands'].copy()
            if not np.isfinite(now).all():raise ValueError((i,'nonfinite guide'))
            err=check_roots(m)
            if err>.001:raise ValueError((i,'attachment',err))
            trees['neck']=tree(m['skin'],neck)
            from folds import refined
            draw=refined(m)
            if original is not None and i==0:
                p=base.canonical
                par=m['fold_parent']
                u=len(p);level1=np.flatnonzero((par>=u).any(1))
                lim=int(level1[0]) if len(level1) else len(par)
                for e in (par[:lim],par[lim:]):p=np.vstack([p,p[e].mean(1)])
                f=draw['skin_faces']
                throat=f[p[f,1].max(1)<-141]
                lining=f[p[f,1].min(1)<-96]
            trees['draw_neck']=tree(draw['skin'],throat)
            hair=tree(m['hair'],m['hair_faces'])
            counts=[len(hair.overlap(trees[key])) if key in trees else 0 for key in ('robe','torso','neck','veil','belt','mantle')]
            counts.append(len(tree(m['skin'],m['skin_faces']).overlap(trees['veil'])) if 'veil' in trees else 0)
            # Full uncut strips still tested against all clothing, lower neck and trunk.
            free=tree(*free_strip(m))
            counts.append(len(free.overlap(tree(m['skin'],extended))))
            counts.extend([len(hair.overlap(trees['draw_neck'])),
                           len(free.overlap(tree(draw['skin'],lining))),
                           len(tree(draw['skin'],draw['skin_faces']).overlap(trees['veil'])) if 'veil' in trees else 0])
            velocity=0.;accel=0.;reverse=0.
            if past is not None:
                v=(now-past)*1000.
                velocity=np.linalg.norm(v,axis=2).max()
                if speed is not None:
                    accel=np.linalg.norm(v-speed,axis=2).max()
                    # Triangle excess is large when a point jumps out and back.
                    reverse=.5*(np.linalg.norm(v,axis=2)+np.linalg.norm(speed,axis=2)-np.linalg.norm(v+speed,axis=2)).max()
                speed=v
            past=now
            w.writerow([d['id'],i,j,round(kw.get('pitch',0),3),round(kw.get('yaw',0),3),int(m['contacts']),round(float(m['lag_mm']),4),round(float(err),7),*counts,round(float(velocity),4),round(float(accel),4),round(float(reverse),4)])
            fp.flush()
            if strict and (sum(counts) or reverse>3.):raise ValueError(('frame',i,'source',j,'intersections',counts,'reversal mm',reverse))
            if save is True or (isinstance(save,set) and i in save):
                m['body_frame']=np.array(j)
                np.savez(out/('frame%03d.npz'%i),**m)
def run(a):
    b=Base(a.gnm)
    with np.load(a.body,allow_pickle=False) as f:poses=f['body']
    with np.load(a.cloth,allow_pickle=False) as f:clothes={k:f[k] for k in f.files if k.endswith(('_faces','_vertices'))}
    if poses.ndim==2:poses=poses[None]
    if poses.shape[1:]!=(37105,3):raise ValueError('GNM body frames required')
    if a.action:
        with a.action.open(encoding='utf-8-sig') as fp:
            motion=list(csv.DictReader(fp))
        idx=[int(row['frame']) for row in motion]
        angles=[{k:float(v) for k,v in row.items() if k in ('pitch','yaw','roll','blink')}|{'neck_motion':True} for row in motion]
    elif a.turn:
        idx=[a.frame]*72
        angles=[gaze(i) for i in range(72)]
    else:
        idx=[a.frame] if a.frame is not None else list(range(len(poses)))
        angles=[dict(pitch=a.pitch,yaw=a.yaw,neck_motion=True)]*len(idx)
    if any(j is None or not 0<=j<len(poses) for j in idx):raise ValueError('check body frame number')
    d=actor(a.actor,a.table,hair=a.hair)
    if a.keep and any(k<0 or k>=len(idx) for k in a.keep):raise IndexError("output frame")
    solve(b,d,poses,clothes,idx,angles,a.out,not a.diagnose,set(a.keep) if a.keep else not a.audit_only)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ['body','cloth','out']:ap.add_argument(name,type=Path)
    ap.add_argument('--actor',default='D');ap.add_argument('--hair')
    ap.add_argument('--table',type=Path,default=HOME/'cast.csv')
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--frame',type=int)
    ap.add_argument('--action',type=Path)
    ap.add_argument('--turn',action='store_true');ap.add_argument('--pitch',type=float,default=0.)
    ap.add_argument('--yaw',type=float,default=0.)
    ap.add_argument('--diagnose',action='store_true',help='report every failure in an investigation')
    output=ap.add_mutually_exclusive_group()
    output.add_argument('--audit-only',action='store_true')
    output.add_argument('--keep',type=int,nargs='+',help='save only selected output frames, still solve and check every frame')
    run(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
