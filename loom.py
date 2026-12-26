"""Dynamics for a fitted pattern, SI units, Y up. No Blender scene or cache."""
import numpy as np
from cloth import fabric
from wear import KEEP,ROWS,N,surf

def length(v):
    return np.sqrt(np.einsum('ij,ij->i',v,v)+1e-16)

def dot(a,b):
    return np.einsum('ij,ij->i',a,b)

def ease(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

class Fabric:
    def __init__(self,parts,d):
        self.d=d
        self.scale=s=d['scale']
        self.names=list(parts)
        self.sheet={};self.faces={};i=0
        for key,(v,q,uv) in parts.items():
            self.sheet[key]=slice(i,i+v.shape[1])
            self.faces[key]=q
            i+=v.shape[1]
        self.size=i
        self.topologies={k:q.tolist() for k,q in self.faces.items()}
        self.seed=np.concatenate([v for v,_,_ in parts.values()],1).astype(float)
        self.robe=r=self.sheet['robe']
        self.belt=b=self.sheet['belt']
        self.b0=b.start
        self.band=np.arange(b.start,b.start+13*N).reshape(13,N)
        self.tie=slice(b.start+13*N,b.stop)
        self.out=o=slice(b.stop,i)
        self.sleeve=slice(len(KEEP)-1440,r.stop)
        self.row=row=np.full(i,-1.)
        row[:self.sleeve.start]=KEEP[:self.sleeve.start]//N
        self.col=col=np.zeros(i)
        col[:self.sleeve.start]=KEEP[:self.sleeve.start]%N
        # Garment mass per unit area. Reduce free travel at the neck seam,
        # tied ends and waistband. The loose warp carries the load below it.
        self.thick,mass,bend=fabric(d)
        self.mass=d['weight']/.32*mass/.32
        self.stiff=np.clip(bend*(.32/mass)**.5,.22,1.72)
        self.mobility=m=np.ones(i)
        m[r]=.64+.36*ease(0.,5.,row[r])
        m[r]*=1.-.94*ease(16.,26.,row[r])*ease(37.,30.,row[r])
        m[self.sleeve]=1.
        self.fullness=ease(.033,.058,d.get('belt_width',0.) or .060)
        m[b]=.055+.045*self.fullness
        m[self.tie]=.27
        m[o]=.85
        self.sk=np.searchsorted(KEEP,np.arange(28*N,ROWS*N)).reshape(-1,N)
        self.cut(parts)
    def cut(self,parts):
        edges=[];weights=[];bending=[]
        for name,sl in self.sheet.items():
            q=self.faces[name]+sl.start
            e=np.unique(np.sort(np.vstack([q[:,[j,(j+1)%4]] for j in range(4)]),1),axis=0)
            edges.append(e)
            weights.append(np.full(len(e),1.3 if name=='belt' else 1.))
            bending.append(e)
            diag=np.vstack([q[:,[0,2]],q[:,[1,3]]])
            edges.append(diag);weights.append(np.full(len(diag),.34))
        self.a,self.b=np.vstack(edges).T
        self.i,self.j=np.vstack(bending).T
        self.spring=k=np.concatenate(weights)
        self.deg=np.bincount(np.r_[self.i,self.j],minlength=self.size)[:,None]
        self.denom=np.bincount(self.a,k,minlength=self.size)+np.bincount(self.b,k,minlength=self.size)
        # Freeze intrinsic lengths, including bias diagonals, once. Use the
        # median of quiet samples rather than imprinting per-pose curvature.
        distances=np.array([length(x[self.a]-x[self.b]) for x in self.seed[::max(1,len(self.seed)//9)]])
        rest=np.quantile(distances,.33,axis=0)
        sleeves=(self.b>=self.sleeve.start)&(self.b<self.b0)
        rest[sleeves]*=.94
        belt=(self.a>=self.b0)&(self.b<self.tie.start)
        rest[belt]*=1.-.014*self.d['pull']
        self.rest=rest
    def gather(self,a,b,v):
        return np.stack([np.bincount(a,c,self.size)-np.bincount(b,c,self.size) for c in v.T],1)
    def laplace(self,x):
        return self.gather(self.i,self.j,x[self.j]-x[self.i])/self.deg
    def elastic(self,x):
        dv=x[self.b]-x[self.a]
        stretch=1.-self.rest/length(dv)
        # Low compression stiffness lets warp threads buckle.
        f=self.spring*np.clip(np.where(stretch<0,.38*stretch,stretch),-.48,.78)
        strain=self.gather(self.a,self.b,f[:,None]*dv)/self.denom[:,None]
        lap=self.laplace(x)
        bend=-self.laplace(lap)
        return .88*strain+.095*self.stiff*bend+.056*lap
    def planes(self,g,skin):
        points=np.array([skin.find_nearest(tuple(p))[0] for p in g])
        normal=g-points
        gap=length(normal)
        return normal/gap[:,None],np.maximum(0.,gap-.00215*self.scale-self.thick)
    def loads(self,g,normal,gap,floor,w,body):
        row=self.row
        m=self.mobility
        # Move load to the nearest support where tension pulls across
        # convex anatomy. No normal pressure on the free lining of a cuff.
        dr=np.zeros_like(g)
        dr[:,1]=-9.81/24**2
        press=.004*(1.-ease(0.,.15,gap))
        press[self.sleeve]=.0145
        press[self.belt]=0.
        press[self.out]=0.
        press[row>=38]=.001
        dr-=press[:,None]*normal
        # Circumferential membrane tension, in addition to local springs.
        # A continuous ring model supplies the long wavelength component.
        ids=np.where(row>=38)[0].reshape(-1,N)
        skirt=g[ids]
        offset=skirt-skirt.mean(1,keepdims=True)
        offset[:,:,1]=0.
        radial=offset/(np.linalg.norm(offset,axis=2,keepdims=True)+1e-9)
        dr[ids]-=.0108*radial
        dr[ids]+=.049*(np.roll(skirt,5,1)+np.roll(skirt,-5,1)-2*skirt)
        # Rest curvature of gathered warp. It spreads from alternating
        # compression at the sash and weakens under longitudinal tension.
        theta=self.col[ids]*np.pi/36
        u=(row[ids]-28)/45
        phase=theta+.073*np.sin(theta*4+.32+1.7*u)+.14*u*np.cos(3*theta+1.74)
        crease=np.sin(10*phase+.28)+.39*np.sin(17*phase+2*u)+.34*np.sin(5*phase-.44)
        dr[ids]+=.020*crease[:,:,None]*radial
        # Give the rib and back panels the same woven-in bending memory.
        h=np.where((row>=5)&(row<38))[0]
        a=self.col[h]*np.pi/36.
        taper=ease(4.,14.,row[h])
        rib=g[h]-g[self.band[6]].mean(0)
        rib[:,1]=0.
        rib/=length(rib)[:,None]
        fold=np.sin(10*a+.7*np.sin(4*a)+.09*row[h])+.5*np.sin(6*a-1.1)
        dr[h]+=(.012*taper*fold)[:,None]*rib
        dr[h,1]*=.79
        # The seam drapes over a moving arm. Resolve the tensile load
        # into components along and across its measured anatomical axis.
        from wear import fit_segment
        for j,joint in enumerate((9,33)):
            ids=self.sleeve.start+720*j+np.arange(720)
            sh,el=fit_segment(w,body,joint)
            axis=(el-sh)/np.linalg.norm(el-sh)
            p=g[ids]-sh
            lat=p-(p@axis)[:,None]*axis
            r=length(lat)
            around=np.arange(720)%60*np.pi/30
            u=np.arange(720)//60/11.
            top=.5+.5*np.cos(around)
            bend=np.sin(4*around+u*.72)+.55*np.sin(7*around+.6)
            load=np.maximum(0.,r-(.054+.025*(1.-top))*self.scale)
            radial=lat/r[:,None]
            dr[ids]+=radial*(.005*bend-(.24+.22*u)*load)[:,None]
            dr[ids,1]+=.0036-.009*ease(.1,1.,u)*(1.-top)
            dr[ids]+=((-.0035+.0074*(1.-top))*u)[:,None]*axis
        dr[self.tie,1]*=1.32
        # Drop the loose back neckline onto the trapezius.
        collar=np.where((row>=0)&(row<=6))[0]
        dr[collar,1]-=.021*ease(7.,0.,row[collar])
        dr[collar]-=.016*normal[collar]
        # Back neck follows the actual cervical surface, with the rear
        # seam drawing forward as the spine tilts. Keep the front slit.
        rear=ease(.18,.86,-np.cos(self.col[collar]*np.pi/36))
        travel=rear*ease(6.,.3,row[collar])*np.maximum(0.,gap[collar]-.0015)
        dr[collar]-=1.27*travel[:,None]*normal[collar]
        dr[collar,1]-=.32*travel
        lip=np.where((row>11)&(row<28))[0]
        h=g[lip,1]-g[self.band[-1],1][self.col[lip].astype(int)]
        dr[lip,1]-=.025*self.fullness*ease(.006,.032,h)*ease(.08,.038,h)
        dr[self.sk,:]*=self.mass**.25
        # Re-distribute circumferential surplus along the warp from
        # the pressure band. The stride shears the ridges at their feet.
        stand=ease(.74,1.,(g[self.band[6],1].mean()-floor)/self.scale)
        ids=self.sk
        theta=np.arange(N)[None,:]*(np.pi/36.)
        u=np.linspace(0.,1.,len(ids))[:,None]
        skirt=g[ids]
        radial=skirt-skirt.mean(1,keepdims=True)
        radial[:,:,1]=0.
        radial/=np.maximum(1.e-6,np.linalg.norm(radial,axis=2,keepdims=True))
        advance=np.mean(skirt[-7:,[5,6,7],2]-skirt[-7:,[-5,-6,-7],2])/self.scale
        phase=theta+u*(.17*np.sin(theta*2.-.48)+.56*advance)
        phase+=.076*np.sin(3.*theta+.55+.82*u)+.042*np.cos(theta*5.-1.1)
        ridge=np.maximum(0.,np.cos(10.*phase+.49))**1.5-.25
        ripple=.38*np.sin(6.*phase-.78)+.17*np.sin(14.*phase+.32)
        gather=ease(.012,.165,u)*(1.-.26*u)*stand*min(1.34,self.d['pull']/2.)
        dr[ids]+=(.066*gather*(ridge+ripple))[:,:,None]*radial
        if stand<1. and not self.seated:
            # At low pelvis height take up the spare warp above each
            # heel. Bend over a broad contact arc and pool the return
            # at floor level, leaving a shallow trough between the feet.
            h=(skirt[:,:,1]-floor)/self.scale
            heel=ease(.054,.006,np.min(h))*(1.-stand)
            rear=ease(.49,.95,-np.cos(theta))
            crown=np.exp(-((h-.294)/.090)**2)
            fall=np.exp(-((h-.112)/.080)**2)
            split=np.exp(-((abs(theta-np.pi)-.36)/.237)**2)
            dr[ids]+=radial*(heel*rear*((.020*crown+.024*fall)*(.55+.58*split)+.013*np.cos(12.*theta-5.*h)))[:,:,None]
            dr[ids,1]-=.024*rear*heel*ease(.18,.028,h)
        return m[:,None]*dr
    def warp(self,x):
        ids=self.sk
        p=x[ids]
        dp=p[1:]-p[:-1]
        ds=np.linalg.norm(dp,axis=2)
        # Long-range tension measured along each warp from the band, not
        # the chord through a bent knee. Pull slack up towards the lap.
        width=np.linalg.norm(np.roll(p,1,1)-p,axis=2).sum(1)
        limit=self.d['drop']+self.d['hem']*np.cos(np.arange(N)*np.pi/12-.45)
        extra=np.maximum(0.,ds.sum(0)-limit*1.04)
        extra=.5*extra+.25*(np.roll(extra,-1)+np.roll(extra,1))
        u=np.linspace(0,1,len(ds))[:,None,None]
        warp=dp/(ds[:,:,None]+1e-8)
        for j in range(4):
            warp=.5*warp+.25*(np.vstack([warp[:1],warp[:-1]])+np.vstack([warp[1:],warp[-1:]]))
        # Damped yarn pull. A buckled hem carries very little longitudinal load.
        dx=-.065*extra[None,:,None]*u*warp
        wide=ease(1.68,2.42,width[1:])
        tension=np.roll(p[1:],6,1)+np.roll(p[1:],-6,1)-2*p[1:]
        dx+=.056*wide[:,None,None]*tension
        # Long-range shear spreads point loads over the lap and the
        # seat edge. Do not transmit compression across a resting hem.
        for n,stiff in ((4,.040),(8,.020)):
            lap=p[2*n:]+p[:-2*n]-2*p[n:-n]
            dx[n-1:-n]+=stiff*lap*ease(.0,.15,p[n:-n,:,1])[:,:,None]
        x[ids[1:]]+=dx

    def waistband(self,x,g):
        idx=self.band
        dress=np.arange(21*N,36*N).reshape(-1,N)
        # Same cloth column, nearest warp sample in the lumbar frame.
        r=np.searchsorted(KEEP,dress)
        h=x[idx]
        n=h-h.mean(1,keepdims=True)
        n/=np.maximum(.0001,np.linalg.norm(n,axis=2,keepdims=True))
        closest=np.argmin(((g[idx][:,None]-g[r][None])**2).sum(-1),axis=1)
        robe=r[closest,np.arange(N)]
        h-=.00036*self.d['pull']*n
        blocked=np.maximum(.005*self.scale-((h-x[robe])*n).sum(2),0.)
        move=np.minimum(blocked,.004)[:,:,None]*n
        x[idx]=h+.44*move
        counts=np.bincount(robe.ravel(),minlength=self.size).clip(1)
        for j in range(3):
            x[:,j]-=.56*np.bincount(robe.ravel(),move[:,:,j].ravel(),self.size)/counts
    def heel_support(self,g,body,floor):
        scale=self.scale
        base=g[self.band[6]].mean(0)
        high=(base[1]-floor)/scale
        if self.seated or high>.82:return None
        back=g[self.band[6,36]]-g[self.band[6,0]]
        back[1]=0.
        back/=np.linalg.norm(back)
        side=np.cross(back,[0.,1.,0.])
        foot=(body[(body[:,1]-floor)<.30*scale]-base)/scale
        if not len(foot):return None
        aft=foot@back
        peak=aft.max()
        load=ease(.81,.68,high)*ease(.25,.372,peak)
        if not load:return None
        weight=np.exp((aft-peak)/.006)
        height=(high+np.average(foot[:,1],weights=weight))
        centre=np.average(abs(foot@side),weights=weight)
        return scale,base,back,side,height,peak,centre,load
    def rocker(self,x,support,floor):
        scale,base,back,side,top,peak,centre,load=support
        ids=self.sk[-34:]
        p=x[ids]
        y=(p[:,:,1]-floor)/scale
        d=(p-base)@back/scale
        r=abs((p-base)@side/scale)
        # Match a vertical hanging tangent to a sloping contact span.
        # A smooth hinge spreads the heel load across neighbouring
        # rows. The space between feet and the return are free.
        limit=peak+.026-1.16*.038*np.logaddexp(0.,(y-top-.037)/.038)
        limit-=2.25*(r-centre)**2
        w=load*ease(.09,.247,d)*ease(.014,.081,y)*ease(.475,.333,y)
        w*=np.exp(-((r-centre)/.135)**2)
        pressure=.265*w*np.maximum(0.,limit-d)
        for _ in range(4):pressure=.5*pressure+.25*(np.roll(pressure,-1,1)+np.roll(pressure,1,1))
        x[ids]+=scale*pressure[:,:,None]*back
    def frame(self,g,skin,floor,seat,delta,velocity,w,body):
        normal,gap=self.planes(g,skin)
        load=self.loads(g,normal,gap,floor,w,body)
        support=self.heel_support(g,body,floor)
        m=self.mobility[:,None]
        x=g+delta+.32*velocity
        for j in range(18):
            x+=self.elastic(x)*(.62+.38*m)+load/14.
            x+=(g-x)*(.023+.17*(1.-m))
            self.warp(x)
            self.waistband(x,g)
            depth=np.minimum(0.,dot(x-g,normal)+gap)
            x-=depth[:,None]*normal
            # Compressive buckling in the warp when a free end reaches
            # the floor. Phase changes with the depth of the pile.
            x[:,1]=np.maximum(x[:,1],floor+.002)
            self.ground(x,g,floor,seat)
            if support is not None:self.rocker(x,support,floor)
        return x
    def ground(self,x,g,floor,seat):
        ids=self.sk[-18:]
        p=x[ids]
        h=g[ids][:,:,1]-floor
        # An inextensible strip starts to buckle where its accumulated
        # undeformed length exceeds the available vertical clearance.
        if h.min()>.072 or seat>floor:return
        a=np.arange(N)[None,:]*np.pi/36.
        rest=self.d['drop']/45.
        z=rest*np.arange(18)[:,None]-(h[0]-.046)
        onset=ease(-.020,.038,z)
        normal=p-p.mean(1,keepdims=True)
        normal[:,:,1]=0.
        normal/=np.maximum(.0001,np.linalg.norm(normal,axis=2,keepdims=True))
        radius=.032+.011*np.sin(4*a+.62)+.006*np.sin(7*a)
        # Separate the upper return, the underfold and the free end.
        # The heel constrains the back, leaving more room at the front.
        turn=.068+.035*np.sin(3*a-.8)+.013*np.cos(6*a)
        u=(z-turn)/radius
        fold=np.exp(-((u+.12)/.76)**2)-.74*np.exp(-((u-1.28)/.92)**2)
        fall=.003+.018*ease(2.,.8,u)+.032*ease(.82,-.26,u)
        fall+=.003*(1.+np.sin(7*a+u))+.016*np.cos(4*a-.46)*ease(1.,-.21,u)
        width=ease(.025,.16,z[-1])*(.71+.20*np.sin(3*a-.46)+.088*np.cos(5*a))
        rear=ease(.39,.89,-np.cos(a))
        force=onset*width
        fall+=rear*(.019*np.exp(-((u+.35)/.98)**2)-.009*ease(1.34,2.18,u))
        q=p-g[ids]
        outward=np.sum(q*normal,axis=2)
        # Friction resists both downslip and lateral spreading of the return.
        roll=radius*fold-.054-.043*ease(.0,.21,z)+rear*(.037+.015*np.sin(8*a+u*.5))
        p+=normal*(.17*force*(roll-outward))[:,:,None]
        p[:,:,1]+=.29*force*(floor+fall-p[:,:,1])
        p[:,:,1]=np.maximum(floor+.002,p[:,:,1])
        x[ids]=p
        # Transfer the reaction at the heel to adjacent warp samples.
        # Enforce a soft vertical turning radius where the upper foot
        # projects past the shins. Below it the yarn is free to buckle.
        strip=self.sk[-32:]
        r=x[strip]
        gate=ease(.19,.035,h[-1].min())*ease(.83,.655,(g[self.band[6],1].mean()-floor)/self.scale)
        near=ease(.04,.14,r[:,:,1]-floor)*ease(.45,.29,r[:,:,1]-floor)
        for span in (3,6):
            centre=r[span:-span]
            mean=.5*(r[2*span:]+r[:-2*span])
            f=(gate*.052*rear*near[span:-span])[:,:,None]*(mean-centre)
            centre+=f
        r[-1,:,1]+=gate*rear[0]*.36*(floor+.003-r[-1,:,1])
        x[strip]=r
        return x
    def clear(self,g,v,gain,skin,bench):
        # Collision line search in the local displacement field. Limit
        # only impacted triangles and their immediate supporting warp.
        from mathutils.bvhtree import BVHTree
        x=g+v*gain[:,None]
        fixed={'body':skin}
        if bench:fixed['seat']=bench
        moving=[]
        for key,sl in self.sheet.items():
            if not np.any(v[sl]):fixed[key]=surf(x[sl],self.faces[key])
            else:moving.append((key,sl))
        for it in range(14):
            trees=fixed.copy()
            adjust=np.zeros(self.size)
            for key,sl in moving:
                q=self.faces[key]
                tree=BVHTree.FromPolygons(x[sl].astype(np.float32).tolist(),self.topologies[key],all_triangles=False)
                trees[key]=tree
                for other,mesh in trees.items():
                    pairs=tree.overlap(mesh)
                    if not pairs:continue
                    a,b=np.array(pairs).T
                    adjust[q[a]+sl.start]=1
                    if other in self.sheet:
                        adjust[self.faces[other][b]+self.sheet[other].start]=1
            if not adjust.any():break
            spread=adjust[:,None]
            for _ in range(7):spread=np.maximum(spread,spread+.86*self.laplace(spread))
            gain*=1.-(.42 if it<8 else 1.)*spread[:,0]
            x=g+v*gain[:,None]
        return gain
    def contact(self,w,b,result,bench,loop,floor):
        # Solve contact for the whole time interval. Preserve relative
        # movement over a fast bow rather than averaging world coordinates.
        v=result-self.seed
        for _ in range(2):
            q=.48*v+.26*(np.roll(v,1,0)+np.roll(v,-1,0))
            if not loop:q[[0,-1]]=v[[0,-1]]
            v=q
        v[:,:,1]=np.maximum(v[:,:,1],floor+.0018-self.seed[:,:,1])
        gain=np.ones(v.shape[:2])
        ids=np.arange(len(v))
        from mathutils.bvhtree import BVHTree
        body_faces=w.faces.tolist()
        for k in range(6):
            for i in ids:
                skin=BVHTree.FromPolygons(b[i].tolist(),body_faces,all_triangles=True)
                self.clear(self.seed[i],v[i],gain[i],skin,bench)
            if k==5:break
            # The influence of impending contacts ramps up over three frames.
            prev=gain.copy()
            for n,weight in enumerate((.87,.56,.24,.05),1):
                for sign in (-1,1):
                    j=np.arange(len(v))+(sign*n)
                    j=j%len(v) if loop else j.clip(0,len(v)-1)
                    gain=np.minimum(gain,1.-(1.-prev[j])*weight)
            ids=np.where(np.max(prev-gain,axis=1)>1e-8)[0]
            if not len(ids):break
        # A contact can move across a different face on the last sweep.
        # Limit acceleration inside the active set and recheck geometry
        # after every impulse. Never filter the already certified surface.
        for _ in range(5):
            p=self.seed+v*gain[:,:,None]
            before=p-np.roll(p,1,0)
            after=np.roll(p,-1,0)-p
            norm=lambda z:np.sqrt((z*z).sum(2))
            risk=np.maximum((norm(before)+norm(after)-norm(before+after))/.050,
                            norm(before-after)/.112)/self.scale
            if not loop:risk[[0,-1]]=0.
            if not np.any(risk>1.):break
            zone=np.zeros_like(gain)
            for i in np.where(risk.max(1)>1.)[0]:
                area=(risk[i]>1.)[:,None].astype(float)
                for j in range(10):area=np.maximum(area,area+.85*self.laplace(area))
                for j in range(-4,5):
                    f=i+j
                    if not loop and not 0<=f<len(v):continue
                    zone[f%len(v)]=np.maximum(zone[f%len(v)],area[:,0]*(.89-.17*abs(j)))
            gain*=1.-zone
            for i in np.where(zone.max(1)>0.)[0]:
                self.clear(self.seed[i],v[i],gain[i],surf(b[i],w.faces),bench)
        return self.seed+v*gain[:,:,None]
    def integrate(self,w,b,parts,floor,seat,loop):
        from wardrobe import slab
        bench=slab(floor,seat) if seat>floor else None
        self.seated=seat>floor
        result=np.empty_like(self.seed)
        delta=vel=np.zeros_like(result[0])
        steps=list(range(-min(8,len(b)),0)) if loop else [0]*3
        for step in steps+list(range(len(b))):
            g=self.seed[step]
            skin=surf(b[step],w.faces)
            last=self.seed[step-1] if loop or step>0 else g
            transport=delta-.24*self.mobility[:,None]*(g-last)
            trial=self.frame(g,skin,floor,seat,transport,vel,w,b[step])
            x=trial
            vel=x-g-delta
            delta=x-g
            result[step]=x
        result=self.contact(w,b,result,bench,loop,floor)
        from ties import drape_ends
        base=self.seed
        self.seed=result
        free=result.copy()
        for i,x in enumerate(free):
            drape_ends(self,w,b[i],x,free[i-1] if i>0 else None,floor)
        result=self.contact(w,b,free,bench,loop,floor)
        self.seed=base
        return {k:(result[:,sl].astype(np.float32),*parts[k][1:]) for k,sl in self.sheet.items()}
