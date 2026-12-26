"""A free-edged second layer with explicit warp, weft and bias constraints."""
import numpy as np
from loom import Fabric, ease, length, dot
from wear import surf
from cloth import fabric
from outer import drape,dimensions,ROWS,COLS,FOLD

def norm(v):
    return np.sqrt((v*v).sum(-1,keepdims=True)+1e-14)

def average(p):
    q=np.pad(p,((1,1),(1,1),(0,0)),mode='edge')
    return .25*(q[1:-1,2:]+q[1:-1,:-2]+q[2:,1:-1]+q[:-2,1:-1])

def diffuse(p,n):
    for _ in range(n):p=.34*p+.66*average(p)
    return p

class Sheet:
    def __init__(self,seed,d):
        self.d=d
        self.thick,self.gsm,self.bend=fabric(d,True)
        self.stiff=np.clip(self.bend*(.32/self.gsm)**.5,.26,1.72)
        self.veil=d['outer']==2
        self.size=np.array([d['outer_width'],d['outer_drop']])
        self.seed=seed.reshape(-1,ROWS,COLS,3).astype(float)
        self.u,self.v=np.meshgrid(np.linspace(-1.,1.,COLS),np.linspace(0,1,ROWS))
        self.u=self.u[:,:,None];self.v=self.v[:,:,None]
        # The pressure over the crown or the loaded shoulder is the
        # main support, not the free outer edge.
        a=np.abs(self.u)
        free=ease(.12,.51,a)+ease(.11,.40,self.v)
        if self.veil:self.free=.17+.83*np.minimum(1.,free)
        else:self.free=.22+.78*ease(.018,.28,np.abs(self.v-FOLD/(ROWS-1))+.25*(1.-a))
        self.links=[]
        dy,dx=self.size[::-1]/[ROWS-1,COLS-1]
        for h,k,stiff,l in ((0,1,.62,dx),(1,0,.62,dy),(1,1,.23,np.hypot(dx,dy)),(1,-1,.23,np.hypot(dx,dy))):
            left=np.s_[:ROWS-h,max(0,-k):COLS-max(0,k)]
            right=np.s_[h:,max(0,k):COLS-max(0,-k)]
            ref=np.median(norm(self.seed[(slice(None),*right)]-self.seed[(slice(None),*left)]),0)
            self.links.append((left,right,stiff,(.70*ref+.30*l if self.veil else .54*ref+.46*l)))
    def elastic(self,p):
        force=np.zeros_like(p)
        for a,b,stiff,rest in self.links:
            d=p[b]-p[a]
            f=stiff*np.clip(1.-rest/norm(d),-.63,.82)*d
            force[a]+=f;force[b]-=f
        lap=average(p)-p
        return .37*force+.092*lap-.133*self.stiff*(average(lap)-lap)
    def tensile(self,p):
        # Project each mean geodesic length. Smoothed gradients spread
        # the force across the panel rather than stretching a corner.
        for axis,desired in zip((1,0),self.size):
            tangent=np.diff(p,axis=axis)
            dist=norm(tangent)
            error=desired-dist.sum(axis).mean()
            direction=tangent/dist
            grad=np.diff(-direction,axis=axis,prepend=0.,append=0.)
            force=diffuse(grad,3 if self.veil else 7)*self.free
            if not self.veil and axis==0:
                force*=.44+.72*ease(.32,.86,np.cos(1.50+(self.u+1.)*np.pi))
            work=(force*grad).sum()/p.shape[1-axis]
            p+=np.clip(.51*error/max(work,.0001),-.01,.01)*force
    def frame(self,g,delta,vel,surfaces,floor,seat):
        # Contact half-spaces determined on the actual moving surfaces.
        points=g.reshape(-1,3)
        closest=None
        for tree in surfaces:
            q=np.array([tree.find_nearest(tuple(t))[0] for t in points])
            dist=length(points-q)
            if closest is None:closest=q;gap=dist
            else:
                mask=dist<gap
                closest[mask]=q[mask];gap[mask]=dist[mask]
        n=((points-closest)/gap[:,None]).reshape(g.shape)
        gap=gap.reshape(ROWS,COLS,1)
        weight=self.free
        load=np.zeros_like(g)
        load[:,:,1]=-9.81/24**2
        u=self.u;v=self.v
        if self.veil:
            # A bias selvedge has residual curvature. Carry it over the
            # crown, then let the loose edge turn back beside the cheek.
            edge=np.exp(-v/.056)
            rim=np.exp(-((v-.069)/.046)**2)
            wings=ease(.33,.86,abs(u))
            flank=ease(.78,.38,v)*ease(.05,.28,v)
            load[:,:,0:1]-=(.006+.015*flank)*np.sign(u)*wings
            load[:,:,2:]+=(.020*rim-.021*edge)*ease(.11,.55,abs(u))
            load[:,:,0:1]+=np.sign(u)*(.009*edge-.007*rim)
            load-=.014*n*ease(.148,.025,gap)
            # Trace four broad windings in material space. The folds
            # differ in origin, curvature, depth and release point. This
            # preserves a quiet section between two loaded warp lines.
            bias=self.d.get('pin',0.)
            trail=np.zeros_like(u)
            for side,slip,radius,height,start,end in [
                    (-.38,-.125,.065,.065,.35,1.14),
                    (-.118,-.092,.047,.080,.24,.94),
                    (.093,.138,.058,.069,.29,1.19),
                    (.323,.172,.076,.071,.39,1.07)]:
                mark=side+slip*(v-.5)+.11*bias*(v-.40)+.026*np.sin(v*5.+side*6.+bias)
                t=(u-mark)/radius
                lane=ease(start,start+.20,v)*ease(end,end-.24,v)
                trail+=height*lane*(np.exp(-t*t)-.32*np.exp(-((t-1.47)/1.22)**2))
            trail*=ease(.32,.60,v)*(.74+.21*np.sin(9*u+3.*bias+3*v))
            load[:,:,2:]-=trail
            load[:,:,1:2]-=.31*trail*ease(.35,.92,v)
            nape=np.exp(-((v-.40)/.127)**2-(u/.22)**2)
            load[:,:,2:]+=.002*nape
            load[:,:,2:]-=.006*np.exp(-((v-.476)/.101)**2-((abs(u)-.164)/.077)**2)
            load[:,:,1:2]+=.004*nape
            load[:,:,2:]-=.021*nape*np.exp(-((abs(u)-.121)/.051)**2)
            # Gravity hangs material clear of the wrist after contact.
            # Penalise curvature along the long free side, not its cross fall.
            outer=ease(.50,.78,abs(u))*ease(.12,.37,v)
            load[:,:,0:1]+=outer*.23*diffuse(average(g)-g,2)[:,:,0:1]
            # Couple azimuthal tension to the direction of the falling edge,
            # allowing a soft rollover instead of a stiff flared cuff.
            roll=np.exp(-((v-.045)/.036)**2)-np.exp(-(v/.037)**2)
            load[:,:,2:]+=.019*roll*ease(.34,.59,abs(u))
            load[:,:,0:1]+=.012*np.sign(u)*roll*ease(.34,.59,abs(u))
            strand=ease(.47,.79,abs(u))*ease(.07,.30,v)*ease(.88,.62,v)
            load[:,:,0:1]-=.009*strand*np.sign(u)
            # The arm bears the side panel. Spread the contact reaction
            # toward shoulder and wrist and maintain a hanging tangent
            # beyond the last point of support. Measure each side separately.
            flank=ease(.31,.55,abs(u))*ease(.015,.21,v)*ease(1.0,.77,v)
            fair=g[:,:,0:1].copy()
            for sign in (-1.,1.):
                ids=(sign*u[:,:,0]>.22)
                y=g[ids][:,1]
                x=g[ids][:,0]*sign
                yy=np.linspace(y.min(),y.max(),48)
                outline=np.array([np.max(x-1.4*abs(y-h)) for h in yy])
                for j in range(46,0,-1):
                    outline[j]=max(outline[j],outline[j+1]-.0028)
                for _ in range(28):
                    outline[1:-1]=.5*outline[1:-1]+.25*(outline[2:]+outline[:-2])
                h=np.interp(y,yy,outline)
                w=ease(.129,.021,abs(h-x))
                fair[ids,0]=sign*(x+w*(h-x))
            load[:,:,0:1]+=.74*flank*(fair-g[:,:,0:1])
            load[:,:,2:]+=.021*roll*ease(.13,.48,abs(u))
            load[:,:,1:2]+=.006*np.cos(14.*u-.5)*ease(.61,1.,v)
        else:
            a=1.50+(.5*u+.5)*(2*np.pi-.006)
            a-=.34*(np.sin(a)-np.sin(1.50))
            c=np.cos(a);s=np.sin(a)
            front=ease(.45,.91,c)
            radial=np.concatenate([s,0*c,c],axis=2)
            fall=ease(.24,.55,v)
            crest=9.*a+1.25*np.sin(3.*a+.55)+3.4*v
            load-=.018*radial*ease(.014,.086,gap)
            load-=.012*n*ease(.155,.029,gap)
            load+=radial*(.014*np.sin(crest)+.006*np.sin(17.*a-4.1*v))*fall
            arm=ease(.27,.83,s)*ease(.26,.51,v)*ease(.97,.71,v)
            load[:,:,1:2]-=.017*arm
            load-=radial*.016*arm
            if seat>floor:
                # Resolve the lap as two supports. Inside the gap the
                # weft sags until contact, while the free warp falls.
                level=g[:,:,1:2]-floor
                seated=ease(1.37,1.07,g[:,:,1].max()-floor)
                thigh=seated*front*ease(.69,.49,level)*ease(.16,.38,level)
                valley=np.exp(-((a-2*np.pi)/.116)**2)
                knees=np.exp(-((abs(a-2*np.pi)-.246)/.115)**2)
                load[:,:,1:2]+=thigh*(.019*knees-.036*valley-.012)
                load+=thigh*radial*(.014*knees-.021*valley)
                load+=.016*radial*front*fall*np.sin(15*a+1.8*v+np.sin(5*a))
                load-=.021*n*thigh*ease(.08,.022,gap)
        load*=weight*(self.gsm/.32)**.24
        x=g+delta+.29*vel
        for j in range(16):
            # Substep the stronger bending impulse on heavy outer cloth.
            # Otherwise alternating curvature at the elbow gets amplified.
            count=2 if self.stiff>1.12 else 1
            if count==1:
                x+=self.elastic(x)+load/13.+(.021+.125*(1-weight))*(g-x)
            else:
                for _ in range(count):
                    x+=(self.elastic(x)+load/13.+(.021+.125*(1-weight))*(g-x))/count
            if self.veil:
                # Distributed bending through the nape avoids a horizontal
                # shadow at the lower edge of a small contact patch.
                z=x[:,:,2:3]
                z[4:-4]+=.096*nape[4:-4]*(z[8:]+z[:-8]-2*z[4:-4])
                side=x[:,:,0:1]
                for band in (4,8,13):
                    bend=side[2*band:]+side[:-2*band]-2*side[band:-band]
                    side[band:-band]+=.024*outer[band:-band]*bend
                for band in (4,9,14):
                    middle=side[:,band:-band]
                    bow=side[:,2*band:]+side[:,:-2*band]-2*middle
                    middle+=.016*outer[:,band:-band]*bow
                # Couple the return over the triceps to the cloth before
                # and after it, across the bias rather than across the neck.
                margin=outer[6:-6,6:-6]
                centre=side[6:-6,6:-6]
                k=side[12:,12:]+side[:-12,:-12]+side[12:,:-12]+side[:-12,12:]
                centre+=.021*margin*(k-4.*centre)
                side+=.082*flank*ease(.17,.038,abs(fair-side))*(fair-side)
            elif j%2:
                x[2:-2]+=.10*(x[4:]+x[:-4]-2*x[2:-2])*ease(.04,.24,abs(v[2:-2]-.22))
            if j%2:self.tensile(x)
            if not self.veil and seat>floor:
                x[:,:,1:2]+=.064*ease(.71,.97,v)*(np.pad(x[:,4:,1:2],((0,0),(0,4),(0,0)),mode='edge')+np.pad(x[:,:-4,1:2],((0,0),(4,0),(0,0)),mode='edge')-2*x[:,:,1:2])
                x[1:-1]+=.16*(x[2:]+x[:-2]-2*x[1:-1])*ease(.037,.23,abs(v[1:-1]-.22))
            if not self.veil:
                # Sliding contact between the two ends on the supporting
                # arm. Friction acts across the wrap, not along the warp.
                seam=x[:,-1]-x[:,0]
                pull=.39*np.maximum(0.,1.-.0027/norm(seam))*seam
                for col,f in enumerate((1.,.64,.27,.09)):
                    x[:,col]+=f*pull
                    x[:,-col-1]-=f*pull
                x[:,:,1]=np.minimum(x[:,:,1],g[:,:,1].max())
            step=np.minimum(0.,((x-g)*n).sum(2,keepdims=True)+np.maximum(gap-.00315-self.thick,0.))
            x-=n*step
            x[:,:,1]=np.maximum(x[:,:,1],floor+.0022)
        return x
    def run(self,w,b,inner,floor,seat,loop):
        result=np.empty_like(self.seed)
        delta=vel=np.zeros_like(result[0])
        for i in (list(range(-min(len(b),6),0)) if loop else [0,0,0])+list(range(len(b))):
            g=self.seed[i]
            surfaces=[surf(b[i],w.faces)]+[surf(x[i],q) for x,q,_ in inner.values()]
            carry=delta-.26*self.free*(g-self.seed[i-1]) if loop or i>0 else delta
            x=self.frame(g,carry,vel,surfaces,floor,seat)
            vel=x-g-delta
            delta=x-g
            result[i]=x
        return result.reshape(len(b),-1,3)

