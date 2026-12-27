"""Repeatability, duplicate rejection, seams and the three mesh budgets."""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from people import Base,actor,keys,generate,signature,front_separation,HOME
from head import make
from tiny import reduce
import numpy as np
def verify(gnm,output,saved_only=False):
    b=Base(gnm)
    table=HOME/'people.csv'
    ids=keys(table)
    if not saved_only:
        fn=output.with_suffix('.replayed.csv')
        generate(b,fn,5172,minimum=4.15)
        # The table contains directed edits to a v4 cast. Test regeneration
        # of the seeded search separately from replaying the 24 saved roles.
        copy=output.with_suffix('.second.csv')
        generate(b,copy,5172,minimum=4.15)
        if copy.read_bytes()!=fn.read_bytes():raise ValueError('seed replay failed')
    bank=[signature(b,actor(k)) for k in keys(HOME/'cast.csv')]
    # Include every lead-to-lead pair in the same rejection test as extras.
    for i,q in enumerate(bank[1:],1):
        previous=np.array(bank[:i])
        r=np.sqrt(np.mean(np.sum((previous-q)**2,axis=2),axis=1)).min()
        g=front_separation(q,previous).min()
        if r<4.15 or g<2.41:raise ValueError(("near-duplicate leads",i,r,g))
    result=[]
    for k in ids:
        d=actor(k,table)
        sig=signature(b,d)
        rms=np.sqrt(np.mean(((np.array(bank)-sig)**2).sum(2),axis=1)).min()
        if rms<4.15:raise ValueError(('similar',k,rms))
        front=float(front_separation(sig,np.array(bank)).min())
        if front<2.41:raise ValueError(('frontal similarity',k,front))
        bank.append(sig)
        m=make(b,d,far=True)
        other=make(b,actor(k,table),far=True)
        if m.keys()!=other.keys() or not all(np.array_equal(m[key],other[key]) for key in m):raise ValueError(('repeat',k))
        t=reduce(b,m,d)
        for name in ('skin','eye','teeth','hair'):
            p=t[name];f=t[name+'_faces']
            if not (0<=f.min() and f.max()<len(p) and np.isfinite(p).all() and
                    t[name+'_uv'].shape==(len(p),2) and t[name+'_rgb'].shape==p.shape):
                raise ValueError((k,name))
        if int(t['triangles'])>10000 or not np.array_equal(t['skin'][t['neck_index']],b.rest[b.seam]):raise ValueError(k)
        result.append([k,len(sig),len(bank)-1,round(rms,5),round(front,5),len(m),int(m['triangles']),int(t['triangles']),len(t['neck_index'])])
    with output.open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['id','landmarks','compared_to','nearest_mm','min_front_mm','identical_far_arrays','far_triangles','tiny_triangles','exact_neck_points'])
        w.writerows(result)
    print(len(bank),'roles,',len(bank)*(len(bank)-1)//2,'pairs,',len(result),'extra rebuilds verified')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--out',type=Path,default=Path('repeat.csv'))
    ap.add_argument('--saved-only',action='store_true',help='validate the published rows without also drawing two new casts')
    a=ap.parse_args()
    verify(a.gnm,a.out,a.saved_only)
