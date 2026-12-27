"""Hood, shoulder cape, circular chasuble, and split right-fastened cloaks."""
import numpy as np
from numpy import pi, sin, cos, exp, array as V
from .cut import (N,BAND,A,UP,soft,power,vec,shoulder,spline,
                  panel,combine,mix)


def sample_surface(v,row,col):
    row,col = np.broadcast_arrays(row,col)
    i = np.minimum(np.floor(row).astype(int),len(v)-2)
    j = np.floor(col).astype(int)
    u = (row-i)[...,None]
    a,b = j%v.shape[1],(j+1)%v.shape[1]
    return mix(mix(v[i,a],v[i+1,a],u),mix(v[i,b],v[i+1,b],u),(col-j)[...,None])


def girdle(m,outer):
    a = A
    across = np.linspace(-1,1,8)[:,None]
    width = 1.01 if m.role=='monk' else 1.67
    row = BAND+.73+width*across+.43*sin(2*a+.57)
    band = sample_surface(outer,row,np.arange(N))
    n = vec(sin(a),.01,cos(a))
    buckle = exp(-((2-2*cos(a+.48))/.007))
    band += (.005+.001*cos(5*across)+.011*buckle*(1+.3*sin(4*across)))[...,None]*n
    # Strap slides over successive warp rows. Its free end follows the
    # pelvis with increasing phase delay, then lies along the seated thigh.
    t = np.linspace(0,1,36)[:,None]
    u = np.linspace(-1.,1.,7)
    swing = m.walk*(.24*sin(m.a-2.15*t)+.09*sin(2*m.a-2.5*t))
    angle = -.48+t*(.068+swing+.047*cos(t*5+m.seed))+.052*u
    row = BAND+.49+(14.+2*m.sit)*t
    tail = sample_surface(outer,row,angle*N/(2*pi))
    high = soft(.06,.39,t)
    bend = .007+.021*(1-high)+.005*high*m.walk+.016*high*m.walk*(1+cos(m.a-2.7*t))
    bend = bend + .002*sin(7*t+.33)+.002*cos(2.5*u)
    tail += bend[...,None]*vec(sin(angle),m.sit*soft(.08,.45,t),cos(angle))
    return panel(band),panel(tail,False)


def gathering(a,t,seed):
    """Uneven folds. Each has a load point, a return crease and a free lower end."""
    out=np.zeros(np.broadcast_shapes(a.shape,t.shape))
    for k,origin in enumerate([.035,.39,.93,1.145,1.92,2.25,2.79,3.17,3.63,3.92,4.49,5.30,5.64]):
        q=seed+2.31*k
        pivot=origin+.083*sin(q)+.023*cos(3*q)
        b=a-pivot-.081*t*cos(1.43*q)-.033*sin(5*t+q)
        wid=(.072+.039*(1+sin(1.6*q)))*(.83+.56*t)
        strength=(.013+.011*sin(q)**2)*(.91+.29*cos(2.17*q))
        strength=strength*soft(.11+.15*cos(q),.52+.18*sin(q),t)
        core=exp(-(2-2*cos(b))/wid**2)
        valley=exp(-(2-2*cos(b-.103-.048*t))/(.66*wid)**2)
        out+=strength*(core-.65*valley)
    out+=.0034*sin(31*a+3*t+1.45*sin(5*a+t))*(.58+.42*cos(7*a-6*t))
    return out


def envelope(m,robe,rays):
    # Derive the supporting planes from the sewn tunic in chest coordinates.
    # The mantle can bridge a hollow, but cannot cut through a shoulder.
    from .cut import pattern,CIRC,SLEEVE,SKIRT
    tags=pattern()[1]
    arm=tags-(BAND+SKIRT+1)*N
    local=(robe-m.p[1])@m.r[1]+UP*.097
    selected=(local[:,1]>.285)&((arm<0)|(arm%(SLEEVE*CIRC)<CIRC*19))
    origin=V([0,.307,.012])
    rad,elev=np.meshgrid(2*pi*np.arange(48)/48,np.linspace(0,.5*pi,13))
    normal=vec(sin(rad)*cos(elev),sin(elev),cos(rad)*cos(elev)).reshape(-1,3).astype('f')
    distance=np.max((local[selected]-origin).astype('f')@normal.T,axis=0)+(.0021+.005*soft(.64,.18,normal[:,1]) if m.role=='monk' else .007)
    plane=normal/distance[:,None]
    extent=np.max(rays.reshape(-1,3).astype('f')@plane.T,axis=1)
    return origin+rays/extent.reshape((*rays.shape[:2],1))


