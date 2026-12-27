"""Neutral lid fit. Intersect the delivered triangles at the pupil meridian."""
import sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from inspect_heads import depth
from landmarks import location,sheet_rows
def overlap(m):
    def local(k):
        return (m[k].astype(float)-m['origin'])@m['rotation'].T*(1000./float(m['scale']))
    eyes=local('eye').reshape(2,-1,88,3)
    for rings in eyes:
        pupil=rings[0].mean(0)
        top,bottom=rings[9,:,1].max(),rings[9,:,1].min()
        skin,eye=[depth(local(k)*.008,m[k+'_faces'],pupil*.008,2,360) for k in ('skin','eye')]
        good=(eye>skin)&(eye>-400)
        low,high=np.where(good[:,2])[0][[0,-1]]
        yield top-(pupil[1]+(high-360)*.025),pupil[1]+(low-360)*.025-bottom
if __name__=='__main__':
    result=[]
    for d in sheet_rows():
        k=d['id']
        with np.load(location(Path(sys.argv[1]),Path(sys.argv[2]),k),allow_pickle=False) as m:
            for side,(a,b) in zip('RL',overlap(m)):
                result.append([k,side,a,b])
    with open(sys.argv[3],'w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','side','upper_mm','lower_mm']);w.writerows(result)
    data=np.array([r[2:] for r in result])
    print(len(data),data.min(0),data.mean(0),data.max(0))
    if len(data)!=72 or not np.isfinite(data).all():raise ValueError('missing eyes')
    failures=[(k,s) for k,s,a,b in result if not (1.<=a<=2. and abs(b)<.5)]
    if failures:raise ValueError(('lid contact',failures))
