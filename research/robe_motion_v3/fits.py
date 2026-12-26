"""Five male bodies by two tunics. Validate each entire clasp cycle."""
from pathlib import Path
import sys,csv,argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cast import motion,preset
from wardrobe import ac,style,solve
from wear import surf

def hands(w,b):
    sides=[]
    for arm in [8,32]:
        ids=np.where((w.labels>=arm+3)&(w.labels<arm+24))[0]
        sides.append((ids,w.faces[np.isin(w.faces,ids).all(axis=1)]))
    gaps=[]
    for i,v in enumerate(b):
        left,right=[surf(v,q) for _,q in sides]
        if left.overlap(right):raise ValueError(f'hands at frame {i}')
        if i==24:
            gaps=[1000*right.find_nearest(p)[3] for p in v[sides[0][0]]]
    return round(min(gaps),4)

def main(args):
    ac.GNM_DIR=args.gnm
    w=ac.Playback()
    result=[]
    for k in range(1,6):
        b,s=motion(preset(k),'clasp')
        gap=hands(w,b)
        for look in [13+k,24+k]:
            d=style(Path(__file__).with_name('wardrobe.csv'),look)
            parts,_,tab,bad=solve(w,b,d)
            intersections=sum(int(t.sum()) for key,t in tab.items() if key.endswith('_pairs'))
            rear=[]
            for i,pts in enumerate(parts['belt'][0]):
                cloth=surf(parts['robe'][0][i],parts['robe'][1])
                rear.extend([1000*cloth.find_nearest(v)[3] for v in pts[:936].reshape(13,72,3)[:,32:41].reshape(-1,3)])
            row=[k,look,len(b),gap,intersections,round(np.median(rear),4),round(max(rear),4),
                 'FAIL' if bad else 'PASS',bad[0][0] if bad else '',bad[0][1] if bad else '']
            print(row,flush=True)
            result.append(row)
    with args.report.open('x',encoding='ascii',newline='') as fp:
        wr=csv.writer(fp)
        wr.writerow(['subject','look','frames','left_hand_samples_to_right_min_mm_frame24','all_pairs','sash_robe_back_median_mm','sash_robe_back_max_mm','result','first_bad_frame','reason'])
        wr.writerows(result)
    if any(r[7]=='FAIL' for r in result):raise ValueError('See report')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