def cover(m,robe):
    monk=m.role=='monk'
    full=m.role=='bishop'
    short=m.role=='soldier'
    opened=not (monk or full)
    t=np.linspace(0,1,34)[:,None]
    if opened:
        u=np.linspace(0,1,129)
        a=mix(-1.29+3.52*soft(.18,.91,t),4.955-.918*soft(.14,.86,t),u)
    else:
        a=np.arange(144)*pi/72+0*t
    s,c=sin(a),cos(a)
    front=soft(-.06,.95,c)
    rear=soft(.07,-.94,c)
    # Ease the outer sleeve under the edge, exposing the forearm.
    left=soft(.15,.78,-s)
    reach=m.offer if opened else m.walk*left if monk else 0.
    work=m.sit if monk else 0.
    theta0=.307+.269*front+.253*rear
    if full:
        theta0=.265+.176*front+.188*rear
    end=1.397+.162*rear+.234*front
    end-=.49*soft(-.44,.4,c)*(work+.62*reach)
    if full:end-=(.22*m.sit+.17*sin(pi*m.sit))*soft(-.6,.4,c)
    if opened:end-=.22*m.walk*soft(-.94,-.55,c)
    theta=mix(theta0,end,t)
    d=vec(.297*sin(theta)*s,.303*cos(theta),sin(theta)*c*(.166+.056*front))
    base=envelope(m,robe,d)
    seed=m.seed+1.7
    g=gathering(a,t*.59,seed)
    phase=9*a-2.7*t+seed
    crease=.003*sin(phase)+.0022*sin(4*phase+1.66*t)
    lift=soft(0,.55,t)
    relief=.003+lift*(.005+g*.48+crease)
    relief+=.002*exp(-((t-.025)/.023)**2)
    if opened:
        relief+=front*(.0035+.004*sin(29*t-2*a)+.002*cos(47*t+a))
    if monk:
        # Keep the tight support zone thin, then allow a little more ease.
        relief*=.18+.82*soft(.51,.81,t)
        relief+=.0075*m.walk*left*soft(.73,.98,t)
    v=shoulder(m,base+relief[...,None]*d/np.linalg.norm(d,axis=-1,keepdims=True))
    if opened:v[:,:,0]+=.012*s**3*soft(.09,.67,t)
    if opened:v[:,:,2]-=.044*m.walk*soft(.53,.96,t)*soft(-.94,-.62,c)*soft(.1,-.44,c)
    if monk:
        v[:,:,1]+=(.009*sin(5*a+seed)+.006*cos(9*a)-.035*rear)*t**4
        v[-1]+=vec(.002*s[-1],-.002,.002*c[-1])
        return v

    # The lower panel hangs under gravity. At the back, the small folds
    # retain their position on the warp while the larger ones open out.
    a=a[-1]
    s,c=sin(a),cos(a)
    t=np.linspace(0,1,64)[:,None]
    w=m.sit
    mid=m.p[0]
    seam=v[-1]
    rear=soft(.04,-.89,c)
    rise=sin(pi*w)
    move=sin(m.a-1.68*t)*m.walk
    g=gathering(a+.057*move*t,.59+t*.86,seed)
    bellows=soft(.73,1,t)*(.009*sin(9*a+12*t)+.006*sin(19*a-10*t+seed))
    hem=(.651 if short else .176 if full else .123)+.022*cos(3*a+seed)+.012*sin(6*a)
    hem+=.009*sin(15*a+seed)+.006*sin(23*a+.25)
    if opened:
        hem+=(.056 if short else .105)*soft(-.71,-.04,c)+.046*s
        depth=mid[2]-.134-.129*power(-c,.70)-.023*t-.033*rear*sin(t*pi)
        depth-=.072*m.walk*soft(-.08,.27,t)
        depth-=.099*m.walk*soft(.46,.9,t)*rear
        width=(.321+.028*t+.008*move)*power(s,.82)
        blend=soft(-.036,.58,t)
        trail=.012*move*t*sin(2*a+3*t)
        ext=.008+g+trail+bellows
        target=vec(mid[0]+width+ext*s+.011*move*t,0,depth+c*ext)
        drop=mix(seam[None],target,blend[...,None])
        drop[:,:,1]=mix(seam[:,1],hem,t)+.010*sin(pi*t)*cos(5*a+3*t)
    else:
        # The round vestment is pulled up at each forearm. Each warp
        # leaves the yoke vertically. The rear panel lies against the
        # front of the backrest, clearing the seat when the wearer rises.
        back=soft(-.395,-.993,c)
        front=soft(.37,.99,c)
        over=soft(.126,.77,w)
        hem=mix(seam[:,1]-.016,hem+.342+.161*w,back)
        hem-=front*(.336-.248*over-.123*rise)
        arrow=sin(pi*t)*(.015+.018*rise)
        d=seam[None]+vec(s*(.013*t+g*t*.68),0,
            (c*(.02*t+.59*g*t)+.010*t*front))
        d[:,:,1]=mix(seam[:,1],hem,t)
        drape=mid[2]-.233-.046*m.walk-.018*t-.026*rise
        d[:,:,2]=mix(d[:,:,2],drape-.63*g,back**.71*soft(-.06,.86,t))
        d[:,:,2]-=arrow*back
        d[:,:,2]+=front*(.004*sin(3*t)+.008*t+.033*soft(0,.245,t)-.028*soft(.55,.99,t)*(1.-w))
        d[:,:,2]+=.014*t*front*sin(10*a+1.4*t+seed)
        d[:,:,1]-=.044*t*front*(1.-w)
        # Keep the lower back in front of the seat rail at both statures.
        d[:,:,2]+=soft(.92,.67,d[:,:,1])*soft(.17,.4,w)*back*.027
        drop=d
    cloth=np.concatenate([v,drop[1:]])
    if full:
        # Relax longitudinal tension at the slope change above the elbows.
        for _ in range(9):
            cloth[28:40]=.5*cloth[28:40]+.25*(cloth[27:39]+cloth[29:41])
    return cloth


