"""Strand groups sampled once in material space. No frame-dependent noise."""
import numpy as np
from anatomy import ease,unit,linear
from pigment import regions

HAIR=('curl','straight','shoulder','thin','bald')
BEARD=('none','short','regular','long','salt')
LABELS=('scalp','jaw','moustache','brow','upper_lash','lower_lash')
def distribution(p,n,d,kind):
    x,y,z=p.T;a=abs(x-.2)
    scalp,beard,must=regions(p,d)
    if kind==0:return scalp*ease(-.47,.05,n[:,1])*ease(.9,.32,abs(n[:,0])*(a>76))
    if kind==1:return beard*ease(-.45,.09,n[:,2])*ease(.58,.21,n[:,1])
    if kind==2:return must*ease(.1,.55,n[:,2])
    if kind==3:
        arch=14+4.6*np.cos((a-33)*.064)-.044*(a-30)
        thick=3.55 if d['sex']=='M' else 2.65
        return np.exp(-((y-arch)/thick)**2)*ease(9,16,a)*ease(56,43,a)*ease(1,10,z)*ease(-.2,.4,n[:,2])
    u=(a-31)/13.3
    target=(3.7-5.4*u*u+.42*u) if kind==4 else (-5.5+3.2*u*u+.41*u)
    cutoff=14.-6.6*u*u
    return np.exp(-((y-target)/.92)**2)*ease(.99,.72,abs(u))*ease(cutoff,cutoff+1.7,z)*ease(0,.64,n[:,2]+.36)

def roots(base,d,kind,count):
    # A material triangle and barycentric coordinate remain stable for every shot.
    f=base.f
    a,b,c=base.canonical[f].transpose(1,0,2)
    size=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    weight=distribution((a+b+c)/3.,base.norm[f].mean(1),d,kind)*size
    rng=np.random.default_rng(d['seed']+kind*47)
    each=(3,2,2,2,1,1)[kind]
    groups=(count+each-1)//each
    g=rng.choice(len(f),groups,p=weight/weight.sum())
    ids=np.repeat(g,each)[:count]
    mu=rng.exponential(size=(groups,3))
    mu=np.repeat(mu/mu.sum(1,keepdims=True),each,0)[:count]
    z=rng.exponential(size=(count,3))
    bc=.16*mu+.84*z/z.sum(1,keepdims=True)
    return ids,bc
