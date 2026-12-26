"""Recreate any supplied motion from a local GNM 4.0 export."""
from pathlib import Path
import argparse,csv,subprocess,sys

HOME=Path(__file__).resolve().parent

def main():
    with (HOME/'examples.csv').open(encoding='utf-8',newline='') as f:
        jobs={r['clip']:r for r in csv.DictReader(f)}
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clip',choices=tuple(jobs)+('all',))
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets'/'gnm')
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=12)
    p.add_argument('--film',action='store_true')
    p.add_argument('--views',action='store_true')
    p.add_argument('--chart',action='store_true')
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    def call(cmd):
        subprocess.run([str(x) for x in [*cmd,'--gnm',args.gnm.resolve()]],check=True)
    def blender(script,*parameters):
        call([args.blender,'-b','--factory-startup','--disable-autoexec','-t',args.threads,
            '--python-exit-code',1,'-P',HOME/script,'--',*parameters])
    for k,d in jobs.items():
        if args.clip not in ('all',k):continue
        body=args.output/(k+'-body.npz')
        cloth=args.output/(k+'.npz')
        sheet=HOME/'wardrobe.csv'
        python=[sys.executable,'-I','-B','-X','utf8']
        if k in ('chair','down','stoop'):
            call([*python,HOME/'stress.py',k,body])
        elif d['motion'] in ('clasp','lead','breeze'):
            call([*python,HOME/'cast.py',d['body_flags'],d['motion'],body])
        else:
            call([*python,HOME/'actions.py',d['motion'],body,*d['body_flags'].split()])
        blender('wardrobe.py',body,sheet,cloth,'--look',d['look'],'--report',args.output/(k+'.csv'),*d['fit_flags'].split())
        if args.views:
            blender('cinema.py',body,cloth,args.output/(k+'.png'),'--frame',d['pose'],*d['render_flags'].split())
        if args.film:
            blender('cinema.py',body,cloth,args.output/(k+'.mp4'),*d['render_flags'].split())
        if args.chart and k=='prayer':
            blender('looks.py',body,sheet,args.output/'ten.png','--samples',8)
if __name__=='__main__':
    main()
