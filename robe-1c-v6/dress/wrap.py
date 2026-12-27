"""Woven belt and free ends, shoulder wrap and head covering."""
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
    width = 1.01 if m.role in ('elder','woman','child') else 1.67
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


def garments(m):
    from .cut import tunic
    base,out=tunic(m)
    band,tail=girdle(m,out)
    items=dict(robe=base,belt=band,tail=tail)
    if m.role=="noble":items["mantle"]=himation(m)
    if m.role=="woman":items["hood"]=veil(m)
    if m.role=='child':
        for vertices,_,_ in items.values():
            vertices[:,0]*=.895
    return items

def himation(m):
    """From one corner over the left shoulder, across the back, round
    the right shoulder and back over the supported left forearm."""
    # Transverse stations give each load path an independent drop.
    # Pairs are top edge and free edge, with a middle pair for clearances.
    stations=V([
        [.205,1.466,.084,  .285,-.189, .277,.294,-.148],
        [.184,1.472,.038,  .246,-.189, .239,.408,-.186],
        [.162,1.475,-.008, .179,-.209, .185,.489,-.202],
        [.124,1.463,-.079, .103,-.220, .104,.538,-.238],
        [.016,1.420,-.155, .008,-.244, .007,.574,-.267],
        [-.107,1.464,-.085,-.165,-.23,-.161,.566,-.236],
        [-.165,1.452,-.042,-.323,-.180,-.311,.534,-.158],
        [-.195,1.448,.038,-.427,-.089,-.322,.478,-.076],
        [-.174,1.426,.138,-.431,.083,-.308,.462,.145],
        [-.145,1.344,.208,-.351,.155,-.260,.418,.245],
        [-.124,1.258,.241,-.231,.214,-.169,.386,.316],
        [-.065,1.156,.269,-.122,.269,-.074,.371,.345],
        [.012,1.082,.307,-.068,.324, .006,.406,.345],
        [.066,1.052,.305, .049,.298,.075,.446,.318],
        [.134,1.059,.274, .117,.298,.159,.435,.294],
        [.221,1.073,.175, .159,.276,.241,.379,.262],
        [.316,1.106,.094, .173,.217,.328,.266,.209],
    ])
    u=np.linspace(0,1,209)
    v=np.linspace(0,1,81)[:,None]
    a,b,c,d,e,f,g,h=spline(stations,u).T

    release=1-(1-np.minimum(1,v/.27))**3
    x=mix(mix(a,d,release),f,soft(.58,1,v))
    z=mix(mix(c,e,release),h,soft(.58,1,v))
    y=mix(b,g,v)
    # Bias folds between the two high supports, vertical gathers elsewhere.
    across=soft(.52,.64,u)*soft(.932,.78,u)
    load=soft(.20,.056,u)+soft(.78,.96,u)
    phase=2*pi*(u*14+.088*cos(28*u)+.43*v*sin(19*u)+.036*m.breath*v)
    flutes=(.016+.012*load)*(cos(phase)+.43*sin(phase*2-.3))
    arc=v*4.68+1.49*(u-.77)**2*17+.128*sin(15*u+v*3.4)+.12*m.breath
    ridges=.017*cos(2*pi*arc)+.008*sin(4*pi*arc+.2)
    folds=flutes*(1-.83*across)+across*ridges
    folds*=.10+.90*soft(0,.22,v)
    normal=vec(np.gradient(z,axis=1),0,-np.gradient(x,axis=1))
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    y+=.006*across*sin(2*pi*arc)*soft(0,.18,v)
    y+=.001*m.breath*soft(.68,.94,u)*(1-.34*v)
    z+=.014*sin(2*pi*m.f/85-1.16*v)*v*v
    y-=.071*across*soft(.11,.62,v)*soft(.99,.62,v)*sin(7*u-3.51)
    z+=.021*m.breath*soft(.87,1.,u)*soft(.25,0,v)
    cloth=vec(x,y,z)+folds[...,None]*normal
    return panel(cloth,False)


