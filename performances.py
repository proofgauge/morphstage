"""Check that each role has stable roots and non-mouth motion for all seven moods."""
import csv,sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from anatomy import Base,HOME,EMOTIONS,actor
from head import make
from motion import check_roots,script

def audit(source,folder,output):
    base=Base(source)
    x,y,z=base.canonical.T
    upper=(abs(x)<58)&(y>-38)&(y<38)&(z>4.)
    lower=(abs(x)<33)&(abs(y+70)<16)&(z>15.)
    with output.open('w',newline='',encoding='utf-8') as fp:
        out=csv.writer(fp)
        out.writerow(['id','pose','peak_upper_change_mm','peak_mouth_change_mm','attachment_error_mm','identity_stable'])
        for key in 'ABCDEFGH':
            with np.load(folder/key/'near.npz',allow_pickle=False) as data:ref=dict(data)
            poses=[(m,dict(mood=m,talk=.77)) for m in EMOTIONS]
            poses.extend([('turn_%02d'%f,script(f,key)) for f in (15,29,39,48,63)])
            for name,kw in poses:
                q=make(base,actor(key),**kw)
                stable=all(np.array_equal(ref[k],q[k]) for k in ('root_faces','root_bary','kind','hair_faces','skin_faces','fibre_color'))
                delta=np.linalg.norm(q['skin']-ref['skin'],axis=1)*1000
                a,b=delta[upper].max(),delta[lower].max()
                err=check_roots(q)
                if (not stable or not np.isfinite(delta).all() or err>.001 or
                    (name in EMOTIONS[1:] and a<.5)):raise ValueError((key,name,a,err))
                out.writerow([key,name,round(float(a),4),round(float(b),4),round(float(err),7),int(stable)])
            fp.flush()
            print(key,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--out',type=Path,default=Path('performances.csv'))
    a=ap.parse_args()
    audit(a.gnm,a.folder,a.out)
