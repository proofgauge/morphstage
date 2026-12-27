"""Changes in published archive geometry only. Print group summaries."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from landmarks import Base,HOME,sheet_rows,location
from people import signature,front_separation
from relief import factors

def read(p,b):
    with np.load(p,allow_pickle=False) as m:
        def q(k):return ((m[k].astype(float)-m['origin'])@m['rotation'].T)*(1000./float(m['scale']))
        if not np.array_equal(m['source_index'],b.ix):raise ValueError('different topology')
        v=b.p.copy();v[b.ix]=q('skin')
        sig=np.concatenate([v[b.feature_ids],q('centres')])
        group=m['kind']==3
        return sig,v[26035,2]-v[26037,2],v[26035,1],v[24018,1]-v[24005,1],v[24018,2]-v[26037,2],int(group.sum())

def report(b,before,crowd0,after,crowd1):
    a=[];c=[];rows=[]
    for d in sheet_rows():
        if d['sex']!='F':continue
        if not hasattr(b,'feature_ids'):signature(b,d)
        k=d['id']
        x,n,h,l,z,w=read(location(before,crowd0,k),b)
        y,N,H,L,Z,W=read(location(after,crowd1,k),b)
        a.append(x);c.append(y)
        rows.append([(1-W/w)*100.,.86*(1.+.027*np.sin(.58*d['seed'])),1.5*factors(d)[0],(1-N/n)*100.,H-h,(L/l-1.)*100.,Z-z])
    if len(rows)!=14:raise ValueError('cast')
    result=[]
    for label,t in zip(('v7','v8'),(a,c)):
        s=np.array(t)
        xyz=np.sqrt(np.mean(((s[:,None]-s[None])**2).sum(3),axis=2))
        xy=np.array([front_separation(x,s) for x in s])
        mean=[]
        for q in (xyz,xy):
            p=q[np.tril_indices(len(s),-1)]
            mean.append(p.mean())
            print(label,'min/mean/max mm',np.round([p.min(),p.mean(),p.max()],5))
        result.append(mean)
    print('brows removed %, shaft ratio, brow recess drive mm, projection reduction %, tip up mm, lip height gain %, projection gain mm')
    print(np.round([np.min(rows,0),np.mean(rows,0),np.max(rows,0)],5))
    if not np.all(np.array(result[1])>=result[0]):raise ValueError('reduced mean separation')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('old','old_extra','kit','extra'):p.add_argument(k,type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    a=p.parse_args()
    report(Base(a.gnm),a.old,a.old_extra,a.kit,a.extra)
