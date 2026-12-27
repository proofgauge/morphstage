from render import *
import time,io
import argparse
WORK=ROOT/'work'
SHOW=WORK/'reel'
CHARS='BGK'
SKETCHES=['think','pray','hold','sad','relief','surprise']
def plan(k):
    result=list(MOODS)
    if k=='G':result+=['wait','base']
    if k=='B':result+=['speak','read']
    if k=='K':result+=['cold','after','tired']
    return result
def make_track(a,m):
    mood=m if m not in ('tired','cold','after') else 'wait'
    variant=m if m!=mood else 'rest'
    return Track(mood,a.d['age'],.94,a.d['seed'],variant,load_phones(ROOT/'example.csv') if m=='speak' else ())
def count(m):
    return (192 if m in ('wait','base','read') else 96 if m in ('speak','cold','after','tired') else 72)
def test_point(x,y,z,H):
    # A one-frame excursion must return towards both adjacent samples.
    norm=lambda v:np.sqrt(np.sum(v*v,axis=1))
    hop=np.minimum(norm(y-x),norm(y-z));drift=norm(z-x)
    local=np.maximum(0,hop-drift)
    return (float(np.max(local)/H),int(((hop>.013*H)&(drift<.003*H)).sum()))
def tag(m,key):return WORK/'samples'/f'{key}-{m}'
def run(a,poses,st,m):
    folder=tag(m,a.key)
    folder.mkdir(exist_ok=True,parents=True)
    track=make_track(a,m)
    info=[];states=[];motion=[];last=[];start=time.time()
    for i in range(count(m)):
        t=i/FPS;s=track(t)
        r=a.local(s);lit=lidtest(a,r)
        # Store the actual local motion, as a fraction of each actor's head height.
        motion.append(arr((r['skin']-a.neutral)/a.H))
        pts=arr(np.vstack((r['skin'],r['eye'],r['teeth'],r['tongue']))/a.H)
        p=a.bind(s,poses[i],r)
        both=arr(np.vstack([pts,p['skin']/(.001*a.H),p['eye']/(.001*a.H),p['body']/(.001*a.H)]))
        if not (np.isfinite(both).all() and np.isfinite(lit).all()):raise ValueError('non-finite')
        speed=np.linalg.norm(both-last[-1],axis=1).max() if last else 0.
        spike,hits=test_point(*last,both,1.) if len(last)==2 else (0,0)
        last=(last+[both])[-2:]
        info.append([i,*lit.ravel(),s.blink,speed,spike,hits])
        states.append(list(s.row().values()))
        mesh=st.arrays(p)
        def save(name,**view):
            st.draw(mesh,**view).save(folder/(name+f'{i:03}.png'),compress_level=1)
        if m in MOODS:
            save('f',w=342,h=520)
            if i==51:save('still',size=.60,w=444,h=520,ss=3)
        elif m=='speak':
            for suffix,ang in [('front',-5),('side',82)]:save(suffix,size=.35,yaw=ang,w=476,h=560)
            if i in (8,13,19,24,30,36):save('lips',size=.68,w=448,h=520,ss=3)
        elif m in ('base','wait'):
            save('f',size=.35,w=524,h=568)
            if m=='wait':
                save('mid',size=.15,w=380,h=568)
                save('far',size=.05,w=380,h=568)
        elif m=='read':save('f',size=.35,w=468,h=520)
        else:save('f',size=.30,w=342,h=520)
    with (folder/'channels.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['frame',*s.row().keys()])
        for i,row in enumerate(states):w.writerow([i,*np.round(row,7)])
    with (folder/'metrics.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('frame right_mm2 right_h right_w right_out left_mm2 left_h left_w left_out closure step_H return_H spikes'.split())
        w.writerows(np.round(np.array(info),8))
    np.save(folder/'deltas.npy',np.stack(motion))
    data=np.array(info)
    print(a.key,m,round(time.time()-start,2),np.round(data.max(0),4),flush=True)
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('key',choices=CHARS)
    arg.add_argument('clips',nargs='*')
    u=arg.parse_args()
    a=Actor(u.key)
    poses=fixtures(a);stage=Stage(a,poses[0])
    np.savez(WORK/f'index{a.key}.npz',H=a.H,idx=a.b.ix,rest=a.neutral,bind=a.b.canonical,origin=stage.centre)
    for m in u.clips or plan(a.key):run(a,poses,stage,m)
if __name__=='__main__':main()
