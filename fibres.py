"""Strand groups sampled once in material space. No frame-dependent noise."""
import numpy as np
from anatomy import ease,unit,linear
from pigment import regions

HAIR=('coil','wreath','under','curl','straight','shoulder','thin','bald')
BEARD=('none','short','regular','long','salt')
LABELS=('scalp','jaw','moustache','brow','upper_lash','lower_lash')
def distribution(p,n,d,kind):
    x,y,z=p.T;a=abs(x-.2)
    scalp,beard,must=regions(p,d)
    if kind==0:return (scalp**.71)*ease(-.52,.02,n[:,1])*ease(.99,.47,abs(n[:,0])*(a>79))
    if kind==1:return (beard**.72)*ease(-.7,-.1,n[:,2])*ease(.64,.2,n[:,1])
    if kind==2:return must*ease(-.13,.48,n[:,2])
    if kind==3:
        arch=14+4.6*np.cos((a-33)*.064)-.044*(a-30)
        thick=3.1*float(d['brow'])
        if d['sex']=='F':
            arch+=1.82+.83*np.exp(-((a-40)/12)**2)+.36*np.sin(.34*x)
            thick=4.18*float(d['brow'])*(.79+.35*ease(54.,25.,a))
        return np.exp(-((y-arch)/(.93*thick))**2)*ease(2.18,1.28,abs(y-arch)/thick)*ease(9,16,a)*ease(56,43,a)*ease(1,10,z)*ease(-.2,.4,n[:,2])
    u=(a-31)/13.3
    target=(3.7-5.4*u*u+.42*u) if kind==4 else (-5.5+3.2*u*u+.41*u)
    cutoff=14.-6.6*u*u
    return np.exp(-((y-target)/.92)**2)*ease(.99,.72,abs(u))*ease(cutoff,cutoff+1.7,z)*ease(0,.64,n[:,2]+.36)

