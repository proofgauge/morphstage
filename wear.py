"""Coupled wool and woven sash. Metres, Y up, +Z facing the camera."""
from pathlib import Path
import sys, math, csv, argparse, time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors as ac
from actors import rx,ry,unit,soft,align

A=np.array
TAU=math.tau
N=72
ANG=np.arange(N)*TAU/N
XZ=np.stack([np.sin(ANG),np.cos(ANG)],axis=-1)
DIR=np.insert(XZ,1,0.,axis=1)
H=A([.427,.421,.414,.406,.392,.376,.358,.34,.32,.30,.28,.26,.24,.22,.20,.18,.16,.14,.122,.106,.09,.077,.065,.055,.045,.035,.025,.015,.005,-.005,-.015,-.025,-.035,-.045,-.055,-.065,-.077,-.09])
TOP,PIT,SPAN=3,17,8
DOWN=36
ROWS=len(H)+DOWN
CUFF=12
Z=np.array([0.,0.,1.])
Y=np.array([0.,1.,0.])
DIRECTIONS=1/np.maximum(.001,XZ@XZ.T)

def smooth(a,k=1,end=False):
    for _ in range(k):
        b=.50*a+.25*(np.roll(a,1,axis=0)+np.roll(a,-1,axis=0))
        if end:b[[0,-1]]=a[[0,-1]]
        a=b
    return a

def grid(n,m,start=0,closed=True):
    a=np.arange(n*m).reshape(n,m)+start
    if closed:a=np.c_[a,a[:,:1]]
    f=np.stack([a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]],-1)
    v,u=np.meshgrid(np.linspace(1,0,n),np.linspace(0,1,a.shape[1]),indexing='ij')
    uv=np.stack((u,v),-1)
    tex=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),2)
    return a[:,:m],f,tex