def close_turns(stack,result,sl,w,b,bench,scale,stiff):
    # The shoulder carries both runs together. Couple their border
    # tangents and allow a narrow frictional slip between the two lips.
    # Project against the other run, the robe and the actual upper arm.
    for i,p in enumerate(result):
        x=p[sl].reshape(ROWS,COLS,3)
        v=np.zeros_like(p)
        y=v[sl].reshape(x.shape)
        q=x.copy()
        rows=np.arange(ROWS)[:,None]
        weight=ease(FOLD-4,FOLD+4,rows)*ease(46.,31.,rows)
        for j in range(10):
            seam=q[:,-1]-q[:,0]
            tangent=(q[:,1]-q[:,-2])
            force=.46*weight*(seam+.0021*scale*tangent/norm(tangent))
            for k,f in enumerate((1.,.74,.32,.095)):
                q[:,k]+=f*force
                q[:,-k-1]-=f*force
            along=(np.roll(q,-1,axis=1)+np.roll(q,1,axis=1)-2*q)
            lengthwise=(np.roll(q,-1,axis=0)+np.roll(q,1,axis=0)-2*q)
            crease=ease(10.,.5,np.minimum(np.arange(COLS),np.arange(COLS)[::-1]))
            q+=weight[:,:,None]*crease[None,:,None]*(.208*lengthwise+.146*along)*stiff
        # Enforce separation after bending so that tension in the edge
        # does not reopen a slit while the forearm takes its load.
        seam=q[:,-1]-q[:,0]
        tangent=q[:,1]-q[:,-2]
        move=.488*weight*(seam+.00225*scale*tangent/norm(tangent))
        q[:,0]+=move
        q[:,-1]-=move
        y[:]=q-x
        g=stack.clear(p,v,np.ones(len(p)),surf(b[i],w.faces),bench)
        p+=v*g[:,None]

