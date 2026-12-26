"""Reproducible external landmarks in neutral GNM 4.0 coordinates (mm).
These surface proxies do not recover a person's actual skeleton.
"""
import sys,csv,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import HOME,Base,actor,unit
import numpy as np
with (HOME/'norms.csv').open(encoding='utf8') as f:
    REFS={r['metric']:r for r in csv.DictReader(f)}
def stats(sex,key):
    r=REFS[key]
    return float(r[sex+'_mean']),float(r[sex+'_sd'])
# Anatomical right is negative X. Ar approximates the preauricular hinge.
PAIR={'zy':(30987,24424),'go':(28613,21971),'ar':(30974,24411),
      'en':(27247,20596),'ex':(30932,24369),'ch':(27565,20914),'al':(26478,19822)}
SINGLE={'g':23106,'sn':26037,'gn':23226,'me':23226,'ls':24018,'li':24005,'throat':26017}
def midhair(base,d):
    # Central hairline on the original material coordinates, before the hairstyle.
    q=.073*d['seed'];age=np.clip((d['age']-25.)/45.,0.,1.)
    parted=d['hair'] in ('under','coil','wreath')
    if parted:
        height=d['hairline']+1.4+1.1*age+.68*np.sin(q)+.43*np.sin(q)+.24+1.8
    else:height=d['hairline']+3.*age+1.24*np.sin(.7*q)+1.24*np.sin(q)+1.2*np.sin(q)
    if not hasattr(base,'trichion'):
        x,y,z=base.canonical.T
        ix=base.ix[(abs(x-.25)<1.3)&(y>28)&(z>-38)]
        base.trichion=ix[np.argsort(base.p[ix,1])]
    ix=base.trichion;h=base.p[ix,1]
    j=int(np.clip(np.searchsorted(h,height),1,len(h)-1))
    t=np.clip((height-h[j-1])/max(h[j]-h[j-1],1.e-5),0.,1.)
    return ix[j-1],ix[j],t
def points(base,v,d):
    pts={k:v[j].copy() for k,j in SINGLE.items()}
    for name,ids in PAIR.items():
        for side,i in zip('RL',ids):pts[name+side]=v[i].copy()
    i,j,u=midhair(base,d)
    pts['tr']=(1-u)*v[i]+u*v[j]
    pts['pg']=max(v[[23515,23514,23518,23525,23523,23521,23231]],key=lambda p:p[2]).copy()
    return pts
def angle(hinge,corner,tip):
    a=unit((hinge-corner)[1:]);b=unit((tip-corner)[1:])
    return float(np.rad2deg(np.arccos(np.clip(a@b,-1,1))))
def sizes(p):
    def dist(u,v):return float(np.linalg.norm(p[u]-p[v]))
    values={k+'_'+k:dist(k+'R',k+'L') for k in ['zy','go','en','ex','ch','al']}
    for side in 'RL':
        values['en_ex_'+side]=dist('en'+side,'ex'+side)
        values['ar_go_me_'+side]=angle(p['ar'+side],p['go'+side],p['me'])
    for k,l in [('tr','g'),('g','sn'),('sn','gn')]:values[k+'_'+l]=float(p[k][1]-p[l][1])
    for k in ['pg','ls','li']:values[k+'_sn']=float(p[k][2]-p['sn'][2])
    return values
def sheet_rows():
    for path in (HOME/'cast.csv',HOME/'people.csv'):
        with path.open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):yield actor(row['id'],path)
def location(kit,extra,k):
    return (kit if len(k)==1 else extra)/k/'near.npz'
def collect(gnm,kit,extra,out,strict=False):
    b=Base(gnm);records=[];coords=[];fail=[]
    for d in sheet_rows():
        k=d['id']
        with np.load(location(kit,extra,k),allow_pickle=False) as f:
            assert str(f['actor'])==k and np.array_equal(f['source_index'],b.ix)
            assert not np.any(f['expression'][:8])
            v=b.p.copy()
            v[b.ix]=(f['skin'].astype(float)-f['origin'])@f['rotation'].astype(float).T*(1000./float(f['scale']))
        p=points(b,v,d);m=sizes(p)
        row=dict(id=k,sex=d['sex'],age=int(d['age']),tr_basis='nominal' if d['hair'] in ('thin','bald') else 'edge')
        row.update({n:round(m[n],5) for n in REFS})
        row['eye_ratio']=round(m['en_en']*2/(m['en_ex_R']+m['en_ex_L']),5)
        row['jaw_ratio']=round(m['go_go']/m['zy_zy'],5)
        bad=[]
        for n in REFS:
            mu,sd=stats(d['sex'],n);z=(m[n]-mu)/sd
            row[n+'_z']=round(z,5)
            if abs(z)>2.:bad.append(n);fail.append((k,n,round(m[n],2),round(z,2)))
        row['outside']=len(bad)
        for name,xyz in p.items():coords.append([k,name,*np.round(xyz,6)])
        records.append(row)
    assert len(records)==36
    with out.open('w',encoding='utf8',newline='') as fp:
        wr=csv.DictWriter(fp,fieldnames=list(records[0]));wr.writeheader();wr.writerows(records)
    with out.with_suffix('.points.csv').open('w',encoding='utf8',newline='') as fp:
        wr=csv.writer(fp);wr.writerow(['id','landmark','x_mm','y_mm','z_mm']);wr.writerows(coords)
    from collections import Counter
    print(len(fail),'outside on',len(set(t[0] for t in fail)),'roles',Counter(t[1] for t in fail))
    if fail and strict:raise ValueError(fail[:12])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for n in ['kit','extra','out']:ap.add_argument(n,type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--strict',action='store_true')
    a=ap.parse_args();collect(a.gnm,a.kit,a.extra,a.out,a.strict)