def roots(base,d,kind,count):
    if kind>=4:
        from lid_edge import margin
        return margin(base,d,kind,count)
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
    if d['sex']=='F':counts[3]=1320
    if d['hair']=='thin':counts[0]//=2
    if d['beard']=='none':counts[1:3]=[0,0]
    if study:counts=[int(i*.38) for i in counts]
    ids=[];weights=[];allk=[]
    for k,count in enumerate(counts):
        if not count:continue
        tri,bc=roots(base,d,k,count)
        if k==3 and d['sex']=='F':
            # Rank across the arch, not by global height (which cuts off the tails).
            px,py,_=np.einsum('nij,ni->nj',base.canonical[base.f[tri]],bc).T
            ax=abs(px-.2)
            ridge=15.82+4.6*np.cos((ax-33)*.064)-.044*(ax-30)+.83*np.exp(-((ax-40)/12)**2)+.36*np.sin(.34*px)
            score=(py-ridge)/(.79+.35*ease(54.,25.,ax))+.63*np.sin(px*1.31+d['seed'])
            trim=int(round(count*(.25+.012*np.sin(.15*d['seed']))))
            keep=np.argsort(score,kind='stable')[trim:]
            keep.sort()
            tri,bc=tri[keep],bc[keep]; count=len(tri)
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
    t[lip]=unit(xyz((1.08+.69*ease(4,13,a)-1.35*ease(15,27,a))*s,-.81-.95*ease(10,24,a),.49))[lip]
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
    length[region]={'curl':31.,'straight':25.,'thin':24.,'bald':0.,'shoulder':61.,'coil':58.,'wreath':60.,'under':16.}[d['hair']]
    length[region]*=(.69+.42*ease(-18,65,y[region]))*(1.+.18*clump[region])
    length[kind==1]={'short':5.,'regular':19.,'long':53.,'salt':24.,'none':0.}[d['beard']]
    length[kind==1]*=(.48+.68*ease(-42,-111,y[kind==1]))
    length[lip]=(6.2 if d['beard']=='short' else 10.4)*(.76+.54*ease(5,18,a[lip]))
    length[lip]*=1.+.088*np.sin(.38*x[lip]+d['seed']*.17)+.045*s[lip]
    length[brow]=7.6
    if d['sex']=='F':
        length[brow]=6.8+1.90*cv[3,brow]
        t[brow]=tang(xyz(s*(.89+.66*cv[2]),.69-.037*(a-17)+cv[3]*.57,.14),n)[brow]
    length[region]*=.6+.41*ease(-16.,44.,y[region])
    length[mask]=np.where(kind[mask]==4,5.35,3.2)
    if d['sex']=='F':length[kind==4]*=1.25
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
    # Mandibular locks: the cheek sweeps inward, the chin projects and the
    # submental region descends. Small children orbit shared, irregular guides.
    j=np.flatnonzero(kind==1)
    if len(j):
        chin=ease(-76,-105,y)*ease(-5,20,z)
        cheek=ease(27.,60.,a)*ease(-108,-62,y)
        jawline=ease(-64,-100,y)
        guides=unit(xyz(-s*(.34*cheek+.12*jawline),-1.,.14+.47*chin+.14*cheek-.15*ease(4,-28,z)))
        curliness=(.29+.76*d['wave'])*(.73 if d['hair']=='straight' else 1.)
        frizz=np.sin(np.floor((x+1.35*np.sin(y*.21))/6.)*3.2+np.floor((y+z*.29)/7.)*7.71)
        var=np.sin(x*.19+y*.15+z*.08)+.36*frizz
        guides=unit(guides+side*(.165*var+.25*cv[8])[:,None])
        root=col(length[j]*(.65+.36*ease(-50,-109,y[j])))
        flow=guides[j,None,:]*U+n[j,None,:]*(.22*ease(.0,.35,U)+.113*U)
        locks=unit(np.cross(guides[j],n[j]))
        lift=unit(np.cross(locks,guides[j]))
        phi=col(3.1*frizz[j]+.36*cv[6,j])+U*col(4.21+2.48*var[j]+1.85*rnd[4,j])
        spiral=np.sin(phi)*locks[:,None,:]+np.cos(phi)*lift[:,None,:]
        wave=(.138*curliness*ease(.0,.33,U))*spiral
        wave+=col(.082*var[j])*locks[:,None,:]*np.sin(U*4.25)
        path[j]=r[j,None,:]+root*(flow+wave)
        thin=ease(.51,.01,density[1][j])
        path[j]=r[j,None,:]+(path[j]-r[j,None,:])*col(1.-.77*thin)
    if d['beard']=='long':
        # Let the ends hang from the chin rather than continuing along its normal.
        jaw=kind==1
        dist=(path[jaw,:,2]-r[jaw,2,None])
        path[jaw,:,2]-=dist*.53*U[0,:,0]**1.4
        path[jaw,:,0]-=.124*r[jaw,0,None]*U[0,:,0]**2
        path[jaw,:,1]-=6.5*U[0,:,0]**2
        # Weight and curl converge into irregular locks below the jaw. Use the
        # identical trajectories for near and distant views, including turns.
        side0=r[jaw,0];end=path[jaw,-1]
        phase0=(d['seed']%97)*.18
        u_beard=U[0,:,0]
        fall=ease(-75.,-117.,end[:,1])
        key=side0+.7*np.sin(.38*r[jaw,1])+.025*r[jaw,2]
        tips=np.array([-38.,-30.,-21.,-14.,-6.,1.7,10.,20.5,26.,35.,42.])
        tips+=1.32*np.sin(.31*tips+phase0)
        idx=np.argmin(abs(key[:,None]-tips),axis=1)
        centre=tips[idx]
        lift=np.sin(idx*4.72+phase0)+.54*np.cos(idx*2.3-phase0)
        # Shorter sides and sparse, separated, gently hooked terminal points.
        height=(.25*abs(centre)+.009*centre**2+3.3+5.9*lift+1.86*np.sin(.13*centre+phase0))
        goal=-173.+height+4.3*cv[13,jaw]+2.87*np.sin(key*.54)
        arc=ease(.06,1.,u_beard)[None,:]*fall[:,None]
        final=.73*centre+1.9*np.sin(phase0+.23*centre)+.69*cv[6,jaw]
        flow=2.0*np.sin(phase0+idx[:,None]*.82+5.14*u_beard)*np.sin(np.pi*u_beard)
        path[jaw,:,0]+=arc*(.86*(final-end[:,0])[:,None]+flow)
        path[jaw,:,1]+=arc*.86*np.clip(goal-end[:,1],-18.,34.)[:,None]
        path[jaw,:,2]+=arc*(2.6*lift[:,None]+1.6*np.sin(5.*u_beard+phase0))
        # Comb the very long submental guides too. Otherwise their ends can
        # fill all the space behind the smaller locks at screen resolution.
        line=path[jaw]
        trim_level=-172.+.018*centre**2+.14*abs(centre)+7.1*lift
        trim_level+=4.7*np.sin(phase0+centre*.168)+7.3*cv[1,jaw]+4.9*np.abs(cv[2,jaw])
        split=ease(1.,7.,d['seed']%11)
        trim_level+=split*(12.*np.exp(-(centre/6.)**2)-6.*np.exp(-((abs(centre)-15.)/10.)**2))
        trim_level=np.minimum(trim_level,r[jaw,1]-15.)
        z0=line[:,-1,1]
        line[:,:,1]+=np.minimum(1.,u_beard[None,:]**1.4)*np.maximum(0.,trim_level-z0)[:,None]
        q=ease(-86.,-144.,line[:,:,1])
        x0=(.69+.092*split)*centre+1.47*np.sin(phase0+.23*centre)+.85*cv[8,jaw]
        drift=1.24*np.sin(phase0+u_beard*7.+idx[:,None]*.87)
        line[:,:,0]+=q*(x0[:,None]+drift-line[:,:,0])*.945
        # Rest toward the convex chest. A cloth binding can still push these
        # stops outward. Each end bends on its own guide, unshared across gaps.
        depth=ease(-110.,-165.,line[:,:,1])
        drift_z=2.7*np.sin(.87*idx+phase0)+.52*cv[8,jaw]
        chest=43.+.39*(-line[:,:,1]-115.)-.0029*line[:,:,0]**2
        line[:,:,2]+=.69*depth*(chest+drift_z[:,None]-line[:,:,2])
        line[:,:,0]+=q*(1.3*np.sin(idx[:,None]*.52+4.*depth+phase0)*depth)
        line[:,:,0]+=q**1.4*(2.35*np.sin(idx*3.2+phase0)+1.12*np.cos(idx*.71))[:,None]
        line[:,:,1]+=q*(5.3*np.sin(.96*idx+phase0)+3.2*cv[11,jaw])[:,None]
        # Only the loose end can cross guide columns. Close to a low root,
        # grow along the neck normal before following the sweep over the chest.
        low=ease(-91.,-118.,r[jaw,1])[:,None,None]
        guide=unit(.78*n[jaw]+np.array([0.,-.39,.19]))
        short=r[jaw,None,:]+guide[:,None,:]*(5.+14.*rnd[6,jaw])[:,None,None]*U
        hold=ease(-10.,-46.,r[jaw,2])[:,None,None]
        release=ease(.0,.68,U)*(1.-.93*hold)
        line+=low*(1.-release)*(short-line)
        path[jaw]=line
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
        angle=np.maximum(theta,1.11 if loose else 1.36)+.058*np.sin(phase)
        angle-=.12*ease(2.5,3.14,angle)
        turns=ease(.01,.51,u)
        alpha=theta[:,None]*(1-turns)+angle[:,None]*turns
        end=-171.+13*np.sin(phase*3.5)+45*cv[3,ix]+(21 if not loose else 0.)+13.*np.sin(x0*.11+z0*.31)
        end+=13.*np.cos(theta*3.56+sign*.74)+10.*np.sin(phase*5.2)+7.*np.sin(sign*1.24+theta*2.1)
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
        Z+=ease(1.64,.86,angle)[:,None]*tuck*39.
        Z+=5.6*flare*np.sin(phase[:,None]+u*12.5)
        guide=np.stack([X,y1,Z],-1)
        path[ix]+=ease(.0,.49,U)*(guide-path[ix])
        path[ix,:,1]+=ease(.06,.61,u)*(y1-path[ix,:,1])
    if d['hair'] in ('coil','wreath','under'):
        from updo import route
        ix=np.flatnonzero(region)
        path[ix]=route(d['hair'],r[ix],face,cv[:,ix],U)
    # The fringe has short, narrow hairs between the regular locks.
    if d['hair'] not in ('thin','bald'):
        br=region&(density[0]<.75)
        tip=col(.25+.75*ease(.0,.68,density[0][br]))
        baby=r[br,None,:]+col(4.+7.*rnd[8,br])*(t[br,None,:]*U+n[br,None,:]*(.28*U+.14*np.sin(3.14*U)))
        path[br]=tip*path[br]+(1-tip)*baby
    path[mask,:,1]+=np.where(kind[mask]==4,2.,-.48)[:,None]*U[0,:,0]**2
    path[:,0]=r
    # Reuse the same root and random streams. Only low-coverage, lateral
    # scalp locks are softened, with a separate length for each fine hair.
    fine=np.zeros(N)
    if not d.get('classic') and d['hair'] in ('curl','straight'):
        az=np.arctan2(a,z+76.)
        fine=region*ease(.41,.67,az)*ease(1.53,1.19,az)*ease(-22,3,y)
        fine*=ease(1.,.27,density[0]+.24*cv[12])
        short=xyz(.17*s,-.4+cv[15],.62+.45*cv[2])
        tangent=unit(tang(short,n))
        arc=n[:,None,:]*(1.36+cv[8])[:,None,None]*np.sin(2.13*U)
        tip=tangent[:,None,:]*(2.8+8.9*rnd[15])[:,None,None]*U
        path+=col(fine)*(r[:,None,:]+arc+tip-path)
    # Feather the part, temples and nape separately. Keep the roots attached even
    # when the moving head is fitted to a different GNM body.
    if d['hair'] in ('coil','wreath'):
        angle=np.arctan2(a,z+76.)
        edge=ease(.99,.02,density[0]+.29*cv[8])*region
        nape=ease(1.33,1.94,angle)*ease(-21.,-59.,y)
        ear=ease(.76,1.06,angle)*ease(1.475,1.25,angle)*ease(24.,2.,y)
        loose=np.maximum(edge,.93*nape+ear*ease(.77,.19,rnd[13]))*region
        loose=np.maximum(loose,.91*region*ease(.95,.04,density[0])*ease(32,48,y))
        pull=ease(.25,.84,loose+cv[7]*.36)
        drop=np.maximum(nape,ear)
        vec=tang(xyz(s*(.41+cv[11]*.74),1.02-2.93*drop+.65*cv[7],-.98+.53*cv[10]),n)
        length=(3.5+11.*rnd[6])*(.74+1.17*drop)+(rnd[11]>.88)*7.
        arc=(.58+1.41*rnd[9]+1.44*drop)
        drift=np.cross(vec,n)[:,None,:]*np.sin(5.1*U+col(cv[3]*5.3))*col(1.+drop)*U
        end=r[:,None]+col(length)*vec[:,None]*U+col(arc)*n[:,None]*np.sin(2.49*U)+drift
        end[:,:,1]-=col(drop*8.)[:,:,0]*U[0,:,0]**2
        path+=col(pull)*(end-path)
        fine=np.maximum(fine,loose*.95)
        # Lift the middle part off the forehead gradually over a broad span.
        front=region*ease(20,58,y)*ease(-39,-8,z)
        path[:,:,1]+=col(front*ease(30,3,a)*3.5)[:,:,0]*np.sin(U[0,:,0]*np.pi)**1.32
    # Reduce the contribution of long guides at the entire rim, including
    # the front edge and the lower occiput. Follow local comb direction.
    if np.any(region):
        rim=region*ease(.98,.10,density[0]+.26*cv[6])
        fine=np.maximum(fine,.87*rim)
        ix=np.flatnonzero(rim>.04)
        guide=unit(path[ix,2]-r[ix])
        grain=unit(np.cross(guide,n[ix]))
        lay=unit(guide+.54*cv[3,ix,None]*grain+.095*n[ix])
        wisps=r[ix,None,:]+col(3.+13.5*rnd[8,ix])*U*lay[:,None,:]
        wisps+=np.sin(U*3.6)*col(.43+1.25*rnd[12,ix])*n[ix,None,:]
        path[ix]+=col(ease(.13,.96,rim[ix]+.36*cv[13,ix]))*(wisps-path[ix])
    hue=np.broadcast_to(d['dark'],(N,3)).copy()
    if 'beard_color' in d:hue[(kind==1)|(kind==2)]=d['beard_color']
    hue[brow]*=.93
    hue[mask]=[.11,.064,.051]
    salt=(.41 if d['beard']=='salt' else np.clip((d['age']-40.)/49.,0,.77))
    # A silver lock is composed of grey, undyed dark hairs and a smaller
    # number of pale fibres. Reduce isolated hot highlights.
    silver=(kind<3)*np.clip(salt*(1.+.38*clump),0.,.89)
    grey=(rnd[4]<silver)&(kind<3)
    ash=np.array([.59,.56,.511])*(.90+.112*clump[:,None]+.18*cv[7,:,None])
    if salt>0.:
        # The first pale hairs still carry pigment, especially at the root.
        ash*=.68+.32*ease(.10,.64,salt)
    if salt>.28:
        natural=(kind<3)&~grey
        hue[natural]*=np.where(hue[natural].mean(1)>.41,.50+.27*rnd[14,natural],.97)[:,None]
        snow=(kind<3)&(rnd[4]<silver*.28)
        ash[snow]*=1.18
        soft=np.flatnonzero(kind<3)
        bundles=np.column_stack([kind[soft],np.floor(roots0[soft]/[6.4,7.4,7.8])])
        _,index=np.unique(bundles,axis=0,return_inverse=True)
        index=index.ravel()
        groups=np.zeros((int(index.max())+1,L,3))
        np.add.at(groups,index,path[soft])
        groups/=np.bincount(index)[:,None,None]
        influence=.35*ease(0.,.48,U)*col(ease(.28,.65,salt)*(.95+.25*cv[13,soft]))
        if d['beard']=='long':
            influence*=1.-(kind[soft,None,None]==1)*ease(.43,.88,U)
        path[soft]+=influence*(groups[index]-path[soft])
    hue[grey]=ash[grey]
    if not d.get('classic'):
        # Colour is inherited independently of the hairline and root count.
        base_tint=.57*d['dark']+.43*d.get('beard_color',d['dark'])
        light=float(ease(.39,.69,np.mean(base_tint)))
        share=np.clip(.86*salt+.33*light+.09*ease(45,75,d['age']),0.,.94)
        hue[brow]=base_tint*.89
        mixed=brow&(rnd[7]<share)
        hue[mixed]=np.array([.60,.574,.53])*(.80+.38*rnd[9,mixed,None])
        hue[region]+=(.085*fine[region])[:,None]
    if d['beard']=='long':
        ix=np.flatnonzero(kind==1)
        valley=np.cos(.62*(x[ix]-.04*y[ix])+d['seed']*.076)
        hue[ix]*=(.91+.19*valley)[:,None]
    muted=np.maximum((kind<=3)*ease(.12,.53,salt),.86*grey)
    hue*=np.exp((cv[6]*(1.08-.80*muted)+(.243-.17*muted)*clump)[:,None])
    hue=np.clip(hue,.023,.88)
    w=np.array([.221,.123,.077,.074,.062,.04])[kind]
    if study:w*=2.3
    w*=.51+.86*rnd[10]
    w*=np.where(kind>2,1.,.78+.27*ease(-25.,-83.,y))
    w[brow]*=float(d["brow"])**(.48 if d['sex']=='F' else 1.)
    if d['sex']=='F':w[brow]*=.86*(1.+.027*np.sin(.58*d['seed']))
    w[fuzzy]*=.42
    w*=1.-muted*.13
    w*=1.-fine*(.61+.285*rnd[9])
    if d['hair']!='thin':w[region]*=.36+.65*ease(.03,.88,density[0][region])
    for k in (1,2):
        sel=kind==k
        w[sel]*=.57+.49*ease(.01,.72,density[k][sel])
    if d['hair']=='under':w[region]*=.77
    # Translucent new growth spends its first millimetres over exposed skin.
    transition=ease(.97,.27,density[0])*region
    w*=1.-.20*transition
    hue+=transition[:,None]*.18*(d['skin']-hue)
    from lid_edge import fan
    fan(kind,r,path,cv,U,d)
    w[kind==4]*=1.64
    w[kind==5]*=.25
    hue[mask]=[.159,.101,.071]
    # Thin the lash rows before selecting the far subset. Scalp and beard seeds
    # are independent of this change. Use a single row of fine lashes.
    selected=np.r_[np.flatnonzero(kind<4),np.flatnonzero(kind==4)[:162],np.flatnonzero(kind==5)[:29]]
    kind=kind[selected];ids=ids[selected];bc=bc[selected];n=n[selected];roots0=roots0[selected]
    r=r[selected];path=path[selected];hue=hue[selected];cv=cv[:,selected];w=w[selected];N=len(r)
    if far:
        # Same guides at both distances. Use full-length sections rather than
        # randomly resampling the scalp, and keep both endpoints of every lock.
        take=[]
        # Spend the missing beard's budget on long hair. Preserve grey coverage
        # in sparse styles. A guide now represents the mean light reflected
        # by nearby roots of the same kind instead of one arbitrary white hair.
        limits=[960,710,215,206,78,22]
        if d['hair']=='thin':limits=[1152,1030,268,214,78,22]
        if d['hair']=='bald':limits=[0,1440,348,249,78,22]
        if d['beard']=='none':limits[0]=1860
        for k,limit in enumerate(limits):
            subset=np.flatnonzero(kind==k)
            if not len(subset):continue
            if k==0 and d['hair']=='thin':limit//=2
            if study:limit=int(.38*limit)
            take.append(subset[np.linspace(0,len(subset)-1,limit,dtype=int)])
        chosen=np.concatenate(take)
        local=np.floor(roots0/np.where((kind<1)[:,None],16.,10.)).astype(int)
        _,label=np.unique(np.column_stack([kind,local]),axis=0,return_inverse=True)
        label=label.ravel()
        nlocal=np.bincount(label)
        rgb=linear(hue)
        bins=np.stack([np.bincount(label,weights=component) for component in rgb.T],axis=1)
        mean=(bins/nlocal[:,None])[label]
        approx=.76*mean+.24*rgb
        group=kind<3
        shade=np.where(approx<=.0031308,approx*12.92,1.055*(approx**(1/2.4))-.055)
        hue[group]=shade[group]
        if d['beard']=='long':
            sel=kind==1
            hue[sel]*=(.96+.135*np.sin(.67*roots0[sel,0]+d['seed']))[:,None]
        kind=kind[chosen];ids=ids[chosen];bc=bc[chosen]
        n=n[chosen];r=r[chosen];path=path[chosen,::2];hue=hue[chosen]
        cv=cv[:,chosen];w=w[chosen]*np.array([6.7 if d['hair']=='shoulder' else 9.1,7.3 if d['hair']!='bald' else 4.1,5.4,4.1,2.56,1.86])[kind]
        L=6;N=len(r);U=U[:,::2]
    width=w[:,None]*(1.-.956*U[0,:,0]**1.72)
    if d['beard']=='long':
        width[kind==1]*=(1.-.71*ease(.30,.90,U[0,:,0]))*(.76 if far else .93)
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
