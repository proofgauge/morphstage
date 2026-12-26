"""Measure trichion-to-chin projected height per view and make far proofs at 60 pixels."""
import csv,sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from head import actor,Base,make,HOME,EMOTIONS
from test_poses import options
import portrait as P

def run(args):
    b=Base(args.gnm);out=args.out;folder=args.folder
    out.mkdir(exist_ok=True,parents=True)
    P.scene(120,136,args.samples)
    P.shawl()
    with (out/'projected.csv').open('w',encoding='utf8',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(['id','pose','angle','amount','small','projected_mm','pixels','triangles'])
        def shoot(m,d,angle,tag,amt='',small=''):
            lights=P.setup(angle,'morning',.34)
            k=d['id']
            cam=P.G.camera
            # Reproject each posed mesh. For a bald scalp use the same virtual hairline.
            q=b.canonical
            line=d['hairline']
            fore=(abs(q[:,0])<8)&(q[:,2]>-36)
            lower=np.argmin(np.where(fore&(q[:,1]<=line),line-q[:,1],np.inf))
            upper=np.argmin(np.where(fore&(q[:,1]>line),q[:,1]-line,np.inf))
            t=(line-q[lower,1])/(q[upper,1]-q[lower,1])
            points=m['skin']
            top=(1.-t)*points[lower]+t*points[upper]
            chin=points[np.flatnonzero(b.ix==23521)[0]]
            cam.data.type='ORTHO'
            cam.data.ortho_scale=.35
            cam.data.shift_y=0
            bpy.context.view_layer.update()
            def projection(x):
                p=(x-np.array([0.,1.604,.112]))[[0,2,1]]*[1.,-1.,1.]
                return world_to_camera_view(P.G,cam,Vector(p)).y*136
            def distance():return abs(projection(top)-projection(chin))
            dep=distance()
            cam.data.ortho_scale*=dep/60.
            bpy.context.view_layer.update()
            final=distance()
            if abs(final-60.)>.01:raise ValueError((k,final))
            wr.writerow([k,tag,angle,amt,small,round(dep*.35/136*1000,3),round(final,4),int(m['triangles'])])
            head=P.install(m,maps=(folder/k) if (folder/k/'skin_color.png').exists() else None)
            P.shot(out/(k+'_'+tag+'_'+str(angle)+'.png'))
            P.clear(head);P.clear(lights)
        if args.beards:
            for k in ['D','M04','M06','M15']:
                path=folder/k if k=='D' else args.beards/k
                with np.load(path/'far.npz',allow_pickle=False) as a:m=dict(a)
                for angle in (0,33):
                    shoot(m,actor(k,HOME/('cast.csv' if k=='D' else 'people.csv')),angle,'beard')
            return
        for k in 'GLJNHKABCDEF':
            with np.load(folder/k/'far.npz',allow_pickle=False) as a:m=dict(a)
            for angle in (90,37,142):shoot(m,actor(k),angle,'far')
        for i,pose in enumerate(EMOTIONS):
            for k in dict.fromkeys(['A','B','D','E','ABFECDH'[i]]):
                d=actor(k)
                for small in ([0,1] if k=='A' else [1]):
                    m=make(b,d,far=True,small=small,**options(pose,.4))
                    shoot(m,d,0,pose+str(small),.4,small)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    p.add_argument('--beards',type=Path,help='alternate crowd folder for long beards')
    p.add_argument('--samples',type=int,default=12)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
