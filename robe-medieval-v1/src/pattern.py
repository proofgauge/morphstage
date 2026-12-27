"""Surface coordinates for tailored pieces. All decorations follow the warp."""
import mesh
from pose import *
from wardrobe import *
from mesh import add, grid, unit, parts, tube, pole
face=V([.49,.303,.167])
hair=V([.083,.043,.026])
dark=V([.04,.021,.012])
def strip(part,mat,p,col,span=None,closed=False,flip=True):
    h,w=p.shape[:2]
    if closed:
        p=np.concatenate([p,p[:,:1]],1)
        if np.ndim(col)==3 and col.shape[1]==w:
            col=np.concatenate([col,col[:,:1]],1)
        w+=1
    # Consistent parameter directions along open cuts and across the back seam.
    f=grid(h,w)
    if part=='Tunic':
        row,colidx=divmod(f[::2,0],w)
        hole=(row>=2)&(row<22)&(abs((colidx+.5)%(N//2)-N//4)<14)
        f=f[np.repeat(~hole,2)]
    dx=np.gradient(p,axis=1)
    if closed:dx[:,0]=dx[:,-1]=.5*(p[:,1]-p[:,-2])
    n=unit(np.cross(dx,np.gradient(p,axis=0)))
    if flip:f,n=f[:,::-1],-n
    if span is None:span=(1.,1.)
    uv=np.stack(np.meshgrid(np.linspace(0,span[0],w),np.linspace(0,span[1],h)),2)
    color=np.broadcast_to(col,p.shape)
    add(part,mat,p,f,uv,color.reshape(-1,3),n.reshape(-1,3))
    return n[:,:p.shape[1]-int(closed)]

def orb(part,pos,size,col,mat='Wood',k=16,rot=np.eye(3)):
    a,h=np.meshgrid(np.arange(k)*2*pi/k,np.linspace(-1.566,1.566,k//2+1))
    q=vec(sin(a)*cos(h),sin(h),cos(a)*cos(h))
    r=V(size)
    strip(part,mat,pos+(q*r)@rot.T,col,(2*pi*np.max(r),pi*np.max(r)),True,False)

def sweep(part,mat,path,r,col,spike=0,k=24):
    tangent=unit(np.gradient(path,axis=0))
    # Rotation-minimising frame. Keep the initial reference parallel to the back.
    b=unit(np.cross(tangent[0],Z if 'leg' not in str(part) and part!='Hose' else X))
    axes=[]
    for z in tangent:
        b=unit(b-z*(z@b))
        axes.append(b)
    a=np.arange(k)*2*pi/k
    t=np.linspace(0,1,len(path))[:,None]
    q=sin(a)[None,:,None]*np.cross(tangent,axes)[:,None,:]+cos(a)[None,:,None]*V(axes)[:,None,:]
    radius=np.broadcast_to(r,(len(path),))[:,None]+spike*(.0027*sin(7*a+3*t)+.0038*sin(4*a-2*t)
                +.0041*sin(42*t+2.5*cos(a))*exp(-((t-.55)/.217)**2)+.006*soft(.1,-.73,q[:,:,1]))
    p=path[:,None,:]+q*radius[...,None]
    if part:strip(part,mat,p,col,(float(np.max(r))*6.28,.59),True,False)
    return p,q

def limb(m,side):
    a,b,c=m.hands[side]
    t=np.linspace(0,1,37)
    u,v=unit(b-a),unit(c-b)
    def hinge(x):
        return .5*(x+np.sqrt(x*x+.019))
    path=a+np.outer(2*t,b-a)+np.outer(2*hinge(t-.5),a-2*b+c)
    root=m.width**.57
    narrow=m.year>=1300 and m.role in ('merchant','worker','spinner','child','elder')
    wide=m.role in ('monk','nun','queen')
    ref=[0,.065,.145,.26,.46,.56,.81,.94,.982,1.]
    rad=np.interp(t,ref,[.074,.092,.101,.087,.076,.077,.068,.065,.066,.06])*root
    rad+=soft(.47,.96,t)*(-.017*narrow+.024*wide)
    path-=np.outer(soft(.71,1,t),v*.008)
    p,q=sweep(None,m.mat,path,rad,m.base,1.,96)
    # A continuous cut around the armhole. The two selvages share a contour.
    mid=side*N//4%N
    ring=m.outer[:,mid+np.arange(14,-15,-1)]
    rootline=np.concatenate([ring[2,14:-1],ring[2:22,-1],ring[22,:0:-1],ring[22:2:-1,0],ring[2,:14]])
    if side==1:rootline=np.roll(rootline,48,0)
    h=np.arange(15)[:,None,None]/14
    p[:15]=mix(rootline,p[14],h)
    crest=-side*cos(2*pi*np.arange(96)/96)
    p[:15]+=sin(pi*h)*vec((.058+.048*crest-.023*(1-crest)*soft(.56,1.,m.q[-1]))*side,.061*crest,-.033*sin(2*pi*np.arange(96)/96))
    for j in range(13):
        p[1:17]+=.21*(p[:16]+p[2:18]-2*p[1:17])
    strip('Sleeves',m.mat,p,m.base,(.501,.604),True,False)
    edge=p[-4:-1]+.0013*q[-4:-1]
    if m.rich or m.role in ('bishop','priest','merchant'):
        strip('Cuffs','Trim',edge,flax,(.378,.084),True,False)
    elif narrow:
        for j in range(22,36,3):
            at=48 if side==1 else 0
            orb('Fastening',p[j,at],.006,umber,'Leather',10)
    # Separate body and cloth volumes, with a carved shoulder rounding at the socket.
    sweep('Body.arm','Wood',path,np.interp(t,[0,.19,.44,.58,1],[.048,.059,.044,.043,.029])*root,face,k=16)
    orb('Body.arm',a,[.062*root,.054*root,.056*root],face)
    m.armpit.append(p[11])
    # Rounded palm with a fan of four fingers and opposed thumb.
    grip=m.staff and side==-1 and m.action!='raise'
    if grip:d=Z
    elif m.sit:d=unit(V([-.51*side,-.277,1.]))
    elif m.action=='kneel':d=unit(V([-.671*side,.612,.18]))
    else:d=v
    x=unit(np.cross(d,X))
    y=unit(np.cross(d,x))
    hand=V([x,y,d]).T
    orb('Body.hand',c+.041*d,[.039,.024,.059],face,k=18,rot=hand)
    for j in range(4):
        start=c+d*.069+(j-1.5)*.017*x
        end=start+d*(.068-abs(j-1.3)*.012)+y*(.027 if grip else .011)*side
        tube('Body.hand','Wood',[start,mix(start,end,.54)-y*.006*side,end],.008,face,8)
        orb('Body.hand',end,.008,face,k=8)
    pole('Body.hand','Wood',c+.02*d+.026*x,c+.077*d+.037*x+.015*side*y,.011,face)
    return c+.077*d

def head(m):
    o=m.head
    size=1.15 if m.role=='child' else 1.
    r=m.rot
    def at(v):return o+r@(V(v)*size)
    h=slate*.91 if m.old else hair
    prof=[(-.111,.018,.045,.036),(-.106,.039,.063,.024),(-.093,.052,.073,.019),
          (-.071,.064,.081,.009),(-.04,.069,.089,.005),(-.021,.076,.093,.003),
          (.002,.078,.092,.002),(.015,.079,.097,0.),(.046,.078,.097,-.004),
          (.077,.069,.091,-.009),(.099,.051,.066,-.011),(.114,.027,.032,-.013),(.119,.001,.002,-.014)]
    y,w,d,b=V(prof).T[:,:,None]
    a=A[::2]
    p=vec(power(sin(a),.88)*w,y,power(cos(a),.74)*d+b)
    strip('Body.head','Wood',o+p*size@r.T,face,None,True,False)
    for s in (-1,1):
        orb('Body.head',at([.077*s,-.021,.001]),V([.011,.024,.015])*size,face,k=12,rot=r)
        for key,height,dep,shade,rad in [('brow',.011,.094,h,.0036),('lid',-.004,.091,dark,.0023)]:
            path=[at([s*x,height+dh,dep+dz]) for x,dh,dz in [(.013,.000,.001),(.028,.004,.0),(.041,.003,-.006),(.053,-.001,-.015)]]
            tube('Body.head','Wood',path,rad,shade,8)
    orb('Body.head',at([0,-.028,.098]),V([.012,.028,.012])*size,face*.98,k=12,rot=r@rx(-.337))
    tube('Body.head','Wood',[at([x,-.065+.001*cos(x*210),.092-8*x*x]) for x in np.linspace(-.026,.026,11)],.00186,umber,8)
    if m.cap not in ('veil','coif') or m.role=='nun':
        # Scalloped hairline, a circular tonsure on the lighter crown.
        t=np.linspace(0,1,17)[:,None]
        start=.94 if m.cap=='tonsure' else .019
        ang=mix(start,1.811-.586*cos(a)+.037*sin(12*a),t)
        shape=1+.02*sin(23*a+ang)
        p=vec(.089*sin(a)*sin(ang)*shape,.129*cos(ang)+.006,.113*cos(a)*sin(ang)*shape-.004)
        if not m.cap or m.cap=='crown':
            p[:,:,2]-=.012*soft(.25,-.53,cos(a))*sin(ang)
        strip('Body.hair','Wood',o+p*size@r.T,h*(.84+.16*cos(23*a+ang))[:,:,None],None,True)
    neck=spine(m,np.linspace(.439,.645,10)[:,None],.055*sin(a),.057*cos(a)+.018)
    strip('Body.neck','Wood',neck,face,None,True,False)
    if m.old or m.role=='king':
        t=np.linspace(0,1,16)[:,None]
        q=np.linspace(-1.33,1.33,34)
        p=vec(.067*sin(q)*(1-.69*t),-.038-.042*cos(q)-t*(.051+.016*cos(3*q)**2),
              .056+.077*cos(q)+.005*cos(22*q+2*t))
        strip('Body.hair','Wood',o+p@r.T,h*(1+.21*cos(q*22+t))[:,:,None],None)


def body(m):
    # Grading landmarks from the seated long tunic. The back waist stays continuous.
    i=np.arange(BAND+1)[:,None]
    def line(knots):
        return np.interp(i,[0,1,2,4,6,10,14,19,22,26,29,31,33,34],knots)
    h=line([.568,.567,.561,.547,.521,.47,.413,.346,.293,.234,.194,.163,.14,.128])
    x=line([.086,.098,.148,.205,.223,.227,.213,.19,.182,.183,.184,.18,.172,.172])
    front=line([.087,.098,.11,.122,.131,.15,.164,.17,.17,.171,.17,.166,.159,.159])
    back=line([.078,.086,.097,.106,.114,.124,.126,.121,.115,.116,.124,.125,.119,.119])
    h=h+.066*m.sit*soft(16,32,i)-.047*soft(8,0,i)*soft(-.04,1.,C)
    grade=1+(m.width-1)*soft(0,4,i)
    w=soft(1,11,i)*soft(34,31,i)
    late=m.year>=1300 and m.role in ('worker','merchant','spinner','child','elder')
    lift=soft(20,30,i)*(.021*late+.015*m.female)
    phase=A+.08*cos(.19*i+m.seed)
    tuck=exp(-((i-30.1-.86*sin(4*A+m.seed))/1.32)**2)
    wrinkle=w*(.008*cos(9*phase+m.seed)+.006*sin(13*phase+.9*m.seed)+.004*sin(5*A+.22*i)
         +.012*tuck+.007*cos(.51*i+4*A+m.seed)*soft(.5,.92,C)+.008)
    wrinkle*=1-.84*soft(-.29,-.83,C)*soft(18,29,i)
    wrinkle+=.002*m.breath*soft(30,17,i)*soft(2,12,i)*np.maximum(0,C)
    width=(x-lift)*grade*power(S,.85)+wrinkle*S
    depth=(np.where(C>0,front,back)-.52*lift)*grade*power(C,.85)+wrinkle*C
    top=spine(m,h-.004*tuck,width,depth)
    skirt=fall(m,top[-1])
    outer=np.concatenate([top[:-1],skirt])
    # A separately dimensioned torso is retained as an actual mesh for the intersection test.
    t=np.linspace(0,1,24)[:,None]
    a=A[::3]
    width=np.interp(t,[0,.19,.53,.80,.913,1],[.133,.119,.125,.166,.156,.055])*m.width
    thick=np.interp(t,[0,.194,.5,.74,.93,1],[.099,.084,.087,.098,.083,.045])*m.width
    skin=spine(m,-.042+.551*t,width*sin(a),thick*cos(a)+.016)
    strip('Body.torso','Wood',skin,face,None,True,False)
    if m.poverty:
        skirt[-1,:,1]+=.011*sin(31*A)+.004*cos(17*A)
        outer[-1]=skirt[-1]
    bleed=soft(len(outer)-8,len(outer)-1,np.arange(len(outer))[:,None])**1.63
    clay=(.44+.19*sin(15*A+m.seed)+.21*cos(32*A)+.14*cos(5*A))*(1 if m.poverty else .52)
    dye=mix(m.base,umber*.615,(bleed*clay)[:,:,None])
    strip('Tunic',m.mat,outer,dye,(1.412,.44+.89*m.length),True)
    m.collar=outer[0]
    m.outer=outer
    tube('Neckline',m.mat,np.vstack([outer[0],outer[0,0]]),.006,m.base*.73)
    if m.rich:
        strip('Border','Trim',outer[-4:]+.002*vec(S,0,C),flax,(1.68,.084),True)
    else:
        tube('Turn','Flax',np.vstack([outer[-1],outer[-1,0]]),.003,m.base*.68)
    if m.poverty:
        for i,j in [(60,4),(72,-17),(49,46)]:
            patch=outer[i:i+7,j:j+9]+.0025*vec(S[j:j+9],0,C[j:j+9])
            strip('Mend','Flax',patch,ash*.492 if i==60 else umber,(.106,.118))
            border=np.concatenate([patch[0],patch[1:,-1],patch[-1,-2::-1],patch[-2::-1,0]])
            for k in range(0,len(border)-1):
                pole('Stitch','Cord',border[k],mix(border[k],border[k+1],.62),.00138,oat*.663,k=5)
        for j in range(0,N,3):
            tip=outer[-1,j]
            tube('Fray','Cord',[tip,tip+[.002,-.008,.002],tip+[.003*sin(j),-.015-.006*cos(j),0]],.00122,ash,k=4)
    if m.band:
        ring,tail=girdle(m,outer)
        if m.rope:
            for k in range(3):
                a=2*pi*k/3
                p=ring[4]+.007*vec(S*cos(36*A+a),sin(36*A+a),C*cos(36*A+a))
                tube('Belt','Cord',np.vstack([p,p[0]]),.0059,oat*.8,7)
                tube('Belt','Cord',tail[:,2*k+1],.005,oat*.83,7)
            for j in [9,17,26]:
                orb('Belt',tail[j,3],.014,oat*.72,'Cord',12)
        else:
            strip('Belt','Leather',ring,bark,(1.22,.045),True)
            strip('Belt','Leather',tail,bark,(.022,.287))
            orb('Buckle',tail[0,3]+.004*Z,[.031,.025,.01],gold,'Gold')
    if m.pouch and m.role!='pilgrim':
        p=outer[39,15]+[.043,-.046,.038]
        orb('Purse',p,[.092,.101,.059],bark,'Leather',24)
        orb('Purse',p+[.006,.038,.014],[.088,.061,.062],umber,'Leather',24)
        orb('Purse',p+[.021,-.009,.067],.009,gold,'Gold')
        tube('Purse','Cord',[p+[-.051,.046,.014],outer[33,14]+[.014,0,.029],p+[.044,.05,.015]],.007,umber)
    if m.apron or m.scap is not None or m.role=='knight':
        knight=m.role=='knight'
        a=12 if m.apron else 18 if knight else 9
        for j in ([0] if m.apron else [0,N//2]):
            ix=np.arange(-a,a+1)+j
            short=35 if m.apron else 0
            base=outer[short:-6,ix]
            lift=.016+.007*cos(13*A[ix])+.011*soft(.34,.78,np.linspace(0,1,len(base))[:,None])
            if knight:lift+=.009
            if m.scap is not None:lift*=.188+.812*soft(19,25,np.arange(len(base))[:,None])
            flap=base+lift[:,:,None]*vec(S[ix],.34,C[ix])
            color=m.trim if knight or m.apron else m.scap
            strip('Panel','Flax' if m.apron else 'Wool',flap,color,(.37,1.1))
            if knight:
                for band in [flap[12:19],flap[3:-9,16:21]]:
                    strip('Device','Flax',band+.002*Z*(1 if not j else -1),oat,(.25,.52))

def legs(m):
    for side,i in [(-1,57),(1,61)]:
        a=m.p[0]+[side*.084,0,0]
        b,c=m.p[i:i+2]
        t=np.linspace(0,1,25)
        h=.5*(t-.5+np.sqrt((t-.5)**2+.0367))
        path=a+np.outer(2*t,b-a)+np.outer(2*h,a-2*b+c)
        rad=np.interp(t,[0,.17,.42,.5,.68,.96,1],[.071,.075,.056,.048,.055,.034,.032])
        sweep('Body.leg','Wood',path[:-2],rad[:-2],face,k=20)
        sweep('Hose','Mail' if m.role=='knight' else 'Wool',path[6:],rad[6:]+.012,steel if m.role=='knight' else ash*.52,k=18)
        shoe=bark if not m.rope else face
        o=c+[0,-.035-.061*m.kneel,.049-.097*m.kneel]
        orb('Shoes',o,[.057,.044,.128],shoe,'Leather',18)
        orb('Shoes',o+[0,-.032,0],[.058,.016,.13],dark,'Leather',20)
        if m.rope:
            for j in (.012,.084):
                p=vec(.057*sin(A[::6]),.036*cos(A[::6]),j)+o
                tube('Shoes','Leather',p,.009,bark)
