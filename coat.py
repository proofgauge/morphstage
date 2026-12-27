"""Tapered limb sections, fleece and facial detail. All colour is linear."""
from shapes import *
from scipy.ndimage import map_coordinates

black=V([.011,.008,.006])
muzzle=V([.051,.031,.024])
bone=V([.847,.752,.574])
brown=V([.259,.128,.061])

def fleece(skin,profile,dirt,wool,small=False):
    # Closed bands of clumped locks. Sample wraparound in angular space.
    def displace(p,a):
        shape=a.shape
        u=np.linspace(0,1,shape[0])[:,None]+np.zeros_like(a)
        v=(a+pi)/(2*pi)
        def band(n,k):
            return map_coordinates(skin.rng.standard_normal((n,k)),[u*n,v*k],order=3,mode='grid-wrap')
        clump=band(17,29)
        middle=band(35,54)
        fibre=band(77,104)
        change=band(7,9)
        dirtfield=band(8,14)
        r=np.clip(1.1*clump+.51*middle+.31*fibre,-2.8,2.81)
        radius=.019+.073*wool+(.009+.012*wool)*r*.553
        end=np.minimum(np.clip(11*u,0,1),np.clip((1-u)*11,0,1))
        radius*=end
        p[:,:,1]+=np.cos(a)*radius
        p[:,:,2]+=np.sin(a)*radius
        shade=np.clip(1-.34*dirt-.177*dirt*np.maximum(0,dirtfield)+.079*r+.053*middle+.032*fibre+.103*change,.269,1.15)
        shade*=.896+.139*np.sin(a)
        displace.c=shade[:,:,None]*V([.837,.753,.569])
        return p
    scale=.59 if small else 1
    p,n,c=skin.loft(profile,lambda p,a:displace.c,int(152*scale),int(186*scale),displace)
    skin.hair(p,n,c,int(14650*scale),.018+.017*wool,.00119,(-.351,.02,-.941),.284,.349)
    skin.hair(p,n,c,int(4985*scale),.034+.016*wool,.00064,(-.421,0,-.92),.16,.359)
def sheep_body(s,dirty,wool):
    a=s.young
    dy=.86 if a else 1.
    height=.86 if a else 1.
    return [(x,.741+z,dy*w,height*u,height*v) for x,z,w,u,v in
      [(-.591,.011,.032,.021,.028),(-.563,-.021,.109,.134,.151),(-.47,-.013,.184,.227,.216),
       (-.337,.0,.211,.246,.221),(-.213,.004,.202,.222,.193),(.039,-.013,.224,.228,.228),
       (.274,-.009,.219,.25,.244),(.389,.003,.185,.228,.214),(.484,.017,.123,.153,.178),(.527,.028,.021,.036,.057)]]
def sheepskin(g,s,dirty,wool):
    fleece(g,sheep_body(s,dirty,wool),dirty,wool)
def neck_skin(g,s,dirty,wool):
    length=np.linalg.norm(V(s.poll)-s.neck)
    r=.86 if s.young else 1.
    profile=[(-.09,0,.049,.06,.047),(0,0,.184*r,.153,.192),(.123,0,.175*r,.148,.164),
          (.316,0,.109*r,.114,.131),(length,0,.091*r,.087,.094),(length+.042,0,.019,.021,.018)]
    fleece(g,profile,dirty*.61,wool*.64,True)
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
def sheep_face(g,s,dirty,wool):
    shade=V([.237,.16,.101]) if not s.young else V([.473,.318,.191])
    profile=[(-.117,.014,.014,.024,.015),(-.081,.005,.078,.098,.083),(.005,0,.105,.107,.111),(.061,-.004,.091,.102,.101),
       (.113,.002,.078,.082,.091),(.189,-.002,.061,.063,.073),(.246,-.006,.062,.052,.059),
       (.269,-.012,.041,.036,.041),(.28,-.017,.004,.009,.005)]
    def color(p,a):
        x,y,z=p.transpose(2,0,1)
        blaze=np.exp(-(y/.032)**2)*np.clip((z-.01)*22,0,1)
        return (shade+(bone-shade)*blaze[:,:,None]*.599)*(.88+.15*np.sin(a)+g.r(-.104,.119,a.shape))[:,:,None]
    if s.young:
        profile=[(x*.88,z,w*1.02,h,b) for x,z,w,h,b in profile]
    p,n,c=g.loft(profile,color,68,58)
    g.hair(p,n,c,6350,.009,.00046,(-1.,0,-.306),0,.274)
    # Curled forelock, separated from the smooth bridge.
    mane=.471 if s.young else .809
    p,n,c=g.loft([(-.126,.049,.021,.019,.024),(-.067,.082,.092,.076*mane,.066),
       (-.012,.093,.092,.067*mane,.061),(.039,.101,.074,.049*mane,.027),(.064,.089,.004,.009,.008)],
       lambda p,a:bone*g.r(.54,.93,a.shape)[:,:,None],39,53,lambda p,a:p+g.r(-.002,.002,p.shape))
    g.hair(p,n,c,2234,.014,.00102,(.731,0,-.421),.245)
    for side in [-1,1]:
        eye(g,[.071,.091*side,.029],[.337,side,.14],.0186)
        if s.young and side==-1: start=len(g.parts)
        g.oval([.239,.027*side,-.029],[.047,.037,.044],shade*.871,k=25)
        g.oval([.267,.021*side,.008],[.026,.029,.023],muzzle,k=26,shine=.093)
        g.oval([.284,.032*side,.011],[.011,.012,.0053],black*.371,ry(-.72)@rz(side*.327),k=21)
        g.path([[.282,.002*side,-.04],[.265,.043*side,-.046],[.225,.061*side,-.051],[.176,.052*side,-.053]],[.003,.0035,.002,.0004],black,6)
    g.path([[.291,0,.007],[.283,0,-.023],[.275,0,-.042]],.0021,black)
    g.oval([.203,0,-.06],[.066,.049,.024],shade*.59)
    if s.young:
        for a,f in g.parts[start:]:
            # Keep both eyes in place when shortening the muzzle.
            a[a[:,0]>.126,0]*=.88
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
