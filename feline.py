"""Bone landmarks for the head, russet mantle, chin and interdigital creases."""
from coat import *
tan=V([.498,.264,.103])
ochre=V([.318,.137,.048])
cream=V([.742,.571,.347])
tawny=V([.213,.089,.031])
charcoal=V([.031,.016,.01])
rose=V([.226,.057,.052])
ivory=V([.758,.643,.449])
def torso(g,s,dirty,wool):
    profile=[(-.689,.742,.013,.029,.031),(-.637,.757,.121,.139,.173),
             (-.537,.766,.165,.223,.217),(-.421,.757,.173,.232,.209),
             (-.234,.749,.153,.209,.171),(-.071,.738,.184,.209,.222),
             (.156,.72,.211,.233,.262),(.342,.723,.218,.284,.297),
             (.442,.729,.193,.254,.262),(.531,.726,.13,.196,.223),(.594,.721,.01,.044,.093)]
    def paint(p,a):
        x,y,z=p.transpose(2,0,1)
        belly=np.clip((.663-z)*5,0,.928)
        groundcoat=tan+(cream-tan)*belly[:,:,None]
        rosettes=.025*np.cos(42*x-11*a)*np.sin(53*x+21*a)
        return groundcoat*(.971-.183*dirty+rosettes-.209*np.clip((z-.821)*5,0,1)+g.r(-.11,.108,a.shape))[:,:,None]
    p,n,c=g.loft(profile,paint,149,138)
    g.hair(p,n,c,22163,.021,.00094,(-.886,0,-.473),0,.239)
def neck(g,s,dirty,wool):
    profile=[(-.09,.002,.048,.12,.108),(.018,.008,.193,.201,.266),
          (.164,.013,.187,.198,.241),(.28,.009,.161,.167,.187),(.411,.004,.137,.143,.142),
          (.524,0,.034,.047,.067)]
    def paint(p,a):
        return (tan+(cream-tan)*np.clip(-np.sin(a)*1.6-.411,0,1)[:,:,None])*g.r(.72,1.046,a.shape)[:,:,None]
    p,n,c=g.loft(profile,paint,84,105)
    g.hair(p,n,c,12843,.023,.00082,(-1,0,-.39),0,.189)
def ruff(g,s,dirty,wool):
    neck(g,s,dirty,wool)
    profile=[(-.166,0,.013,.012,.021),(-.09,0,.192,.203,.229),(.043,-.051,.237,.277,.326),
         (.243,-.036,.285,.324,.349),(.424,.004,.231,.236,.254),
         (.508,-.024,.198,.202,.26),(.581,-.048,.093,.127,.141),(.613,-.063,.014,.022,.026)]
    def grooves(p,a):
        x,y,z=p.transpose(2,0,1)
        ridge=19*a-7*x+np.sin(31*x+7*a)*.439
        change=(.014*np.sin(ridge)+.009*np.sin(31*a+9*x)+g.r(-.006,.006,a.shape))
        p[:,:,1]+=change*np.cos(a)
        p[:,:,2]+=change*np.sin(a)
        return p
    def paint(p,a):
        x,y,z=p.transpose(2,0,1)
        rusty=.051+.87*np.clip(.26+z*1.48+.794*x+.11*np.cos(a*8),0,1)
        band=1.+.138*np.sin(19*a-7*x)+.146*np.sin(31*a+9*x)+g.r(-.192,.129,a.shape)
        return (charcoal+(tawny-charcoal)*rusty[:,:,None])*band[:,:,None]
    p,n,c=g.loft(profile,paint,109,146,grooves)
    x,y,z=p.transpose(2,0,1)
    flow=np.stack([-1.01-.41*np.sin(21*x-5*z),y*.44,-.312-1.983*np.clip(.28-z,0,1)+.135*np.cos(41*x-3*y)],2)
    g.hair(p,n,c,13741,.108,.00216,flow,.042,.269)
    g.hair(p,n,c*1.04,6490,.141,.00082,flow,.054,.273)
