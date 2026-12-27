"""Hood, shoulder cape, circular chasuble, and split right-fastened cloaks."""
import numpy as np
from numpy import pi, sin, cos, exp, array as V
from scipy.ndimage import gaussian_filter1d
from .cut import (N,BAND,A,UP,X,Z,soft,power,vec,shoulder,spline,folds,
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


def cover(m):
    monk = m.role=='monk'
    full = m.role=='bishop'
    short = m.role=='soldier'
    open_front = not (monk or full)
    u = np.linspace(0,1,129) if open_front else np.arange(144)/144
    t = np.linspace(0,1,34)[:,None]
    # The front edge of the chlamys sweeps from the right fibula over
    # the left shoulder, leaving both forearms free to receive the scroll.
    def angle(t):
        if open_front:
            left = -1.21+2.62*soft(.21,.87,t)
            right = 5.03-.57*soft(.16,.86,t)
            return mix(left,right,u)
        return u*(2*pi)+t*0
    a = angle(t)
    s,c = sin(a),cos(a)
    # Parametric cap in thoracic axes. Fold origins start near the neck.
    def profile(*samples):
        return spline(samples,t.ravel())[:,None]
    h = profile(.606,.600,.571,.535,.491,.443,.395,.334)
    front = soft(-.17,1.16,c)
    h = h-(.068+.006*m.sit)*front*(1.-.16*t)
    h += .017*sin(3*a+m.seed)*t-.017*front*(1-t)
    if monk:
        h -= .082*soft(.32,1,t)*soft(-.2,-.95,c)
        h += (.138*m.sit+.089*m.walk*soft(0,-.86,s))*t*soft(-.58,.16,c)
    width = profile(.096,.151,.221,.265,.30,.338,.358,.383)
    width = width+.040*m.sit*soft(.24,1,t)
    forward = profile(.132,.182,.216,.238,.254,.262,.260,.259)
    back = profile(.091,.112,.136,.158,.17,.183,.192,.193)
    # Additional ease on the working shoulder for the lifted upper arm.
    pushing = soft(.13,.8,s*-1)*m.walk if monk else m.offer
    forward = forward+(.093*m.sit+.121*pushing)*soft(.35,1,t)*soft(.15,.67,abs(s))
    k = soft(0,.55,t)
    pleat = k*(.014+folds(a,t,m.seed+1.7,1.61)+.006*sin(6*a-3.1*t))
    if open_front:
        pleat += .017*sin(20*t-1.75*a)*soft(-.2,.48,c)*k
        h += .068*m.offer*soft(.12,.77,t)*soft(-.2,.78,c)
    if full:
        width = width+.036*soft(.45,.93,t)
        back = back+.032*soft(.30,.65,t)
        forward = forward+(.072+.143*m.sit+.046*sin(pi*m.sit))*soft(.36,.81,t)
        pleat += soft(.27,.79,t)*(.019*sin(14*a+1.4*t)+.015*cos(9*a+1.3*t))
    if monk:
        width -= .049*m.sit*t*t
        width += .032*soft(.50,.87,t)
        forward = forward+.035*soft(.36,.8,t)*soft(.28,.81,abs(s))
        pleat += soft(.05,.68,t)*(.012*sin(13*a+1.3*t)+.011*cos(8*a-2.1*t))
    x = width*power(s,.78)+pleat*s
    z = np.where(c>0,forward,back)*power(c,.72)+pleat*c
    if full:
        z += .025*soft(.22,.82,t)*soft(.19,.77,c)*sin(12*a+1.6*t)
        z -= .043*soft(.31,.92,t)*soft(.63,.99,c)*np.exp(-(s/.19)**2)
    if open_front:
        # Diagonal gathers carry the front turn into the edge tablet.
        z += .012*sin(19*t+2*a)*soft(.08,.63,t)*soft(-.5,.41,c)
        h += .013*cos(14*t+3*a)*soft(.06,.65,t)*soft(-.73,-.18,c)
    # Ease at shoulder points and at the edge of the opening.
    v = shoulder(m,vec(x,h,z))
    if monk:
        # Bias cut. A short side edge cups the top of the arm while the
        # centre hangs further down in front and at the nape.
        v[:,:,0] -= .022*t**2.8*s**5
        v[:,:,1] -= .035*t*t*soft(.21,.96,c)*(1-m.sit)
        v[:,:,2] += t*(.013*sin(12*a+2*t)+.009*sin(19*a-1.5*t))*c*c
        # Turn the edge down against the upper arm and let several
        # gathered folds hang lower than the tips of the shoulders.
        side = soft(.45,.81,abs(s))
        cup = soft(.47,1,t)*(1-side)*(1-m.sit*soft(-.4,.2,c))
        v[:,:,0] += .004*side*s*soft(.34,.78,t)
        slack = .043-.018*m.sit-.013*m.walk*soft(-.23,-.87,s)
        v[:,:,0] -= slack*cup*s**3
        v[:,:,1] -= cup*(.025+.020*sin(6*a+1.27*m.seed)+.009*cos(11*a+1.9*t))
        v[:,:,2] -= .029*cup*c**3*soft(.01,.71,c)*(1-.6*m.sit)
        v[-1] += .003*vec(s[-1],-.55,c[-1])
        return v
    # Below the elbows the mantle falls in world space. For a seated
    # celebrant the rear hem trails behind the stool and the front spans
    # the two knees. Start the shift before he leaves the seat.
    a = a[-1]
    s,c = sin(a),cos(a)
    t = np.linspace(0,1,64)[:,None]
    w = m.sit
    knee = mix(m.p[57,2],m.p[61,2],soft(-.8,.8,s))
    shin = mix(m.p[58,2],m.p[62,2],soft(-.8,.8,s))
    mid = m.p[0]
    base = v[-1]
    hem = (.681 if short else .104 if full else .149)+.025*cos(3*a+m.seed)+.011*sin(6*a)
    if open_front:
        hem += (.05 if short else .12)*soft(-.68,.24,c)+.042*s
    else:
        hem += .076*w*soft(.14,.85,c)
    wave = folds(a+.106*m.walk*t*sin(m.a-1.58*t),t,m.seed+1.7,1.86)
    flutter = .023*m.walk*sin(m.a-2.2*t+2*a)*t+.012*sin(3*a+t*2.6)
    down = mix(base[None,:,1],hem,t)
    sway = .017*m.walk*t*sin(m.a-1.8*t)
    r = .425+.025*w-.050*sin(pi*t)-.012*t if full else .455+.015*sin(pi*t)-.045*t
    reach = soft(.25,.72,t)
    target = mix(knee,shin,reach)
    front = target+.318*power(c,.69)+.045*soft(.72,.26,t)
    rear = mix(mid[2],shin,.51*reach*(1-w))-.292-.105*w
    # Follow the rear of a grounded foot and allow the hem to trail.
    rear -= m.walk*(.085+.089*soft(.1,-.21,shin-mid[2]))*soft(.1,.65,t)
    rear -= .098*sin(pi*w)*soft(.12,.42,w)
    width = r*power(s,.64)
    depth = mix(rear,front,soft(-1.06,.59,c))
    if m.action=='rise':
        # The rear sector comes up as the seated hem catches the stool.
        lift = soft(.008,.185,w)*soft(.99,.78,w)*soft(.03,-.60,c)
        down += .455*lift*t
        depth += .054*soft(.36,.11,w)*soft(.04,-.7,c)*soft(.18,.54,t)
    if open_front:
        depth = rear+.335*(1+power(c,.79))-.062*t-.07
        width = r*power(s,.88)
        depth -= .079*m.walk*soft(.0,.32,t)
    extra = .024+wave+flutter
    dest = vec(mid[0]+width+s*extra+sway,down,depth+c*extra)
    blend = soft(-.082,.52,t)
    drop = mix(base,dest,blend[...,None])
    drop[:,:,1] = down+.024*sin(pi*t)*sin(a*4.+t*2)
    if full:
        # Ease down from the elbows to the lap. Avoid a straight bar
        # between the supporting points, and split the long front fall.
        valley = np.exp(-(s/.175)**2)*soft(.2,.96,c)
        kneecaps = np.exp(-((abs(s)-.33)/.146)**2)*soft(.34,.76,c)
        drop[:,:,1] += w*(.028*kneecaps-.049*valley)*np.exp(-((t-.41)/.24)**2)
        drop[:,:,2] += (.025*kneecaps-.035*valley)*soft(0,.31,t)
        drop[:,:,2] += w*(.026*kneecaps-.045*valley)*np.exp(-((t-.35)/.21)**2)
        ridge = .018*sin(14*a+1.4+.5*t)+.015*cos(9*a+1.3-.55*t)
        drop += (blend*ridge)[...,None]*vec(s,0,c)
        drop[:,:,2] += .034*blend*soft(-.06,.56,c)
    if m.action=='rise':
        # Rolled edge of the seat. As the back releases, prevent the
        # recovering cloth from falling back into the front of the stool.
        lip = soft(.35,.165,w)*soft(m.chair+.17,m.chair+.03,drop[:,:,1])*soft(.37,.256,abs(drop[:,:,0]))
        drop[:,:,2] += lip*np.logaddexp(0.,(-.266-drop[:,:,2])*72)/72
    result = np.concatenate([v,drop[1:]])
    relax = gaussian_filter1d(result,3.3,axis=0,mode='nearest')
    row = np.arange(len(result))[:,None]
    result = mix(result,relax,(soft(1,14,row)*soft(81,58,row))[...,None])
    return result


def ribbon(m,surface):
    # A single cloth strip goes over the left shoulder and down the back.
    # In the turn it changes from circumferential to longitudinal picks.
    t = np.linspace(0,1,163)[:,None]
    q = np.linspace(-1.,1.,11)
    angle = pi*soft(.35,.65,t)
    start = .34-.24*soft(.15,.41,t)
    a = angle+start*cos(angle)+.036*sin(11*t+.9*m.seed)
    l = abs(t-.5)
    row = 4+84*(np.sqrt(l*l+.002)-np.sqrt(.002))/.457
    row = row + q*2.26*soft(.174,.077,l)
    a = a-q*.115*soft(.072,.15,l)*np.sign(t-.5)
    r = sample_surface(surface,row,a*surface.shape[1]/(2*pi))
    return r+(.011+.002*cos(4*q))[...,None]*vec(sin(a),soft(26,6,row),cos(a))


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
    # Concentric arches, open at the face. A turned light selvage
    # surrounds the brows and sweeps out into a flared nape.
    t = np.linspace(0,1,64)[:,None]
    a = pi+u*(2.41+.28*soft(.35,.92,t))
    def radius(*values):
        return spline(values,t.ravel())[:,None]
    r = radius(.002,.074,.109,.111,.112,.126,.134,.158,.197)
    h = radius(.211,.202,.174,.129,.089,.058,.051,.044,.042)
    z = radius(.029,.021,.018,.012,.009,.005,-.008,-.023,-.044)
    distance = r*(1+.058*sin(7*a+3*t)*t+.047*cos(4*a-1.3*t))
    h = h+.025*abs(u)**4*soft(.08,.34,t)-.125*abs(u)**2*soft(.60,1,t)
    h += (.013*sin(4*a+t*5)+.009*cos(6*a-2*t))*sin(pi*t)**2
    z = z+.022*abs(u)**3*soft(0,.28,t)*soft(.65,.27,t)
    points = vec(distance*sin(a),h,z+distance*cos(a))
    crown = points@m.r[5].T+m.p[5]
    a = pi+u*2.51
    rim = sample_surface(cape,9+3*cos(u*pi),a*cape.shape[1]/(2*pi))
    rim += vec(.003*sin(a),.006,.005*cos(a))
    return mix(crown,rim,soft(.58,1.03,t)[...,None])


def garments(m,raised=None):
    from .cut import tunic
    robe,outer=tunic(m)
    parts={'robe':robe}
    if m.role!='bishop':
        parts['belt'],parts['tail']=girdle(m,outer)
    cape = cover(m)
    parts['mantle'] = panel(cape,m.role in ('monk','bishop'))
    if m.role=='monk':
        if raised is None:
            raised = m.action in ('walk','stand')
        parts['hood'] = panel(hood(m,cape,raised),False)
    if m.role=='bishop':
        parts['stole'] = panel(ribbon(m,cape),False)
    if m.role in ("emperor","official","soldier"):
        parts["pin"]=fibula(cape)
    parts["shoes"]=footwear(m)
    return parts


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
