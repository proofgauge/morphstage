"""Recreate v1, v3 and v4 plates on generated examples. No remote access."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
DYE=dict(walk=3,sit=3,prayer=2,clasp=14,pick=2)

def first_release(args):
    # Call unmodified v1 simulation and validation once. Preserve any
    # failed result only as a clearly labelled diagnostic in this folder.
    repo,gnm,body,dest,k=args
    sys.path.insert(0,str(Path(repo).resolve()))
    import robe as old
    old.actors.GNM_DIR=Path(gnm)
    b=old.read_body(Path(body))
    w=old.Porter()
    s=1.1334941387176514 if k=='clasp' else 1.
    dim=old.Dimensions(.904*s,.764*s,1.10*s,s,.718*s,.32)
    loop=k=='walk'
    raw=old.cloth_pass(b,w,dim,loop)
    parts=old.collect(b,w,dim,loop,raw)
    status='valid'
    try:old.validate(b,w,parts,loop,s)
    except ValueError as exc:status=str(exc)
    data={'validation':status}
    for key,(v,q,t) in parts.items():
        p='robe' if key=='cloth' else key
        data.update({p+'_vertices':v,p+'_faces':q,p+'_uv':t})
    with Path(dest).open('xb') as fp:np.savez(fp,**data)
    print(k,'v1 diagnostic only',status,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('motion',choices=[*DYE,'all'])
    for k in ('delivery','v3','gnm','dest'):p.add_argument(k,type=Path)
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=10)
    a=p.parse_args()
    a.dest.mkdir(parents=True,exist_ok=False)
    def command(*args):
        subprocess.run([str(x) for x in args],check=True)
    def blender(script,*args):
        command(a.blender,'-b','--factory-startup','--disable-autoexec','-t',a.threads,
                '--python-exit-code',1,'-P',script,'--',*args)
    with (HERE/'examples.csv').open(encoding='utf-8') as f:
        jobs={r['clip']:r for r in csv.DictReader(f)}
    for k,dye in DYE.items():
        if a.motion not in (k,'all'):continue
        row=jobs[k]
        command(sys.executable,'-I','-B','-X','utf8',HERE/'examples.py',k,a.dest,
                '--blender',a.blender,'--threads',a.threads,'--gnm',a.gnm)
        body=a.dest/(k+'-body.npz')
        v1=a.dest/('diagnostic-v1-'+k+'.npz')
        v3=a.dest/('v3-'+k+'.npz')
        v4=a.dest/(k+'.npz')
        blender(__file__,a.delivery,a.gnm,body,v1,k)
        blender(a.v3/'wardrobe.py',body,a.v3/'wardrobe.csv',v3,'--look',row['look'],
                '--gnm',a.gnm,*row['fit_flags'].split())
        for label,angle in [('front',0),('side',90),('back',180)]:
            dest=a.dest/(k+'-'+label+'.png')
            blender(HERE/'plates.py',body,dest,v1,v3,v4,'--views',angle,'--frame',row['pose'],
                    '--sheet',HERE/'wardrobe.csv','--look',dye,'--samples',5,'--gnm',a.gnm,
                    '--size',2560,*(['--seat','.309'] if k=='sit' else []))

if __name__=='__main__':
    if '--' in sys.argv:first_release(sys.argv[sys.argv.index('--')+1:])
    else:main()
