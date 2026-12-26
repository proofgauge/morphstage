"""Two free ribbons with a stitched root and a sliding contact on the lap."""
import numpy as np
from wear import surf,Form
from loom import ease

def drape_ends(solver,w,body,p,previous,floor):
    # Work in a 45-degree chart running down the trunk and over the
    # thighs. A sagittal arclength, not a skirt row, controls ribbon fall.
    scale=solver.scale
    basis=Form(w,body).yaw
    belt=p[solver.band]
    root=belt[6].mean(0)
    shift=(p[solver.robe]-root)@basis/scale
    tree=surf(shift,solver.faces['robe'])
    ray=tree.ray_cast
    D=np.sqrt(.5)
    normal=np.array((0.,D,D))
    down=np.array((0.,-D,D))
    width=np.array((1.,0.,0.))
    t=np.linspace(0.,.36,107)[:,None]
    dye=solver.d.get('knot',0.)
    first=solver.tie.start
    for sign,n in ((-1,18),(1,15)):
        ids=first+np.arange(5*n).reshape(n,5)
        first+=n*5
        tie=(p[ids]-root)@basis/scale
        anchor=tie[0]
        # Leave the sewn crossing for variant knots. A free end can
        # rest against a slope but cannot extend itself to match it.
        x=anchor[None,:,0]+sign*(.009 if dye!=2 else .008)*ease(.005,.172,t)
        along=(anchor@down)[None]+t
        origin=x[:,:,None]*width+along[:,:,None]*down+.47*normal
        depth=np.array([ray(o,(0.,-D,-D),.68)[3] for o in origin.reshape(-1,3).tolist()],float)
        height=.47-depth.reshape(t.size,5)
        # A forked edge bends across the thigh. Bridge sub-cell holes
        # and transfer pressure to the transverse weft of the ribbon.
        height=np.where(np.isfinite(height),height,-.18)
        base=anchor@normal
        h=np.maximum(height+.005+solver.thick,base-t*.99)
        for j in range(1,len(h)):h[j]=np.maximum(h[j],h[j-1]-.00353)
        for j in range(len(h)-2,-1,-1):h[j]=np.maximum(h[j],h[j+1]-.00363)
        for _ in range(4):
            a=np.pad(h,1,mode='edge')
            h=np.maximum(h-.00045,.25*(a[2:,1:-1]+a[:-2,1:-1]+a[1:-1,:-2]+a[1:-1,2:]))
        track=x[:,:,None]*width+along[:,:,None]*down+h[:,:,None]*normal
        dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(track,axis=0),axis=2).mean(1))]
        u=np.linspace(0,1,n)
        reach=(.236 if sign<0 else .188)*u
        target=np.stack([np.interp(reach,dist,c) for c in track.reshape(t.size,-1).T],1).reshape(n,5,3)
        relative=ease(0.,.029 if not dye else .079,reach)[:,None,None]
        if dye:relative*=.60
        if previous is not None:
            drag=(previous[ids]-previous[ids[0]]+p[ids[0]]-root)@basis/scale
            target+=.18*relative*np.clip(drag-target,-.022,.022)
        target=tie+(target-tie)*relative
        # Gravity, resistance to curvature and stretch of the free end.
        for _ in range(7):
            target[1:, :,1]-=.00051
            target[1:-1]+=.098*solver.stiff*(target[2:]+target[:-2]-2*target[1:-1])
            v=target[1:]-target[:-1]
            strain=1.-reach[1]/np.maximum(.0001,np.linalg.norm(v,axis=2))
            v*=np.clip(.34*strain,-.2,.27)[:,:,None]
            target[1:]-=v
            target[1:-1]+=v[1:]
            a=target@down
            contact=np.stack([np.interp(a[:,c],along[:,c],h[:,c]) for c in range(5)],1)
            target+=np.maximum(0.,contact-target@normal)[:,:,None]*normal*relative
        # Resolve the full ribbon against triangle edges as well as rays
        # through vertices. The last centimetres can cross a knee ridge.
        j=np.arange((n-1)*5).reshape(n-1,5)[:,:-1].ravel()
        quads=j[:,None]+[0,1,6,5]
        for _ in range(9):
            pairs=surf(target.reshape(-1,3),quads).overlap(tree)
            if not pairs:break
            impulse=np.zeros(n*5)
            impulse[quads[np.array(pairs)[:,0]]]=.002
            impulse=impulse.reshape(n,5)
            for _ in range(2):
                a=np.pad(impulse,1,mode='edge')
                impulse=np.maximum(impulse,.25*(a[2:,1:-1]+a[:-2,1:-1]+a[1:-1,:-2]+a[1:-1,2:]))
            target+=normal*impulse[:,:,None]*relative
        p[ids]=target@basis.T*scale+root
        p[ids,1]=np.maximum(p[ids,1],floor+.002)
