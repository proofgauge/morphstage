"""Outer cloth drafted on the new torso. Nothing above the tunic is a rigid shell."""
from pattern import *

def shoulder_wrap(m,base):
    # Shoulder width increases around the humerus. Across the sternum the mantle
    # shares the curved warp of the tunic with only the thickness of the overlap.
    a=A
    p=m.outer[:21].copy()
    t=np.linspace(0,1,len(p))[:,None]
    side=soft(.339,.992,abs(S))
    d=.014+.004*cos(7*a-3*t)+.004*sin(3*a+4*t)+.004*m.sit
    p+=vec(d*S,.018*(1-t),d*C)
    # Across the shoulder follow the pitch of the arm socket back to gravity.
    v=V([m.hands[i][1]-m.hands[i][0] for i in (-1,1)])
    swing=np.where(S>0,v[1,2],v[0,2])
    shoulder=spine(m,.474)
    def curve(values):
        return np.interp(t,[0,.21,.41,.6,.81,1],values)
    w=curve([.103,.189,.268,.324,.351,.376])*(1+(m.width-1)*.858)
    y=curve([.121,.112,.083,.022,-.066,-.149])
    z=curve([.106,.125,.169,.19,.208,.207])
    fall=soft(.13,1.21,t)
    q=vec((w+.007*cos(12*a+3*t))*power(S,.876),
          y+.012*cos(7*a)*t,(z+.009*cos(13*a+3*t))*power(C,.721)+swing*.613*fall)
    if m.role in ('elder','child','beggar'):
        q+=vec(.057*S,.022,.056*C)*soft(.14,.61,t)[:,:,None]
    p=mix(p,q+shoulder,side[None,:,None])
    strip('Cowl','Wool',p,base,(1.345,.27),True)
    tube('Cowl','Flax',np.vstack([p[-1],p[-1,0]]),.0045,base*.86)
    m.gap=np.linalg.norm((p-m.outer[:21])[8:,C>.931],axis=-1).max()
    return p

def headdress(m):
    o=m.head
    r=m.rot
    scale=1.15 if m.role=='child' else 1.
    def local(q):return o+(q*scale)@m.rot.T
    a=A
    t=np.linspace(0,1,31)[:,None]
    if m.cap in ('veil','coif') or (m.female and m.cap=='crown'):
        mail=m.role=='knight'
        veil=m.cap=='veil' or m.female
        col=steel if mail else flax
        mat='Mail' if mail else 'Flax'
        angle=mix(.01,2.21-1.192*soft(.16,.84,C)+.041*soft(-.38,-1,C),t)
        width=.103+.007*soft(.31,.94,t)
        p=local(vec(width*S*sin(angle),.149*cos(angle),.135*C*sin(angle)-.008))
        strip('Coif',mat,p,col,(.721,.398),True)
        if veil:
            a=np.linspace(.79,2*pi-.79,75)
            q=np.linspace(0,1,27)[:,None]
            w=.093+.016*q+.007*q*cos(13*a+3*q)
            y=.036-.163*q+.008*cos(5*a)
            p=local(vec(w*power(sin(a)),y,(.141+.031*q)*cos(a)-.003))
            strip('Veil',mat,p,col*.895,(.561,.318))
            a=A
        if m.role=='nun':
            p=m.outer[:4]+vec(.008*S,.006,.009*C)
            strip('Wimple','Flax',p,flax,(.85,.213),True)
    if m.hood:
        col=m.hoodcolor
        wrap=shoulder_wrap(m,col)
        if m.hood=='up':
            # Oval face opening, volume behind the crown and a softened tail.
            t=np.linspace(0,1,47)[:,None]
            gap=.819*soft(0,.361,t)*soft(.811,.637,t)
            a=gap+np.linspace(0,1,N+1)*(2*pi-2*gap)
            y=-.161+.337*t
            r=np.sqrt(1-.999*soft(.653,1,t)**1.3)
            x=(.129+.012*cos(4*t)+.012*sin(7*a+3*t)-.032*soft(.35,0,t))*r*sin(a)
            z=(.194+.009*cos(9*a-2*t))*r*cos(a)-.019
            z-=.046*soft(.25,-.83,cos(a))*(1-t)**2
            y=y-.153*soft(-.21,-.91,cos(a))*(1-t)**3
            p=mix(local(vec(x,y,z)),spine(m,.702+y,x,.031+z),soft(.33,0,t)[:,:,None])
            strip('Hood','Wool',p,col,(.904,.382),False,False)
            tube('Facing','Wool',np.vstack([p[1:37,0],p[36:0:-1,-1]]),.008,col*.75,8)
        else:
            # A folded bag of cloth that hangs from both sides of the neck.
            a=np.linspace(1.21,2*pi-1.21,85)
            t=np.linspace(0,1,26)[:,None]
            w=.099+.012*t+.009*sin(13*t+1.2*sin(5*a))
            z=.143+t*.044+.02*sin(16*t+1.2*sin(4*a))
            y=-.069-.063*t-.187*t*soft(.22,-.72,cos(a))+.013*sin(15*t+cos(a)*3)
            room=max(m.width-1,0.)
            p=spine(m,.699+y,w*(1+room)*sin(a),z*(1+room)*cos(a)-.009*t)
            strip('HoodFold','Wool',p,col*.915,(.911,.325))
            tube('Facing','Wool',p[-1],.009,col*.74,9)
    if m.cap in ('brim','cap','roll','crown','mitre'):
        hat(m,local)

