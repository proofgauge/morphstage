"""Render the supplied v5 wardrobe on its own body with fitted head hair."""
import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P
from anatomy import Base,HOME,ZERO

def run(a):
    b=Base(a.gnm)
    with np.load(a.body,allow_pickle=False) as f:poses=f['body']
    if poses.ndim==2:poses=poses[None]
    with np.load(a.cloth,allow_pickle=False) as f:
        cloth={k:f[k] for k in f.files if k.endswith(('_vertices','_faces','_rgb'))}
    files=sorted(a.poses.glob('frame*.npz'))
    if a.frames:files=[a.poses/('frame%03d.npz'%j) for j in a.frames]
    if not files:raise FileNotFoundError(a.poses)
    a.out.mkdir(parents=True,exist_ok=True)
    P.scene(*a.size,a.samples)
    P.setup(a.angle,a.light,a.span)
    last=None
    for path in files:
        with np.load(path,allow_pickle=False) as f:m=dict(f)
        if a.face_axis:
            # The supplied body can already be turned and pitched. A zero
            # world azimuth is not necessarily a frontal picture of its face.
            from mathutils import Matrix
            axes=m['rotation'].astype(float)[:,[0,2,1]]*[1.,-1.,1.]
            focus=-axes[2]*.064-axes[1]*.018
            P.G.camera.location=focus+axes[2]*1.05
            P.G.camera.rotation_euler=Matrix(axes.T.tolist()).to_euler()
        key=str(m['actor'])
        j=int(m['body_frame'])
        view=P.install(m,maps=a.maps/key)
        if j!=last:
            if last is not None:P.clear(rest)
            last=j
            torso=poses[j]
            _,_,origin=b.body_pose(torso)
            def space(p):return (p-ZERO)[:,[0,2,1]]*[1.,-1.,1.]
            offset=((ZERO-origin)[[0,2,1]]*[1.,-1.,1.]).tolist()
            c=np.mean(m['skin_rgb'][m['neck_index']],0)
            rest=[P.model('torso',space(torso),b.skin[~b.keep],col=c)]
            for part in ('robe','belt','mantle','veil'):
                if part+'_vertices' in cloth:
                    v=cloth[part+'_vertices'][j]
                    rest.append(P.model(part,space(v),cloth[part+'_faces'],col=cloth[part+'_rgb']))
            for o in rest:o.location=offset
        for o in view:o.location=offset
        P.shot(a.out/(path.stem+'.png'))
        P.clear(view)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('body','cloth','poses','maps','out'):ap.add_argument(k,type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--face-axis',action='store_true',help='align to the actual head axes')
    ap.add_argument('--size',type=int,nargs=2,default=[540,608])
    ap.add_argument('--samples',type=int,default=10)
    ap.add_argument('--light',default='morning')
    ap.add_argument('--span',type=float,default=.59);ap.add_argument('--angle',type=float,default=4.)
    ap.add_argument('--frames',type=int,nargs='+')
    run(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
