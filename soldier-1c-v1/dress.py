"""Cloth, belts, hair, sandals. Material zones share their seam vertices."""
from functools import lru_cache
import numpy as np
from scipy.spatial import ConvexHull
from forge import X,Y,Z,BRASS,DARK,HIDE,SKIN,DYES,WOOL,vec,rgb,circle,ry,rz,soft
from cut import tunic,pattern,BAND,SKIRT,N,CIRC,SLEEVE,UP,shoulder
from numpy import sin,cos,pi,array as V,exp

@lru_cache(18)
def skin(w):
    col=np.tile(rgb(SKIN[w.idx]),(len(w.rest),1))
    x,y,z=(w.rest-w.b[5]).T
    x=abs(x)
    head=w.labels==5
    rng=np.random.default_rng(w.idx+928)
    grain=rng.uniform(.73,1.22,len(x))
    brow=soft(.010,.003,abs(y-.094+4*(x-.034)**2))*soft(.061,.044,x)*soft(.006,.023,x)*(z>.066)
    lips=soft(.009,.003,abs(y+.010))*soft(.032,.017,x)*soft(.099,.106,z)
    beard=soft(.018,-.024,y-1.23*x)*soft(.119,.092,y)*soft(.052,.078,z+1.2*x)
    beard*=soft(.01,-.006,y-.54*x)*(1.-lips)*soft(.004,.04,z)
    scalp=soft(.052,.028,z-.94*(y-.113))*soft(-.008,.056,y)
    sideburn=soft(.042,.074,x)*soft(.08,.052,z)*soft(.015,.092,y)
    hair=rgb('433127')*(1.-w.old)+rgb('776b5d')*w.old
    shadow=[.22,.88,.42,.94,.3,.24,.6,.77,.29,.1,.18,.55,.8][w.idx]
    amount=head*np.maximum.reduce([brow*.93,beard*shadow,scalp,sideburn])
    col+=lips[:,None]*(rgb('88473c')-col)
    col+=amount[:,None]*(hair*(.35+grain[:,None]**3*.68)-col)
    col[w.a['masks']['eye']]=rgb('c5ad93')
    col[w.a['masks']['iris']]=rgb('463324')
    col[w.a['masks']['pupil']]=rgb('1c1411')
    return col

def zone(g,title,v,q,color,mat,uv):
    used,indices=np.unique(q.reshape(-1),return_inverse=True)
    g.add(title,v[used],indices.reshape(-1,4),color[used],mat,uv)

def clothes(g,m):
    w=m.w
    i=w.idx
    g.frame(kind='skin')
    g.add('Body',m.body,w.geom,skin(w),0,w.a['uvs'][w.geom])
    (v,q,uv),outer=tunic(m)
    keep=pattern()[1]
    torso=N*(BAND+SKIRT+1)
    raw=keep[q]
    rows=raw//N
    sleeve=(raw>=torso).any(1)
    arm=np.maximum(0,raw-torso)%(SLEEVE*CIRC)//CIRC
    active=~sleeve|(arm.max(1)<(16 if w.guard else 12))
    neck=keep<N*5
    u=keep[neck]/N
    v[neck]+=m.r[1,:,1]*(.012+.007*cos(3*np.floor(u)+.71*sin(12*u)))[:,None]
    h=rows.mean(1)
    skirt=(h-BAND)/SKIRT
    linen=rgb(DYES[i])
    dye=np.broadcast_to(linen,v.shape).copy()
    # Dark woven edge, faded by dust at the bottom.
    row=keep//N
    armrow=np.maximum(0,keep-torso)%(SLEEVE*CIRC)//CIRC
    band=(row==BAND+SKIRT-3)|(row==BAND+SKIRT-5)
    band&=keep<torso
    band|=(keep>=torso)&(armrow==(13 if w.guard else 10))
    dye[band]*=V([.44,.41,.37])
    dust=soft(BAND+SKIRT-10,BAND+SKIRT,row)*(keep<torso)
    dye+=dust[:,None]*.28*(rgb('bb9977')-dye)
    # Belt and reinforced borders are built into the fit. Separate pieces
    # share only the edge, with no hidden second skin under the mail.
    belt=(h>=30)&(h<35)&~sleeve
    mail=((~sleeve&((h<30)|(skirt<.33)))|(sleeve&(arm.max(1)<7)))&~belt&~np.full(len(h),w.guard)
    seam=(h<5)&~sleeve
    mail&=~seam
    woven=active&~mail&~belt&~seam
    uv=uv.copy()
    uv[~sleeve,:,0]*=1.13
    uv[~sleeve,:,1]*=1.05
    uv[sleeve]*=[.55,.58]
    g.frame(kind='cloth')
    zone(g,'Wool tunic',v,q[woven],dye,1,uv[woven])
    zone(g,'Bound collar',v,q[seam],(1.+.20*cos(row[:,None]*3))*rgb('c1a477' if not w.guard else 'a98b64'),2,uv[seam])
    g.frame()
    if not w.guard:
        iron=np.tile(rgb(['777368','777269','817d73','6b6960'][i%4]),(len(v),1))
        zone(g,'Hamata',v,q[mail],iron,5,uv[mail])
    zone(g,'Belt',v,q[belt],np.tile(rgb(DARK if not w.guard else '7e5734'),(len(v),1)),3,uv[belt])
    return v,outer

