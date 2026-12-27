"""Dorsal cross, short mane, long ears, muzzle and optional tack."""
from coat import *
from motion import SEAT
from figures import person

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
def reins(g,r):
    def body(q):
        return r['center']+r['tilt']@V(q)
    def head(q):
        return r['poll']+r['head']@V(q)
    a=np.linspace(0,2*pi,43)
    g.path([head([.226,.061*cos(t),.003+.071*sin(t)]) for t in a],.008,leather,9)
    for side in (-1,1):
        g.path([head(q) for q in [[-.045,0,.118],[-.052,.094*side,.081],[.007,.097*side,-.002],
            [.11,.079*side,-.015],[.226,.064*side,-.01]]],.007,leather)
        g.path([head([.24,.063*side,-.029]),body([.494,.156*side,.864]),body([.319,.132*side,1.223])],.005,leather)
