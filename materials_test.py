"""Exercise the three fibre presets on the same input, including the outer sheet."""
from pathlib import Path
import argparse,csv,sys
import numpy as np
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from wardrobe import ac,style,read,solve
from cloth import fabric,metadata,select

def run(a):
    ac.GNM_DIR=a.gnm
    actor=ac.Playback()
    rows=[]
    for clip,look,frame,seat in [('mantle-sit',11,32,.309),('prayer',13,42,0.),('breeze',21,18,0.)]:
        b=read(a.folder/(clip+'-body.npz'))[frame:frame+1]
        base=style(HOME/'wardrobe.csv',look)
        reference=None
        for i in [2,1,3]:
            d=base.copy()
            cfg=argparse.Namespace(fabric=i,mm=None,gsm=None,bend=None)
            for outer in (False,True):select(d,cfg,outer)
            mm,kg,bend=fabric(d)
            assert fabric(d,True)==fabric(d)
            parts,stats,tab,bad=solve(actor,b,d,seat=seat)
            if bad:raise ValueError((clip,i,bad[:4]))
            if reference is None:reference=parts
            delta=[]
            for key in ('robe','belt','mantle','veil'):
                if key not in parts:
                    delta.append('')
                    continue
                q=parts[key][0]-reference[key][0]
                change=float(np.sqrt(np.mean(np.sum(q*q,axis=2)))*1000)
                if i!=2 and change<.001:raise ValueError((clip,i,key,'unchanged geometry'))
                delta.append(round(change,4))
            rows.append([clip,frame,i,round(mm*1000,3),round(kg*1000,2),bend,*delta,0])
            print(clip,i,delta,flush=True)
    with a.report.open('x',newline='',encoding='ascii') as f:
        writer=csv.writer(f)
        writer.writerow(['clip','pose','preset','thickness_mm','mass_g_m2','relative_bend',
                         'robe_rms_mm','belt_rms_mm','mantle_rms_mm','veil_rms_mm','failures'])
        writer.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
