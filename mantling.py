"""Drape a folded rectangular warp along the occupied cross sections."""
import numpy as np
from loom import ease
from wear import surf,KEEP,Form
from outer import ROWS,COLS,FOLD,dimensions,Q

TAU=np.pi*2
def smooth(x,r=1,axis=0):
    for _ in range(r):
        q=.25*(np.roll(x,1,axis)+np.roll(x,-1,axis))+.5*x
        if axis==0:q[[0,-1]]=x[[0,-1]]
        else:q[:,[0,-1]]=x[:,[0,-1]]
        x=q
    return x

def route(w,body,parts,i,d,floor,seat):
    # Material coordinates. The previously creased edge turns down on
    # the inside. It need not reach all the way down to the second hem.
    u,v=np.meshgrid(np.linspace(0.,1.,COLS),np.arange(ROWS)-FOLD)
    full=np.maximum(v,0.)/(ROWS-1-FOLD)
    reverse=np.maximum(-v,0.)/FOLD
    S=d['scale']
    origin=body[w.labels==1].mean(0)
    floor=(floor-origin[1])/S
    bench=(seat-origin[1])/S
    sitting=seat>0. and bench>floor
    yaw=Form(w,body).yaw
    b=(body-origin)@yaw/S
    p=(parts['robe'][0][i]-origin)@yaw/S
    sash=(parts['belt'][0][i]-origin)@yaw/S
    # Distribute extra crosswise resolution where the cloth touches the lap.
    base=1.50+(TAU-.006)*u
    phi=base-.34*(np.sin(base)-np.sin(1.50))
    sin,cos=np.sin(phi),np.cos(phi)
    sit=ease(.497,.339,-bench) if sitting else 0.
    # Samples are cast from the outside. Omit the free arm that lies
    # over the wrap. Include the real robe, belt, supporting arm and hand.
    torso=(w.labels<=4)|(w.labels>=32)
    bodyq=w.faces[np.all(torso[w.faces],1)]
    rq=parts['robe'][1]
    left=len(KEEP)-1440
    rq=rq[~np.any((rq>=left)&(rq<left+720),1)]
    q=np.concatenate([bodyq,
        *[t+len(b) for t in (rq[:,[0,1,2]],rq[:,[0,2,3]])],
        *[t+len(b)+len(p) for t in (parts['belt'][1][:,[0,1,2]],parts['belt'][1][:,[0,2,3]])]])
    tree=surf(np.concatenate((b,p,sash)),q)
    dy=.009
    y0=floor+.001
    heights=np.arange(y0,.465,dy)
    direction=np.stack([sin[0],np.zeros(COLS),cos[0]],1)
    # Shift the centre through the lap as the shins move forward.
    def axis(y):
        return sit*.112*ease(-.11,-.52,y)
    zc=axis(heights)
    ptr=np.repeat(direction[None],len(heights),axis=0)
    org=.92*ptr
    org[:,:,1]=heights[:,None]
    org[:,:,2]+=zc[:,None]
    ray=tree.ray_cast
    def depth(a,n):
        t=ray(a,n,.92)[3]
        return .92-t if t is not None else .064
    plane=np.fromiter((depth(a,n) for a,n in zip(org.reshape(-1,3).tolist(),(-ptr).reshape(-1,3).tolist())),float,count=org.size//3).reshape(len(heights),COLS)
    raw=plane.copy()
    for _ in range(2):
        plane[1:]=np.maximum(plane[1:],plane[:-1]-.0035)
        plane[:-1]=np.maximum(plane[:-1],plane[1:]-.0035)
    for j in range(1,len(plane)):
        plane[j]=np.maximum(plane[j],plane[j-1]-.020)
    for j in range(len(plane)-2,-1,-1):
        plane[j]=np.maximum(plane[j],plane[j+1]-.007)
    plane=np.maximum(raw+.009,smooth(smooth(plane,3),2,1)+.014)
    for _ in range(3):
        plane=np.maximum(plane,.25*(np.roll(plane,1,1)+2*plane+np.roll(plane,-1,1)))
    plane=smooth(plane,3)
    plane+=.009
    # Round the corners of the ray chart ahead of the fabric, so a
    # warp spanning a narrow wrist or tie lands on its outer surface.
    for n in (1,2):
        plane=np.maximum(plane,np.maximum(np.roll(raw,n,1),np.roll(raw,-n,1))+.022-.013*n)
    def at(y):
        m=np.clip((y-y0)/dy,0.,len(plane)-1.001)
        r=m.astype(int)
        t=m-r
        j=np.arange(COLS)
        return (1-t)*plane[r,j]+t*plane[r+1,j]
    # Shoulder crest is taken from the underlying garment over the
    # acromion. The two ends drape down the two sides of that crest.
    crown=p[(p[:,0]>.09)&(p[:,0]<.196)&(p[:,1]>.21)]
    shoulder=crown[:,1].max()
    load=ease(.52,.985,sin)
    top=.157+.205*sin+.022*cos-.016*np.cos(3*phi-.68)
    top+=sit*.043*ease(.7,-.8,sin)-sit*.052*ease(.72,.98,cos)
    top=top*(1.-load)+load*(shoulder+.006-.133*cos**2)
    # Keep the free arm opening below the armpit.
    opening=ease(-.53,-.91,sin)
    top+=(1.-load)*(opening*(.029+.026*sit)+.093*ease(.05,-.81,cos))
    # Seated: feed surplus length into the inner fold across the
    # shoulder blades. The bench stops the rear edge from descending.
    top+=sit*(1.-load)*(.065*ease(-.055,-.78,cos)+.001*ease(-.71,-.95,sin))
    top=np.minimum(top,shoulder+.006-.035*ease(.36,-.43,sin))
    length=d['outer_drop']/S
    end=floor+.202-.071*sin+.061*np.cos(2*phi-.73)
    end-=.69*(length-1.60)+.143*ease(.94,.60,-floor)*(1-sit)
    end=np.maximum(floor+.026,end)
    front=ease(.0,.79,cos)
    if sitting:
        # Lift the front edge onto the knees and leave the free
        # corners hanging beside the chair, particularly on the left.
        wing=ease(.63,.96,sin)
        leg=ease(.26,.872,cos)
        hem=.219+.056*leg-.118*wing+.013*np.sin(4.*phi+.82)
        hem-=.033*wing*ease(.41,-.20,cos)
        end=end*(1.-sit)+sit*(floor+hem)
        end=np.maximum(floor+.023,end)
        end=np.maximum(end,bench+.024-.45*np.maximum(wing,ease(-.14,.53,cos)))
    else:
        end=np.maximum(end,floor+.028+.025*(1.-cos))
    span=np.maximum(.11,top-end)
    # Crease memory across the width of the rectangle. The centres fan
    # out from the two ends supported on the shoulder and forearm.
    def layout(turn,amp):
        return_warp=np.minimum(turn*(.96+.17*sin+.09*cos),span-.010)
        drop=span*full+return_warp*reverse
        y=top-drop
        edge=ease(.058,.004,drop)
        radius=at(y)
        width=.0
        for angle,bias,size,spread in [(2.12,.33,.71,.12),(2.72,.50,.86,.149),
                      (3.62,-.17,.90,.128),(4.32,-.34,.64,.106),(5.11,.27,.62,.11),
                      (5.73,-.22,1.,.101),(6.08,-.08,.62,.082),(6.52,-.54,.84,.097),
                      (7.095,-.16,.96,.122),(7.58,-.45,.79,.105)]:
            diff=phi-angle-bias*(drop-.43)-.034*np.sin(6*drop+angle)
            width+=size*np.exp(-np.abs(diff/spread)**1.6)
        folds=amp*width*ease(.024,.21,drop)
        folds*=1.-.62*ease(.75,.97,sin)
        folds*=1.-.34*ease(.30,.60,reverse)
        # Shape the load either side of the inter-knee trough.
        knees=np.exp(-((abs(phi-TAU)-.26)/.106)**2)
        middle=np.exp(-((phi-TAU)/.113)**2)
        lap=sit*ease(.70,.52,y-floor)*ease(.27,.41,y-floor)
        folds*=1.-.78*lap*front
        radius+=folds+.012*ease(.005,.10,drop)
        radius+=lap*(.028*knees-.008*middle)
        radius+=(.038-.009*sit*ease(.018,.156,drop))*ease(.0,.037,drop)*ease(-.1,0.,v)
        if sitting:
            # The edge passes outside the actual box instead of resting
            # on its top. A soft contact reaches the edge before the hem.
            take=wing*ease(bench+.173,bench+.028,y)
            limit=(.272+.014*np.sin(6*phi+3*full))/np.maximum(.54,sin)
            radius+=take*np.maximum(0.,limit-radius)
            # Fan diagonally downhill from the loaded shoulder, with a
            # deeper return along the crook of the supporting arm.
            weight=sit*ease(.03,.37,cos)*ease(-.57,.28,sin)
            for seam,spread,rise,width in [(.96,.20,.041,.044),(.53,.17,.026,.028),(.19,.11,.020,.021)]:
                line=drop-(.073+.20*(1.-sin))*seam-.050*(1.-sin)
                radius+=weight*rise*np.exp(-(line/width)**2)*ease(.036,spread,drop)
        y+=lap*(.010*knees-.007*middle)
        y+=.006*np.sin(4*phi-.32+2*drop)*full
        return np.stack([sin*radius,y,cos*radius+axis(y)],2)
    amp=.067;turn=.46
    for _ in range(5):
        g=layout(turn,amp)
        size=dimensions(g.reshape(1,-1,3))[0]
        amp=np.clip(amp+.125*(d['outer_width']/S-size[0]),.022,.137)
        turn=np.clip(turn+.57*(length-size[1]),.12,.81)
    if sit>0.:
        # Switch to a frontal, orthographic contact chart for the lap.
        # A radial ray can hit an arm instead of the fabric between the
        # knees. Project each material point back onto its own support.
        x,y,z=g.transpose(2,0,1)
        h=y-floor
        patch=sit*ease(.87,.996,cos)*ease(.191,.128,abs(x))*ease(.71,.53,h)*ease(.22,.35,h)
        ids=np.where(patch>0)
        steps=np.column_stack([x[ids],y[ids],np.full(len(ids[0]),.90)])
        contact=np.array([ray(o,(0.,0.,-1.),1.)[3] for o in steps.tolist()],float)
        valid=np.isfinite(contact)
        ix=tuple(a[valid] for a in ids)
        support=np.maximum(.90-contact[valid].astype(float),z[ix]-.094)
        miss=np.maximum(0.,z[ix]-support-.014)
        between=np.exp(-((x[ix]+.012)/.065)**2)
        above=np.exp(-((abs(x[ix])-.115)/.060)**2)
        gap=miss*(.63+.29*between-.39*above)*(.72+.28*ease(.19,.08,reverse[ix]))
        z[ix]-=gap*patch[ix]
        y[ix]+=patch[ix]*(.014*above-.017*between)
    # Release the lower lap over the outside of the knees. Warp
    # curvature resists the short waves from the support samples.
    if sit>0.:
        weight=sit*ease(.0,.16,full)*(1.-.35*ease(.64,.95,cos))
        for _ in range(3):
            prior=smooth(smooth(g,1,1),2)
            g+=.54*weight[:,:,None]*(prior-g)
        g[:,:,1]+=sit*.83*ease(.66,.99,full)*(smooth(g[:,:,1],12,1)-g[:,:,1])

    return g@yaw.T*S+origin,direction@yaw.T

def separate(p,direction,w,body,parts,i,seat,floor,scale):
    # Spread a local contact impulse in material space. A self-collision
    # between opposing runs is resolved on the outer, descending run.
    from wardrobe import slab
    trees=[surf(body,w.faces)]+[surf(x[i],q) for x,q,_ in parts.values()]
    bench=slab(floor,seat) if seat>floor else None
    for it in range(16):
        mesh=surf(p.reshape(-1,3),Q)
        mask=np.zeros(ROWS*COLS)
        for tree in trees:
            hits=mesh.overlap(tree)
            if hits:mask[Q[np.array(hits)[:,0]]]=1.
        both=mesh.overlap(mesh)
        if both:
            a,c=np.array(both).T
            fold=(np.minimum(a,c)//(COLS-1)<FOLD)&(np.maximum(a,c)//(COLS-1)>=FOLD)
            mask[Q[np.maximum(a,c)[fold]]]=1.
            if np.any(~fold):
                ix=np.unique(Q[a[~fold]])
                fair=smooth(smooth(p,2),2,1).reshape(-1,3)
                p.reshape(-1,3)[ix]+=.63*(fair[ix]-p.reshape(-1,3)[ix])
        lift=np.zeros_like(mask)
        if bench:
            hits=mesh.overlap(bench)
            if hits:lift[Q[np.array(hits)[:,0]]]=1.
        if not both and not mask.any() and not lift.any():break
        def expand(a):
            z=a.reshape(ROWS,COLS)
            for _ in range(4):
                t=np.pad(z,1,mode='edge')
                z=np.maximum(z,.235*(t[1:-1,2:]+t[1:-1,:-2]+t[:-2,1:-1]+t[2:,1:-1]))
            return z
        p+=.010*scale*expand(mask)[:,:,None]*direction
        p[:,:,1]+=.010*scale*expand(lift)
    return p

def mantle(w,b,parts,d,floor,seat,loop=False):
    g,axes=zip(*(route(w,v,parts,i,d,floor,seat) for i,v in enumerate(b)))
    g=np.stack(g)
    # Carry the contact chart relative to the pelvis, not world space.
    # A hand entering or leaving one angular bin must not move an
    # entire column of cloth in a single step.
    origin=b[:,w.labels==1].mean(1)[:,None,None,:]
    delta=g-origin
    for _ in range(5):
        q=.5*delta+.25*(np.roll(delta,-1,0)+np.roll(delta,1,0))
        if not loop:q[[0,-1]]=(delta[[0,-1]]+q[[0,-1]])*.5 if len(b)==1 else .75*delta[[0,-1]]+.25*delta[[1,-2]]
        delta=q
    g=delta+origin
    if seat>floor:
        # Continue the free wing around the front corner before the
        # pelvis reaches the seat. Carry slip along the outside wall,
        # not vertically through the return. Work in bench coordinates.
        x,y,z=g.transpose(3,0,1,2)
        contact=ease(seat+.143,seat+.061,y)*ease(-.077,-.222,z)*ease(.043,.126,x)
        edge=.277+.27*(x-.205)
        x+=contact*np.logaddexp(0.,140.*(edge-x))/140.
    out=[separate(v,axes[i],w,b[i],parts,i,seat,floor,d['scale']) for i,v in enumerate(g)]
    return np.array(out).reshape(len(b),-1,3).astype(np.float32)
