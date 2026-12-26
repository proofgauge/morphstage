"""Paired measurements on the deformed surface. Positive Y points up."""
import sys, argparse, csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import Base, HOME, actor
from head import make
from inspect_heads import depth

def occlusion(obj):
    # At the projected pupil centreline, compare the upper limbus to the
    # highest visible sample on the eye. Resolution is 0.2 mm in head space.
    result=[]
    n=40 if obj["far"] else 88
    for centre,eye in zip(obj['centres'],obj['eye'].reshape(2,-1,n,3)):
        lid=depth(obj['skin'],obj['skin_faces'],centre)
        globe=depth(obj['eye'],obj['eye_faces'],centre)
        rim=(eye[9]-centre)*1000
        ix=round(58+5*float(rim[:,0].mean()))
        test=(globe>lid)&(globe>0)
        h=np.flatnonzero(test[:,ix])
        if not len(h):raise ValueError("no visible iris centreline")
        result.append(round(float(rim[:,1].max())-(h[-1]-36)*.2,3))
    return result

def audit(gnm,folder,dest):
    base=Base(gnm)
    def nearest(x,y,z):
        return np.argmin(np.linalg.norm(base.canonical-[x,y,z],axis=1))
    corners=np.searchsorted(base.ix,[27565,20914])
    assert np.array_equal(base.ix[corners],[27565,20914])
    def pair(x,y,z):
        return [nearest(.25-x,y,z),nearest(.25+x,y,z)]
    # Two homologous locations per measurement in the rest mesh.
    ids=np.array([corners,pair(36,-27,16),pair(31,-4.4,15),pair(17,18,19),pair(1,-77,28)])
    def ydiff(q,r):
        return ((q['skin'][ids,1]-r['skin'][ids,1])*1000).round(3)
    with dest.open('w',newline='',encoding='utf8') as fp:
        wr=csv.writer(fp)
        wr.writerow(['id','eye_spacing_mm','near_lid_cover_R_mm','near_lid_cover_L_mm','far_lid_cover_R_mm','far_lid_cover_L_mm',
            'smile_corner_R_mm','smile_corner_L_mm','smile_cheek_R_mm','smile_cheek_L_mm','smile_lower_lid_R_mm','smile_lower_lid_L_mm',
            'sad_inner_brow_R_mm','sad_inner_brow_L_mm','sad_corner_R_mm','sad_corner_L_mm','sad_lower_lip_mean_mm'])
        for key in 'ABCDEFGH':
            with np.load(folder/key/'near.npz',allow_pickle=False) as a:neutral=dict(a)
            with np.load(folder/key/'far.npz',allow_pickle=False) as a:far=dict(a)
            for v in ('skin','source_index','centres','target','axes'):
                if not np.array_equal(neutral[v],far[v]):raise ValueError((key,v))
            joy=ydiff(make(base,actor(key),mood='joy'),neutral)
            sad=ydiff(make(base,actor(key),mood='sad'),neutral)
            cover=occlusion(neutral)+occlusion(far)
            if min(cover)<0 or joy[:3].min()<=0 or min(sad[3])<=0 or max(sad[0])>=0:
                raise ValueError((key,cover,joy,sad))
            d=abs(neutral['centres'][1,0]-neutral['centres'][0,0])*1000
            wr.writerow([key,round(float(d),2),*cover,*joy[:3].flatten(),*sad[3],*sad[0],sad[4].mean().round(3)])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path);p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--out',type=Path,default=Path('landmarks.csv'))
    args=p.parse_args()
    audit(args.gnm,args.folder,args.out)
