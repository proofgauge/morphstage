"""Analytic stance and swing, clamped anatomical joints in withers-height units."""
from shapes import *
from dataclasses import dataclass

@dataclass
class Spec:
    name:str
    height:float
    stride:float
    front:float
    rear:float
    span:float
    hip:float
    shoulder:float
    neck:tuple
    poll:tuple
    pitch:float
    toe:float
    vertebrae:tuple
    duty:tuple=(.589,.619)
    young:bool=False
    sink:float=.386
    feed:float=2.056
    rate:float=.241
def ramp(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def progression(s,t,gait,speed,seconds):
    if gait not in ('walk','low','stop'):
        return 0.,0.
    if gait=='stop':
        start=seconds*.355
        period=seconds*.46
        u=max(0,min(1,(t-start)/period))
        return (min(t,start)+period*(u-.5*u*u))*speed/s.height,1-u
    return t*speed/s.height,1.
def pose(s,t,gait='walk',speed=1.1,seconds=4,offset=0):
    x,velocity=progression(s,t,gait,speed,seconds)
    phase=x/s.stride+offset
    ph=phase*2*pi
    active=gait in ('walk','low','stop')
    u=t/max(.001,seconds)
    fold=ramp((u-.067)*1.37) if gait in ('lie','sit') else (1-ramp((u-.096)*1.36) if gait=='rise' else 0.)
    sit=gait=='sit'
    graze=(ramp(u*4.4)*(1-.73*ramp((u-.81)*5))) if gait=='graze' else 0.
    look=sin(pi*ramp(u)) if gait=='turn' else 0.
    roar=sin(pi*ramp(u)) if gait=='roar' else 0.
    low=.121 if gait=='low' else 0.
    bob=(.013*sin(2*ph-.65)*velocity if active else 0)+.003*sin(2.88*t)
    lower=(.299 if sit else s.sink)*fold+low
    center=V([x,velocity*.019*sin(ph+.44),bob-lower])
    tilt=ry(-.393*fold if sit else .024*cos(2*ph+.23)*velocity)
    def trunk(q):
        return tilt@V(q)+center
    legs={}
    # Sequential lateral walk: hind, fore on same side, opposite hind, opposite fore.
    for fo,side,touch,label in [(0,1,0,'LH'),(1,1,s.rate,'LF'),(0,-1,.5,'RH'),(1,-1,s.rate+.5,'RF')]:
        duty=s.duty[0 if fo else 1]
        cx=s.front if fo else s.rear
        cycle=(phase-touch)%1
        if active:
            if cycle<duty:
                fx=s.stride*(.5*duty-cycle)
                lift=0.
            else:
                q=(cycle-duty)/(1-duty)
                # The departing forefoot clears the track before the hind foot advances.
                timing={'donkey':.084,'sheep':.103,'lion':.096}[s.name]
                w=q+(timing if fo else -timing)*sin(q*pi)
                fx=s.stride*(.5*duty-cycle+w-sin(w*2*pi)/(2*pi))
                lift=.117*sin(q*pi)**2*ramp(velocity*2.7)
        else:
            fx=(.036 if fo else -.02)*side
            lift=0
        tuck=fold*(1-int(fo and sit))
        # Fold a pair in sequence. The hoof lifts before changing position.
        start=(.012 if fo else .467)+(.152 if side<0 else 0)
        step=ramp((tuck-start)/.365)
        fx+=(.208 if not fo else -.168)*step
        if 0<step<1:lift=.053*sin(pi*step)**2
        spacing=(.064 if fo else -.064) if s.name=='donkey' and active else 0.
        base=V([x+cx+fx+spacing,s.span*side,lift])
        glide=fx*(.268 if fo else .111) if s.name=='donkey' else fx*(.299 if fo else .174)
        load=.016*max(0,sin(pi*cycle/duty)) if cycle<duty and active else 0
        if s.name=='lion' and not fo:glide*=.396
        root=trunk((cx+glide+( .023 if fo else 0),side*s.span*.761,
                    (s.shoulder if fo else s.hip)-load))
        if s.name=='donkey' and not fo:root[0]+=.011
        blade=trunk((cx+glide*.935+(-.112 if fo else -.023),side*s.span*.714,
                     (.963 if fo else .918)-load))
        ankle=base+[-.035,0,s.toe+.035]
        u0=root-ankle
        # Move the carpus ahead of the fetlock; the hock points backwards.
        bend=(.014 if fo else -.081)+(lift*(.88 if fo else -.41))
        joint=ankle+u0*(.324 if fo else .323)+[bend,side*.005,0]
        elbow=root*.509+joint*.491
        elbow[0]+=(-.103 if fo else .142)*(1+fold*.419)-fx*.109
        if fo:
            joint[0]+=.286*tuck
            joint[2]-=.083*tuck
            elbow[0]-=.058*fold
        else:
            joint[0]-=.18*tuck
            joint[2]-=.054*tuck
            elbow[0]+=.093*fold
        if s.name=='lion':
            elbow[0]+=.041 if fo else -.027
            joint[0]+=.027 if not fo else -.028
            if sit and fo: joint[0]+=.014*fold
        if s.name=='donkey':
            if fo:elbow[0]+=.047
            if not fo:
                elbow[0]-=.028
                joint[0]+=.031
        for p in (root,blade,ankle,joint,elbow):
            p[2]=max(.096,p[2])
        legs[label]=(base,blade,root,elbow,joint,ankle,lift==0)
    neck=trunk(s.neck)
    rel=V(s.poll)-s.neck
    yaw=1.26*look+.029*sin(3.7*t)
    theta=(s.feed*graze+.48*low-.464*roar+.019*sin(2*ph+.3)*velocity)
    poll=neck+rz(yaw)@ry(theta)@rel
    if graze>0:
        poll[2]-=graze*(.022+.004*sin(11*t))
    angle=s.pitch+.723*graze+.137*low-.747*roar+.039*cos(2*ph)*velocity+.011*sin(5*t)
    return dict(center=center,tilt=tilt,legs=legs,neck=neck,poll=poll,head=rz(yaw)@ry(angle),
                pitch=angle,yaw=yaw,roar=roar,graze=graze,phase=ph,fold=fold,travel=x)

SEAT=V([.027,0,1.046])
def donkey(age,weight):
    h=1.152*(weight/185)**.26
    return Spec('donkey',h,1.095,.357,-.377,.105,.795,.749,
                (.328,0,.783),(.625,0,1.137),.828,.062,(7,18,5,5,18),
                duty=(.641,.635),sink=.456,feed=1.773,rate=.237)
from scipy.ndimage import map_coordinates

black=V([.011,.008,.006])
muzzle=V([.051,.031,.024])
bone=V([.847,.752,.574])
brown=V([.259,.128,.061])

def eye(g,c,d,r,feline=False):
    q=frame(d)
    if not feline: q=q@rz(-.626*np.sign(d[1]))
    else: q=q@rz(.169*np.sign(d[1]))
    o=V(c)
    # Corneal sheen, dark moist lid, iris rays and the species' pupil.
    def loc(x,y,z):
        return o+q@V([x,y,z])*r
    g.oval(o,[1.301*r,.877*r,.445*r],black,q,k=30,shine=.181)
    def iris(u):
        angle=np.arctan2(u[:,:,1],u[:,:,0])
        col=V([.246,.137,.037]) if feline else V([.168,.065,.021])
        return col*(.878+.164*np.sin(39*angle)+.1*np.sin(71*angle)+.116*u[:,:,1])[:,:,None]
    g.oval(loc(0,0,.319),V([.898,.831,.323])*r,iris,q,k=36,shine=.172)
    g.oval(loc(0,0,.538),V([.485,.557,.167] if feline else [.874,.186,.179])*r,black*.153,q,k=32,shine=.242)
    g.oval(loc(-.269,.286,.701),V([.106,.083,.037])*r,(1.8,1.95,2.1),q,k=12,shine=.3)
    for sign in (-1,1):
        points=[loc(1.283*cos(t),sign*.728*sin(t)+.074*cos(t),.291+.047*sin(t)) for t in np.linspace(0,pi,26)]
        g.path(points,r*.129,black,8,.08)
    if feline:
        g.path([loc(1.23*cos(t),.582*sin(t)+.022,.346) for t in np.linspace(0,pi,21)],.151*r,black,8,.046)
        g.path([loc(1.154*cos(t),.83*sin(t)+.22,.291) for t in np.linspace(.041,pi-.02,21)],
               r*(.109+.324*np.sin(np.linspace(0,pi,21))),(.315,.145,.048),11)
        g.path([loc(1.19*cos(t),-.761*sin(t)-.163,.162) for t in np.linspace(.04,pi-.071,21)],
               r*(.072+.121*np.sin(np.linspace(0,pi,21))),(.618,.444,.249),9)
        return
    g.path([loc(1.39*cos(t),.928*sin(t)+.091,.083) for t in np.linspace(.068,pi-.22,19)],.314*r,(.153,.091,.057))
def ear(g,kind,side):
    # Root at the poll, longitudinal parameter along local Y.
    if kind=='sheep':
        length,width,depth=.188,.052,.034
    elif kind=='donkey':
        length,width,depth=.229,.052,.043
    else:
        length,width,depth=.127,.067,.027
    a,u=np.meshgrid(np.linspace(-pi,pi,29),np.linspace(.002,.996,31))
    bulge=np.sin(np.pi*u)**(.437 if kind=='lion' else .665)
    z=np.cos(a)*width*bulge+(.021 if kind!='sheep' else -.042)*u**2
    x=depth*np.sin(a)*bulge-.044*u
    mask=np.sin(a)>.484
    x-=.041*np.maximum(0,np.sin(a)-.44)*bulge*(1-np.cos(a)**2)
    if kind=='donkey':
        z=.048*np.cos(a)*bulge+.018*u
        x=(.038*np.sin(a)-.059*np.maximum(0,np.sin(a))**3.4)*bulge-.019*u
        x+=.014*bulge*np.maximum(0,np.sin(a))**37
    q=np.stack([x,side*(u*length+.04),z],2)
    color=np.where(mask[:,:,None],V([.359,.157,.099]),V([.203,.114,.049]))*g.r(.754,1.214,a.shape)[:,:,None]
    if kind=='donkey':
        color=np.where((np.sin(a)>.32)[:,:,None],V([.276,.121,.075]),V([.118,.084,.056]))*(.221+np.sin(u*pi)**.65*.858)[:,:,None]
        color+=np.exp(-((np.sin(a)-.39)/.15)**2)[:,:,None]*bone*.29
        color*=g.r(.836,1.113,a.shape)[:,:,None]
    p,n=g.patch(q,color)
    if kind=='donkey':
        g.hair(p,n,color,1710,.009,.00059,(0,side,.128))
        return
    g.hair(p,n,color,419,.014,.001,(0,side,.258))
def leg_strip(points,radii,c,lod,shade=1,feline=False):
    # Cross-sections follow the bending joint chain, muscles taper toward the toes.
    pts=V(points)
    if lod>.26:
        def round_corners(a):
            b=.69*a[:-1]+.31*a[1:]
            e=.31*a[:-1]+.69*a[1:]
            return np.vstack([a[0:1],np.stack([b,e],1).reshape(-1,a.shape[-1]),a[-1:]])
        pts=round_corners(pts)
        radii=round_corners(V(radii))
        c=round_corners(c[:,0,:])[:,None,:]
    axes=unit(np.gradient(pts,axis=0))
    lateral=unit(np.cross(axes,[0,1,0]))
    a=np.linspace(0,2*pi,8 if lod<.6 else 16)[None,:,None]
    scale=V(radii)[:,None,:]
    v=np.cos(a)*lateral[:,None,:]*scale[:,:,:1]+np.sin(a)*V([0,1,0])*scale[:,:,1:]
    p=pts[:,None,:]+v
    n=unit(v)
    g=Skin(lod=lod)
    color=np.broadcast_to(V(c)*shade,p.shape)*(.913+.089*np.cos(3*a)+.037*np.sin(6*a))
    if feline and lod>.32:
        color*=g.r(.89,1.045,color.shape[:2])[:,:,None]
    g.patch(p,color,n=n)
    if lod>.45:
        g.hair(p,n,color,2541 if feline else 933,.015 if feline else .011,.000692 if feline else .00051,(0,0,-1),0,.143)
    return g.finish()
def limb(s,gait,fo,side,leg,lod,coat):
    toe,blade,root,elbow,bend,ankle,contact=leg
    k=.774 if s.young else 1.
    points=[blade,blade*.57+root*.43,root,.64*root+.36*elbow,elbow,
            .67*elbow+.33*bend,.236*elbow+.764*bend,bend,.802*bend+.198*ankle,
            .42*bend+.58*ankle,.192*bend+.808*ankle,ankle,.61*ankle+.39*toe+[0,0,.012]]
    r=V([.046,.092,.107,.086,.068,.054,.033,.039,.029,.021,.019,.031,.024] if fo else
        [.057,.124,.149,.137,.093,.074,.041,.051,.032,.023,.019,.03,.023])*k
    if s.name=='lion':
        if not fo:
            points[0]=gait['center']+gait['tilt']@[-.503,.074*side,.948]
            points[1]=.505*points[0]+.495*root
        r*=V([.81,1.139,1.221,1.31,1.34,1.571,1.58,1.48,1.61,1.94,1.99,1.53,1.884])
        for j in range(5):
            points[j]=points[j]*1.+[0,-.027*side*(1-j/6),0]
    if s.name=='donkey':
        r*=V([.47,.85,.918,.89,.904,.875,.754,.872,.816,.819,.943,.971,.986])
        if not fo:
            points[0]=.48*points[0]+.52*(gait['center']+gait['tilt']@[-.345,.021*side,.975])
            points[1]=points[0]*.544+root*.456
        for j in range(5):
            points[j]=points[j]*1.+[0,-.019*side*(1-j/6),0]
    colors=V([1,1,.98,.95,.89,.74,.621,.56,.49,.584,.48,.443,.336])[:,None]*coat
    if s.name=='lion':
        colors=coat*V([.829,.858,.87,.873,.862,.853,.839,.86,.87,.91,.921,.947,.973])[:,None]
    if s.name=='donkey':
        colors[:7]*=.816
        colors[7:]*=.514
    return leg_strip(points,np.c_[r,r*.784],colors[:,None,:],lod,feline=s.name=='lion')
def hoof(g,s):
    for sign in [-1,1]:
        x=sign*.014 if s.name=='sheep' else 0
        if not x and sign>0:
            break
        m=np.linspace(0,2*pi,19)
        u,z=np.meshgrid(m,[0,.003,.026,s.toe*.795,s.toe])
        a=z/s.toe
        p=np.stack([.0365*np.cos(u)*(1-.201*a)+.005-.035*a**.671,
                x+(.0142 if x else .032)*np.sin(u)*(1-.119*a),z],2)
        g.patch(p,V([.115,.073,.052])*(.56+.451*a+.05*np.cos(18*u))[:,:,None])
        for row,h in [(0,0.),(-1,s.toe)]:
            v=np.vstack([p[row],p[row].mean(0)])
            g.mesh(v,np.tile([0,0,-1. if row==0 else 1.],(len(v),1)),(.108,.079,.043),
                   V([[len(v)-1,j,j+1] for j in range(len(v)-2)]))
dun=V([.206,.153,.119])
dark=V([.037,.024,.017])
grey=V([.462,.403,.334])
leather=V([.096,.043,.019])

def donkey_body(g,s,dirty,wool):
    sections=[(-.526,.769,.003,.016,.021),(-.497,.757,.087,.133,.133),
      (-.421,.775,.141,.214,.201),(-.327,.798,.159,.226,.202),(-.199,.769,.147,.213,.185),
      (-.067,.737,.173,.214,.228),(.103,.741,.178,.219,.249),(.242,.76,.163,.236,.244),
      (.326,.774,.142,.227,.208),(.402,.762,.106,.175,.143),(.467,.772,.007,.053,.037)]
    def colors(p,a):
        x,y,z=p.transpose(2,0,1)
        line=np.exp(-((y+.002*np.sin(44*x))/.018)**4)*(z>.89)
        cross=np.exp(-((x-.282-.044*np.cos(a)**2)/.018)**2)*np.clip((z-.691)*5,0,1)
        darken=(1-.897*np.maximum(cross,line))
        pale=np.clip((.66-z)*6.5,0,.814)
        mottled=1+.054*np.sin(41*x-3*a)+.039*np.sin(58*x+21*a)+g.r(-.13,.13,a.shape)
        field=1-dirty*(.136+.317*pale*(1+.56*np.cos(37*x)))
        return (dun+(grey-dun)*pale[:,:,None])*(mottled*darken*field)[:,:,None]
    p,n,c=g.loft(sections,colors,136,126)
    g.hair(p,n,c,34828,.017,.00078,(-.739,0,-.72),0,.265)
def donkey_neck(g,s,dirty,wool):
    length=np.linalg.norm(V(s.poll)-s.neck)
    profile=[(-.092,0,.039,.129,.043),(.041,0,.118,.168,.142),(.185,.016,.109,.145,.157),
          (.328,.017,.086,.119,.117),(length,0,.073,.101,.094),(length+.061,0,.015,.032,.021)]
    def colors(p,a):
        stripe=np.exp(-(p[:,:,1]/.022)**4)*(p[:,:,2]>.07)
        return dun*((1-.896*stripe)*(.967+.076*np.cos(10*a)+g.r(-.122,.124,a.shape)))[:,:,None]
    p,n,c=g.loft(profile,colors,92,97)
    g.hair(p,n,c,11958,.015,.00068,(-1,0,-.49))
    # Stiff brush, with tufts of unequal heights along the crest.
    x=np.linspace(.006,length+.012,128)
    z=PchipInterpolator(V(profile)[:,0],V(profile)[:,1]+V(profile)[:,3])(x)
    h=.044+.012*np.sin(x*53)+g.r(-.008,.008,len(x))
    u=np.linspace(-pi,pi,17)
    p=np.stack([x[:,None]-.013*np.sin(u),np.zeros_like(x[:,None])+.017*np.cos(u),
                z[:,None]+h[:,None]*(np.sin(u)+.529)],2)
    c=dark*g.r(.52,1.18,p.shape[:2])[:,:,None]
    _,n=g.patch(p,c)
    g.hair(p,n,c,3052,.037,.0011,(-.226,0,1),0,.361)
def donkey_face(g,s,dirty,wool):
    profile=[(-.109,.019,.008,.029,.011),(-.077,.002,.074,.103,.097),
      (-.022,-.021,.091,.128,.127),(.049,-.014,.094,.111,.127),
      (.124,.005,.068,.081,.091),(.213,.007,.052,.064,.069),(.275,.007,.061,.064,.064),
      (.324,.008,.064,.062,.069),(.361,.007,.024,.034,.036),(.369,.009,.002,.004,.003)]
    def colors(p,a):
        x,y,z=p.transpose(2,0,1)
        white=np.clip((x-.186+.009*np.sin(11*a))*13.47,0,1)
        ring=np.exp(-((x-.062)/.056)**2-((z-.038)/.045)**2)
        stripe=np.exp(-(y/.016)**2)*np.clip((z-.01)*16,0,1)
        pale=np.maximum(np.maximum(white,ring*.975),stripe*.397)
        return (dun+(bone-dun)*pale[:,:,None]*.774)*g.r(.773,1.054,a.shape)[:,:,None]
    p,n,c=g.loft(profile,colors,114,104)
    g.hair(p,n,c,12241,.009,.000453,(-.839,0,-.379),0,.24)
    for side in (-1,1):
        eye(g,[.069,side*.081,.038],[.353,side,.241],.0179)
        g.oval([.308,.032*side,.012],[.052,.036,.052],lambda v: grey*(.87-.198*v[:,:,0]+g.r(-.112,.112,v.shape[:2]))[:,:,None],k=46,shine=.035)
        q=frame([.537,.786*side,.58])@rz(side*-.76)
        o=V([.331,.053*side,.036])
        g.oval(o,[.029,.018,.008],muzzle,q,k=31,shine=.051)
        g.oval(o+q[:,2]*.004,[.026,.014,.008],black*.596,q,k=23)
        g.path([o+q@[.029*cos(t),.017*sin(t),.005] for t in np.linspace(.036,pi*1.34,29)],
               .0034,grey*.732,10,.064)
        g.path([[.367,0,-.007],[.355,side*.036,-.016],[.323,side*.063,-.029],
                [.294,.062*side,-.037],[.25,.055*side,-.043],[.226,.052*side,-.038]],
               [.006,.004,.0036,.0025,.002,.0011],black,7)
    g.oval([.314,0,-.039],[.041,.054,.029],grey*.716,k=33,shine=.029)
    g.oval([.317,0,.033],[.046,.044,.041],grey*.853,k=34,shine=.048)
    for i in range(44):
        p=V([.323,g.r(-.038,.039),g.r(-.04,.011)])
        g.path([p,p+[.026,p[1]*.328,-.001],p+[.041,p[1]*.61,-.009]],[.00059,.00031,.00002],grey,4)
def donkey_tail(g,pts):
    u=np.linspace(0,1,len(pts))
    g.path(pts,.034-.026*u,dun*.653,14)
    for i in range(max(9,int(89*g.lod))):
        start=g.r(.002,.019)*V([cos(i*5.28),sin(i*5.28),0])
        q=np.linspace(0,1,8)[:,None]
        path=pts[-8:]+start*(2.18+.56*np.sin(q*4))*q**.6
        g.path(path,(.009-.007*q[:,0]),dark*g.r(.449,1.27),5)
def equipment(g,mode):
    # Shaped saddle blanket follows a transverse arc.
    x,a=np.meshgrid(np.linspace(-.203,.239,59),np.linspace(-1.533,1.533,74))
    p=np.stack([x,.189*np.sin(a),.747+.241*np.cos(a)+.029*x+.022*np.sin(8*x)],2)
    col=np.where((np.cos(31*np.pi*x)>.539)[:,:,None],V([.566,.38,.193]),V([.248,.047,.024]))
    col*= (.871+.089*np.cos(253*a)+.03*np.sin(353*x))[:,:,None]
    g.patch(p,col)
    for j in [1,-2]:
        g.path(p[j],.007,leather)
    g.oval([.033,0,.985],[.174,.162,.061],leather,k=32)
    for end in [-.131,.186]:
        g.oval([end,0,1.004],[.049,.174,.076],leather*.762,k=21)
    a=np.linspace(-2.76,2.76,69)
    g.path(np.stack([.119+np.cos(a)*.01,.189*np.sin(a),.744-.251*np.cos(a)],1),.016,leather)
    for side in (-1,1):
        for x in [-.132,.133]:
            g.path([[x,0,1.034],[x,.161*side,.961],[x,.191*side,.726]],.012,leather)
        if mode=='pack':
            for k in range(2):
                g.oval([.012,side*.239,.722+.12*k],[.211,.102,.13],V([.411,.285,.16])*(1-.19*k),ry(-.119),k=37)
            for x in (-.105,.111):
                g.path([[x,side*.042,1.042],[x,side*.227,.987],[x,side*.329,.909],
                        [x,.34*side,.739],[x,.299*side,.632],[x,.241*side,.609],[x,.183*side,.661]],.012,leather)
    if mode=='pack':
        for i in range(3):
            g.oval([-.02,0,1.033+i*.06],[.196,.193,.055],V([.19,.11,.064])*(1+.22*i),k=26)
        for x in (-.119,.085):
            g.path([[x,-.21,.974],[x,-.19,1.149],[x,-.101,1.204],[x,0,1.21],
                    [x,.103,1.197],[x,.188,1.144],[x,.211,.96]],.011,leather)
class Companion:
    def __init__(self):
        self.s=donkey(5,185)
        self.lod=.396
        self.pieces=[]
        for i,fn in enumerate((donkey_body,donkey_neck,donkey_face,hoof)):
            g=Skin(82+i,self.lod)
            if i==3:fn(g,self.s)
            else:fn(g,self.s,.38,.7)
            self.pieces.append(g.finish())
        self.ears={}
        for j in (-1,1):
            g=Skin(593+j,self.lod)
            ear(g,'donkey',j)
            self.ears[j]=g.finish()
        g=Skin(323,self.lod)
        equipment(g,'pack')
        self.tack=g.finish()

    def evaluate(self,t):
        s=self.s
        r=pose(s,t,'walk',.712,3)
        out=[transform(self.pieces[0],r['center'],r['tilt'])]
        d=r['poll']-r['neck']
        axis=rz(r['yaw'])@ry(-np.arctan2(d[2],np.hypot(*d[:2])))
        out.append(transform(self.pieces[1],r['neck'],axis))
        out.append(transform(self.pieces[2],r['poll'],r['head']))
        for side in [-1,1]:
            a=side*(.247+.144*sin(t*3.1+side*1.361)+.281*max(0,cos(6.2*t+side))**13)
            rot=rz(r['yaw'])@ry(-.217+.143*side+.109*sin(3.8*t+side))@rx(.77*a+.936*side)
            out.append(transform(self.ears[side],r['poll']+r['head']@[-.029,.035*side,.071],rot))
        g=Skin(937,self.lod)
        u=np.linspace(0,1,19)
        pts=np.stack([-.48-.136*u**.42+.074*u**4,.153*u*np.sin(3.142*t-4.22*u),
                      .903-.627*u+.053*u*np.cos(3*t)],1)
        donkey_tail(g,pts@r['tilt'].T+r['center'])
        out.append(g.finish())
        for key,leg in r['legs'].items():
            out.append(limb(s,r,key[1]=='F',1 if key[0]=='L' else -1,leg,self.lod,dun*1.11))
            out.append(transform(self.pieces[3],leg[0]))
        out.append(transform(self.tack,r['center'],r['tilt']))
        v,f=join(out)
        v[:,:3]*=s.height
        v[:,0]-=.712*t+.308
        v[:,1]-=1.13
        return v,f
