"""A free-edged second layer with explicit warp, weft and bias constraints."""
import numpy as np
from loom import Fabric, ease, length, dot
from wear import surf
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
            self.links.append((left,right,stiff,.7*ref+.3*l))
    def thread_lap(self,seat,floor):
        # Re-thread the free lower warp over the bent support. Retain
        # the innermost turn and the arm openings. This is a starting
        # parameterisation for the subsequent elastic and contact solves.
        if self.veil or seat<=floor:return
        self.seed=self.seed.copy()
        a=1.47+np.pi*(self.u[:,:,0]+1.)
        t=self.v[:,:,0]
        for g in self.seed:
            depth=ease(.228,.062,np.mean(g[-1,69:80,1])-floor)
            height=ease(.85,.29,g[-1,:,1]-floor)
            origin=np.arange(ROWS)[:,None]
            grip=ease(-.14,.74,np.cos(a-.29))
            pull=depth*grip*height*(.48+.36*np.sin(a-.26)+.15*np.cos(4*a))
            v=origin-11.2*pull*np.maximum(0.,(t-.38)/.62)
            v+=4.25*pull*np.maximum(0.,1.-t*6.)
            j=np.floor(v).astype(int).clip(0,ROWS-2)
            f=(v-j)[:,:,None]
            k=np.arange(COLS)
            g[:]=(1.-f)*g[j,k]+f*g[j+1,k]
    def elastic(self,p):
        force=np.zeros_like(p)
        for a,b,stiff,rest in self.links:
            d=p[b]-p[a]
            f=stiff*np.clip(1.-rest/norm(d),-.63,.82)*d
            force[a]+=f;force[b]-=f
        lap=average(p)-p
        return .37*force+.092*lap-.133*(average(lap)-lap)
    def tensile(self,p):
        # Project each mean geodesic length. Smoothed gradients spread
        # the force across the panel rather than stretching a corner.
        for axis,desired in zip((1,0),self.size):
            tangent=np.diff(p,axis=axis)
            dist=norm(tangent)
            error=desired-dist.sum(axis).mean()
            direction=tangent/dist
            grad=np.diff(-direction,axis=axis,prepend=0.,append=0.)
            force=diffuse(grad,3)*self.free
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
            load[:,:,2:]+=.013*np.sin(18.*u+1.63*v)*ease(.16,.61,v)
            nape=np.exp(-((v-.40)/.127)**2-(u/.22)**2)
            load[:,:,2:]+=.031*nape
            load[:,:,1:2]+=.022*nape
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
            load[:,:,0:1]-=.013*strand*np.sign(u)
            load[:,:,1:2]+=.006*np.cos(14.*u-.5)*ease(.61,1.,v)
        else:
            # Slack under the forearm is drawn in against the tunic.
            # The long sheet should fall around, rather than bridge over,
            # the apex of the knees and the arm extending in front.
            a=1.47+np.pi*(u+1.)
            front=ease(-.32,.8,np.cos(a))
            loaded=ease(.61,.19,gap)
            load-=n*(.013+.013*front)*loaded
            radial=np.concatenate((np.sin(a),0*a,np.cos(a)),axis=2)
            load-=.018*radial*ease(.004,.21,gap)
            crest=np.sin(8*a+3.1*v+.9*np.cos(3*a))+.36*np.sin(13*a-2*v)
            load+=.017*radial*crest
            if seat>floor:
                seated=ease(.50,.095,float(g[:,:,1].min())-floor)
                # As the lap shortens the available hanging length there
                # is both transverse compression and longitudinal slip.
                down=ease(.20,.55,v)
                free_front=ease(.21,.73,np.cos(a))
                load-=seated*(.009+.014*down)*n*front
                load[:,:,1:2]-=.026*seated*front*ease(.9,.4,v)
                load[:,:,2:]-=.026*seated*free_front*ease(.02,.125,gap)
                phase=13*a+2.4*v+1.16*np.sin(3*a-2.6*v)
                pleat=.019*np.sin(phase)+.013*np.sin(19*a-3.1*v)
                load+=seated*radial*down*pleat
                # The fold line follows the two supported thighs. Resolve
                # contact along gravity, leaving slack in the middle.
                throat=np.exp(-((g[:,:,0:1]+.013*(v-.59))/.054)**2)*free_front
                lateral=free_front*np.sin(11*a+1.27*np.sin(2.1*a)+6*v+.97)
                load[:,:,1:2]-=.032*throat*seated*ease(.34,.54,v)*ease(.86,.57,v)
                load[:,:,2:]-=.020*throat*seated*ease(.31,.56,v)
                load[:,:,2:]+=.022*lateral*down*seated
                load[:,:,1:2]+=.010*seated*lateral*down
                load[:,:,0:1]-=.014*np.sin(a)*down*seated
                # Coarse warp bending between the arm and the table edge
                # under asymmetric support. Compression at the lap buckles
                # into oblique creases rather than a circular shell.
                row=ease(.36,.59,v)*ease(1.03,.80,v)
                load[:,:,2:]-=.003*row*seated*front
                load[:,:,1:2]-=.018*seated*front*ease(.39,.55,v)*ease(.68,.57,v)
                load[:,:,1:2]+=.019*seated*np.sin(7*a+5*v)*row
                load+=seated*(.016*np.sin(14*a-5*v+.87*np.sin(3*a))+.009*np.cos(21*a+6*v))*radial*front*down
                # The loaded shoulder takes up warp on the outer side.
                load[:,:,1:2]+=.019*seated*ease(.64,.99,v)*(.5+.5*np.sin(3*a+1.))
                # A long free warp can slide over the support, with
                # more draw on the load-bearing side. Trace material
                # distance up the sheet instead of lifting it vertically.
                arc=norm(g[1:]-g[:-1])[:,:,0]
                arc=np.vstack([np.zeros((1,COLS)),np.cumsum(arc,axis=0)])
                excess=np.maximum(arc[-1]-self.size[1]*.58,0.)
                tension=seated*ease(.28,.94,v)*(.13+.092*np.sin(2*a+.54)+.061*np.cos(5*a))
                tension*=ease(-.61,.52,np.cos(a))*(.67+.33*ease(.0,.48,excess)[None,:,None])
                slide=np.empty_like(g)
                for col in range(COLS):
                    dist=arc[:,col]
                    target=dist-tension[:,col,0]
                    for c in range(3):
                        slide[:,col,c]=np.interp(target,dist,g[:,col,c])
                load+=.11*(slide-g)
                # Stress fans obliquely away from the support. Sharpen the
                # leading ridge relative to the broad trailing valley.
                phi=11*a-6.5*v+.8*np.sin(4*a+4*v)
                q=np.maximum(0.,np.cos(phi))**3-.28
                load+=.034*radial*q*seated*front*ease(.29,.62,v)
        load*=weight
        x=g+delta+.29*vel
        for j in range(16):
            x+=self.elastic(x)+load/13.+(.021+.125*(1-weight))*(g-x)
            if self.veil:
                side=x[:,:,0:1]
                for band in (5,10):
                    bend=side[2*band:]+side[:-2*band]-2*side[band:-band]
                    side[band:-band]+=.028*outer[band:-band]*bend
                side[:,5:-5]+=.022*outer[:,5:-5]*(side[:,10:]+side[:,:-10]-2*side[:,5:-5])
            elif seat>floor:
                # Transfer support between distant warp samples over a
                # movable hinge. The lifted arm shortens the free drop.
                dp=x[5:]-x[:-5]
                hinge=ease(.35,.6,v[5:])*front[5:]*seated
                upward=.0038*hinge*dp/(norm(dp)+.002)
                x[5:]-=upward
                x[:-5]+=.45*upward
            if j%2:self.tensile(x)
            if seat>floor and not self.veil:
                # The double fold below the supporting shoulder has two
                # free branches. Open the inner return under compression.
                fold=ease(.28,.04,v)
                slack=np.maximum(0.,self.size[1]-norm(np.diff(x,axis=0)).sum(0).mean())
                x[:,:,1:2]-=.048*slack*fold
                x[:,:,2:]+=.045*slack*fold*np.cos(a)
            step=np.minimum(0.,((x-g)*n).sum(2,keepdims=True)+np.maximum(gap-.005,0.))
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

def wrap(w,b,guides,inner,d,floor,seat,loop):
    from wardrobe import slab
    name,(raw,q,t),_=drape(w,b,guides,d,floor,seat,loop)
    solver=Sheet(raw,d)
    solver.thread_lap(seat,floor)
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
            for j in range(7):solver.tensile(q)
            v=np.zeros_like(p)
            v[sl]=((q-x)*gain).reshape(-1,3)
            v[sl,1]=np.maximum(v[sl,1],floor+.0019-p[sl,1])
            step=stack.clear(p,v,np.ones(len(p)),tree,bench)
            p+=v*step[:,None]
            err=np.max(np.abs(dimensions(p[None,sl])[0]/solver.size-1.))
            gain=ease(.014,.037,err)
            if not gain:break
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