def sandals(g,m):
    w=m.w
    g.frame()
    for j,side in [(58,-1),(62,1)]:
        R=m.r[j]
        feet=(m.body[np.isin(w.labels,[j,j+1])]-m.p[j])@R
        # Rounded hobnailed sole. Fit around the plantar outline.
        base=feet[:,1].min()
        p=feet[feet[:,1]<base+.067]
        angles=circle(56)
        z=(p[:,2].max()+p[:,2].min())*.5
        o=V([p[:,0].mean(),base,z])
        t=np.c_[sin(angles),cos(angles)]
        normals=(p-o)[:,[0,2]]@t.T
        support=normals.max(0)+.007
        width=np.min(support/(t@t.T).clip(.001),axis=1)
        rad=vec(t[:,0]*width,0,t[:,1]*width)

        g.frame(m.p[j],R)
        sole=o+rad[None]*V([.001,.96,1,1,.97,.001])[:,None,None]+V([-.016,-.016,-.014,-.003,-.0014,-.0014])[:,None,None]*Y
        g.sheet('Sole',sole,'493122',3)
        g.tube('Welt',o+np.r_[rad,rad[:1]]-.006*Y,.0018,'906344',3,6,Y,False)
        for k in range(0,len(rad),4):
            g.bead('Hobnail',o+.81*rad[k]-.016*Y,[.0045,.0027,.0045],'61594a',4,6)
        for t0 in np.linspace(-.082,.072,5):
            g.bead('Hobnail',o+t0*Z-.016*Y,[.0045,.0027,.0045],'716957',4,6)
        # Each cross-strap is a geodesic approximation over the convex
        # envelope of the foot. A ray in the local section sets clearance.
        leg=(m.body[w.labels==j-1]-m.p[j])@R
        shell=np.r_[feet,leg[leg[:,1]<.056]]
        hull=ConvexHull(shell).equations
        for pos,slope in [(.069,.021),(.043,-.018),(.018,.025),(-.002,-.012)]:
            angle=np.linspace(-pi/2,pi/2,24)[None]
            ray=vec(sin(angle),cos(angle),0.)
            line=o+V([-.0065,0,.0065])[:,None,None]*Z+Z*(pos+.068*m.kneel*(.94-8*pos)+slope*sin(angle))[...,None]
            den=(ray@hull[:,:3].T)
            reach=np.min(np.where(den>.001,(.006-line@hull[:,:3].T-hull[:,3])/den.clip(.001),1),-1)
            straps=line+reach[...,None]*ray
            g.sheet('Caliga straps',straps,'74452c',3,False)
        # Heel counter, reinforced with narrow straps.
        theta=np.linspace(-1.54,1.54,26)[None,:]
        t=np.linspace(0,1,5)[:,None]
        back=vec(.061*sin(theta),base*(1-t)+.024*t,-.077*cos(theta)-.006)
        g.sheet('Heel counter',back,'553523',3,False)
        # Back stay and ankle tie.
        a=circle(32)
        g.frame(m.p[j],m.r[j-1])
        cuff=vec(.060*sin(a),0.,.065*cos(a)-.001)
        g.sheet('Ankle tie',cuff+np.linspace(.048,.071,4)[:,None,None]*Y,'66412b',3)
        g.bead('Ankle stud',[side*.061,.059,0],[.004,.007,.007],BRASS,4,8)

def drape(g,m,v):
    w=m.w
    i=w.idx
    local=(v-m.p[1])@m.r[1]+UP*.097
    g.frame(m.p[1]-.097*m.r[1,:,1],m.r[1],'cloth')
    # Circled neck cloth, gathered at the right. Position is relative to
    # the spine so the shoulder clasp follows the torso through its pitch.
    col=WOOL[i]
    # The folded cloak first covers the back of both shoulders then drops
    # vertically, lagging at its free end. Gravity stays in world space.
    t=np.linspace(0,1,44)[:,None]
    s=np.linspace(-1,1,64)[None,:]
    fold=.017*cos(6.15*pi*s+.89*t+.4*m.seed)+.013*sin(3*pi*s+1.8*t)
    x=(.219+.081*t)*s-.04*(1-t)+.014*m.walk*sin(m.a-2.3*t)*t
    y=.553-.038*s*s-(.823 if not w.guard else .94)*t+.035*t*s+.047*t*s*s+.38*t*fold
    z=-.192-.083*soft(0,.435,t)+fold+.019*m.walk*t*sin(m.a-2.1*t)
    z-=.065*m.kneel*t+.105*m.sit*t
    # Drop behind seat when sitting. The lower edge gathers on the heels
    # in the kneeling pose.
    cape=vec(x,y,z)
    cape[:,:,1]+=.133*t**3*(m.kneel+m.sit)
    cape[:,:,2]-=m.lean*t*.75
    dye=rgb(col)*np.ones_like(cape)
    dye[-4]*=.53
    dye[-2]*=.68
    g.sheet('Sagum' if not w.guard else 'Shawl',cape,dye,1,False)
    # Folded oblique shoulder band with a round pinned boss.
    t=np.linspace(0,1,27)[:,None]
    s=np.linspace(-1,1,12)[None,:]
    x=-.157+.052*s-.024*sin(pi*t)
    y=.554+.062*sin(pi*t)-.086*t**4-.008*s*s+.006*sin(10*s+3*t)
    z=-.222+.463*t
    g.sheet('Fold at shoulder',vec(x,y,z),col,1,False)
    if not w.guard:
        g.k='armor'
        g.tube('Clasp',[[ -.156,.469,.247],[-.156,.469,.257]],.031,BRASS,4,24)
        g.bead('Clasp centre',[-.156,.469,.257],[.02,.02,.007],'714f2d',4,16)
        g.ellipse('Pin rim',V([-.156,.469,.257]),.027*X,.027*Y,.002,'dbb975',4)
