"""Export channels without assets, or evaluate them on a local Body 4.0 cache."""
from targets import *
import argparse

def control_csv(track,n,path):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['frame','time',*track(0).row()])
        for i in range(n):
            w.writerow([i,round(i/FPS,7),*np.round(list(track(i/FPS).row().values()),8)])

def export_frames(a,track,body,n,out):
    import render
    if body is not None:
        with np.load(body,allow_pickle=False) as d:
            poses=d['body']
        if poses.ndim!=3 or poses.shape[1:]!=(37105,3) or len(poses)<n:raise ValueError('GNM Body frames')
    else:poses=render.fixtures(a,n/FPS)
    fields='skin eye water teeth tongue centres axes rotation body'.split()
    caches={}
    for i in range(n):
        s=track(i/FPS)
        local=a.local(s)
        lid=render.lidtest(a,local)
        if lid[:,3].sum() or (s.blink>=.99999 and lid[:,0].sum()):
            raise ValueError(f'lid coverage failed at {i}')
        delta=(local['skin']-a.neutral)/a.H
        p=a.bind(s,poses[i],local)
        p.update(delta_H=delta)
        if not i:
            np.savez(out/'topology.npz',source_index=a.b.ix,neutral_mm=a.neutral,height_mm=a.H,
                     skin=a.b.f,body=a.b.skin[~a.b.keep],**a.arch)
            for name in fields+['delta_H']:
                caches[name]=np.lib.format.open_memmap(out/(name+'.npy'),mode='w+',dtype='<f4',shape=(n,*p[name].shape))
        for name,cache in caches.items():cache[i]=p[name]
    for cache in caches.values():cache.flush()

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('out',type=Path)
    arg.add_argument('--mood',choices=(*MOODS,'wait','base','speak','read'),default='wait')
    arg.add_argument('--seconds',type=float,default=8.)
    arg.add_argument('--age',type=float)
    arg.add_argument('--actor',help='Optional Head v8 ID')
    arg.add_argument('--table',type=Path)
    arg.add_argument('--seed',type=int,default=26)
    arg.add_argument('--strength',type=float,default=.87)
    arg.add_argument('--breath',choices=['rest','after','cold','tired'],default='rest')
    arg.add_argument('--phones',type=Path)
    arg.add_argument('--body',type=Path)
    arg.add_argument('--gnm',type=Path)
    args=arg.parse_args()
    n=round(args.seconds*FPS)
    if n<12:arg.error('at least 12 frames')
    if args.body and not args.actor:arg.error('--body requires --actor')
    if args.mood=='speak' and not args.phones:arg.error('--phones required for speech')
    if args.phones and args.mood!='speak':arg.error('use --mood speak with phones')
    rows=load_phones(args.phones) if args.phones else ()
    if rows and rows[-1][1]>n/FPS:arg.error('phones run past end')
    who=None
    if args.actor:
        from perform import Actor
        who=Actor(args.actor,args.table,args.gnm)
    age=args.age if args.age is not None else (who.d['age'] if who else 30.)
    t=Track(args.mood,age,args.strength,args.seed,args.breath,rows)
    args.out.mkdir(parents=True,exist_ok=False)
    control_csv(t,n,args.out/'controls.csv')
    if who:export_frames(who,t,args.body,n,args.out)
if __name__=='__main__':main()
