"""Measure the actual visible lid aperture and signed lip motion in local mm."""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_heads import visible,check_roots
from test_poses import Base,actor,make,EMOTIONS,VISEMES,options,HOME
import numpy as np
def test(gnm,dest):
    b=Base(gnm)
    x,y,z=b.canonical.T
    def marker(X,Y,Z):
        return np.argmin((x-X)**2+(y-Y)**2+(z-Z)**2)
    ids=[marker(side*24,-70,19) for side in (-1,1)]
    lids=[marker(side*16,17,19) for side in (-1,1)]
    rows=[]
    def local(o):return (o['skin']-o['origin'])@o['rotation'].T*1000./o['scale']
    for k in 'ABDECFGLJNHK':
        d=actor(k)
        neutral=make(b,d)
        rest=local(neutral)
        poses=EMOTIONS+('soft','strain') if k in 'ABDE' else {'C':('joy',),'F':('surprise',)}.get(k,())
        if d['sex']=='F':poses=EMOTIONS+('soft','strain')
        if k=='A' or d['sex']=='F':poses+=tuple('lip_'+s for s in VISEMES)
        for mood in poses:
            for a in ([.4,1.] if (k in 'ABDE' or d['sex']=='F') and not mood.startswith('lip_') else [1.]):
                m=make(b,d,**options(mood,a))
                err=check_roots(m)
                if err>.001 or any(not np.array_equal(m[q],neutral[q]) for q in ['root_faces','root_bary','skin_faces','teeth_faces','hair_faces']):raise ValueError((k,mood,a,'root or topology'))
                if len(m['teeth'])!=24*72 or not np.all(m['teeth_faces']//72==(m['teeth_faces'][:,:1]//72)):raise ValueError('crown connection')
                aperture=visible(m)
                if mood in ['prayer','strain'] and max(aperture):raise ValueError((k,a,mood,aperture))
                delta=local(m)-rest
                corner=delta[ids,1]
                inner=delta[lids,1]
                if mood in ['joy','soft'] and min(corner)<=0:raise ValueError('asymmetric smile')
                if mood=='sad' and (max(corner)>=0 or min(inner)<=0):raise ValueError('sad')
                rows.append([k,mood,a,*[round(float(v),3) for v in [*corner,*inner]],*aperture,24,round(float(err),7)])
    with dest.open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp);w.writerow(['id','pose','amount','mouth_R_dy_mm','mouth_L_dy_mm','inner_brow_R_dy_mm','inner_brow_L_dy_mm','visible_R','visible_L','crowns','root_error_mm']);w.writerows(rows)
    print(len(rows),'poses checked')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--out',type=Path,default=Path('poses.csv'))
    args=ap.parse_args()
    test(args.gnm,args.out)
