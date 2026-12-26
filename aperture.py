"""Secondary palpebral opening check in local mm. Not used to measure canthal lengths."""
import sys, csv, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from inspect_heads import depth
from landmarks import sheet_rows, location
def opening(path):
    with np.load(path,allow_pickle=False) as m:
        def local(k):
            return (m[k].astype(float)-m['origin'])@m['rotation'].T*(1000./float(m['scale']))
        span=[]
        for c in local('centres'):
            s,e=[depth(local(k)*.002,m[k+'_faces'],c*.002,200,85) for k in ('skin','eye')]
            # Ray / triangle intersections in the local front plane. Require
            # 0.3 mm of vertical visibility to reject tangent samples.
            good=(e>s)&(e>0)
            x=np.where(good.sum(0)>=3)[0]
            if not len(x):raise ValueError(('no opening',path))
            span.extend((x[[0,-1]]-200)*.1+c[0])
        right,gap,left=np.diff(span)
        return [right,left,gap,2*gap/(right+left)]
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for arg in ('kit','extra','out'):ap.add_argument(arg,type=Path)
    a=ap.parse_args();rows=[]
    for d in sheet_rows():
        k=d['id'];rows.append([k,*np.round(opening(location(a.kit,a.extra,k)),5)])
    with a.out.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['id','visible_R_mm','visible_L_mm','gap_mm','gap_over_eye']);w.writerows(rows)
    print('ranges',np.min([r[1:] for r in rows],0),np.max([r[1:] for r in rows],0))