def cat_face(g,s,dirty,wool):
    profile=[(-.133,0,.008,.015,.018),(-.071,.004,.143,.166,.142),
        (.018,.003,.162,.171,.151),(.117,.001,.164,.154,.143),
        (.182,-.007,.132,.129,.12),(.227,-.016,.094,.097,.071),
        (.274,-.027,.081,.07,.068),(.32,-.046,.059,.057,.046),
        (.334,-.044,.009,.019,.018)]
    def paint(p,a):
        x,y,z=p.transpose(2,0,1)
        r=np.exp(-((x-.169)/.061)**2-((z-.058)/.048)**2)
        cheeks=np.clip((.058-z)*5.31,0,.81)*np.clip((abs(y)-.03)*12,0,1)
        brow=np.exp(-(y/.051)**2)*(z>.018)
        c=(tan+(cream-tan)*np.maximum(cheeks,r*.88)[:,:,None])*(1-.329*brow[:,:,None])
        tear=np.exp(-((x-.235)/.041)**2-((z-.023)/.025)**2)
        mask=np.exp(-((x-.187)/.052)**2-((z-.06)/.042)**2)
        return c*(g.r(.721,1.04,a.shape)-.446*mask-.366*tear)[:,:,None]
    def contour(p,a):
        x,y,z=p.transpose(2,0,1)
        eyebrow=np.exp(-((x-.174)/.059)**2-((z-.097)/.029)**2)
        jowl=np.exp(-((x-.113)/.086)**2-((z+.017)/.072)**2)
        socket=np.exp(-((x-.188)/.042)**2-((z-.059)/.022)**2)
        p[:,:,1]*=1+.149*eyebrow+.101*jowl-.059*socket
        p[:,:,0]+=.021*eyebrow
        return p
    p,n,c=g.loft(profile,paint,154,156,contour)
    g.hair(p,n,c,13882,.012,.000619,(-.879,0,-.494),0,.211)
    # Fold above the eye socket, pale cheek tufts and a dark tear duct.
    for side in (-1,1):
        eye(g,[.198,.106*side,.063],[.89,side*.637,.05],.0227,True)
        g.path([[.214,.09*side,.061],[.224,.083*side,.044],[.237,.071*side,.034],[.245,.064*side,.012]],
               [.004,.0049,.0031,.0004],charcoal*.95,8)
        g.oval([.238,.052*side,-.094],[.087,.06,.036],charcoal,ry(-.126),k=34)
        # Whisker pad and three curved rows of dark follicles.
        o=V([.257,.051*side,-.067])
        g.oval(o,[.079,.065,.065],lambda v: (cream+(bone-cream)*.394)*(.756+g.r(-.204,.173,v.shape[:2])+.127*v[:,:,0]+.094*v[:,:,2])[:,:,None],k=64)
        for row in range(3):
            for j in range(7):
                x=.31-.015*j-.008*row+g.r(-.004,.004)
                z=-.052-row*.014-.006*cos(j*.73)+g.r(-.002,.002)
                y=.051+.065*sqrt_pos(1-((x-o[0])/.079)**2-((z-o[2])/.065)**2)
                start=V([x,y*side,z])
                g.oval(start,[.0031,.0023,.0028],muzzle,k=11)
                length=g.r(.085,.178)
                u=np.linspace(0,1,12)[:,None]
                pts=start+length*np.c_[u*(.412+.031*j)-.41*u*u,side*u,g.r(-.207,.234)*u-(.224+row*.084)*u*u]
                g.path(pts,.000509*(1.033-u[:,0]),bone*.833,4)
        g.oval([.319,side*.033,-.024],[.031,.039,.021],muzzle,rx(side*.233),k=31,shine=.084)
        g.oval([.342,.037*side,-.021],[.015,.019,.009],black*.333,ry(-.319),k=26,shine=.074)
        g.path([[.35,.049*side,-.022],[.356,.027*side,-.034],[.344,0,-.059]],
            [.009,.012,.008],black,10,.078)
        g.path([[.331,.003*side,-.058],[.323,.021*side,-.112],[.288,.093*side,-.12],
                [.191,.109*side,-.115],[.142,.102*side,-.094]],[.002,.0024,.004,.004,.001],black,8)
    g.oval([.331,0,-.026],[.023,.052,.034],lambda v: muzzle*g.r(.718,1.14,v.shape[:2])[:,:,None],k=43,shine=.094)
    g.oval([.195,0,-.104],[.103,.091,.024],rose*.429,k=29)
def canines(g):
    for side in (-1,1):
        g.path([[.289,.065*side,-.113],[.298,.066*side,-.151],[.293,.064*side,-.183]],
               [.015,.011,.0009],ivory,15)
def mandible(g):
    g.oval([.205,0,-.149],[.124,.095,.051],cream,ry(-.035),k=44)
    g.oval([.209,0,-.134],[.111,.092,.027],charcoal,k=35)
    g.oval([.216,0,-.121],[.11,.084,.027],rose*.648,k=30)
    g.oval([.236,0,-.11],[.083,.053,.018],rose,k=31)
    for side in (-1,1):
        g.path([[.276,.071*side,-.135],[.284,.067*side,-.109],[.281,.066*side,-.082]],
               [.015,.01,.001],ivory,13)
    g.oval([.262,0,-.16],[.064,.074,.033],lambda v: bone*g.r(.53,.876,v.shape[:2])[:,:,None],k=44)
def sqrt_pos(x):
    return max(0,x)**.5
def paw(g,s):
    for i in range(4):
        inside=1 if i in (1,2) else 0
        g.oval([.043+.021*inside,(i-1.5)*.031,.033],[.05-.009*(1-inside),.023,.033],
               cream*(.942 if inside else .803),k=20)
    g.oval([-.011,0,.048],[.067,.064,.048],tan*.886,k=31)
    g.oval([-.033,0,.077],[.049,.049,.056],tan*.948,k=27)
def rounded_ear(g,side):
    loc=V([-.027,side*.041,.024])
    q=rz(side*.773)@ry(-.293)
    a,u=np.meshgrid(np.linspace(0,2*pi,49),np.linspace(-1.526,1.56,45))
    width=.062*np.cos(u)**.81
    x=.031*np.sin(a)*np.cos(u)-.041*np.maximum(np.sin(a),0)**3*np.cos(u)**2
    p=np.stack([x,width*np.cos(a),.081*np.sin(u)],2)@q.T+loc
    rim=np.exp(-((np.sin(a)-.491)/.22)**2)*np.cos(u)**.4
    mask=(np.sin(a)>.491)[:,:,None]
    c=(charcoal+(tawny-charcoal)*mask*.347+cream*.706*rim[:,:,None])*g.r(.676,1.181,a.shape)[:,:,None]
    p,n=g.patch(p,c)
    g.hair(p,n,c,2941,.014,.00071,(.647,-side*.56,.379),0,.548)