def groom(base,d,face,far=False,study=False):
    if d['hair'] not in HAIR or d['beard'] not in BEARD:raise ValueError('hair or beard style')
    L=11
    counts=[11850,6890,1580,1390,440,158]
    if d['hair']=='bald':counts[0]=0
    if d['hair']=='thin':counts[0]//=2
    if d['beard']=='none':counts[1:3]=[0,0]
    if study:counts=[int(i*.38) for i in counts]
    ids=[];weights=[];allk=[]
    for k,count in enumerate(counts):
        if not count:continue
        tri,bc=roots(base,d,k,count)
        ids.append(tri);weights.append(bc);allk.append(np.full(count,k,np.int8))
    ids=np.concatenate(ids);bc=np.concatenate(weights);kind=np.concatenate(allk)
    f=base.f[ids]
    def interp(v):return np.einsum('nij,ni->nj',v[f],bc)
    roots0=interp(base.canonical);n=unit(interp(base.norm));r=interp(face)
    x,y,z=roots0.T;a=abs(x-.2);s=np.sign(x-.2)
    N=len(r);rng=np.random.default_rng(d['seed']+173)
    rnd=rng.random((17,N));cv=rnd-.5
    U=np.linspace(0.,1.,L)[None,:,None]
    def col(m):return m[:,None,None]
    def xyz(X,Y,Z):return np.stack(np.broadcast_arrays(X,Y,Z),axis=1)
    def tang(v,n):return unit(v-n*(v*n).sum(1)[:,None])
    t=tang(xyz(.08*s,-1.,.53),n)
    # Use a whorl near the crown, combing asymmetrically to the temples.
    wh=unit(xyz(z+106.,-8.,-x+11))
    flow=tang(.39*wh+xyz(.26+.13*s,-.93,-.42),n)
    region=kind==0
    t[region]=flow[region]
    lip=kind==2
    t[lip]=unit(xyz((.59+.62*ease(4,14,a))*s,-.92-.42*ease(10,21,a),.63))[lip]
    brow=kind==3
    t[brow]=unit(xyz(s,.53-.026*(a-17)+cv[3]*.44,.18))[brow]
    mask=kind>=4
    t[mask]=unit(xyz(.24*s,np.where(kind==4,.38,-.68),.85))[mask]
    t=unit(t+.47*cv[5,:,None]*np.cross(n,t))
    side=unit(np.cross(t,n))
    # Each guide carries a bundle with its own curvature, pitch and tip scatter.
    geom=xyz(np.floor(x/11),np.floor(y/9),np.floor(z/10))
    clump=np.sin(geom@[3.1,8.5,7.1]+1.5)
    phase=clump*3.4+.67*cv[1]
    length=np.full(N,8.)
    length[region]={'curl':31.,'straight':25.,'thin':24.,'bald':0.,'shoulder':61.}[d['hair']]
    length[region]*=(.69+.42*ease(-18,65,y[region]))*(1.+.18*clump[region])
    length[kind==1]={'short':5.,'regular':19.,'long':53.,'salt':24.,'none':0.}[d['beard']]
    length[kind==1]*=(.48+.68*ease(-42,-111,y[kind==1]))
    length[lip]=(4.75 if d['beard']=='short' else 7.65)*(.76+.54*ease(5,18,a[lip]))
    length[lip]*=1.+.088*np.sin(.38*x[lip]+d['seed']*.17)+.045*s[lip]
    length[brow]=7.6
    length[mask]=np.where(kind[mask]==4,5.35,3.2)
    length*=.67+.62*rnd[0]
    density=regions(roots0,d)
    for kk in range(3):
        reg=kind==kk
        length[reg]*=.40+.61*ease(.03,.84,density[kk][reg])
    fuzzy=rnd[12]>.96
    length[fuzzy]*=1.27
    if study:length*=.76
    mag=np.where(region,.56,np.where(kind==1,.44,np.where(lip,.32,.19)))
    if d['hair']=='thin':mag[region]=.27
    if d['hair']=='straight':mag[region]=.34
    wave=np.where(region,1.,np.where(kind==1,.34,.048))*d['wave']
    if d['hair']!='curl':wave[region]*=.22
    curl=col(wave*length*.25)
    phi=col(phase)+U*col(4.4+3.4*rnd[8])
    wind=side[:,None,:]*np.sin(phi)+n[:,None,:]*np.cos(phi)
    axis=t[:,None,:]*U*(1.-col(wave)*.34)+n[:,None,:]*col(mag)*(1.53*U-.67*U**2)
    axis+=side[:,None,:]*col(.19*cv[1]+.15*clump)*U**1.4
    path=r[:,None,:]+col(length)*axis+curl*wind*np.minimum(1.,U*3.7)
    path+=col(length*.032)*side[:,None,:]*np.sin(U*col(4.+rnd[2]*4))*U
    path[:,:,1]-=(length*length/155.)[:,None]*U[0,:,0]**2*(kind[:,None]<3)
    if d['beard']=='long':
        # Let the ends hang from the chin rather than continuing along its normal.
        jaw=kind==1
        dist=(path[jaw,:,2]-r[jaw,2,None])
        path[jaw,:,2]-=dist*.53*U[0,:,0]**1.4
        path[jaw,:,0]-=.124*r[jaw,0,None]*U[0,:,0]**2
        path[jaw,:,1]-=6.5*U[0,:,0]**2
    if d['hair']=='curl':
        # Cluster the roots around guide helices on the skull. Vary both the turn
        # and the pitch of each lock, with an unbound halo of short fine hairs.
        ix=np.flatnonzero(region)
        prng=np.random.default_rng(d['seed']+629)
        count=252
        guides=ix[prng.choice(len(ix),count,replace=False)]
        rp=roots0[ix]
        gp=roots0[guides]
        labels=np.empty(len(ix),int)
        for lo in range(0,len(ix),600):
            diff=rp[lo:lo+600,None,:]-gp
            labels[lo:lo+600]=(diff**2).sum(2).argmin(1)
        g=guides[labels]
        D=(length[g]*.63+length[ix]*.37)*(.81+.155*rnd[11,g])
        gn=n[g,None,:];gt=t[g,None,:];gs=side[g,None,:]
        delta=r[g]-r[ix]
        tight=.49+.25*rnd[15,ix]
        bundle=col(tight)*ease(.0,.52,U)*delta[:,None,:]
        phi=col(clump[g]*2.4+cv[1,ix]*.55)+col((6.15+2.*rnd[3,g]+.5*cv[7,ix])*(.74+.34*d['wave']))*U
        coil=gs*np.sin(phi)+gn*np.cos(phi)
        K=.56+.45*ease(.0,.76,density[0][ix])
        core=col(D*K)*(gn*(.306*ease(0,.39,U)+.1*U)+gt*(.68*U-.19*U**2))
        helix=col(K*D*(.162+.082*rnd[4,g])*(.69+.39*d['wave']))*coil*ease(.0,.36,U)
        curled=r[ix,None,:]+bundle+core+helix
        curled+=col(1.35*cv[14,ix])*gs*np.sin(U*11.4)
        curled[:,:,1]-=col(D*.16)[:,:,0]*U[0,:,0]**2
        curled[:,0]=r[ix]
        alpha=col(np.where(fuzzy[ix],.31,.873)*ease(.14,.83,density[0][ix]))
        path[ix]+=alpha*(curled-path[ix])
    if d['hair']=='shoulder':
        # Comb the crown over a curved cranium, then let the locks turn downwards.
        # Keep distinct sections in front of and behind the ear.
        ix=np.flatnonzero(region)
        u=U[0,:,0][None,:]
        x0,y0,z0=r[ix].T
        split=(6. if d['age']<35 else -16.)
        sign=np.sign(x0-split)
        theta=np.arctan2(abs(x0-split)*1.15,z0+76.)
        phase=np.floor(theta*11.)*.832+np.floor(y0/26.)*.613+sign*1.23
        loose=(d['age']<35)
        angle=np.maximum(theta,1.11 if loose else 1.49)+.058*np.sin(phase)
        angle-=.12*ease(2.5,3.14,angle)
        turns=ease(.01,.51,u)
        alpha=theta[:,None]*(1-turns)+angle[:,None]*turns
        end=-171.+13*np.sin(phase*3.5)+45*cv[3,ix]+(21 if not loose else 0.)+13.*np.sin(x0*.11+z0*.31)
        y1=y0[:,None]+(end-y0)[:,None]*(.55*u+.45*u**1.35)
        section=(5.+5.*ease(5,90,y0)+2.5*np.cos(phase)+2.*cv[1,ix])[:,None]
        span=np.sqrt(np.clip(1-((np.maximum(y1,0)-3)/114.)**2,.04,1.))
        tuck=ease(-12,-127,y1)
        flare=ease(-97,-156,y1)
        radial=section+span*83.-(6 if loose else 14)*tuck+12.*flare
        wave=(6.9 if loose else 4.75)*np.sin(u*12.+phase[:,None]*2.3)*ease(.16,.75,u)
        wave+=3.1*np.sin(u*16.+alpha*5.3+sign[:,None])
        X=sign[:,None]*np.sin(alpha)*radial+wave+(2. if loose else 6.)*tuck
        X+=flare*(5.*cv[8,ix,None]+3.8*np.sin(phase[:,None]*3.))
        X+=1.9*np.sin(phase[:,None]*5.4+u*19)*tuck
        Z=-75.+np.cos(alpha)*(span*99.+section-7*tuck)+1.1*wave
        Z+=ease(1.54,.86,angle)[:,None]*tuck*39.
        Z+=5.6*flare*np.sin(phase[:,None]+u*12.5)
        guide=np.stack([X,y1,Z],-1)
        path[ix]+=ease(.0,.49,U)*(guide-path[ix])
        path[ix,:,1]+=ease(.06,.61,u)*(y1-path[ix,:,1])
    path[mask,:,1]+=np.where(kind[mask]==4,2.,-.48)[:,None]*U[0,:,0]**2
    path[:,0]=r
    hue=np.broadcast_to(d['dark'],(N,3)).copy()
    hue[brow]*=.93
    hue[mask]=[.11,.064,.051]
    salt=(.41 if d['beard']=='salt' else np.clip((d['age']-40.)/49.,0,.77))
    grey=rnd[4]<(salt*(.8+.45*clump))*(kind<3)
    hue[grey]=np.array([.68,.631,.559])*(.73+rnd[7,grey,None]*.64)
    hue*=np.exp(cv[6,:,None]*1.08+.243*clump[:,None])
    hue=np.clip(hue,.023,.88)
    w=np.array([.221,.123,.077,.074,.062,.04])[kind]
    if study:w*=2.3
    w*=.51+.86*rnd[10]
    w*=np.where(kind>2,1.,.78+.27*ease(-25.,-83.,y))
    w[fuzzy]*=.42
    if far:
        # Same guides at both distances. Use full-length sections rather than
        # randomly resampling the scalp, and keep both endpoints of every lock.
        take=[]
        for k,limit in enumerate([880,615,215,206,78,42]):
            subset=np.flatnonzero(kind==k)
            if not len(subset):continue
            if k==0 and d['hair']=='thin':limit//=2
            if study:limit=int(.38*limit)
            take.append(subset[np.linspace(0,len(subset)-1,limit,dtype=int)])
        chosen=np.concatenate(take)
        kind=kind[chosen];ids=ids[chosen];bc=bc[chosen]
        n=n[chosen];r=r[chosen];path=path[chosen,::2];hue=hue[chosen]
        cv=cv[:,chosen];w=w[chosen]*np.array([7.1,5.48,4.2,3.24,2.35,1.86])[kind]
        L=6;N=len(r);U=U[:,::2]
    width=w[:,None]*(1.-.956*U[0,:,0]**1.72)
    along=unit(np.gradient(path,axis=1))
    cross=unit(np.cross(along,n[:,None,:]))
    across=unit(cross*np.cos(col(cv[9]*2.2))+np.cross(cross,along)*np.sin(col(cv[9]*2.2)))
    strips=np.stack([path-width[:,:,None]*across,path+width[:,:,None]*across],2)
    fc=np.arange(len(r)*L*2).reshape(-1,L,2)
    quad=np.stack([fc[:,:-1,0],fc[:,:-1,1],fc[:,1:,1],fc[:,1:,0]],2).reshape(-1,4)
    return dict(strands=path,radii=width,fibre_color=linear(hue),kind=kind,root_faces=ids,root_bary=bc,
                hair=strips.reshape(-1,3),hair_faces=quad,
                hair_rgb=np.repeat((linear(hue)[:,None,:]*(.65+.54*U)).reshape(-1,3),2,0),
                hair_uv=np.broadcast_to(np.stack(np.meshgrid([0.,1.],U.ravel()),-1),(N,L,2,2)).reshape(-1,2))
