"""Quad patterns. Units here are metres on the reference actor, before grading."""
from functools import lru_cache
import numpy as np
from numpy import pi, cos, sin, exp, array as V
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from actors import soft, unit, align
from wear import grid

N = 112
A = 2*pi*np.arange(N)/N
S,C = sin(A),cos(A)
UP = V([0.,1.,0.])
Z = V([0.,0.,1.])
X = V([1.,0.,0.])
BAND = 34
TOP, PIT, SPAN = 4, 20, 12
SLEEVE = 40
SKIRT = 52
CIRC = 4*SPAN+2*(PIT-TOP)


def vec(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),-1)


def power(x,k=.77):
    return x*(.002+x*x)**((k-1)*.5)


def mix(x,y,t):
    return x+(y-x)*t


def spline(values, samples):
    return CubicSpline(np.linspace(0,1,len(values)),values,axis=0,bc_type='natural')(samples)


@lru_cache(None)
def sheet(rows,cols,closed=True,reverse=True):
    _,q,t = grid(rows,cols,0,closed)
    q,t = q.reshape(-1,4),t.reshape(-1,4,2)
    if reverse:
        q,t = q[:,::-1],t[:,::-1]
    return q.astype(np.int32), t.astype(np.float32)


def panel(x,closed=True,reverse=True):
    return x.reshape(-1,3),*sheet(*x.shape[:2],closed,reverse)


def combine(*parts):
    vs,fs,ts = [],[],[]
    start = 0
    for v,f,t in parts:
        vs.append(v)
        fs.append(f+start)
        ts.append(t)
        start += len(v)
    return np.concatenate(vs),np.concatenate(fs),np.concatenate(ts)


@lru_cache(None)
def pattern():
    rows = BAND+SKIRT+1
    index,q,t = grid(rows,N)
    mask = np.ones((rows-1,N),bool)
    paths = []
    seams = []
    # Cut the armhole out of the ground cloth. Share every seam vertex.
    for k,side in enumerate((-1,1)):
        mid = side*N//4 % N
        mask[TOP:PIT,mid-SPAN:mid+SPAN] = False
        u = index[:,mid+side*np.arange(SPAN,-SPAN-1,-1)]
        path = np.r_[u[TOP,SPAN:-1],u[TOP:PIT,-1],u[PIT,:0:-1],u[PIT:TOP:-1,0],u[TOP,:SPAN]]
        paths.append(path)
        f,uv = sheet(SLEEVE+1,CIRC,True,side<0)
        start = index.size+k*CIRC*SLEEVE
        ids = np.r_[path,start+np.arange(CIRC*SLEEVE)]
        seams.append((ids[f],uv))
    faces = np.concatenate([q[mask][:,::-1]]+[s[0] for s in seams])
    uv = np.concatenate([t[mask][:,::-1]]+[s[1] for s in seams])
    keep = np.unique(faces)
    return paths,keep,np.searchsorted(keep,faces).astype(np.int32),uv.astype(np.float32)


def folds(a,t,seed,load=1.):
    # Each fold is a shifted, tapered ridge with slack taken from one side.
    # Different shoulders, staggered origins, and delayed release at the hem.
    b = np.zeros(np.broadcast_shapes(np.shape(a),np.shape(t)))
    for i in range(13):
        root = i*(2*pi/13)+.14*sin(5.3*i+seed)+.16*seed
        bias = .14*sin(3.6*i+2.4*seed)
        delta = a-root-bias*t-.044*sin(4*t+1.31*i+seed)
        width = .096+.038*cos(3.38*i+seed)+.046*t
        strength = (.016+.010*cos(1.55*i+seed))*load
        g = 2-2*cos(delta)
        b += strength*(exp(-g/width**2)-.44*exp(-(2-2*cos(delta-.16))/(1.1*width)**2))
    return b


def shoulder(m,xyz):
    return (xyz-UP*.097)@m.r[1].T + m.p[1]


