"""Read the geometry in millimetres. A good score here cannot certify a first impression."""
import csv,sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from anatomy import Base,actor,pose_values,shape,HOME
from bilateral import pairs
from head import make
from people import keys
from swatches import SWATCHES
def main(a):
    b=Base(a.gnm)
    left,right=pairs(b)
    assert (27565,20914) in set(zip(left,right))
    def vertices(d,mode,amount,soft):
        return shape(b,dict(d,_soft=float(soft)),pose_values(mode,amount))[0]
    def both(m):return m[[27565,20914],:2]*[[-1.,1.],[1.,1.]]
    with (a.out/'corners.csv').open('w',newline='') as fp:
        wr=csv.writer(fp)
        wr.writerow(['id','amount','gentle','pairs','R_out_mm','L_out_mm','R_up_mm','L_up_mm','max_asymmetry_pct','rest_diff_y','smile_diff_y'])
        for table in (HOME/'cast.csv',HOME/'people.csv'):
            for k in keys(table):
                d=actor(k,table)
                rest=vertices(d,'quiet',1.,False)
                for amount in (.4,1.):
                    for soft in (False,True):
                        v=vertices(d,'joy',amount,soft)
                        xy=both(v)-both(rest)
                        diff=100*(abs(xy[1]-xy[0])/xy.mean(0)).max()
                        if xy.min()<=0 or diff>10:raise ValueError((k,soft,diff))
                        dy=lambda u:float(u[20914,1]-u[27565,1])
                        wr.writerow([k,amount,int(soft),len(left),*np.round(xy.T.ravel(),4),round(diff,4),round(dy(rest),4),round(dy(v),4)])
    with (a.out/'swatches.csv').open('w',newline='') as fp:
        wr=csv.writer(fp)
        wr.writerow(['id','NIST_column','sRGB','L','a','b','pinna_proxy_mm','neck_width_mm','eye_centres_mm'])
        with (HOME/'measured.csv').open(encoding='utf8') as src:data=list(csv.DictReader(src))
        for table in (HOME/'cast.csv',HOME/'people.csv'):
            for k in keys(table):
                d=actor(k,table)
                color=np.rint(255*d['skin']).astype('uint8').tobytes().hex().upper()
                with table.open(encoding='utf8') as src:assert next(x for x in csv.DictReader(src) if x['id']==k)['skin']==color
                c=data[SWATCHES.index(color)]
                v,centres=shape(b,d,pose_values('quiet'))
                mask=abs(b.canonical[:,1]+120.)<3.
                x=v[b.ix[mask],0]
                wr.writerow([k,c['reference'],c['sRGB'],c['L'],c['a'],c['b'],
                    round(np.linalg.norm(v[21993]-v[22187]),3),round(x.max()-x.min(),3),round(np.linalg.norm(centres[1]-centres[0]),3)])
    with (a.out/'gaze.csv').open('w',newline='') as fp:
        wr=csv.writer(fp)
        wr.writerow(['id','up_mm','down_mm','decoupled_down_mm','inner_linear','outer_linear','upper_sclera','lower_sclera'])
        for k in keys(HOME/'cast.csv'):
            d=actor(k)
            def shot(y,follow=.84):
                m=make(b,d,target=(0,y,1.3),far=True,lid_follow=follow)
                i=np.flatnonzero(m['source_index']==20506)[0]
                return float(m['skin'][i,1])*1000.,m
            ref,m=shot(1.604)
            up=shot(1.976)[0]-ref
            down=shot(1.07)[0]-ref
            free=shot(1.07,0.)[0]-shot(1.604,0.)[0]
            eye=m['eye_rgb'].reshape(2,-1,40,3)
            inner=eye[:,4:6].mean()
            outer=eye[:,8:10].mean() # 5.75 and 5.93 mm. Ring 10 is sclera.
            upper=eye[:,13:15,8:12].mean()
            lower=eye[:,13:15,28:32].mean()
            if up<1 or down>-3 or not inner>outer or not upper<lower or abs(free)>.01:raise ValueError((k,up,down,free,inner,outer))
            wr.writerow([k,*np.round([up,down,free,inner,outer,upper,lower],6)])
    print('36 identities, 144 bilateral smiles, 12 eye rigs')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path.cwd())
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    main(p.parse_args())
