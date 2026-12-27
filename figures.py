"""Small figure for scale and interaction. All lengths here are in metres."""
from shapes import *

def rod(g,a,b,r,c):
    a,b=V(a),V(b)
    d=b-a
    g.oval(.5*(a+b),[r,r,np.linalg.norm(d)*.5+r*.59],c,frame(d),k=15)

def drape(g,profile,base,folds=9):
    m=np.linspace(0,2*pi,49)
    p=[]
    for x,z,r,d in profile:
        w=1+(.056*np.cos(m*folds+z*2.76)+.027*np.sin(15*m))*max(.2,1.1-z)
        p.append(np.stack([x+r*w*np.cos(m),d*w*np.sin(m),z+np.sin(3*m)*.006],1))
    p=V(p)
    g.patch(p,np.broadcast_to(V(base)*(.897+.039*np.cos(m*folds)+.032*np.sin(m*28))[None,:,None],p.shape))
def person(t,lod,riding=False,speed=.91):
    g=Skin(72,lod)
    fabric=V([.236,.121,.056])
    trim=V([.368,.293,.187])
    skin=V([.252,.133,.068])
    shoes=V([.092,.051,.027])
    shift=0 if riding else .93+.017*sin(2*pi*t*speed/.653)
    # Seat or moving pelvis as local origin.
    drape(g,[(0,-.128,.121,.192),(0,0,.132,.183),(0,.138,.106,.157),
             (.021,.356,.136,.211),(.016,.514,.096,.177),(.022,.546,.069,.099)],fabric)
    drape(g,[(0,.091,.139,.178),(0,.152,.129,.173)],shoes)
    drape(g,[(-.105,-.016,.094,.172),(-.081,.321,.116,.226),
             (-.018,.499,.144,.226),(.011,.575,.093,.128)],trim)
    g.oval([.018,0,.593],[.068,.069,.129],skin)
    g.oval([.039,0,.692],[.095,.084,.115],skin)
    g.oval([.123,0,.672],[.03,.024,.033],skin)
    g.oval([.044,0,.614],[.079,.083,.076],shoes)
    drape(g,[(-.067,.523,.09,.116),(-.04,.707,.138,.124),(.02,.76,.121,.117),
              (.026,.813,.103,.092),(.02,.844,.012,.011)],trim*1.12)
    g.oval([.019,0,.749],[.128,.129,.031],shoes)
    if not riding:
        drape(g,[(0,-.615,.271,.242),(0,-.584,.26,.235),(0,-.526,.268,.236),
                 (-.013,-.206,.176,.201),(0,0,.139,.181)],fabric*.847)
    for side in (1,-1):
        if riding:
            knee=V([.223,.342*side,-.237])
            foot=V([.142,.354*side,-.64])
        else:
            cycle=(t*speed/1.306+(.5 if side<0 else 0))%1
            u=max(0,(cycle-.616)/.384)
            delta=1.306*(.308-cycle+u-sin(2*pi*u)/(2*pi))
            foot=V([delta,.094*side,-shift+.054+.125*sin(pi*u)**2])
            knee=foot*.537+[.087+.113*sin(pi*u),.057*side,0]
        hip=V([0,.126*side,0])
        rod(g,hip,knee,.097,fabric)
        rod(g,knee,foot,.057,trim*.697)
        g.oval(foot+[.061,0,0],[.142,.052,.054],shoes)
        shoulder=V([.013,.184*side,.455])
        hand=V([.337 if riding else (.33 if side<0 else -.235*delta),.123*side if riding else .268*side,.203 if riding else (.153 if side<0 else -.058)])
        elbow=.5*(shoulder+hand)+[-.093,.04*side,-.101]
        rod(g,shoulder,elbow,.084,fabric)
        rod(g,elbow,hand,.057,trim)
        g.oval(hand,[.061,.044,.052],skin)
        if not riding and side<0:
            rod(g,[.453,-.273,-shift+.018],[.23,-.265,.928],.017,shoes)
    return transform(g.finish(),[t*speed if not riding else 0,0,shift])