def ribbon(m,surface):
    # True constant-width woven band. Sample many points across the neck bend.
    u=np.linspace(-1.,1.,13)
    n=surface.shape[1]
    z=np.linspace(0,1,164)[:,None]
    sign=np.sign(.5-z)
    dist=abs(2*z-1)
    bend=soft(.345,0,dist)
    a=pi*(1-sign)*.5+sign*(.058+(.5*pi-.058)*bend)
    a=a+sign*(.068+.006*sin(4*z))*soft(.29,.49,dist)
    row=5.6+79*(np.maximum(0,dist-.16)/.84)**1.29
    row=row+u*1.81*soft(.35,.185,dist)
    a=a+sign*u*(.121-.023*soft(.25,.52,dist))*soft(.159,.33,dist)
    r=sample_surface(surface,row,a*n/(2*pi))
    return r+(.008+.0016*cos(3*u)+.0012*sin(4*u+7*z))[...,None]*vec(sin(a),soft(20,4,row),cos(a))


def hood(m,cape,raised):
    # The laid hood piles in three descending turns towards the spine.
    u = np.linspace(-1,1,101)
    if not raised:
        t = np.linspace(0,1,46)[:,None]
        a = pi+u*1.48
        row = (.012+.94*t*(1-.67*u*u))*33
        z = sample_surface(cape,row,a*cape.shape[1]/(2*pi))
        ridge = .023+.016*cos(4*pi*t+1.8*u+.96*sin(4*u))+.007*sin(4*u+6*t)**2
        ridge += .027*soft(.32,.96,t)*(1-u*u)
        ridge *= 1.-.74*abs(u)**5
        return z+ridge[...,None]*vec(sin(a),soft(26,4,row),cos(a))
    # Round the vault along the skull. Bias slack falls behind the occiput;
    # the turned edge follows the temples and converges under the chin.
    t = np.linspace(0,1,64)[:,None]
    a = pi+u*(2.54+.14*soft(.35,.92,t))
    def radius(*values):
        return spline(values,t.ravel())[:,None]
    r = radius(.002,.051,.087,.102,.105,.106,.121,.144,.18)
    h = radius(.202,.192,.159,.120,.075,.042,.029,.026,.022)
    z = radius(.022,.021,.015,.010,.011,.012,-.006,-.025,-.043)
    distance = r*(1+.058*sin(7*a+3*t)*t+.047*cos(4*a-1.3*t))
    h = h+.025*abs(u)**4*soft(.08,.34,t)-.125*abs(u)**2*soft(.60,1,t)
    h += (.013*sin(4*a+t*5)+.009*cos(6*a-2*t))*sin(pi*t)**2
    z = z+.022*abs(u)**3*soft(0,.28,t)*soft(.65,.27,t)
    bag=exp(-((u-.043)/.338)**2)*sin(pi*t)**2
    z-=.066*bag
    h-=.046*bag*soft(.39,.78,t)
    z+=.012*cos(12*u+4*t)*t*soft(.65,0,abs(u))
    points = vec(distance*sin(a),h,z+distance*cos(a))
    crown = points@m.r[5].T+m.p[5]
    a = pi+u*2.51
    rim = sample_surface(cape,9+3*cos(u*pi),a*cape.shape[1]/(2*pi))
    rim += vec(.003*sin(a),.006,.005*cos(a))
    return mix(crown,rim,soft(.58,1.03,t)[...,None])