def hat(m,local):
    a=A
    t=np.linspace(0,1,23)[:,None]
    if m.cap=='mitre':
        height=.256 if m.year>=1300 else .163
        # Two fabric points with a central saddle between the front and back.
        w=(1-.817*t**3.7)*(.115+.013*sin(pi*t))
        y=.042+t*height*(1-.317*abs(S)**1.63)
        p=local(vec(w*S,y,(.126-.03*t**3)*power(C)))
        strip('Mitre','Flax',p,oat,(.843,.266),True)
        strip('Mitre','Trim',p[:5]+.002*vec(S,0,C),flax,(.84,.084),True)
        for i in (0,N//2):
            ix=np.arange(-2,3)+i
            strip('Mitre','Trim',p[:,ix]+.003*vec(S[ix],0,C[ix]),flax,(.084,.336))
        for side in (-1,1):
            w=np.linspace(-1,1,8)
            p=local(vec(.052*side+.019*w+.023*side*t,.081-.372*t,
                        -.128-.10*t-.016*sin(9*t+side*.5)))
            strip('Lappets','Trim',p,flax,(.084,.336))
    elif m.cap=='crown':
        w=.127+.014*t
        y=.048+t*(.066+.049*((1+cos(8*a))*.5)**5)
        p=local(vec(w*S,y,(w+.017)*C))
        strip('Circlet','Gold',p,gold,(.863,.088),True)
        for i in range(0,N,7):
            orb('Gems',p[9,i]+.004*vec(S[i],0,C[i]),.012,madder if i%2 else indigo,'Gold',10)
            if i%2==0:orb('Finial',p[-1,i],.01,gold,'Gold',10)
    else:
        color=m.trim if m.cap=='brim' else m.base*.75 if not m.old else madder*.74
        h=.138 if m.cap=='brim' else .123
        r=(.118 if m.cap!='roll' else .146)*np.maximum(.012,1-t**5)**.52
        p=local(vec(S*r+.036*t*(m.cap=='roll'),.027+h*t,(r+.017)*C))
        strip('Cap','Felt',p,color,(.75,.225),True)
        if m.cap=='brim':
            r=.123+.146*t+.008*t*sin(7*a)
            p=local(vec(r*S,.042-.027*t+.018*t**3*cos(3*a),1.034*r*C))
            strip('Brim','Felt',p,color*.926,(1.231,.166),True,False)
            tube('Brim','Leather',np.vstack([p[-1],p[-1,0]]),.005,bark,7)
            orb('Badge',local(vec(.032,.089,.131)),[.027,.031,.008],oat,'Gold')
        else:
            tube('Band','Wool',np.vstack([p[2],p[2,0]]),.029 if m.cap=='roll' else .015,color*.84,12)
            if m.cap=='roll':
                p=spine(m,.737-.374*t,-.125+.027*np.linspace(-1,1,12),-.051-.179*soft(0,.56,t)+.013*sin(13*t))
                strip('Tail','Wool',p,color,(.084,.35))


def mantle(m):
    # The side warp ends at the upper arm. The median warp continues to the shin.
    mass=m.cape=='mass'
    royal=m.cape=='royal'
    short=m.cape=='rain'
    lift=m.raise_
    t=np.linspace(0,1,65)[:,None]
    u=np.linspace(0,2*pi,N+1)
    if royal:
        gap=.016+.735*soft(.023,.31,t)+.137*t
        a=-pi/2+u+gap*(1-u/pi)
    else:
        a=A
    s,c=sin(a),cos(a)
    side=abs(s)
    y0=m.p[0,1]
    turn=soft(0,.226,t)
    pickup=side**4.31
    w=m.width**.64
    seed=m.seed
    # Direct the largest folds away from the fastening. Keep one open selvage.
    root=-pi/2 if royal else .17
    phi=a-root+(.56 if royal else .22)*(1-t)*sin(a-root)+.137*t*sin(3*a+.56*t+seed)
    phi+=m.walk*.113*t*sin(m.a-1.46*t)
    wave=.039*sin(8*phi+.65)+.023*cos(12*phi+.43)+.011*sin(17*phi+1.1*t)
    wave*=soft(.039,.47,t)*(1.01+.28*lift+.27*royal)
    depth=mix(.135,.247+.077*t,soft(0,.297,t))*w
    x=mix(.104,.355+.097*t,soft(0,.29,t))*w
    x=x-lift*.135*pickup*turn
    x+=.075*soft(.30,.91,t)*side**4
    if m.cape=='preach':x+=.023*t
    if mass:
        low=.315+.094*lift
        high=1.221+.455*lift
    elif short:
        low=.631
        high=1.273
    else:
        low=.203 if royal else .253
        high=1.07 if royal else 1.015
    if m.staff and m.action!='raise':
        high=high+.112*soft(-.72,-1.,s)
        pickup=np.maximum(pickup,soft(-.419,-.625,s)*soft(-.1,.3,c))
    bottom=mix(low,high,pickup)
    h=mix(.58,bottom-y0,t**1.41)+.024*t*sin(7*phi+2*t)
    h+=-.026*side*turn+lift*pickup*(.054*turn+.088*sin(pi*t))
    h-=.033*soft(.24,.93,c)*(1-t)
    depth=depth+.073*abs(s)**6*turn+.095*lift*pickup*turn
    edge=soft(.5,.9,side)
    z=(depth+wave)*power(c,.743)
    z+=pickup*(.124*lift+.04)*turn
    z+=m.walk*(.054*sin(m.a-1.7*t)*s+.041*cos(m.a-.91)*s**5)*t
    if royal or short:
        # Clearance follows the forward wrist and lead foot, without locking the hem to them.
        z+=.093*soft(.18,.84,s)*soft(.12,.48,c)*soft(.11,.57,t)*m.walk*(.73+.27*cos(m.a-.16))
        z+=.098*t**2*soft(.23,.87,c)*m.walk
    x=(x+wave*.78)*power(s,.79)
    if royal or m.cape=='preach':
        z+=(.043+.014*royal)*c*soft(.18,.48,t)*soft(1,.8,t)
        h+=.032*soft(.023,.145,t)*soft(.41,.237,t)+.011*soft(.18,.036,t)
    if m.cape=='preach':
        x+=.039*s*turn
        z+=.028*c*turn
    p=spine(m,h,x,z)
    # Outside of the collar is concentric with its inner facing. Smooth neck join.
    start=sample_surface(m.outer,0.,a*N/(2*pi))+.009*vec(s,1.32,c)
    p=mix(start,p,soft(-.02,.103,t)[:,:,None])
    col=m.trim if m.cape!='preach' else ink
    closed=not royal
    n=strip('Chasuble' if mass else 'Mantle','Wool',p,col,(2.42,1.23),closed)
    if mass:
        # One ring and two dependent stems, evaluated after the arm-driven lift.
        outer=p+n*.003
        strip('Pall','Trim',outer[3:10],flax,(1.26,.084),True)
        for i in (0,N//2):
            ix=np.arange(-2,3)+i
            strip('Pall','Trim',outer[9:,ix],flax,(.084,1.092))
        strip('Orphrey','Trim',outer[-3:],oat,(2.52,.084),True)
    if royal:
        for edge in [p[:,0],p[:,-1]]:
            tube('Selvage','Flax',edge,.009,flax*.884,9)
        b=p[4,0]+[-.009,.009,.014]
        orb('Clasp',b,[.038,.019,.04],gold,'Gold',22)
        orb('Clasp',b+[-.007,.011,.014],[.024,.013,.021],madder,'Gold')
        strip('Guard','Trim',p[-4:]+n[-4:]*.003,oat,(2.52,.084))
    if short:
        # Cross-body strap follows the outside of the weather cloak.
        i=np.arange(5,65)
        j=((-11+18*i/64.)[:,None]+np.linspace(-.73,.73,6))
        band=sample_surface(p,i[:,None],j)+vec(.0,.012,.017)
        strip('Sling','Leather',band,bark,(.04,.85))
        o=band[-1,2]+[0,-.052,.029]
        orb('Satchel',o,[.135,.108,.051],bark,'Leather',26)
        orb('Satchel',o+[0,.043,.029],[.136,.081,.04],umber,'Leather',22)
        orb('Satchel',o+[0,.001,.068],[.017,.016,.008],gold,'Gold',12)
    m.hem=p[-1]
    return p

def furniture(m):
    if m.staff and m.action!='raise':
        p=m.grips[-1]
        bishop=m.role=='bishop'
        h=1.674 if bishop else 1.59 if m.role=='pilgrim' else 1.23
        bend=-.067+.058*m.walk*sin(m.a+.38)
        d=V([-.013,1.,bend])
        top=p+(h-p[1])*d
        pole('Staff','Wood',p+(.007-p[1])*d,top,.016,bark,k=16,r2=.021)
        if bishop:
            t=np.linspace(0,1,61)
            a=2*pi*t*1.42
            r=.097-.077*t**1.76
            path=vec(.097-r*cos(a),r*sin(a),0.)+top
            tube('Staff','Gold',path,.0135,gold,12)
            orb('Staff',top,[.034,.044,.034],gold,'Gold')
            orb('Staff',path[-1],.019,gold,'Gold')
        else:orb('Staff',top,.028,bark)
    if m.sit:
        def slab(p,dx,dy,dz,color,mat='Wood'):
            x,y,z=p
            a=V([[-dx,-dz],[-dx,dz],[dx,dz],[dx,-dz]])
            q=vec(a[:,0],V([-dy,dy])[:,None],a[:,1])+p
            strip('Furniture',mat,q,color,(dx*4+dz*4,dy*2),True,False)
            for sides in q:
                add('Furniture',mat,sides,[[0,1,2],[0,2,3]],a,color)
        slab([0,.406,-.064],.26,.035,.157,umber)
        slab([0,.731,.622],.46,.035,.179,umber)
        slab([0,.774,.626],.219,.008,.141,flax)
        for side in (-1,1):
            for z in (-.174,.032):pole('Furniture','Wood',[.178*side,.0,z],[.178*side,.42,z],.026,bark)
            for z in (.531,.735):pole('Furniture','Wood',[.364*side,.0,z],[.364*side,.725,z],.033,bark)
        hand=m.grips[-1]
        tip=hand+[.023,.783-hand[1],.034]
        pole('Pen','Wood',tip,hand+[-.075,.114,-.071],.0035,dark,k=9)
        for i in range(7):
            z=.704-i*.011
            pole('Furniture','Wood',[-.193,.783,z],[-.035+i*.003,.783,z],.0012,bark,k=4)
