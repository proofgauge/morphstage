"""Quad patterns. Units here are metres on the reference actor, before grading."""
from functools import lru_cache
import numpy as np
from numpy import pi, cos, sin, exp, array as V
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from mesh import unit
def soft(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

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


def fall(m,waist):
    s = m.sit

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
    yhem = .104+.045*s
    if m.walk:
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
                mix(knee,p[2]+.70*(knee-p[2]),s),.147+.045*s,.153+.024*s),
        station(.252,ky-.05,ky+.006-.044*gap,seat-.045,
                mix(knee,shin,.18)-.048*s,.16+.009*s-.031*gap*s,.165+.041*s),
        station(.256,.298,ky-.137,seat-.137,
                mix(knee,shin,.48)-.036*s,.167+.014*s,.16+.018*s),
        station(.267,.225,.232,.216,
                mix(knee,shin,.72)-.014*s,.178,.164),
        station(.275,yhem,yhem,yhem,shin+.033,.181,.175)]
    if m.kneel:
        # Keep the fold over the knees, release the rear edge over the heels.
        k=m.kneel
        for j in range(1,len(path)):
            r=j/9.
            y=np.interp(r,[0,.30,.63,.85,1],[high+.128,high-.092,.179,.049,.023])
            z=m.p[0,2]+np.interp(r,[0,.59,.87,1],[0,.045,.015,.025])
            z-=soft(.32,.827,r)*.489*back
            z+=np.where(c>=0,.179,.175)*c
            path[j]=mix(path[j],vec(p[0]+(.186+.143*r**1.4)*x,y+.007*sin(6*A+r)*r,z),k)
    grad=m.width+(1-m.width)*soft(.0,.85,t)
    l=np.minimum(1,t*m.length)
    result=spline(path,l.ravel())
    result[:,:,0]=p[0]+(result[:,:,0]-p[0])*grad/np.where(t==0,m.width,1.)
    result[:,:,2]=p[2]+(result[:,:,2]-p[2])*(1.+(grad-1.)*.85*soft(0,.11,t))
    weight = soft(0,.29,t)
    amount = weight*(wave+.009*sin(5*a+.61*t+m.seed)+.006+.003*cos(12*a+1.3))
    amount *= 1-.66*s*front*exp(-((t-.47)/.18)**2)
    amount*=.69+.45*t
    result += amount[...,None]*vec(S,0,C)
    result[:,:,0] += .014*delay*t**1.7
    result[:,:,2] += (.015*cos(m.a-1.4*t)*m.walk+.003*m.breath)*t*t
    if s:
        # Tension lines fork at the kneecaps. Slack collects in the
        # centre and feeds the bias fold descending from each thigh.
        arc = s*front*exp(-((t-.44)/.19)**2)*soft(.11,.34,t)
        crease = .011*sin(23*A+4.9*t+m.seed)+.006*cos(37*A-5*t)
        result[:,:,1] += arc*(.009+crease-.005*gap)
        result[:,:,2] += arc*(crease-.011*gap)
        result[:,:,0] += .009*s*soft(.23,.5,t)*soft(.85,.64,t)*sin(15*A+8*t)*S*S

        result[:,:,1] += s*(1-s)*.147*back*soft(.21,.48,t)*soft(.84,.65,t)
        result[:,:,2] -= s*.012*back*exp(-((t-.46)/.09)**2)
        result[:,:,2] += .021*s*back*soft(.45,.64,t)
        strength = soft(0,.38,s)
        result[10:41] = mix(result[10:41],gaussian_filter1d(result,1.33,axis=0)[10:41],strength)
    # Keep the last picks in the turned hem.
    result[-2:] += V([.002,-.002])[:,None,None]*vec(S,0,C)
    return result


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
    swing = m.walk*(.145*sin(m.a-2.15*t)+.037*sin(2*m.a-2.5*t))
    angle = -.48+t*(.068+swing+.047*cos(t*5+m.seed))+.052*u
    row = BAND+.49+(14.+2*m.sit)*t
    tail = sample_surface(outer,row,angle*N/(2*pi))
    high = soft(.06,.39,t)
    bend = .007+.021*(1-high)+.005*high*m.walk+.016*high*m.walk*(1+cos(m.a-2.7*t))
    bend = bend + .002*sin(7*t+.33)+.002*cos(2.5*u)
    tail += bend[...,None]*vec(sin(angle),m.sit*soft(.08,.45,t),cos(angle))
    return band,tail
