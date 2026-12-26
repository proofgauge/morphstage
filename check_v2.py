"""Check the approved six at rest against a locally generated v2 kit."""
import argparse,csv
from pathlib import Path
import numpy as np
def compare(old,new,out):
    rows=[]
    for key in 'ABCDEF':
        maps=['skin_color.png','skin_height.png','skin_roughness.png']
        changed=sum((old/key/p).read_bytes()!=(new/key/p).read_bytes() for p in maps)
        for level in ('near','far'):
            with np.load(old/key/(level+'.npz'),allow_pickle=False) as a,np.load(new/key/(level+'.npz'),allow_pickle=False) as b:
                checked=[k for k in a if not k.startswith('teeth') and k not in ('triangles','expression','tongue_rgb')]
                bad=[k for k in checked if k not in b or not np.array_equal(a[k],b[k])]
                if bad or changed:raise ValueError((key,level,bad,changed))
                rows.append([key,level,len(checked),len(bad),changed,int('tongue_rgb' in a and not np.array_equal(b['tongue_rgb'],a['tongue_rgb']))])
    with out.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['id','level','checked_arrays','differences','maps_changed_of_three','separate_tongue_color_update']);w.writerows(rows)
    print(len(rows),'rest comparisons')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('v2',type=Path);p.add_argument('v3',type=Path)
    p.add_argument('--out',type=Path,default=Path('rest.csv'))
    a=p.parse_args();compare(a.v2,a.v3,a.out)
