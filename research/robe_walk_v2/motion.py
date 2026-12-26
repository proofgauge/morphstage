"""Study 03. Register the planted foot, then close the cloth orbit in motion."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from loom import Porter, at, solve, pattern, edges, HALF, SLIT
from walk import PERIOD, SIDES, FPS, soft, unit, align, FRONT, rz


class Stride(Porter):
    finish_edges=True

    def __init__(self):
        super().__init__()
        self.offset=None
        correction=np.zeros((2,PERIOD,3))
        poses=[self.skin(*self.sample(f)) for f in range(PERIOD+PERIOD//2)]
        for i,(side,leg,arm) in enumerate(SIDES):
            # Heel to toe roll. Measure the skin points, not the ankle joint.
            feet=np.asarray(poses[i*14:i*14+PERIOD])[:,np.isin(self.labels,(leg+2,leg+3))]
            for f in range(17):
                low=feet[f,:,1].argmin()
                correction[i,f,1]=.0015-feet[f,low,1]
                if f<16:
                    step=feet[f,low]-feet[f+1,low]
                    correction[i,f+1,[0,2]]=correction[i,f,[0,2]]+step[[0,2]]
            for f in range(17,PERIOD):
                correction[i,f]=(1-soft(16,PERIOD,f))*correction[i,16]+soft(16,PERIOD,f)*correction[i,0]
        self.offset=correction

    def foot(self,phase,side,leg):
        goal,pitch,tip=super().foot(phase,side,leg)
        index=int(side>0)
        f=(int(round(phase*PERIOD))+index*PERIOD//2)%PERIOD
        if self.offset is not None:
            goal+=self.offset[index,f]
        # Ease out of toe-off and into heel strike, only during swing.
        if f>16:
            ease_mm=(12,16,12,6,2,0,-4,-6,-9,-14,-10)
            goal[2]+=.001*ease_mm[f-17]
        return goal,pitch,tip

    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        if self.offset is not None:
            p[:,1]-=.0015*blend
        # Soften the reversal near full extension. Solve both legs again
        # against the same foot targets with the bind segment lengths.
        dip_mm=(2,0,4,8,5,3,2,1,0,0,1,3,8,4)
        sink=.001*dip_mm[frame%(PERIOD//2)]*blend
        p[:56,1]-=sink
        for side,j,_ in SIDES:
            p[j,1]-=sink
            u,v=np.diff(self.b[j:j+3],axis=0)
            axis=p[j+2]-p[j]
            d=np.linalg.norm(axis)
            n=unit(axis)
            pole=FRONT+np.array([side*.08,0,0])
            along=(u@u-v@v+d*d)/(2*d)
            p[j+1]=p[j]+along*n+np.sqrt(max(0.,u@u-along**2))*unit(pole-n*(pole@n))
            r[j]=align(u,p[j+1]-p[j])
            r[j+1]=align(v,p[j+2]-p[j+1])
        return p,r


def simulate(dest):
    solve(dest,Stride(),cycles=3)


class Playback(Stride):
    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        # Bring the forearms in at the ends of the swing after fitting.
        # Preserve elbow location and the hand as a rigid unit. Check the
        # new clearance against the finished mesh on every frame.
        for side,_,arm in SIDES:
            swing=side*np.cos(2*np.pi*frame/PERIOD-.18)
            turn=.012+(.14 if swing>0 else .085)*swing**2
            q=rz(-side*turn*blend)
            elbow=arm+2
            limb=slice(elbow,arm+24)
            p[limb]=p[elbow]+(p[limb]-p[elbow])@q.T
            r[limb]=q@r[limb]
        return p,r


def finish(raw,dest):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if dest.exists():
        raise FileExistsError(dest)
    w=Stride()
    s,_,_=pattern()
    sim=np.load(raw,allow_pickle=False)['cloth'].astype(float)
    assert len(sim)==3*PERIOD+1
    # Around the cut, mix adjacent *simulated* cycles at matching phases.
    # The weight and its slope follow through the seam in both directions.
    t=np.arange(PERIOD)
    window=11.
    ahead=.5*(1-np.sin(np.minimum(t/window,1.)*np.pi/2))
    behind=.5*(1-np.sin(np.minimum((PERIOD-t)/window,1.)*np.pi/2))
    blend=sim[PERIOD:2*PERIOD]*(1.-ahead-behind)[:,None,None]
    blend+=sim[2*PERIOD:3*PERIOD]*ahead[:,None,None]+sim[:PERIOD]*behind[:,None,None]
    cloth=.56*blend+.22*(np.roll(blend,1,axis=0)+np.roll(blend,-1,axis=0))
    # Remove solver chatter at turned edges. Conserve the actual seam
    # lengths, without pinning a cuff in space or to the elbow.
    trim=list(edges(s))
    seams=[s[0,0,:HALF-SLIT+1],s[0,0,HALF+SLIT:]]
    paths=seams+[np.r_[c,c[0]] for c in trim[1:3]]
    a=np.concatenate([path[:-1] for path in paths])
    b=np.concatenate([path[1:] for path in paths])
    target=np.median(np.linalg.norm(sim[:,b]-sim[:,a],axis=-1),axis=0)
    # Each turned edge is fitted to the same target over the whole cycle.
    for f,v in enumerate(cloth):
        p,r=at(w,f)
        tree=BVHTree.FromPolygons(w.skin(p,r).tolist(),w.faces.tolist(),all_triangles=True)
        for it in range(42):
            d=v[b]-v[a]
            force=.43*d*(1.-target/np.maximum(1e-8,np.linalg.norm(d,axis=1)))[:,None]
            np.add.at(v,a,force)
            np.add.at(v,b,-force)
            if it in (0,12,26,41):
                for i in (range(len(v)) if it in (0,41) else np.unique(a)):
                    pt=Vector(v[i])
                    closest,normal,idx,gap=tree.find_nearest(pt,.018)
                    if closest is None:
                        continue
                    separation=(pt-closest).dot(normal)
                    if separation<.0078:
                        v[i]+=(.0078-separation)*np.array(normal)
        if not np.isfinite(v).all():
            raise ValueError(f'Nonfinite geometry at {f}')
    with dest.open('xb') as out:
        np.savez_compressed(out,cloth=cloth,fps=FPS)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='finish':
        finish(Path(args[1]),Path(args[2]))
    elif args[0]=='plate':
        from study import render
        render(Path(args[1]),Path(args[2]),Playback,float(args[3]),'proof' in args)
    elif args[0]=='movie':
        from tracking import track
        track(Path(args[1]),Path(args[2]),Playback,'proof' in args)
    else:
        simulate(Path(args[0]))