def wrap(w,b,guides,inner,d,floor,seat,loop):
    from wardrobe import slab
    if d['outer']==1:
        from mantling import mantle,Q
        from outer import UV
        name='mantle'
        raw,q,t=mantle(w,b,inner,d,floor,seat,loop),Q,UV
        guides=inner
    else:
        name,(raw,q,t),_=drape(w,b,guides,d,floor,seat,loop)
    solver=Sheet(raw,d)
    dynamic=solver.run(w,b,inner,floor,seat,loop)
    # The outer shell can also transfer contact back to an underlying
    # garment. Use a simultaneous feasibility solve for all moving layers.
    raw=solver.seed.reshape(raw.shape).astype(np.float32)
    initial={**guides,name:(raw,q,t)}
    stack=Fabric(initial,d)
    bench=slab(floor,seat) if seat>floor else None
    candidate=np.concatenate([v[0] for v in inner.values()]+[dynamic],1)
    result=stack.contact(w,b,candidate,bench,loop,floor)
    # Contact can shorten the sheet again. Reapply mean warp and weft
    # strain on the now supported surface and solve contact once more.
    sl=stack.sheet[name]
    for i,p in enumerate(result):
        x=p[sl].reshape(ROWS,COLS,3)
        relative=dimensions(p[None,sl])[0]/solver.size-1.
        gain=ease(.007,.028,np.max(np.abs(relative)))
        if gain==0.:continue
        tree=surf(b[i],w.faces)
        passes=3 if seat>floor and not solver.veil else 1
        for iteration in range(passes):
            q=x.copy()
            for j in range(7):
                solver.tensile(q)
                if not solver.veil:q[:,:,1]=np.minimum(q[:,:,1],solver.seed[i,:,:,1].max())
            v=np.zeros_like(p)
            v[sl]=((q-x)*gain).reshape(-1,3)
            v[sl,1]=np.maximum(v[sl,1],floor+.0019-p[sl,1])
            step=stack.clear(p,v,np.ones(len(p)),tree,bench)
            p+=v*step[:,None]
            err=np.max(np.abs(dimensions(p[None,sl])[0]/solver.size-1.))
            gain=ease(.014,.037,err)
            if not gain:break
    if not solver.veil and bench is not None:
        close_turns(stack,result,sl,w,b,bench,d['scale'],solver.stiff)
    # The final length impulse can migrate to the adjacent row when the
    # support changes. Solve a local three-frame acceleration constraint,
    # backtracking the proposed step against all surfaces. The independent
    # motion and dimension tests below still apply at their original limits.
    if len(b)>2:
        for _ in range(5):
            cloth=result[:,sl]
            a=cloth-np.roll(cloth,1,0)
            c=np.roll(cloth,-1,0)-cloth
            n=lambda x:np.sqrt((x*x).sum(2))
            risk=np.maximum((n(a)+n(c)-n(a+c))/.054,n(a-c)/.114)/d['scale']
            if not loop:risk[[0,-1]]=0.
            active=np.where(risk.max(1)>1.)[0]
            if not len(active):break
            for i in active:
                p=result[i]
                mask=ease(.33,.96,risk[i]).reshape(ROWS,COLS,1)
                mask=np.maximum(mask,diffuse(mask,3)).reshape(-1,1)
                v=np.zeros_like(p)
                v[sl]=.315*(c[i]-a[i])*mask
                tree=surf(b[i],w.faces)
                step=stack.clear(p,v,np.ones(len(p)),tree,bench)
                p+=v*step[:,None]
    parts={k:(result[:,sl].astype(np.float32),*initial[k][1:]) for k,sl in stack.sheet.items()}
    x=parts[name][0]
    flat=dimensions(x)
    error=100.*(flat/solver.size-1.)
    inside=np.concatenate([b[:,:,0],parts['robe'][0][:,:,0],parts['belt'][0][:,:,0]],1)
    ratio=np.ptp(np.concatenate([inside,x[:,:,0]],1),axis=1)/np.ptp(inside,axis=1)
    return parts,dict(flat_metres=flat,flat_error_percent=error,width_ratio=ratio)
