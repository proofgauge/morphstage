"""Write CPU camera jobs for the two 7-angle turntables and the unadorned cast."""
import argparse,csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from landmarks import HOME,Base,sheet_rows,location
from maps import atlas,bake

def prepare(kit,crowd,out,gnm,maps,prior,prior_bare=None):
    out.mkdir(parents=True,exist_ok=True)
    actors=list(sheet_rows())
    if maps:
        b=Base(gnm)
        cache=atlas(b,768)
        for d in actors:
            bake(b,dict(d,hair='bald',beard='none'),out/'bare'/d['id'],768,cache)
    def write(name,rows):
        with (out/(name+'.job')).open('w',encoding='utf8',newline='') as f:
            csv.writer(f).writerows(rows)
    for name,keys,span in [('women','GLJNHK',.317),('men','ABCDEF',.35)]:
        for bare in (False,True):
            rows=[]
            for k in keys:
                folder=out/'bare'/k if bare else kit/k
                for a in range(0,91,15):
                    label=('b' if bare else 'h')+k+str(a).zfill(2)
                    rows.append([label,kit/k/'near.npz',folder,a,'morning',span,344,398,14,0,2 if bare else 0])
            write(name+('Bare' if bare else 'Hair'),rows)
    for name,angle in [('equal36',0),('color36',14)]:
        rows=[]
        for d in actors:
            k=d['id']
            rows.append([k,location(kit,crowd,k),out/'bare'/k if angle else 'clay',angle,'morning',.298,316,358,12,0,3])
        write(name,rows)
    if prior:
        for name,keys,angles,span,w,h,n in [
                ('pair','GLJNHK',[0,55],.297,390,430,16),
                ('clay','GLAC',[45,70],.288,378,426,16),
                ('guard','GJKA',[0,75],.33,366,430,15)]:
            rows=[]
            for k in keys:
                for angle in angles:
                    for lab,src in [('v7',prior),('v8',kit)]:
                        mat={'pair':(prior_bare if lab=='v7' and prior_bare else out/'bare')/k,'clay':'clay','guard':src/k}[name]
                        rows.append([k+str(angle)+lab,src/k/'near.npz',mat,angle,'morning',span,w,h,n,0,0 if name=='guard' else 2])
            write(name,rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('kit','crowd','out'):p.add_argument(key,type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--prior-bare',type=Path)
    p.add_argument('--prior',type=Path)
    p.add_argument('--skip-maps',action='store_true')
    a=p.parse_args()
    prepare(a.kit,a.crowd,a.out,a.gnm,not a.skip_maps,a.prior,a.prior_bare)
