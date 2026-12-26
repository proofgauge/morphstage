from pathlib import Path
import sys, csv, argparse
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth import fabric
from wardrobe import ac,read,style,solve
import cinema as c
from cast import motion,preset
from wear import surf

def main(args):
    ac.GNM_DIR=args.gnm
    w=ac.Playback()
    rows=[]
    if args.view:
        scene=c.studio(args,1280,720,4.32 if args.men else 4.47,.99 if args.men else .875)
        body=c.fabric('Clay',(.29,.192,.135),False)
    for j,k in enumerate(range(1,5) if args.view and args.men else range(7,11) if args.view else range(1,11)):
        b,scale=motion(preset(k),'stand')
        d=style(Path(__file__).with_name('wardrobe.csv'),13+k)
        assert abs(scale-d['scale'])<1.e-6
        parts,stat,tab,errors=solve(w,b,d)
        if errors:print(k,errors[:5],flush=True)
        belt=parts['belt'][0][0,:936].reshape(13,72,3)
        cloth=surf(parts['robe'][0][0],parts['robe'][1])
        skin=surf(b[0],w.faces)
        strip=belt[:,32:41].reshape(-1,3)
        gap=[cloth.find_nearest(v)[3]*1000 for v in strip]
        skin_gap=[skin.find_nearest(v)[3]*1000 for v in strip]
        err=stat['flat_error_percent'][0].round(3).tolist() if stat else ['','']
        pairs=sum(int(t.sum()) for n,t in tab.items() if n.endswith('_pairs'))
        rows.append([k,13+k,preset(k)['height'],d['wrist'],d['belt_width'],int(d['knot']),pairs,
                    round(min(gap),3),round(np.median(gap),3),round(max(gap),3),round(max(skin_gap),3),*err,'FAIL' if errors else 'PASS'])
        print(rows[-1],flush=True)
        if args.view:
            dx=(j-1.5)*(1.048 if args.men else 1.115)
            def rotate(v):return c.xyz(v,args.angle,dx)
            c.shape('Model',rotate(b[0]),w.faces,None,body)
            actor=c.skin(rotate(b[0]),w.faces)
            for name,(v,q,t) in parts.items():
                key='outer' if name=='veil' else name
                mesh=c.shape(name,rotate(v[0]),q,t,c.fabric(name,d[key+'_rgb']),fabric(d,key=='outer')[0],1)
                c.Facing(mesh).apply(actor,0)
    if args.view:
        if args.view.exists():raise FileExistsError(args.view)
        scene.render.filepath=str(args.view.resolve())
        bpy.ops.render.render(write_still=True)
    if args.report:
        with args.report.open('x',encoding='ascii',newline='') as fp:
            wr=csv.writer(fp)
            wr.writerow(['subject','look','height_m','wrist','belt_width_m','knot','intersections','back_to_robe_min_mm','back_to_robe_median_mm','back_to_robe_max_mm','back_to_body_max_mm','flat_width_error_pct','flat_drop_error_pct','status'])
            wr.writerows(rows)
    if any(r[-1]=='FAIL' for r in rows):raise ValueError('See subject and frame above')
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Compare ten local GNM presets and photograph groups in colour.')
    p.add_argument('--view',type=Path)
    p.add_argument('--report',type=Path)
    p.add_argument('--men',action='store_true')
    p.add_argument('--angle',type=float,default=180.)
    p.add_argument('--light',default='morning',choices=['morning','lamp'])
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