def stitch():
    ids,q,uv=grid(ROWS,N)
    paths=[]
    mask=np.ones((ROWS-1,N),bool)
    n=ids.size
    for side in (-1,1):
        mid=(side*N//4)%N
        mask[TOP:PIT,mid-SPAN:mid+SPAN]=False
        u=ids[:,mid+side*np.arange(SPAN,-SPAN-1,-1)]
        path=np.r_[u[TOP,SPAN:-1],u[TOP:PIT,-1],u[PIT,:0:-1],u[PIT:TOP:-1,0],u[TOP,:SPAN]]
        seq,faces,tex=grid(CUFF+1,len(path),n-len(path))
        idx=np.r_[path,seq[1:].ravel()]
        n+=len(path)*CUFF
        paths.append((path,idx[faces-seq.min()].reshape(-1,4),tex.reshape(-1,4,2)))
    f=q[mask][:,::-1]
    t=uv[mask][:,::-1]
    for side,(_,g,v) in zip((-1,1),paths):
        if side<0:g,v=g[:,::-1],v[:,::-1]
        f=np.vstack((f,g))
        t=np.vstack((t,v))
    keep=np.unique(f)
    return [p[0] for p in paths],keep,np.searchsorted(keep,f),t

ROOTS,KEEP,FACES,UV=stitch()

def fit_segment(w,v,j):
    a=(w.labels==j)&(w.a['skin_weight'].max(1)>.86)
    x=w.rest[a].astype(float)
    z=v[a].astype(float)
    u,_,r=np.linalg.svd((x-x.mean(0)).T@(z-z.mean(0)))
    u[:,-1]*=np.linalg.det(u@r)
    return (w.b[j:j+2]-x.mean(0))@(u@r)+z.mean(0)

class Form:
    def __init__(self,w,b):
        self.w=w
        self.b=b
        lab=w.labels
        self.c=b[lab==1].mean(axis=0)
        x=unit(b[lab==32].mean(0)-b[lab==8].mean(0))
        up=b[np.isin(lab,[8,32])].mean(0)-self.c
        z=unit(np.cross(x,up))
        self.yaw=ry(math.atan2(z[0],z[2]))
        self.r=np.stack([x,unit(np.cross(z,x)),z],1)
        self.v=(b-self.c)@self.r
        self.spine=self.v[(lab<=4)|(lab==8)|(lab==32)]
        self.legs=(b[(lab<4)|(lab>=56)]-self.c)@self.yaw
        self.sleeves=[(fit_segment(w,self.v,j),fit_segment(w,self.v,j+1)) for j in (9,33)]

def support(points,levels,pad=.010,minimum=.050,band=.016):
    # Convex support lines per slice, with compact vertical influence.
    # A high point can only affect nearby rows.
    p=points[points[:,1]<levels.max()+.06]
    a=p[:,[0,2]]@XZ.T
    y=p[:,1]
    out=[]
    for h in levels:
        d=abs(y-h)
        sub=d<band+.029
        reach=np.maximum(d[sub]-band,0.)
        g=np.max(a[sub]-1.52*reach[:,None],axis=0,initial=minimum)
        g=np.maximum(g,(np.roll(g,2)+np.roll(g,-2))*.506)
        out.append(np.min((g+pad)[:,None]*DIRECTIONS,axis=0))
    return A(out)

def pressure(skin,wide,pull,folds,h):
    # Two deformable layers integrated together in the lumbar frame.
    # Tensile force spreads around the entire sash. Normal contact
    # transfers the load to gathers and back to the band at each step.
    cloth=skin+wide+folds
    band=skin+wide+.018
    local=.005+.0015*(1+np.sin(8*ANG+.31))
    local*=1.-.49*soft(2.61,3.25,pull)
    slack=skin+wide+folds
    for step in range(22):
        force=.0008*pull*soft(0,12,step)
        c0=.17*(slack-cloth)
        t0=.28*(np.roll(band,1,1)+np.roll(band,-1,1)-2*band)-force
        t0+=.10*(np.roll(band,1,0)+np.roll(band,-1,0)-2*band)
        band+=t0
        cloth+=c0
        x=np.maximum(0.,cloth+local-band)
        cloth-=.64*x
        band+=.36*x
        cloth=np.maximum(skin+.0035,cloth)
        band=np.maximum(cloth+local,band)
    return cloth,band

def torso(form,d):
    # The rising thigh bears the lower turn from beneath. The pressure
    # propagates up the same warp rows as the belt, lifting both layers.
    h=H+form.lift*soft(.21,.066,H)
    skin=support(form.spine,h,.008)
    height=h[:,None]
    full=.014+.053*(d['width']-.86)
    slack=full+.018*np.exp(-((height-.079)/.046)**2)
    pleats=(.0038*np.cos(9*ANG-.83*height)+.003*np.sin(13*ANG+5*height)+.002*np.sin(6*ANG-7*height))
    rad=skin+slack+pleats
    # The shoulder crest runs out from the straight neck opening.
    crest=np.hypot(.090*np.cos(ANG),.112*np.sin(ANG))
    for j in range(6):
        x=.102+min(1.,j/3)*.095
        z=.101+min(1.,j/4)*.022
        arc=1./np.hypot(XZ[:,0]/x,XZ[:,1]/z)
        rad[j]=np.maximum(arc,skin[j]+.007)
    depth=(d.get('belt_width',.068)/2)*d['belt']*(1.+.116*np.cos(3*ANG-.48))
    # Wider sashes accumulate slack at the gathered upper turn.
    woven=soft(.033,.058,d.get('belt_width',.060))
    shift=.008*np.sin(ANG-.4)+.004*np.sin(2*ANG+.2)
    wrap=(height-form.lift-shift)/depth
    inclusion=soft(2.05,1.14,abs(wrap))
    cloth,band=pressure(skin,slack,d['pull'],pleats,height)
    rad=rad*(1-inclusion)+cloth*inclusion
    if d.get('wrist',0.) or d.get('knot',0.):
        # Spread the release above a narrow band over a taller zone.
        fade=soft(.205,.11,height)*soft(.026,.074,abs(height-shift))
        fade[[0,-1]]=0.
        for _ in range(8):
            rad+=.24*fade*(np.roll(rad,-1,0)+np.roll(rad,1,0)-2*rad)
            rad=np.maximum(rad,skin+.0035)
    # Reserve additional warp above the upper edge. The belt presses
    # against the underside of the overhang during integration.
    extra=height-form.lift-shift-depth
    roll=soft(-.002,.026,extra)*soft(.099,.029,extra)
    volume=woven*roll*(.013+.006*np.sin(8.*ANG+11.*height)+.004*np.sin(13.*ANG))
    rad+=volume
    suit=rad[:,:,None]*DIR+height[:,:,None]*Y
    suit[:,:,1]-=.52*volume
    # Cut a shallow slit at the front of the two panels. Its centre
    # drops with flexion to clear the underside of the chin.
    head=form.v[form.w.labels==5]
    flex=soft(.410,.326,head[:,1].min())
    for i in range(14):
        a=soft(.45,.948,np.cos(ANG))
        k=soft(.188,.427,H[i])
        suit[i,:,1]-=(.052+.070*flex)*a*k
        suit[i,:,2]+=(.019-.003*flex)*a*k
        if i<3:
            suit[i,:,0]*=(.70+.1*i)
            suit[i,:,2]-=.013*(1-i/3.)*np.sin(ANG)**2
        suit[i,:,1]-=.008*soft(.0,.8,-np.cos(ANG))*k
    # The cervical column can emerge in front of the thorax. Enlarge
    # the slit only on that side, using the moving head and neck centres.
    if d.get('outer')==2:
        neck=form.v[form.w.labels==4].mean(0)
        bowed=max(soft(.491,.439,head[:,1].mean()),soft(.021,.065,abs(head[:,0].mean())))
        for i in range(12):
            load=bowed*soft(.24,.374,H[i])*soft(-.35,.46,np.cos(ANG))
            suit[i,:,0]+=load*(neck[0]+.022*np.sin(ANG))
            suit[i,:,2]+=load*.019
    # Allow the underside to leave the rib cage cleanly.
    for i in range(15,25):
        strip=suit[i,:,0]
        val=.183-.007*soft(17,24,i)
        strip[:]=np.sign(strip)*(-np.logaddexp(-120*abs(strip),-120*val)/120)
    # Sample the solved band in material space. The two thin turns
    # share a tension field. A narrow lip runs diagonally over the first.
    v=np.linspace(-1.,1.,13)[:,None]
    y=shift+depth*v+form.lift
    def interp(a):
        return np.stack([np.interp(y[:,j],h[::-1],a[::-1,j]) for j in range(N)],1)
    snug=soft(2.61,3.25,d['pull'])
    radius=interp(band)+.0022+.0017*np.sin(9*v+.81*np.sin(ANG*3))
    if snug:radius-=.69*snug*(.0022+.0017*np.sin(9*v+.81*np.sin(ANG*3)))
    radius+=.005*np.exp(-((v-.30*np.sin(ANG+.43))/.16)**2)
    # A bias fold and two asymmetric lips move with the wrapped cloth.
    if woven:
        slip=.17*np.sin(3*ANG+.67)+.11*np.sin(5*ANG+.4*v)
        rib=np.exp(-((v+.39-slip)/.21)**2)
        lip=np.exp(-((v-.46+.23*np.cos(ANG-.85))/.186)**2)
        ridge=.0098*rib+.0078*lip+.0022*(1.+np.sin(9*v-2.7*ANG))
        y+=woven*(.0018*np.sin(5*ANG+2.4*v)+.0027*np.sin(3*ANG-.6*v))
        radius=np.maximum(radius,interp(rad)+.0032)+woven*ridge
    knot=(np.arange(N)-N+6.)
    variant=int(d.get('knot',0))
    if not variant:
        radius+=.015*np.exp(-((knot-.5*v)/1.85)**2)*(.85+.15*np.cos(7*v))
    else:
        k0=(66.,66.,69.,63.)[variant]
        knot=(np.arange(N)-k0+36)%72-36
        ridge=np.exp(-((knot-1.14*v)/.81)**2)
        cross=np.exp(-((knot+.78*v)/.65)**2)
        radius+=.006*np.exp(-(knot/2.3)**2)+.010*ridge+.005*cross
        y+=.004*np.exp(-(knot/2.4)**2)*np.sin(2*knot+.6*v)
    belt=radius[:,:,None]*DIR+y[:,:,None]*Y
    return suit,belt

def sleeve(form,side,root,d):
    (sh,e),(g,w)=form.sleeves[int(side>0)]
    elbow=.5*(e+g)
    axis=unit(elbow-sh)
    wrist=unit(w-elbow)
    rot=align(A([side,0.,0.]),axis)
    cross=rot@Y
    fore=rot@Z
    mix=.74*soft(.12,.72,axis[2])
    cross=unit((1-mix)*cross+mix*(align(-Y,axis)@A([side,0.,0.])))
    fore=side*np.cross(axis,cross)
    a=TAU*np.arange(len(root))/len(root)
    ct,st=np.cos(a),np.sin(a)
    flow=.006*np.cos(3*a+.34)+.003*np.sin(7*a-.9)
    bend=soft(.64,.15,axis@wrist)
    rad=.078+flow
    # Keep the opening upstream of a strongly flexed elbow.
    along=d['sleeve']*(.212-.048*bend+.036*ct-.012*st)
    tip=sh+axis*along[:,None]+(ct*rad)[:,None]*cross+(st*rad)[:,None]*fore
    low=.5-.5*ct
    flex=soft(.05,.78,axis[2])
    tip[:,1]-=.009+.037*low+.009*max(0.,1.+axis[1])
    tip+=.012*flex*st[:,None]*fore
    tip[:,2]+=.010*flex*low+.020*flex*st*low
    limit=.204-.063*soft(.084,.16,tip[:,2])
    tip[:,0]=side*(np.logaddexp(155*limit,155*side*tip[:,0])/155)
    # Map each ray through the elbow hinge only once. The inside of
    # the sleeve shortens as the forearm comes forward.
    front=soft(9.,17.,np.arange(len(a)))*soft(31.,22.,np.arange(len(a)))*flex
    tip[:,2]+=front*.013
    tip[:,1]-=.015*soft(-.1,.52,ct)*flex
    tip[:,0]-=side*.012*soft(.36,1.,ct)
    tip[:,0]+=side*.012*soft(-.35,-.85,ct)*flex
    result=[]
    for t in np.linspace(0.,1.,CUFF+1)[1:]:
        arc=np.sin(np.pi*t)
        edge=(1-t)*root+t*tip
        edge+=arc*(.022*ct[:,None]*Y+.030*st[:,None]*fore)
        edge[:,0]+=side*arc*(.015+.016*ct)
        edge[:,2]+=.009*st*arc*flex
        edge[:,0]+=side*arc*(.015-.006*ct)
        taper=soft(.10,-.53,ct)
        edge[:,0]-=side*arc*(.030+.010*ct)*taper
        edge[:,2]+=.012*flex*st*taper
        edge[:,2]-=.025*arc*np.exp(-((a-5.28)/.52)**2)
        edge[:,2]+=.008*arc*st*low
        edge[:,2]+=front*((1.-t)*root[:,2]+t*tip[:,2]-edge[:,2])
        edge[:,0]+=side*arc*.007*soft(-.2,-.96,ct)
        under=soft(30,35,np.arange(len(a)))*soft(44,39,np.arange(len(a)))
        edge[:,0]+=(under*flex)*((1-t)*root[:,0]+t*tip[:,0]-edge[:,0])
        result.append(edge)
    r=np.concatenate([root[None],result])
    for _ in range(5):
        r[1:-1]=.36*r[1:-1]+.17*(r[2:]+r[:-2])+.15*(np.roll(r[1:-1],1,1)+np.roll(r[1:-1],-1,1))
    for _ in range(6):
        r[-1]=smooth(r[-1])
    return r[1:]


def fall_front(a,u):
    d0=0.
    for z,s,amp in [(-1.26,.08,.021),(-.82,.30,.028),(-.38,-.22,.033),(.05,.22,.022),(.47,.063,.036),(1.16,-.25,.029)]:
        q=a-z-s*(u-.47)
        d0+=amp*np.exp(-(np.arctan2(np.sin(q),np.cos(q))/.105)**2)
    return d0

def skirt(form,d,base,floor,seat):
    y0=form.c[1]-floor
    u=np.linspace(0.,1.,DOWN+1)[1:,None]
    lo=base.copy()
    lo-=form.c
    lo=lo@form.yaw
    drop=d['drop']-.09+d['hem']*np.cos(ANG*3-.45)
    y=lo[:,1]-u*drop
    roll=np.maximum(.0,-y-y0+.038)
    y+=roll+.006*u*np.sin(4*ANG+u)-.025*soft(.0,.043,roll)+.011*np.sin(roll*59+ANG*3)*soft(.0,.043,roll)
    y=np.maximum(y,-y0+.003+.003*(1+np.sin(64*roll+ANG*3)))
    # Support the cloth on knees, shins and the front of the foot.
    levels=np.linspace(y.min()-.03,y.max()+.03,50)
    shell=support(form.legs,levels,.016,minimum=.082,band=.021)
    # Anticipate heel contact with a bounded slope through the vertical
    # profile. A single isolated bin must not jerk an entire row.
    for i in range(1,len(shell)):
        shell[i]=np.maximum(shell[i],shell[i-1]-1.27*(levels[i]-levels[i-1]))
    for i in range(len(shell)-2,-1,-1):
        shell[i]=np.maximum(shell[i],shell[i+1]-1.27*(levels[i+1]-levels[i]))
    shell=np.maximum(shell,smooth(shell,3,True)+.002)
    if not seat and y0<.83:
        # A hanging span touches the calf before it reaches the heel.
        # Compute a one-sided rolling envelope of the actual leg support
        # in the lumbar frame. Carry the tangent toward the ground rather
        # than tucking the hem back underneath the raised foot.
        depth=soft(.79,.665,y0)*soft(.26,.356,-form.legs[:,2].min())
        reach=soft(.48,.90,-np.cos(ANG))*depth
        high=levels[:,None]+y0
        delta=levels[:,None]-levels[None,:]
        turn=np.sqrt(delta**2+.105**2)-.105
        loss=np.where(delta>=0,.87*turn,.085*turn)
        foot=shell.copy()
        foot*=soft(.345,.269,levels[:,None]+y0)
        bridge=np.max(foot[None,:,:]-loss[:,:,None],axis=1)
        for _ in range(3):
            bridge=.58*bridge+.21*(np.roll(bridge,-1,1)+np.roll(bridge,1,1))
        extra=.014-.017*soft(.20,.018,high)
        shell+=reach*soft(.51,.31,high)*np.maximum(0.,bridge+extra-shell)
    radius=np.stack([np.interp(y[:,j],levels,shell[:,j]) for j in range(N)],1)
    standing=.182+.058*soft(0.,.69,u)+.124*(d['width']-.90)
    ripple=(.010*np.cos(7*ANG-.48*u)+.007*np.sin(11*ANG+1.22*u)+.004*np.cos(4*ANG+.8*u))
    rad=np.maximum(radius+.004,standing+ripple)
    fall=np.zeros_like(rad)
    for start,slope,size in [(-2.82,.17,.023),(-2.1,.34,.023),(-1.27,-.15,.029),(-.94,.14,.027),(-.42,.25,.039),(.22,.13,.034),(.76,-.12,.030),(1.26,.2,.027),(2.01,.23,.034),(2.67,-.31,.024)]:
        a=ANG-start-u*slope-.08*np.sin(u*3.+start)
        fall+=size*np.exp(-np.abs(np.arctan2(np.sin(a),np.cos(a))/.105)**1.38)
    rad+=.34*(.022+ripple)*soft(0.,.28,u)+fall*soft(.0,.34,u)*(.32/d['weight'])**.35
    rad+=roll*(.54+.07*np.sin(ANG*5))
    rad+=.004*soft(.0,.06,roll)*np.sin(roll*62+ANG)
    r0=np.hypot(lo[:,0],lo[:,2])
    rad=np.maximum(radius,r0+soft(.0,.18,u)*(rad-r0))
    xyz=rad[:,:,None]*DIR+y[:,:,None]*Y
    pos=xyz@form.yaw.T+form.c
    if seat:
        # Gather the posterior panel along the top of the seat then let
        # the remaining length drop vertically from its front edge.
        # Reparameterise the drape round the front of the block instead
        # of collapsing the rear half onto a single plane.
        hy=pos[:,:,1]-seat
        seated=soft(.0,-.17,form.c[2])
        side=np.sin(ANG)
        front=np.cos(ANG)
        baseh=lo[:,1].mean()+y0+floor-u*(d['drop']-.090)-seat
        same=soft(.14,.052,baseh)
        hy=hy*(1-same)+baseh*same
        fall=soft(.039,-.066,baseh)
        # A single ordered ellipse takes the slack under both thighs.
        # Distribute folds across its circumference rather than clipping
        # the back vertices into the front ones.
        zc=max(-.011,form.c[2])
        free=.217+.013*np.sin(7*ANG+u)+.006*np.sin(11*ANG+2*u)
        pools=np.maximum(0.,.030-(hy+seat))
        free=free+.22*pools*(1+.1*np.sin(5*ANG))
        # Keep a few pressure ridges below each kneecap, broadening
        # the falls at the floor. The seat leaves the rear panel quiet.
        free+=fall*(.72*fall_front(ANG,u)+.002*np.sin(52*pools+ANG*5)*soft(0,.08,pools)*soft(0.,.61,front))
        x=free*side
        z=zc+(.008+free)*front
        pos[:,:,0]+=fall*(x-pos[:,:,0])
        pos[:,:,2]+=fall*(z-pos[:,:,2])
        support_y=seat+.005+.009*np.clip((hy+.08)/.10,0.,1.)+np.minimum(0.,hy+.08)*1.37
        rear=.94+.06*soft(.91,.51,front)
        pos[:,:,1]=hy+seat+rear*np.maximum(0.,support_y-seat-hy)
        pos[:,:,1]+=pools-.020*soft(.0,.049,pools)+.006*soft(.0,.041,pools)*np.sin(59*pools+3*ANG)
        pos[:,:,1]=np.maximum(pos[:,:,1],floor+.004)
        band=soft(.24,.15,baseh)*soft(-.193,-.095,baseh)
        # Allow the skirt to bridge the seat corner at the outside of
        # the knees. Keep rows ordered in depth at both lateral folds.
        band[[0,-1]]=0.
        for _ in range(4):
            p=(.46*pos+.27*(np.roll(pos,1,0)+np.roll(pos,-1,0)))
            pos+=band[:,:,None]*(p-pos)
        pos[:,:,1]=np.maximum(pos[:,:,1],floor+.004)
    return pos

def binding():
    neighbors=[set() for _ in KEEP]
    for a,b in zip(FACES.ravel(),np.roll(FACES,1,axis=1).ravel()):
        neighbors[a].add(b)
        neighbors[b].add(a)
    ix=KEEP-N*ROWS
    span=ix%60
    row=KEEP//N
    dr=ix%720//60
    weights=np.where(ix>=0,soft(10,19,span)*soft(46,38,span)*soft(12,10,dr),
                     soft(10,15,row)*soft(24,19,row)*soft(8,4,abs(KEEP%36-18)))
    focus=np.where(weights>0)[0]
    pairs=np.array([sorted(neighbors[i])+[i]*(6-len(neighbors[i])) for i in focus])
    return focus,pairs,weights[focus,None]

FOCUS,ADJ,RELAX=binding()


def cuffs(form,robe,outer):
    # Contact-limited settling in the direction of gravity. Sample the
    # original triangle surface, not a cylinder around a guessed bone.
    if outer==2:return
    skin=surf(form.b,form.w.faces)
    for j,side in enumerate([-1,1]):
        if outer and side==1:continue
        mesh=robe[-1440+j*720:][:720].reshape(12,60,3)
        dist=np.array([skin.find_nearest(point)[3] for point in mesh.reshape(-1,3)]).reshape(12,60)
        u=np.linspace(1./12.,1.,12)[:,None]
        a=TAU*np.arange(60)[None,:]/60
        st,ct=np.sin(a),np.cos(a)
        free=soft(.08,.88,u)
        up=soft(-.46,.76,ct)
        ridges=np.exp(-((a-1.12-.36*u)/.234)**2)+.68*np.exp(-((a-4.97+.21*u)/.19)**2)
        delta=np.zeros_like(mesh)
        delta[:,:,0]=-side*free*(.025*up+.005*np.cos(5*a))
        delta[:,:,1]=-free*(.011+.020*up+.012*st**2+.014*np.sin(3*a-.3))
        delta[:,:,2]=free*st*(.025*ridges-.014)
        delta=delta@form.r.T
        ds=np.linalg.norm(delta,axis=-1)
        gain=np.clip((dist-.008)/(ds+.00001),0.,1.)
        for _ in range(3):
            q=np.pad(gain,((1,1),(0,0)),mode='edge')
            gain=np.minimum(gain,.2*(gain+np.roll(gain,1,1)+np.roll(gain,-1,1)+q[2:]+q[:-2]))
        mesh+=gain[:,:,None]*delta

def sew(form,d,floor,seat):
    form.lift=0.
    if seat:
        thighs=form.v[np.isin(form.w.labels,[56,60])]
        depth=np.max(thighs[:,2])
        form.lift=.061*soft(.128,.318,depth)
    suit,belt=torso(form,d)
    upper=suit@form.r.T+form.c
    lower=skirt(form,d,upper[-1],floor,seat)
    # In a deep bow, transport the last rows of the torso into the
    # hanging section over a finite distance to avoid a hinge singularity.
    lean=soft(.36,.74,form.r[2,1])
    if lean:
        stack=np.concatenate([upper,lower])
        for _ in range(20):
            stack[33:44]+=.194*lean*(stack[32:43]+stack[34:45]-2*stack[33:44])
        upper,lower=stack[:len(upper)],stack[len(upper):]
    sleeves=[]
    for side,idx in zip((-1,1),ROOTS):
        root=suit.reshape(-1,3)[idx]
        sleeves.append(sleeve(form,side,root,d).reshape(-1,3)@form.r.T+form.c)
    robe=np.concatenate([upper.reshape(-1,3),lower.reshape(-1,3)]+sleeves)[KEEP]
    # The opening can meet a wide, angled neck. At contact, slide the
    # neckline away from the cervical axis over an angular neighbourhood.
    # Keep the already clear boundary unchanged.
    nfaces=12*N
    neck_faces=form.w.faces[(form.w.labels[form.w.faces]==4).any(axis=1)]
    neck=surf(form.b,neck_faces)
    collar=FACES[:nfaces]
    for trial in range(4):
        pairs=surf(robe[:collar.max()+1],collar).overlap(neck)
        if not pairs:break
        touched=KEEP[collar[np.array(pairs)[:,0]]].ravel()%N
        dif=np.abs((np.arange(N)[:,None]-touched[None,:]+N/2)%N-N/2)
        strength=np.exp(-(dif.min(1)/5.2)**2)
        angle=KEEP%N
        v=KEEP//N
        gain=strength[angle]*soft(7.,.0,v)
        robe+=.0045*gain[:,None]*(DIR[angle]@form.r.T)
    if seat:
        side_seam=KEEP>=N*ROWS
        rel=(robe[side_seam]-form.c)@form.r
        rel[:,0]+=np.sign(rel[:,0])*.026*soft(.256,.17,abs(rel[:,0]))*soft(.182,.098,rel[:,1])*soft(0.,.05,form.lift)
        robe[side_seam]=rel@form.r.T+form.c
    for _ in range(31):
        robe[FOCUS]+=RELAX*(robe[ADJ].mean(1)-robe[FOCUS])
    cuffs(form,robe,d.get("outer",0))
    if d.get('knot',0.) and not d.get('wrist',0.):
        edge=robe[-1440:].reshape(2,12,60,3)
        for _ in range(7):
            p=np.pad(edge,((0,0),(1,1),(0,0),(0,0)),mode='edge')
            edge[:,7:]+=.157*(p[:,9:]+p[:,7:-2]+np.roll(edge[:,7:],1,2)+np.roll(edge[:,7:],-1,2)-4*edge[:,7:])
    # Let the ends follow the solved skirt, with tension only at the tie.
    skirt_rows=np.concatenate([upper,lower])
    sash=belt@form.r.T+form.c
    knot=[]
    for sign,length in [(-1,18),(1,15)]:
        rows=skirt_rows[27:27+length]
        idx=66+sign*1.35
        slide=np.linspace(0.,1.,length)[:,None]
        x=idx+sign*.52*slide+np.linspace(-1.,1.,5)[None,:]*(.82+.14*slide)
        variant=int(d.get('knot',0))
        if variant:
            k0=(66.,66.,69.,63.)[variant]
            edge=np.linspace(-1.,1.,5)[None,:]
            s=soft(.0,.54,slide)
            spread=.96+.56*s
            if variant==2:spread=.97-2.88*s+.51*slide
            if variant==3:spread=.94+(.47 if sign<0 else 3.74)*soft(.08,.86,slide)
            x=k0+sign*spread+.4*slide*np.sin(4.*slide)+edge*(.62+.16*slide)
        a=np.floor(x).astype(int)
        u=(x-a)[:,:,None]
        a%=N
        j=np.arange(length)[:,None]
        gr=rows[j,a]*(1.-u)+rows[j,(a+1)%N]*u
        n=((DIR[a]*(1-u)+DIR[(a+1)%N]*u) if seat else DIR[a])@form.yaw.T
        if lean:
            n=(1-lean)*n+lean*(DIR[a]@form.r.T)
        dist=.018+.027*soft(.76,.27,slide)+.003*np.cos(3.1*x+.24*j)
        if variant:
            n=(DIR[a]*(1-u)+DIR[(a+1)%N]*u)@form.r.T
            dist+=.003*edge*np.sin(7*slide)
            if variant==2 and sign==1:
                dist+=.026*soft(.0,.16,slide)*soft(.88,.35,slide)
            if variant==3 and sign==1:
                dist+=.034*np.sin(np.pi*slide)
        tail=gr+n*dist[:,:,None]
        if variant==3 and sign==1:
            tail[:,:,1]+=.087*slide+.008*np.sin(2*np.pi*slide)
        start=sash[9,a[0]]*(1.-u[0])+sash[9,(a[0]+1)%N]*u[0]
        if seat:
            tail[:,:,1]+=.009*soft(.0,.060,form.lift)
            tail+=n*.018*soft(.0,.060,form.lift)
        tail[0]=start+n[0]*.004
        tail[1]=(tail[0]+tail[2])*.5+n[1]*.003
        if not seat:
            tail[1:]=smooth(tail[1:],4,True)
            tail[1:]+=lean*n[1:]*.017
        knot.append(tail.reshape(-1,3))
    if d.get('wrist',0.)>0.:
        from sleeves import extend
        robe=extend(form,robe,d['wrist'],d.get('cuff',1.))
    return robe,np.concatenate([sash.reshape(-1,3)]+knot)

def surf(v,q):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(v.tolist(),q.tolist(),all_triangles=(q.shape[1]==3))

def build(w,b,d,floor,seat):
    parts=[]
    for v in b:
        form=Form(w,v)
        parts.append(sew(form,d,floor,seat))
    g,belt=[A(k,dtype=np.float32) for k in zip(*parts)]
    _,bf,bt=grid(13,N)
    bf=bf.reshape(-1,4)
    bt=bt.reshape(-1,4,2)
    start=N*13
    for length in [18,15]:
        _,f,t=grid(length,5,start,False)
        bf=np.vstack([bf,f.reshape(-1,4)[:,::-1]])
        bt=np.vstack([bt,t.reshape(-1,4,2)[:,::-1]])
        start+=length*5
    rf,rt=FACES,UV
    if d.get('wrist',0.)>0.:
        from sleeves import layout
        rf,rt=layout()
    return {'robe':(g,rf,rt),'belt':(belt,bf,bt)}

def put(path,data,**kw):
    for name,(v,q,t) in data.items():
        kw[name+'_vertices']=v.astype(np.float32)
        kw[name+'_faces']=q.astype(np.int32)
        kw[name+'_uv']=t.astype(np.float32)
    with Path(path).open('xb') as fp:
        np.savez_compressed(fp,**kw)
