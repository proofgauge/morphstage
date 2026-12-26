"""Build numeric baselines twice, once with v4's modules and once with v5's.
Only point --source at your trusted local copy of the relevant head branch.
"""
import sys,csv,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--source',default=Path(__file__).resolve().parent,type=Path)
p.add_argument('--gnm',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.source.resolve()))
from head import Base,make,actor
b=Base(a.gnm)
with a.out.open('w',encoding='utf8',newline='') as fp:
    w=csv.writer(fp)
    w.writerow(['id','neck_slice_mm','chin_to_seam_mm','corner_minus_up','corner_plus_up','corner_minus_out','corner_plus_out','sad_up','fear_up','sad_span','fear_span','down_mm'])
    for k in 'ABCDEFGLJNHK':
        if k in 'LN' and k not in [r['id'] for r in csv.DictReader((a.source/'cast.csv').open())]:continue
        d=actor(k)
        def shot(mood='quiet',target=(0,1.604,1.30)):
            return make(b,d,mood=mood,far=True,target=target)['skin'].astype(float)*1000.
        def id(n):return int(np.flatnonzero(b.ix==n)[0])
        v=shot();jaw=id(23521);rim=id(20506);seam=np.isin(b.ix,b.seam)
        neck=abs(b.canonical[:,1]+120.)<3.
        def dist(points):
            q=points-v
            return [q[id(27565),1],q[id(20914),1],-q[id(27565),0],q[id(20914),0]]
        sad=dist(shot('sad'));fear=dist(shot('fear'))
        vals=[np.ptp(v[neck,0]),v[jaw,1]-v[seam,1].mean(),*dist(shot('joy')),
              np.mean(sad[:2]),np.mean(fear[:2]),np.sum(sad[2:]),np.sum(fear[2:]),
              shot(target=(0,1.07,1.30))[rim,1]-v[rim,1]]
        w.writerow([k,*np.round(vals,5)])