def bodice(m):
    i = np.arange(BAND+1)[:,None]
    knots = [0,1,2,4,6,10,14,19,22,26,29,31,33,34]
    def line(values):
        return np.interp(i,knots,values)
    h = line([.568,.567,.561,.547,.521,.47,.413,.346,.293,.234,.194,.163,.14,.128])
    x = line([.10,.107,.155,.212,.225,.226,.215,.187,.184,.188,.188,.18,.172,.172])
    front = line([.118,.127,.137,.148,.16,.182,.199,.205,.199,.204,.207,.21,.19,.19])
    back = line([.081,.086,.097,.106,.114,.124,.126,.121,.115,.116,.124,.125,.114,.114])
    # Lift the belt and ease out the lumbar tilt when the thighs rise.
    h = h+.074*m.sit*soft(16,31,i)
    chin = soft(10,0,i)*soft(-.12,1.06,C)
    h = h-chin*(.087+.032*soft(.15,.35,m.lean))-.009*S*S*soft(9,1,i)
    seed = m.seed
    phase = A+.11*sin(i*.125+seed)+.086*soft(2,24,i)*sin(2*A)
    gather = soft(34,31,i)*soft(1,9,i)
    tuck = exp(-((i-30.6-.84*sin(4*A+seed))/1.15)**2)
    f = (.011*cos(8*phase+seed)+.006*sin(13*phase+1.7*seed)+.004*sin(5*A+.22*i))
    f = gather*(f + .011 + .014*tuck + .007*cos(.51*i+4*A+seed)*soft(.5,.92,C))
    z = np.where(C>0,front,back+.020*soft(2,10,i)*soft(27,19,i))*power(C,.68)+f*C
    z += .004*m.breath*soft(30,17,i)*soft(2,12,i)*np.maximum(0,C)
    y = h-.007*tuck+.003*gather*sin(5*A+seed)
    width = x*power(S,.84)+f*S
    under = soft(15,20,i)*soft(35,31,i)
    width = mix(width,np.sign(width)*(-np.logaddexp(-160*abs(width),-160*.181)/160),under)
    suit = shoulder(m,vec(width,y,z))
    # Shoulder contact and rounding at neck edge.
    suit[:4,:,1] += .021*(1-soft(1,4,i[:4]))*(1-.67*chin[:4])
    return suit


def sleeve(m,side,root):
    k = 9 if side<0 else 33
    a,e,b = m.p[k:k+3]
    u,v = unit(e-a),unit(b-e)
    x = unit(side*X-u*(side*X@u))
    z = side*np.cross(u,x)
    angle = 2*pi*np.arange(CIRC)/CIRC
    direction = cos(angle)[:,None]*x+sin(angle)[:,None]*z
    bisector = unit(u+v)
    corner = direction-np.outer(direction@bisector,u)/(bisector@u)
    fore = direction@align(u,v).T
    t = np.arange(SLEEVE+1)[:,None]/SLEEVE
    upper,lower = np.minimum(1,2*t),np.maximum(0,2*t-1)
    axis = mix(direction,corner,upper[...,None])
    axis = mix(axis,fore,lower[...,None])
    centers = a+(e-a)*upper[...,None]+(b-e)*(.902*lower[...,None])
    phi = angle+.4*side+.52*m.seed
    size = np.interp(t,[0,.25,.40,.5,.60,.82,.94,1],[.101,.087,.077,.074,.076,.062,.061,.057])
    folds = .004*cos(4*phi+3*t)+.0033*sin(7*phi-2*t)
    folds += .006*sin(39*t+1.8*cos(phi+.34))*exp(-((t-.54)/.21)**2)
    folds += .004*cos(58*t+2*sin(2*phi))*soft(.73,.88,t)
    slack = .011*soft(.5,-.45,axis[:,:,1])
    cuff = soft(.75,1,t)
    size = size+(.008 if m.walk else -.001)*cuff+slack+folds+.003*exp(-((t-.975)/.021)**2)
    rings = centers+size[...,None]*axis
    rings += (.004*cuff*sin(3*phi+1.2*t)+.002*cuff*sin(5*phi))[...,None]*v
    # Fan out into the elbow ring from the full armhole contour.
    # The warp on the underside travels much less than the top.
    g = t[:20]*2
    blend = g[...,None]
    base = mix(root,rings[20],blend)
    arc = sin(pi*g)
    base += (arc*(.017+.015*cos(angle)))[...,None]*side*X
    base += (.028*arc*sin(angle))[...,None]*Z
    base += (.024*arc*cos(angle))[...,None]*UP
    rings[:20] = base
    # Spread the elbow crease towards the cuff.
    inside = soft(.0,-.72,cos(angle))
    edge = soft(0,.19,t)*soft(.69,.46,t)
    rel = (rings[:,:,0]-m.p[0,0])*side
    lo = .204
    rings[:,:,0] += side*inside*edge*np.logaddexp(0,155*(lo-rel))/155
    for _ in range(5):
        rings[1:24] += .21*(rings[:23]+rings[2:25]-2*rings[1:24])
    # Relax the inside of the entire elbow as a single patch.
    eased = gaussian_filter1d(gaussian_filter1d(rings,4.4,axis=0,mode='nearest'),2.,axis=1,mode='wrap')
    eased -= (eased[0]-root)*soft(.29,0,t)[...,None]
    weight = soft(.75,.56,t)*(.45+.55*soft(.18,.8,v[2]))
    rings = mix(rings,eased,weight[...,None])
    return rings[1:]


