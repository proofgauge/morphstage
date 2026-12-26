"""Remeasure the fit on GNM bodies using the exported surfaces, in mm."""
from pathlib import Path
import argparse,csv,sys
import numpy as np
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from wardrobe import ac,style,read,solve,put
from wear import surf,KEEP,N
from cloth import metadata

def widths(a,w):
    rows=[]
    for key in ('down','stoop','chair'):
        j=3 if key=='stoop' else 24
        b=read(a.input/(key+'-body.npz'))[j:j+1]
        for look in (30,31,32):
            d=style(HOME/'wardrobe.csv',look)
            parts,_,tab,bad=solve(w,b,d,seat=.44 if key=='chair' else 0.)
            if bad:raise ValueError((key,look,bad[:4]))
            v=parts['belt'][0][0,:936].reshape(13,72,3)
            height=np.linalg.norm(v[-1]-v[0],axis=-1)
            length=np.linalg.norm(np.diff(v,axis=0),axis=-1).sum(0)
            pairs=sum(int(x.sum()) for k,x in tab.items() if k.endswith('_pairs'))
            rows.append([key,j,look,round(d['belt_width']*1000),round(float(np.mean(height))*1000,2),
                         round(float(length.mean())*1000,2),pairs])
            if a.snapshot and key=='down':
                put(a.snapshot/('width-'+str(look)+'.npz'),parts,**metadata(d),fps=24)
            print(rows[-1],flush=True)
    with a.widths.open('x',encoding='ascii',newline='') as f:
        out=csv.writer(f)
        out.writerow(['clip','frame','look','requested_mm','mean_edge_span_mm','mean_path_mm','intersections'])
        out.writerows(rows)

def metrics(a,w):
    data=[]
    for key,index in [('down',24),('chair',24),('stoop',3),('sit',33),('prayer',42),('mantle-sit',32)]:
        b=read((a.input if key in ('down','chair','stoop') else a.original)/(key+'-body.npz'))[index]
        skin=surf(b,w.faces)
        with np.load(a.clips/(a.prefix+key+'.npz'),allow_pickle=False) as z:
            robe=z['robe_vertices'][index]
            cloth=surf(robe,z['robe_faces'])
            ties=z['belt_vertices'][index,936:]
            rear=np.searchsorted(KEEP,np.arange(28,45))
            def distances(surface,points):
                return np.array([surface.find_nearest(p)[3] for p in points])*1000.
            gap=distances(skin,robe[rear])
            values=[gap.mean(),gap.max()]
            for part in (ties[70:90],ties[-20:]):values.append(distances(cloth,part).mean())
            for start in (11,35):
                fingers=b[(w.labels>=start)&(w.labels<start+21)]
                norm=distances(cloth,fingers)
                values.extend([norm.min(),np.count_nonzero(norm<.01*1000)])
            if key=='mantle-sit':
                v=z['mantle_vertices'][index].reshape(55,97,3)
                values+=[1000*(v[:,:,1].max()-robe[:,1].max()),1000*v[-1,:12,1].min()]
            data.append([key,index,*[round(float(x),3) for x in values]])
            print(data[-1],flush=True)
    with a.measure.open('x',encoding='ascii',newline='') as f:
        out=csv.writer(f)
        out.writerow(['clip','frame','nape_mean_mm','nape_max_mm','long_tip_mean_mm','short_tip_mean_mm',
                      'right_hand_min_mm','right_within_10mm','left_hand_min_mm','left_within_10mm',
                      'mantle_above_robe_mm','low_left_corner_mm'])
        for row in data:out.writerow(row+['']*(12-len(row)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path)
    for name in ('original','clips','measure','widths','snapshot'):p.add_argument('--'+name,type=Path)
    p.add_argument('--prefix',default='')
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    ac.GNM_DIR=a.gnm
    w=ac.Playback()
    if a.widths:widths(a,w)
    if a.measure:metrics(a,w)
