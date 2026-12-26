"""Check the original fit on additional GNM examples. Never export a failed motion."""
from pathlib import Path
import sys,argparse,csv
import numpy as np

def run(a):
    sys.path.insert(0,str(a.source.resolve()))
    from wardrobe import ac,style,read,solve,put
    ac.GNM_DIR=a.gnm
    w=ac.Playback()
    a.output.mkdir(exist_ok=True,parents=True)
    records=[]
    for key,index in [('chair',24),('down',24),('stoop',3)]:
        body=read(a.folder/(key+'-body.npz'))[index:index+1]
        d=style(a.sheet,31)
        parts,stats,tab,errors=solve(w,body,d,seat=.44 if key=='chair' else 0.)
        # An isolated failed still is kept in a separate diagnostic
        # folder for the side-by-side plates, explicitly marked failed.
        print(key,errors[:9],flush=True)
        put(a.output/('v4-'+key+'.npz'),parts,comparison_only=1,failed=bool(errors),fps=24)
        records.append([key,index,*[int(tab[name+'_pairs'][0]) for name in
            ('robe_body','robe_robe','belt_body','belt_robe','belt_belt')],len(errors)])
    with (a.output/'original.csv').open('x',encoding='ascii',newline='') as f:
        c=csv.writer(f)
        c.writerow(['clip','pose','robe_body','robe_self','belt_body','belt_robe','belt_self','failed_checks'])
        c.writerows(records)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('source','folder','output'):p.add_argument(key,type=Path)
    p.add_argument('--sheet',type=Path,default=Path(__file__).with_name('wardrobe.csv'))
    p.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