def veil(m):
    """A single open shawl with a brow edge and two free corners."""
    u=np.linspace(-1,1,113)
    t=np.linspace(0,1,89)[:,None]
    phi=1.34*u
    c=cos(phi)
    x=sin(phi)
    rows=[]
    for i,(y,z) in enumerate(((.157,.102),(.184,.056),(.189,.003),
                              (.171,-.063),(.126,-.101),(.064,-.113))):
        v=i/5
        edge=.049-.052*v
        X=(.121+.002*cos(9*phi+v))*x
        Y=y*c+edge*(1-c)
        Z=z*c+(.049+.050*v)*(1-c)
        rows.append(m.p[5]+vec(X,Y,Z)@m.r[5].T)
    # Cross the shoulder, then let the rear go independently of both corners.
    # Each line is an open weft, back centre -> one free edge, mirrored.
    from scipy.interpolate import CubicSpline
    k=[0,.22,.45,.63,.79,.91,1.]
    def shape(xx,yy,zz):
        def sample(a,odd=False):
            return CubicSpline(k,a,bc_type=((2 if odd else 1,0.),'natural'))(abs(u))
        rows.append(shoulder(m,vec(sample(xx,True)*np.sign(u),sample(yy),sample(zz))))
    shape([0,.046,.091,.117,.145,.141,.131],
          [.618,.614,.612,.605,.604,.594,.567],
          [-.101,-.091,-.057,-.014,.053,.106,.156])
    draw=m.pull
    reach=m.reach*(.54+.46*draw)
    shape([0,.065,.117,.148,.156,.152,.119],
          [.56,.567,.576,.589,.581,.539,.506+.020*reach],
          [-.156,-.147,-.112,-.026,.080,.153,.194])
    shape([0,.086,.151,.199,.196,.149,.107],
          [.421,.453,.523,.566,.551,.466+.035*reach,.399+.075*reach],
          [-.191,-.184,-.144,-.066,.114,.191,.225+.012*reach])
    shape([0,.094,.174,.218,.216,.144,.086-.025*draw],
          [.252,.298,.415,.549,.537,.385+.106*reach,.305+.170*reach],
          [-.205,-.194,-.167,-.083,.123,.217,.241+.074*reach])
    shape([0,.114,.188,.243,.225,.129-.018*draw,.060-.036*draw],
          [.117,.186,.325,.501,.498+.028*reach,.295+.172*reach,.205+.246*reach],
          [-.225,-.21,-.178,-.100,.122,.232,.241+.169*reach-.056*draw])
    free=spline(rows,t.ravel())
    # The travelling transverse lag is strongest below the shoulder blades.
    rear=soft(.62,.14,abs(u))
    release=soft(.49,1,t)
    delay=m.walk*sin(m.a-3.41*t+.23*sin(6*phi))
    ripple=sin(29*u+2.16*t+.53*sin(7*u)+delay*release)
    ridge=.011*ripple+.005*cos(46*u-3.27*t+delay*release)
    ridge*=soft(.38,.9,t)*(1.25-.67*soft(.76,.95,abs(u)))
    free[:,:,0]+=ridge*x+release*rear*delay*.056
    free[:,:,1]+=ridge*.43+release*(.009*sin(8*u+1.1)+.017*m.walk*rear*cos(m.a-3*t))
    free[:,:,2]+=ridge*(.36-1.51*rear)-release*rear*m.walk*(.04+.027*cos(m.a-3.41*t))
    if m.reach:
        # Two pinched corners. Approach the inside of each hand from the
        # centre, maintaining a small air gap even between the fingers.
        for side,tip in ((-1,18853),(1,9268)):
            corner=m.body[tip]-V([side*.0032,0.,.002])
            weight=soft(.63,1.,t)*soft(.92,1.,u*side)
            free+=weight[...,None]*(corner-free[-1,-1 if side>0 else 0])
        # Grade the suspension from brow to hand along a falling warp.
        end=free[57:,:,1]
        drop=mix(end[:1],end[-1:],np.linspace(0,1,len(end))[:,None])
        end[:]=mix(end,drop,soft(.796,.91,abs(u)))
    return panel(free,False)
