from forge import *
from numpy import exp

def helmet(g,m):
    w=m.w
    k=w.helmet
    g.frame(m.p[5],m.r[5])
    if w.guard:
        g.k='cloth'
        a=circle(58)[None,:]
        t=np.linspace(0,1,17)[:,None]
        r=(1-t**2)**.5*.106+.005*sin(27*t+4*a)
        h=.095+.122*t+.009*cos(a)+.009*sin(a)
        cap=vec(r*sin(a),h,.013+1.15*r*cos(a))
        g.sheet('Linen cap',cap,'a88962',2)
        for j in range(3):
            h=.092+.012*j+.011*cos(a)+.013*sin(a+j*.48)
            p=vec((.103+.001*j)*sin(a),h,.014+.121*cos(a))[0]
            g.tube('Cap folds',np.r_[p,p[:1]],.008,'cab494',2,10,Y,False)
        return
    metal=['847148','74736a','706851'][k]
    trim=['b08950','a58151','be9455'][k]
    a=circle(72)[None,:]
    t=np.linspace(0,pi/2-.005,23)[:,None]
    rim=.092-.058*soft(-.15,-.85,cos(a))-.016*sin(a)**2
    rim+=.016*soft(.42,1.,cos(a))
    height=[.202,.194,.204][k]
    r=cos(t)**(.87 if k!=0 else 1.)
    r*=1.+.016*sin(4*t)
    r=r-.032*exp(-((a-1.31)**2/.038+(t-.79)**2/.052))+.003*sin(9*a+7*t)*cos(11*a-8*t)
    h=rim+(height-rim)*sin(t)**1.04
    dome=vec(.103*r*sin(a),h,.013+.116*r*cos(a))
    g.sheet('Copper bowl' if k==0 else 'Iron bowl',dome,metal,6)
    def piping(name,p,c,rad):
        g.tube(name,np.r_[p,p[:1]],rad,c,4,8,Y,False)
    piping('Bowl rolled edge',dome[0],trim,.004)
    if k!=0:
        # The projecting brow and paired embossed brows are independent.
        for side in (-1,1):
            t=np.linspace(0,1,21)
            a=side*(.026+1.14*t)
            h=.119+.018*sin(pi*t)-.015*t
            p=vec(.102*sin(a),h,.014+.111*cos(a))
            g.tube('Repousse brow',p,.0036,trim,4,9,Y)
            g.tube('Brow ridge',p+[0,.008,-.002],.0019,metal,6,8,Y)
    a=np.linspace(-1.35,1.35,48)[None,:]
    d=np.linspace(0,1,6)[:,None]
    brim=vec((.104+.015*d)*sin(a),.103-.009*a*a+.005*d,
              .012+(.116+.021*d)*cos(a))
    g.sheet('Front reinforcing bar',brim,trim,4,False)
    g.tube('Front roll',brim[-1],.003,trim,4,8,Y)
    a=np.linspace(-1.33,1.33,39)[None,:]
    width=(.041+.014*k)*d
    neck=vec((.104+width*.68)*sin(a),.046-.019*d+.038*(1.-cos(a)),.011-(.116+width)*cos(a))
    g.sheet('Nape flange',neck,metal,6,False)
    g.tube('Flange piping',neck[-1],.003,trim,4,9,Y)
    if k==0:
        g.tube('Crest socket',[[0,.196,.013],[0,.215,.013],[0,.219,.013]],[.016,.012,.009],trim,4,18)
    if k==2:
        for angle in [0,pi/2]:
            t=np.linspace(-1.27,1.27,44)
            vs=vec(.104*sin(t),.109+.097*cos(t),0.)@ry(angle).T
            vs[:,2]*=1.12
            g.tube('Bowl rib',vs+.014*Z,.004,trim,4,9,ry(angle)@Z)
    for side in (-1,1):
        t=np.linspace(0,1,20)[:,None]
        u=np.linspace(0,1,12)[None,:]
        z0=.013+.023*sin(t*pi)+.036*t*t
        z1=.073+.026*soft(.22,.45,t)-.018*soft(.69,1.,t)
        z=z0*(1-u)+u*z1+.006*sin(4.4*pi*t)*u
        x=side*(.105-.016*u*u-.016*t**3)
        y=.087-.122*t+.008*(1.-u)*sin(2*pi*t)+.012*(2*u-1.)**2*t**4
        cheek=vec(x,y,z)
        g.sheet('Cheek guard',cheek,metal,6,False)
        pts=np.concatenate([cheek[0],cheek[1:,-1],cheek[-1,-2::-1],cheek[-2::-1,0],cheek[:1,0]])
        g.tube('Cheek binding',pts,.0024,trim,4,7,X,False)
        for ix in [3,15]:
            g.bead('Rivets',cheek[ix,5]+side*.001*X,.0043,trim,4,10)
        g.tube('Hinge',[[.104*side,.079,.02],[.098*side,.086,.066]],.006,trim,4,9)
    if w.chief:
        # Transverse crest. Clamped individually tapering bundles, muted madder.
        g.tube('Fork',[[0,.191,.012],[0,.239,.012]],[.014,.01],BRASS,4,14)
        a=np.linspace(-1.12,1.12,58)
        arc=vec(.195*sin(a),.026+.216*cos(a),.012)
        g.tube('Crest comb',arc,.012,BRASS,4,12,Z)
        rng=np.random.default_rng(43)
        for j in range(116):
            t=-1.11+2.22*j/115
            start=V([.195*sin(t),.026+.216*cos(t),.012])
            end=start+(.093+rng.random()*.016)*V([sin(t),cos(t),-.15])
            shift=V([0,0,.009*(2*(j%2)-1)])
            g.tube('Horsehair',[start,start+shift+(end-start)*.7,end+shift],[.008,.008,.003],
                  ['733929','693424','863e29','562e24'][j%4],1,6)
