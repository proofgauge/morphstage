"""Recreate the eight v4/v5 comparison plates locally using the same actor."""
from pathlib import Path
import argparse,csv,subprocess,sys
import numpy as np

HOME=Path(__file__).resolve().parent
MOTIONS={'mantle-sit':(11,-36),'sit':(3,-36),'prayer':(2,146),'walk':(3,None),'breeze':(21,None),
         'down':(31,None),'chair':(31,None),'stoop':(31,None)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('v4',type=Path)
    p.add_argument('v5',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--extra',type=Path,help='Directory of v4 diagnostic poses from previous.py')
    p.add_argument('--blender',default='blender')
    p.add_argument('--gnm',type=Path,default=HOME/'assets'/'gnm')
    p.add_argument('--threads',type=int,default=12)
    p.add_argument('--only',choices=MOTIONS)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    with (HOME/'examples.csv').open(encoding='utf-8') as f:
        jobs={d['clip']:d for d in csv.DictReader(f)}
    for key,(look,angle) in MOTIONS.items():
        if a.only and a.only!=key:continue
        body=key+'-body.npz'
        if key in ('down','chair','stoop'):
            if not a.extra:
                if a.only:raise ValueError('Supply diagnostic poses with --extra')
                continue
            first=a.extra/('v4-'+key+'.npz')
        else:
            first=a.v4/(key+'.npz')
            with np.load(a.v4/body,allow_pickle=False) as old,np.load(a.v5/body,allow_pickle=False) as new:
                # Float32 skinning can vary by one ULP across CPU builds.
                # Reject differences over one quarter of a micrometre.
                a0,b0=old['body'],new['body']
                if a0.shape!=b0.shape or not np.allclose(a0,b0,rtol=0.,atol=2.5e-7):
                    raise ValueError(key+' actors differ')
        views=[(0,'front'),(90,'side'),(180,'back')]
        if angle is not None:views.append((angle,'angle'))
        for direction,label in views:
            output=a.output/(key+'-'+label+'.png')
            args=[a.blender,'-b','--factory-startup','--disable-autoexec','-t',a.threads,
                  '--python-exit-code',1,'-P',HOME/'plates.py','--',a.v5/body,output,
                  first,a.v5/(key+'.npz'),'--views',direction,'--frame',jobs[key]['pose'],
                  '--look',look,'--samples',3,'--size',2560,'--sheet',HOME/'wardrobe.csv','--gnm',a.gnm]
            if key.endswith('sit'):args+=['--seat',.309]
            if key=='chair':args+=['--seat',.44]
            subprocess.run(list(map(str,args)),check=True)

if __name__=='__main__':main()
