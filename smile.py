"""A three-second silent performance. Export identical topology at 24 fps."""
import csv,sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from head import HOME,Base,actor,make,ease
from motion import check_roots

def beat(i):
    def ramp(a,b):return float(ease(a,b,i))
    cheeks=ramp(5,24)-ramp(43,61)
    mouth=ramp(9,30)-ramp(41,65)
    breath=ramp(7,32)-ramp(39,65)
    return dict(mood='joy',amount=mouth,cheek_lead=cheeks,
        target=(.065-.068*(ramp(2,8)-ramp(50,62)),1.605+.02*breath,1.295),
        pitch=-1.7*breath+.95*(ramp(40,52)-ramp(55,67)),
        yaw=2.4*(ramp(6,25)-ramp(39,61)),roll=-1.24*breath,
        blink=ramp(53,56)-ramp(57,61))

def run(a):
    b=Base(a.gnm);d=actor(a.actor,a.table)
    dest=a.out/d['id'];dest.mkdir(parents=True,exist_ok=True)
    keys=['root_faces','root_bary','hair_faces','skin_faces','teeth_faces']
    ids=[np.flatnonzero(b.ix==j)[0] for j in [27565,20914]]
    for p in ((-34,-29,23),(32,-29,23),(31,-5,16)):
        ids.append(np.linalg.norm(b.canonical-p,axis=1).argmin())
    rows=[];X=[]
    for i in range(72):
        args=beat(i)
        m=make(b,d,**args)
        local=(m['skin'][ids]-m['origin'])@m['rotation'].T*1000.
        if not i:initial=m;rest=local
        if not all(np.array_equal(m[k],initial[k]) for k in keys):raise ValueError(('topology',i))
        err=check_roots(m)
        if err>.001 or not np.isfinite(local).all():raise ValueError(('root',i))
        X.append(m['strands'][:,[0,-1],:].copy())
        delta=local-rest
        rows.append([i,round(i/24.,5),round(args['amount'],5),round(args['cheek_lead'],5),*np.round(delta[:,1],4),round(float(err),7)])
        np.savez(dest/('frame%03d.npz'%i),**m)
    assert all(np.array_equal(m[k],initial[k]) for k in ('skin','eye','strands','teeth'))
    v=np.diff(np.stack(X),axis=0)*1000.
    length=np.linalg.norm(v,axis=-1)
    rev=.5*(length[:-1]+length[1:]-np.linalg.norm(v[1:]+v[:-1],axis=-1))
    worst=rev.max(axis=(1,2))
    if worst.max()>3:raise ValueError(('one frame reversal',int(worst.argmax()+1)))
    with (a.out/'smile.csv').open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['frame','time_s','joy','cheek_lead','corner_R_y_mm','corner_L_y_mm','cheek_R_y_mm','cheek_L_y_mm','lid_L_y_mm','root_err_mm','reversal_mm'])
        for row,r in zip(rows,np.r_[0.,worst,0.]):w.writerow(row+[round(float(r),4)])
    print('72 frames, max reversal mm',worst.max())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path);p.add_argument('--actor',default='A')
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--table',type=Path,default=HOME/'cast.csv')
    run(p.parse_args())