def fall(m,waist):
    s = m.sit
    soldier = True
    p = m.p[0]
    t = np.linspace(0,1,SKIRT+1)[:,None]
    # Leg contacts at two moving stations, interpolated across the front
    # instead of rotating one cone about the spine.
    x = power(S,.77)
    c = power(C,.74)
    side = soft(-.58,.58,S)
    def span(k):
        return mix(m.p[k,2],m.p[k+4,2],side)
    knee = span(57)
    shin = span(58)
    ky = mix(m.p[57,1],m.p[61,1],side)
    gap = exp(-((x-.018)/.285)**2)
    knee_high = exp(-((abs(x)-.524)/.265)**2)
    delay = m.walk*sin(m.a-1.42*t)
    a = A+.115*delay*t+.081*s*sin(2*A)
    wave = folds(a,t,m.seed,1.32)
    yhem = (.488 if soldier else .113)+.019*s
    if not soldier:
        yhem += .027*m.walk*(.6+.4*soft(-.05,.13,shin-p[2]))
    yhem += .009*sin(4*A+m.seed)+.006*sin(7*A+2*m.seed)+.008*m.walk*cos(m.a*2-1.9)*S
    yhem += .012*wave[-1]/.025*t[-1]+.008*m.walk*sin(m.a-2.)*C
    # The back returns under the thighs, turns over the edge, then
    # releases. At the front the same weft crosses both patellae.
    back = soft(.14,-.66,C)
    front = soft(.02,.69,C)
    high = p[1]
    seat = m.chair
    def station(width,ystand,yfront,yback,zcenter,zfront,zrear):
        sy = mix(ystand, mix(mix(yback,yfront,.47),yfront,front)*(1-back)+yback*back,s)
        sz = zcenter+np.where(C>=0,zfront,zrear)*c
        return vec(p[0]+width*x,sy,sz)
    # Heights and depths are independent so the lap can bridge the knee
    # while the compressed underside stays nearly horizontal.
    path = [waist,
        station(.197,high+.041,high+.112,high+.063,p[2]+.006,.201+.026*s,.174),
        station(.219,high-.058,high+.067,seat+.081,p[2]+.024*s,.198+.052*s,.196),
        station(.233,mix(high,ky,.32),high+.026-.023*gap,seat+.023,
                p[2]+.27*(knee-p[2]),.182+.048*s,.186+.053*s),
        station(.243,mix(high,ky,.60),ky+.125-.042*gap+.009*knee_high,seat+.013,
                p[2]+.56*(knee-p[2]),.163+.041*s,.163+.041*s),
        station(.246,ky+.045,ky+.071-.062*gap+.011*knee_high,seat+.006,
                mix(knee,p[2]+.70*(knee-p[2]),s),.147+.019*s,.153+.024*s),
        station(.252,ky-.05,ky+.006-.044*gap,seat-.045,
                mix(knee,shin,.18)-.048*s,.16+.009*s-.031*gap*s,.165+.041*s),
        station(.256,.298,ky-.137,seat-.137,
                mix(knee,shin,.48)-.036*s,.167+.014*s,.16+.018*s),
        station(.267,.225,.232,.216,
                mix(knee,shin,.72)-.014*s,.178,.164),
        station(.275,yhem,yhem,yhem,shin+.033,.181,.175)]
    if soldier:
        path = path[:6]
        path[-1][:,1] = mix(yhem-.391*m.kneel,ky+.049-.026*gap,s)
        if m.kneel:
            path[-1][:,1]=ky+.025+.014*sin(5*A+m.seed)
        if s:
            path[-1][:,1] = ky + .069*front - .066*back + .009*sin(5*A+m.seed)
            path[-2][:,1] += .048*front
        path[-1][:,2] = knee+(.18-.057*s)*c
        if s:
            path[-1][:,2]-=.013+.063*back
    result = spline(path,t.ravel())
    weight = soft(0,.29,t)
    amount = weight*(wave+.009*sin(5*a+.61*t+m.seed)+.006+.003*cos(12*a+1.3))
    amount *= 1-.66*s*front*exp(-((t-.47)/.18)**2)
    result += amount[...,None]*vec(S,0,C)
    result[:,:,0] += .014*delay*t**1.7
    result[:,:,2] += (.015*cos(m.a-1.4*t)*m.walk+.003*m.breath)*t*t
    if m.action not in ('write','lookup'):
        # Loose warp below the seat. Preserve clearance at the passing wrist.
        hip=soft(.08,.29,t)*soft(.97 if soldier else .89,.59 if soldier else .37,t)*(1-s)
        side=np.abs(result[:,:,0]-p[0])
        ease=np.logaddexp(0,170*(side-.207))/170
        result[:,:,0]-=np.sign(S)*ease*hip
        if not soldier:
            backwall=p[2]-.204-.029*t-.036*m.walk*soft(.46,.81,t)
            creases=.006*cos(17*a+4*t)+.014*sin(9*a+1.4*t)+.46*wave
            load=soft(-.08,-.84,C)*soft(.19,.39,t)*((1-s)**4 if m.role=='bishop' else 1.)*(1. if m.role=='monk' else .52)
            result[:,:,2] = mix(result[:,:,2],backwall-creases,load)
    if s:
        # Tension lines fork at the kneecaps. Slack collects in the
        # centre and feeds the bias fold descending from each thigh.
        arc = s*front*exp(-((t-.44)/.19)**2)*soft(.11,.34,t)
        crease = .011*sin(23*A+4.9*t+m.seed)+.006*cos(37*A-5*t)
        result[:,:,1] += arc*(.009+crease-.005*gap)
        result[:,:,2] += arc*(crease-.011*gap)
        result[:,:,0] += (.009 if m.role=="monk" else 0.)*s*soft(.23,.5,t)*soft(.85,.64,t)*sin(15*A+8*t)*S*S

        result[:,:,1] += s*(1-s)*.147*back*soft(.21,.48,t)*soft(.84,.65,t)
        result[:,:,2] -= s*.012*back*exp(-((t-.46)/.09)**2)
        result[:,:,2] += .021*s*back*soft(.45,.64,t)
        strength = soft(0,.38,s)
        result[10:41] = mix(result[10:41],gaussian_filter1d(result,1.33,axis=0)[10:41],strength)
    # Keep the last picks in the turned hem.
    result[:,:,1]+=m.kneel*(.028+.177*soft(.35,-.48,C))*t**1.84
    result[-2:] += V([.002,-.002])[:,None,None]*vec(S,0,C)
    return result


