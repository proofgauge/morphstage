"""Matched sections through actual neutral meshes. No stored actor coordinates."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from landmarks import Base,HOME,PAIR,sheet_rows,location
from inspect_heads import depth

def sections(b,v):
    # Restrict the surface by material coordinates to exclude the ear lobe
    # and cervical area. Interpolate crossed mesh edges at 4 mm intervals.
    P=b.p
    a=b.faces.ravel()
    e=np.roll(b.faces,-1,axis=1).ravel()
    mask=(P[a,2]>-53.)&(P[a,1]<-10.)&(P[a,1]>-109.)&(abs(P[a,0])>18.)
    p=v[a[mask]]
    q=v[e[mask]]
    result=[]
    phi=np.deg2rad([0.,15.,30.])
    directions=np.vstack([np.r_[sign*np.cos(t),0.,np.sin(t)] for sign in (-1.,1.) for t in phi])
    for h in np.arange(-32.,-73.,-4.):
        hit=(p[:,1]>h)!=(q[:,1]>h)
        u=p[hit]
        w=q[hit]-u
        section=u+w*((h-u[:,1])/w[:,1])[:,None]
        result.append((section@directions.T).max(0))
    curve=np.array(result)
    # Maximum sideways return below a local indentation, per side and view.
    return (curve-np.minimum.accumulate(curve,axis=0)).max(0)

def sample(b,path):
    with np.load(path,allow_pickle=False) as m:
        if not np.array_equal(m['source_index'],b.ix) or np.any(m['expression'][:8]):
            raise ValueError('Expected a neutral near mesh with matching indices')
        local=lambda k:(m[k].astype(float)-m['origin'])@m['rotation'].astype(float).T*1000./float(m['scale'])
        v=b.p.copy()
        v[b.ix]=local('skin')
        widths=[np.linalg.norm(v[i]-v[j]) for i,j in (PAIR['zy'],PAIR['go'])]
        belt=b.ix[abs(b.canonical[:,1]+122.)<4.]
        widths.append(np.ptp(v[belt,0]))
        lid=[]
        for c in local('centres'):
            skin,eye=[depth(local(k)*.001,m[k+'_faces'],c*.001,28,58) for k in ('skin','eye')]
            line=((eye>skin)&(eye>0))[:,28]
            raw=np.flatnonzero(line)
            if len(raw)==0:raise ValueError('No aperture')
            lid.append([.2*len(raw),.2*(raw[-1]-58)])
        return np.array(widths),sections(b,v),np.array(lid)

def report(b,kit,extra,old,old_extra):
    records=[]
    for d in sheet_rows():
        k=d['id']
        pair=[sample(b,location(u,v,k)) for u,v in ((old,old_extra),(kit,extra))]
        records.append((len(k)==1,d['sex'],pair))
    for sex in ('F','M'):
        main=[p for lead,s,p in records if lead and s==sex]
        width=np.array([x[1][0]-x[0][0] for x in main])
        print(sex,'max abs change zy, go, neck in main cast (mm)',abs(width).max(0).round(4))
        for version in range(2):
            r=np.array([x[version][1] for x in main])
            print('v'+str(6+version),'lateral return mean, max in mm',round(r.mean(),4),round(r.max(),4))
    for version in range(2):
        a=np.array([x[version][2] for _,_,x in records])
        print('v'+str(6+version),'aperture and upper edge, min/mean/max mm',
              np.array([fn(a,axis=(0,1)) for fn in [np.min,np.mean,np.max]]).round(3))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    for k in ('heads','crowd','old_heads','old_crowd'):ap.add_argument(k,type=Path)
    args=ap.parse_args()
    report(Base(args.gnm),args.heads,args.crowd,args.old_heads,args.old_crowd)
