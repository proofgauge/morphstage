"""Generate the two five-costume rows from a CSV, at full width."""
import sys,math
from pathlib import Path
import argparse
import subprocess
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth import fabric
from wardrobe import ac,style,check,read,clothes
import cinema as c

def main(args):
    ac.GNM_DIR=args.gnm
    w=ac.Playback()
    b=read(args.body)[:1]
    names=[]
    for row in range(2):
        args.light=('morning','lamp')[row]
        scene=c.studio(args,1280,584,4.8,.96) if args.men else c.studio(args,1280,548,4.43,.85)
        body=c.fabric('Clay',(.29,.192,.135),False)
        for j in range(5):
            ix=row*5+j+1
            if args.men:
                from cast import motion,preset
                b,_=motion(preset(j+1),'stand')
                ix=(14,25)[row]+j
            d=style(args.sheet,ix)
            parts,_=clothes(w,b,d,0.,0.,False)
            checks,err=check(w,b,parts,d['scale'],0.,0.,False)
            if err:raise ValueError(f'Look {ix} failed {err[0]}')
            dx=(j-2)*(.95 if args.men else .875)
            a=[13.,-12.,21.,-28.,11.][j]
            c.shape('Model',c.xyz(b[0],a,dx),w.faces,None,body)
            for k,(v,q,uv) in parts.items():
                c.shape(k,c.xyz(v[0],a,dx),q,uv,c.fabric(k,d[k+'_rgb']),fabric(d)[0],1)
            print('Checked look',ix,flush=True)
        out=args.output.with_name(args.output.stem+'-'+args.light+'.png')
        if out.exists():raise FileExistsError(out)
        scene.render.filepath=str(out.resolve())
        bpy.ops.render.render(write_still=True)
        names.append(str(out))
    subprocess.run(['ffmpeg','-v','error','-n','-nostdin','-i',names[0],'-i',names[1],'-filter_complex','vstack=inputs=2','-frames:v','1',str(args.output)],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('body','sheet','output'):p.add_argument(k,type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    p.add_argument('--men',action='store_true',help='Two different garments on each of five study bodies')
    p.add_argument('--samples',type=int,default=12)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