def settle(m,parts):
    """Fit the tunic before laying a separately supported mantle over it.
    Use a local patch of the skinned surface, not a rest-pose joint sphere.
    """
    names=['robe']
    pts=np.concatenate([parts[k][0] for k in names])
    local=(pts-m.p[1])@m.r[1]+UP*.097
    x,y,z=local.T
    patch=soft(.072,.107,abs(x))*soft(.37,.427,y)*soft(.64,.577,y)*soft(.131,.075,abs(z))
    active=soft(.13,.23,abs(x))*(m.sit+m.walk*soft(.055,-.08,x))
    patch*=1-active*soft(.526,.390,y)*.70
    # Keep free, bias-cut edges in place when the arm is outstretched.
    j=np.flatnonzero(patch>0)
    # A finite set of tangents about each deltoid supplies a smooth
    # signed distance. Include only the shoulder, not the neck or ear.
    skin=(m.body-m.p[1])@m.r[1]+UP*.097
    rad,tilt=np.meshgrid(np.linspace(-1.60,1.60,25),np.linspace(0.,1.57,14))
    axes=vec(cos(tilt)*cos(rad),sin(tilt),cos(tilt)*sin(rad)).reshape(-1,3).astype('f')
    for side in [-1.,1.]:
        ids=j[x[j]*side>0]
        region=skin[(side*skin[:,0]>.097)&(skin[:,1]>.349)&(skin[:,1]<.567)]
        normals=axes*V([side,1.,1.]).astype('f')
        sup=(region.astype('f')@normals.T).max(0)
        slack=local[ids].astype('f')@normals.T-sup
        gap=slack.max(1,keepdims=True)
        w=np.exp((slack-gap)*302)
        axis=w@normals/w.sum(1,keepdims=True)
        disp=axis*(.90*np.maximum(0,gap-.005))*patch[ids,None]
        pts[ids]-=disp@m.r[1].T
    base=0
    for k in names:
        v,q,t=parts[k]
        parts[k]=pts[base:base+len(v)],q,t
        base+=len(v)


