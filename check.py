"""Collision and pose checks for the four reference casts. Does not read images."""
from crowd import *
import sys

SIZES=[80,60,40,300]
def matches(c):
    # Distance uses visible, quantised features. Exclude identity, position, random
    # seed, costume row number and clock to avoid manufacturing uniqueness.
    features=[]
    for a in c.actors:
        r=a['render']
        features.append([round(a['height']/.045),round(a['bulk']/.06),int(a['age']//10),
                         a['hair'],a['beard'],a['sex'],a['variant'],
                         *[round(6*np.sqrt(r[k])) for k in ('skinR','hairR','beardR','robeR','robeG','robeB','mantleR','mantleG','mantleB')],
                         round(r['headWidth']/.06),round(r['chin']/.07)])
    f=np.asarray(features)
    distances=np.sum(f[:,None]!=f[None,:],axis=2)
    np.fill_diagonal(distances,1000)
    ids=np.argmin(distances,axis=1)
    return [(MOODS[c.mode],i,int(j),int(distances[i,j]),int(distances[i,j]==0),*features[i]) for i,j in enumerate(ids)]

def audit(c,details):
    frames,n,_=c.motion.shape
    m=c.motion
    assert np.isfinite(m).all()
    rowmatches=matches(c)
    slip=0;planted=0
    for j in (10,13):
        foot=m[:,:,j:j+3].astype('d')
        foot[:,:,1]+=m[:,:,0]
        hold=(foot[:-1,:,2]==0)&(foot[1:,:,2]==0)
        for i,p in enumerate(c.actors):
            if p['role']=='child':hold[:,i]=False
        d=np.linalg.norm(np.diff(foot,axis=0),axis=-1)
        slip=max(slip,float(d[hold].max())*1000)
        planted+=int(hold.sum())
    # Count changes of pose, excluding eye blinks, lashes and speaking lips.
    d=abs(np.diff(m[:,:,[0,1,2,3,4,5,6,16,17]],axis=0))
    active=(d>.004).any(2).sum(1)
    shortest=int(active.min());longest=int(active.max())
    print('action',shortest,longest,'planted mm',slip,flush=True)
    out=dict(people=n,frames=frames,foot_pairs=planted,slip_mm=slip,active_min=shortest,active_max=longest,
             compared=n*(n-1)//2,duplicates=sum(r[4] for r in rowmatches)//2,
             closest_features=min(r[3] for r in rowmatches),detail={})
    for lod in details:
        hist=np.zeros((2,n*7100,3),'f')
        start=time.perf_counter()
        z=np.stack([c.inspect(i,lod,960,hist) for i in range(frames)])
        t=time.perf_counter()-start
        if z[:,:,8].min()<0:raise ValueError('Increase audit buffer')
        if (np.ptp(z[:,:,1:3],axis=0)>0).any():raise ValueError('Unstable mesh topology')
        stats=dict(tris=int(z[0,:,2].sum()),lowest=float(z[:,:,7].min()),max_vertex_step_m=float(z[:,:,8].max()),
                   reverse_m=float(z[:,:,9].max()),seconds=round(t,3))
        if c.mode==3:stats['largest_px']=float(z[:,:,0].max())
        for idx,label,limit in [(11,'self_hit',0),(3,'cloth',0),(4,'pair',0),(6,'chair',0),(8,'step',.16),(9,'reverse',.020)]:
            where=np.argwhere(z[:,:,idx]>limit)
            stats[label]=len(where)
            if len(where):
                print(label,len(where),[(int(i),int(j),float(z[i,j,idx]),int(z[i,j,10]))for i,j in where[:4]],flush=True)
        out['detail'][lod]=stats
        print(lod,stats,flush=True)
    return out,rowmatches

def run(dest,selection=MOODS,frames=96):
    dest.mkdir(exist_ok=True,parents=True)
    summary={};matches_all=[]
    for i,(name,n) in enumerate(zip(MOODS,SIZES)):
        if name not in selection:continue
        print(name,flush=True)
        c=Cast(name,n,5,frames)
        c.save(HERE/'work'/'reload')
        other=Cast.restore(HERE/'work'/'reload')
        assert np.array_equal(c.frame(0,'front',384,1),other.frame(0,'front',384,1))
        stats,rows=audit(c,[0] if i==3 else [2,1])
        summary[name]=stats;matches_all.extend(rows)
    (dest/'tests.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (dest/'nearest.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('group id closest_id different_of_18 duplicate ht45mm build06 age_decade hair beard female cut skin hair_tone beard_tone robeR robeG robeB mantleR mantleG mantleB width chin'.split())
        w.writerows(matches_all)
    for k,v in summary.items():
        assert v['active_min']>0 and v['active_max']<v['people'] and v['slip_mm']<=5 and v['duplicates']==0,k
        for d in v['detail'].values():
            assert d['lowest']>=0 and d.get('largest_px',0)<40 and not any(d[key] for key in ('self_hit','cloth','pair','chair','step','reverse')),k

if __name__=='__main__':run(HERE/'work'/'checked',sys.argv[1:] or MOODS)