def tunic(m):
    top = bodice(m)
    skirt = fall(m,top[-1])
    outer = np.concatenate([top[:-1],skirt])
    paths,keep,q,t = pattern()
    torso = outer.reshape(-1,3)
    arms = [sleeve(m,s,torso[path]).reshape(-1,3) for s,path in zip((-1,1),paths)]
    cloth = np.concatenate([torso,*arms])[keep]
    lap = tension()
    for _ in range(85):
        cloth = lap @ cloth
    # Shape the outside of the sleeve over the deltoid instead of using
    # a circular sleeve as a prop for the mantle. Work in torso space.
    local=(cloth-m.p[1])@m.r[1]+UP*.097
    x,y,z=local.T
    fitted=soft(.218,.336,y)*soft(.534,.46,y)
    passive=(1.-m.sit)*(1.-m.offer)*(1.-m.walk*soft(0.,-.15,x) if m.role=='monk' else 1.)
    if m.action in ('write','lookup'):passive=0.
    fitted*=passive
    x-=np.sign(x)*soft(.197,.313,abs(x))*fitted*(.027 if m.role!='monk' else .033)
    z-=soft(.107,.218,z)*soft(.196,.378,y)*.025*passive
    cloth=shoulder(m,local)
    lateral=soft(.123,.241,abs(x))*soft(.313,.438,y)*soft(.59,.51,y)
    local[:,0]+=np.sign(x)*(.021*m.sit+.021*m.offer)*lateral
    return (shoulder(m,local),q,t),outer

@lru_cache(None)
def tension():
    from scipy.sparse import csr_matrix
    _,keep,q,_ = pattern()
    offset = keep-N*(BAND+SKIRT+1)
    j = keep//N
    k = abs((keep%N)%(N//2)-N//4)
    # Solve on the sewn mesh, including the concave corners on the sleeve
    # side of each gusset. Permit more slip at the inside of the elbow.
    free = soft(3,12,j)*soft(32,25,j)*soft(20,11,k)
    inside = soft(24,13,abs(offset%CIRC-CIRC/2))
    length = offset%(CIRC*SLEEVE)//CIRC
    elbow = soft(37,25,length)*(.08+.92*inside)
    free = np.where(offset>=0,elbow,free)
    a,b = q.ravel(),np.roll(q,1,axis=1).ravel()
    w = .92*free/np.maximum(1,np.bincount(a))
    return csr_matrix((np.r_[w[a],1.-.92*free],(np.r_[a,np.arange(len(keep))],
                            np.r_[b,np.arange(len(keep))])),shape=(len(keep),len(keep)))