def garments(m,raised=None):
    from .cut import tunic
    robe,outer=tunic(m)
    parts={'robe':robe}
    if m.role=='bishop':
        # Bring the linen neck facing up under the wool. Retain its original
        # shoulder seam and shape the inner edge around the forward neck.
        neck=(robe[0][:N]-m.p[1])@m.r[1]+UP*.097
        x,y,z=neck.T
        x*=.71
        z-=.028*soft(.0,.10,z)-.012*soft(0.,-.062,z)
        y+=.039*soft(-.01,.10,z)
        robe[0][:N]=shoulder(m,neck)
    if m.role!='bishop':
        parts['belt'],parts['tail']=girdle(m,outer)
    if m.role=='monk':settle(m,parts)
    cape = cover(m,parts['robe'][0])
    parts['mantle'] = panel(cape,m.role in ('monk','bishop'))
    if m.role=='monk':
        if raised is None:
            raised = m.action in ('walk','stand')
        parts['hood'] = panel(hood(m,cape,raised),False)
    if m.role=='bishop':
        parts['beard']=beard(m)
        parts['stole'] = panel(ribbon(m,cape),False)
    if m.role in ("emperor","official","soldier"):
        parts["pin"]=fibula(cape)
    parts["shoes"]=footwear(m)
    return parts


def beard(m):
    """Grey hair follows the jaw and tapers in irregular locks under the chin."""
    a=np.linspace(-1.,1.,73)
    t=np.linspace(0,1,25)[:,None]
    tip=abs(a)
    wave=sin(a*42+2*t+sin(a*13))+.42*cos(a*79-3*t)
    x=a*(.064-.010*t*t)+.002*t*sin(a*11+4*t)
    y=-.018+.035*tip**1.6-(.081-.022*tip**1.6)*t-.003*cos(a*15)*t
    y+=.0018*wave*t*t+.0011*wave*(1.-t)**4
    z=.1167-.030*a*a+.003*sin(pi*t)-.016*t**4
    z+=.0013*wave+.0008*sin(92*a-2*t)
    return panel(vec(x,y,z)@m.r[5].T+m.p[5],False)


def footwear(m):
    shoes=[]
    phi = 2*pi*np.arange(56)/56
    boot = m.role=='soldier'
    for sign,ankle in zip((-1,1),m.feet):
        # Vamp sections from throat to sole. Heel stays close, the toebox
        # follows the mild outward splay of the foot in the GNM bind.
        values = [[.002,.069,-.060,.048],[.000,.07,-.060,.049],
            [-.009,.10,-.063,.050],[-.021,.148,-.066,.053],[-.030,.182,-.067,.056],
            [-.039,.208,-.068,.057],[-.056,.213,-.069,.058],
            [-.074,.215,-.069,.059],[-.078,.218,-.072,.061],
            [-.087,.218,-.072,.061],[-.0898,.211,-.066,.057],
            [-.0899,.08,.06,.004]]
        if boot:
            values=[[.063,.08,-.06,.054],[.057,.079,-.059,.055],
                    [.049,.069,-.055,.051],[.027,.066,-.056,.047],*values]
        h,tip,heel,r = np.asarray(values).T[:,:,None]
        z = mix(heel,tip,(1+power(cos(phi),.62))*.5)
        x = sign*.113*z+r*power(sin(phi),.68)
        shoes.append(panel(ankle+vec(x,h,z)))
    return combine(*shoes)


def fibula(surface):
    # Worked metal boss resting on the right shoulder near the closure.
    origin = surface[8,1]
    x=surface[8,2]-origin
    y=surface[9,1]-origin
    normal=np.cross(x,y)
    normal/=np.linalg.norm(normal)
    if normal[1]<0:normal=-normal
    x/=np.linalg.norm(x)
    y=np.cross(normal,x)
    phi = 2*pi*np.arange(40)/40
    radius,height = np.array([[.001,.019],[.009,.017],[.015,.012],[.019,.009],[.021,.012],
                            [.024,.011],[.026,.008],[.026,.004]]).T
    return panel(origin+.006*normal+height[:,None,None]*normal+radius[:,None,None]*(
                 cos(phi)[:,None]*x+sin(phi)[:,None]*y))
