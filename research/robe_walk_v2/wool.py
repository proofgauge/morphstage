"""Wool rectangle over the finished tunic. Metres, Y up, +Z forward."""
import time
import argparse
from pathlib import Path
import sys
import math
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
from actors import soft
from weave import cycle
from garb import grid_uv,surface

NU,NV=96,54
ROWS,COLS=NV+1,NU+1
FOLD=12
Q,UV=grid_uv(ROWS,COLS)
IDS=np.arange(ROWS*COLS).reshape(ROWS,COLS)
BORDER=np.stack([IDS[0],IDS[-1],np.pad(IDS[:,0],(0,COLS-ROWS),constant_values=-1),
                 np.pad(IDS[:,-1],(0,COLS-ROWS),constant_values=-1)])
TWOPI=math.tau


def grid(chest):
    # Angular and height bins of the inner costume. Use the true animated
    # body and each garment layer when testing the final cloth.
    x,y,z=chest.T
    r=np.hypot(x,z)
    a=np.arctan2(x,z)
    cells=np.zeros((172,128))
    i=np.clip(np.round(y*100).astype(int),0,len(cells)-1)
    j=np.round(a*128/TWOPI).astype(int)%128
    np.maximum.at(cells,(i,j),r)
    for _ in range(4):
        cells=np.maximum(cells,np.maximum(np.roll(cells,1,axis=0),np.roll(cells,-1,axis=0))-.004)
        cells=np.maximum(cells,np.maximum(np.roll(cells,1,axis=1),np.roll(cells,-1,axis=1))-.005)
    for _ in range(3):
        cells=.32*cells+.17*(np.roll(cells,1,axis=0)+np.roll(cells,-1,axis=0)+
                            np.roll(cells,1,axis=1)+np.roll(cells,-1,axis=1))
    return cells


def lookup(field,y,a):
    x=(a*(128/TWOPI))%128
    z=np.clip(y*100,0,len(field)-1.01)
    i,j=z.astype(int),x.astype(int)
    v,u=z-i,x-j
    j%=128
    k=(j+1)%128
    return (1-v)*((1-u)*field[i,j]+u*field[i,k])+v*((1-u)*field[i+1,j]+u*field[i+1,k])


def load(body,robe,scale):
    w=actors.Porter()
    from robe import read_body
    b=read_body(body)
    g=np.load(robe,allow_pickle=False)
    parts=[(g[k+'_vertices'],g[k+'_faces']) for k in ('cloth','belt','tails')]
    if float(g['fps'])!=24:
        raise ValueError('Expected 24 fps garment sequence')
    if any(len(v)!=len(b) for v,_ in parts):
        raise ValueError('Animation lengths differ')
    if b.shape[1:]!=(37105,3) or len(b)==0:
        raise ValueError('Expected GNM Body 4.0 [frames,37105,3]')
    b=b.astype(float)/scale
    parts=[(p.astype(float)/scale,q) for p,q in parts]
    for p,q in parts:
        if p.ndim!=3 or p.shape[2]!=3 or q.ndim!=2 or q.shape[1]!=4 or q.min()<0 or q.max()>=p.shape[1]:
            raise ValueError('Invalid garment geometry')
    reference=actors.base_pose(w)
    origin=reference[w.labels==0].mean(0)
    centers=b[:,w.labels==0].mean(axis=1)-origin+np.array([0.,0.,.018])
    fields=[]
    mask=(w.labels!=5)&((w.labels<8)|(w.labels>=32))
    for f,v in enumerate(b):
        points=np.concatenate([v[mask]]+[layer[f] for layer,_ in parts])
        fields.append(grid(points-centers[f]))
    return b,w,parts,centers,np.array(fields),bool(g['loop'])


def dress(field,center,width,drop):
    # One continuous pass, from the left shoulder around the back,
    # under the right arm and across the front, returning over the left arm.
    u,v=np.meshgrid(np.linspace(0.,1.,COLS),np.arange(ROWS))
    down=np.maximum(0.,(v-FOLD)/(NV-FOLD))
    flap=np.maximum(0.,(FOLD-v)/FOLD)
    col=[0,6,11,17,23,30,36,42,48,54,61,68,75,81,86,91,96]
    def line(values):
        return np.interp(u*NU,col,values)
    theta=line([1.76,1.95,2.12,2.41,2.95,3.46,3.85,4.28,4.70,5.12,5.58,6.04,6.49,6.96,7.39,7.78,8.23])
    top=line([1.385,1.471,1.481,1.388,1.272,1.15,1.015,.925,.938,.985,1.154,1.285,1.376,1.440,1.489,1.462,1.30])
    bottom=line([.465,.365,.34,.322,.352,.397,.421,.455,.51,.54,.504,.431,.359,.31,.282,.316,.404])
    for _ in range(3):
        top[:,1:-1]=.5*top[:,1:-1]+.25*(top[:,:-2]+top[:,2:])
        bottom[:,1:-1]=.5*bottom[:,1:-1]+.25*(bottom[:,:-2]+bottom[:,2:])
    right=np.exp(-((theta-4.71)/.82)**4)
    end=soft(7.12,7.72,theta)
    y=top*(1-down)+bottom*down-(drop-1.60)*(.77*down+.23*flap)
    theta+=(width-2.60)*1.21*(u-.5)*(.3+.7*down)
    y-=flap*(.473-.193*right+.048*np.cos(2.3*theta+.4)+.016*np.sin(theta*5.))
    # The first return is shallower below the upper arm so its corner
    # stays beneath the turn that comes back across the elbow.
    y+=.056*flap*soft(2.27,1.90,theta)
    # A catenary-like drop across the breast, with a diagonal free edge.
    y-=(.086+.038*right)*down
    y+=.034*np.sin(2.4*theta+.4)*np.sin(np.pi*down)
    angle=theta+down*(.215*np.sin(1.1*theta)-.26*end)+.185*soft(1.17,1.40,y)*end
    tight=right*soft(.55,.79,y)
    cover=lookup(field,y,angle)
    base=.170+.038*soft(.94,.45,y)-.044*soft(1.11,1.44,y)
    core=np.maximum(cover+.016,base+.068*soft(.46,.94,np.sin(angle))*soft(1.35,.86,y))
    # Two long back pleats and three falls from shoulder and forearm.
    # Width, tilt and opening at the bottom differ at each line.
    waves=np.zeros_like(y)
    for start,slant,spread,depth in ((2.34,.80,.115,.048),(2.81,1.13,.143,.041),
                                      (7.18,-1.29,.134,.054),(7.38,-.69,.106,.046),
                                      (7.61,-.27,.096,.032)):
        run=np.clip(1.44-y,0.,1.13)
        curve=start+slant*run+.075*np.sin(4.2*run+start)
        u=(theta-curve)/(spread*(.65+.81*run))
        strength=soft(1.47,1.29,y)*(.54+.46*soft(.31,.69,y))
        waves+=depth*strength*np.exp(-np.sqrt(.044+u*u)*1.24)
    # The two creases of the turned border start together, then part.
    shallow=soft(5.07,5.88,theta)*soft(7.85,7.25,theta)
    for base,depth in ((.28,.052),(.69,.039)):
        slope=base-.07*np.cos(theta*3.7)-.11*soft(6.6,7.5,theta)
        waves+=shallow*depth*np.exp(-((flap-slope)/.12)**2)*soft(1.45,1.30,y)
    compress=np.maximum(.82*right*soft(.66,.94,y),.72*soft(.54,.97,np.sin(angle))*np.exp(-((y-1.075)/.112)**2))
    compress=np.maximum(compress,.7*np.exp(-((y-1.0)/.074)**2)*np.cos(angle)**2)
    waves+=.0055*compress*(1.+np.sin(69*y+5.*np.cos(angle)))
    fullness=waves+.009*soft(.65,.32,y)*np.cos(angle)**2
    radius=core+fullness*(1-.95*tight)+.003*tight
    # Tuck the first turn under the returning edge, tapering towards
    # a thin wool-on-wool gap across the left upper arm.
    arm=soft(.40,.93,np.sin(angle))*soft(.53,.77,y)
    outer=soft(0.,.09,flap)
    # A narrow curtain from the elbow continues down towards the hand.
    curtain=.296-.040*soft(1.12,.73,y)
    lower=soft(.906,.98,np.sin(angle))*soft(.48,.84,y)*soft(1.23,.98,y)
    radius-=arm*(radius-cover-.012)*.71
    # Keep the cloth falling below the supporting forearm rather than
    # tracing the underside of the knuckles as a closed bag.
    ledge=np.maximum.reduce([lookup(field,h+np.zeros_like(y),angle) for h in (.806,.858,.908,.966,1.016)])
    drop=soft(.38,.77,np.sin(angle))*soft(1.06,.89,y)
    radius+=np.maximum(0.,ledge+.021-.16*np.maximum(.0,.908-y)-radius)*drop
    radius+=lower*np.maximum(0.,curtain-radius)
    radius+=end*(.034-.011*soft(1.17,1.39,y))+(.022-.005*arm)*outer
    radius+=.004*soft(1.17,1.31,y)
    contact=soft(1.15,1.36,y)*soft(6.1,6.75,theta)*soft(7.77,7.25,theta)
    radius-=(.34*contact)*np.maximum(0.,radius-cover-.016-.027*soft(0.,.09,flap))
    coords=np.stack([radius*np.sin(angle),y,radius*np.cos(angle)],axis=-1)
    return coords.reshape(-1,3)+center


def diffuse(square,passes):
    for _ in range(passes):
        p=np.pad(square,((1,1),(1,1)),mode='edge')
        square=.38*square+.155*(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])
    return square


def relief(v,field,c):
    # Collision in garment space. The hands are separated by the dressing
    # path. The left forearm is beneath the cloth, the right is outside.
    xyz=v.reshape(ROWS,COLS,3)-c
    x,y,z=xyz.transpose(2,0,1)
    a=np.arctan2(x,z)
    r=np.hypot(x,z)
    dr=np.maximum(0.,lookup(field,y,a)+.017-.006*soft(.60,.94,np.sin(a))-r)
    dr=np.maximum(dr,1.23*diffuse(dr,4))
    x+=dr*np.sin(a)
    z+=dr*np.cos(a)
    return xyz.reshape(-1,3)+c


def press_folds(v,c):
    # Lengthwise creases fan out from the two left load paths. The
    # ridge is narrow, the release on its far side broad and shallow.
    grid=v.reshape(ROWS,COLS,3)
    x,y,z=(grid-c).transpose(2,0,1)
    radius=np.maximum(.02,np.hypot(x,z))
    j=np.arange(COLS)[None,:]
    run=.68*soft(1.48,.40,y)+.32*np.clip(1.41-y,0.,1.)
    edge=np.zeros_like(y)
    for start,end,breadth,depth in ((14,26,1.31,.078),(19,34,1.4,.068),
                                     (79,60,1.32,.079),(84,70,1.29,.079),(87,79,1.22,.060)):
        delta=j-start-(end-start)*run
        stripe=delta/(breadth*(.79+.54*run))
        rise=np.exp(-np.abs(stripe)**1.31)
        edge+=depth*rise*soft(1.44,1.19,y)*(.5+.5*soft(.23,.58,y))
    # Sharpen the lip where it turns over across the chest.
    edge+=.009*soft(1.2,.50,y)*soft(.57,.94,np.sin(np.arctan2(x,z)))
    edge+=.017*np.exp(-((np.arange(ROWS)[:,None]-5.6-.65*np.sin(j*.5))/.98)**2)*soft(53,62,j)*soft(87,81,j)
    grid[:,:,0]+=edge*x/radius
    grid[:,:,2]+=edge*z/radius
    return v


def lay_on(v,c,field):
    # Four layers where the corners meet. The outer turn can slide on
    # the first turn. Sample the previous surface at the current angle
    # and height to close the gap while leaving two-sided clearance.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t=v.reshape(ROWS,COLS,3)
    quads=Q.reshape(NV,NU,4)
    for r0,r1,j0,j1,pstart,pend in [(FOLD,NV,0,49,0,47),(0,NV,0,25,83,97),(FOLD,NV,49,96,51,97)]:
        surface0=BVHTree.FromPolygons(v.tolist(),quads[r0:r1,j0:j1].reshape(-1,4).tolist())
        jr=slice(pstart,pend)
        a=t[:,jr]-c
        dx=np.zeros(a.shape[:2])
        for i in range(ROWS if pstart==83 else FOLD-1):
            for j,(x,y,z) in enumerate(a[i]):
                if y<.42:
                    continue
                r=math.hypot(x,z)
                direction=Vector((x/r,0.,z/r))
                point=Vector((c[0],y+c[1],c[2]))
                hit,_,_,d=surface0.ray_cast(point+.70*direction,-direction,.68)
                if hit is None:
                    continue
                target=.70-d+(.012 if pstart==83 else .023)
                move=target-r
                if pstart==83:
                    # Pull the two thicknesses in together, maintaining
                    # the fold order and leaving only the turned edge proud.
                    if i<FOLD:
                        continue
                    move=max(-.014,move)
                else:
                    move=max(0.,move)
                dx[i,j]=move*float(soft(1.460,1.382,y))
        if pstart==83:
            dx[:FOLD]=dx[FOLD:FOLD+1]
        adjust=diffuse(dx,2)
        adjust=np.where(dx>.0,np.maximum(adjust,dx),adjust)
        radius=np.maximum(.001,np.hypot(a[:,:,0],a[:,:,2]))
        for k in (0,2):
            t[:,jr,k]+=a[:,:,k]*adjust/radius
    v=relief(v,field,c)
    # Give the returned lip room to roll over the inside sheet, especially
    # on the steep section between the clavicle and upper arm.
    t=v.reshape(ROWS,COLS,3)
    weight=.71*soft(4,7,np.arange(COLS))*soft(16,9,np.arange(COLS))+soft(76,84,np.arange(COLS))*soft(95,88,np.arange(COLS))+.64*soft(51,55,np.arange(COLS))*soft(65,59,np.arange(COLS))
    for i in range(6):
        strength=.017*float(soft(6,1,i))*(.51 if i==0 else 1.)
        direction=t[FOLD-i]-c
        direction[:,1]=0.
        direction/=np.maximum(.05,np.linalg.norm(direction,axis=1))[:,None]
        t[FOLD-i]+=strength*weight[:,None]*direction
    return v


def settle(b,layers,centers,fields,loop,width,drop):
    # Motion of the folded sheet in its wrapped configuration, in metres.
    # Measure stretch along the drape, accounting for the deeper gathers
    # on the short side under the right arm. The flat pattern stays rectangular.
    fitted=np.array([dress(field,c,width,drop) for field,c in zip(fields,centers)])
    if loop:
        # The underlying skirt sweeps forward on the stepping side.
        # Carry motion from each half of its bottom nine rings into the
        # outer wool, letting the free corners swing out behind the legs.
        from weave import pattern,Dimensions,ring,HEM
        sheets,_,_=pattern(Dimensions(.904,.764,1.1,1.))
        idx=np.stack([ring(sheets,i) for i in range(HEM-8,HEM+1)])
        skirt=layers[0][0][:,idx]-centers[:,None,None,:]
        direction=np.sin(np.arange(idx.shape[1])*TWOPI/idx.shape[1]-np.pi/2)
        x,y,z=(np.mean(fitted-centers[:,None,:],axis=0)).T
        for side in (-1,1):
            swing=skirt[:,:,side*direction>.23,2].mean((1,2))
            swing-=swing.mean()
            carry=soft(.721,.284,y)*soft(-.125,.185,side*x)
            fitted[:,:,2]+=.922*swing[:,None]*carry
            fitted[:,:,1]+=.16*np.abs(swing[:,None])*carry
    col=IDS.ravel()%COLS
    pin=IDS[FOLD,[9,86,90]]
    # Start each simulation with the two layers of the overfold separated.
    # Gravity and friction at the contact envelope carry the load.
    edges=[]
    for src,dst,k in [(IDS[:,:-1],IDS[:,1:],1.),(IDS[:-1],IDS[1:],1.),
                      (IDS[:-1,:-1],IDS[1:,1:],.62),(IDS[1:,:-1],IDS[:-1,1:],.62),
                      (IDS[:,:-3],IDS[:,3:],.42),(IDS[:-3],IDS[3:],.42)]:
        i=src.ravel()
        j=dst.ravel()
        rest=np.median(np.linalg.norm(fitted[:,i]-fitted[:,j],axis=-1),axis=0)
        edges.append((i,j,rest,k))
    def stretch(x):
        offset=np.zeros_like(x)
        for i,j,rest,k in edges:
            d=x[j]-x[i]
            l=np.maximum(.0001,np.sqrt(np.sum(d*d,axis=1)))
            corr=(.123*k*(1.-rest/l))[:,None]*d
            offset[i]+=corr
            offset[j]-=corr
        return offset
    low=soft(.86,.30,fitted[0,:,1]-centers[0,1])
    right=np.exp(-((col-48.)/10.)**4)
    # Wide, slanted creases resist collapse. Near either free edge the
    # grain can rotate more easily. The bottom responds to arm movement
    # through the sheet and to movement of the skirt by direct contact.
    dt=1./(24*3)
    g=np.array([0.,-9.81*dt*dt,0.])
    pos=fitted[0].copy()
    vel=np.zeros_like(pos)
    last=pos.copy()
    series=[]
    for tick,f in enumerate([0]*12+list(range(len(b)))*(3 if loop else 1)):
        c=centers[f]
        for step in range(3):
            alpha=(step+1)/3.
            guide=last*(1-alpha)+fitted[f]*alpha
            old=pos.copy()
            vec=pos-c
            rad=np.hypot(vec[:,0],vec[:,2])
            distance=rad-lookup(fields[f],vec[:,1],np.arctan2(vec[:,0],vec[:,2]))
            friction=.56*soft(.062,.015,distance)
            vel+=friction[:,None]*((fitted[f]-last)/3.-vel)
            pos+=.86*vel+g
            pos+=stretch(pos)
            # Low order bending response about the dressed folds, with a
            # softer, heavier fall near the free hem.
            delta=(guide-pos).reshape(ROWS,COLS,3)
            bend=(.087-.058*low+.06*right)[:,None]
            pos+=bend*delta.reshape(-1,3)
            pos[pin]=guide[pin]
            pos=relief(pos,fields[f],c)
            vel=pos-old
        series.append(pos.copy())
        last=fitted[f]
    data=np.asarray(series[12:])
    if len(b)>1:
        data=cycle(data,loop)
    out=[]
    for v,field,c in zip(data,fields,centers):
        grid=v.reshape(ROWS,COLS,3)
        for _ in range(2):
            grid[FOLD-1:FOLD+2]=.66*grid[FOLD-1:FOLD+2]+.17*(grid[FOLD-2:FOLD+1]+grid[FOLD:FOLD+3])
            grid[:,1:-1]=.77*grid[:,1:-1]+.115*(grid[:,2:]+grid[:,:-2])
        v=relief(v,field,c)
        # Move both sides of the crest together towards the supporting
        # shoulder. Diffuse the correction along the edge to keep its roll.
        from mathutils import Vector
        cloth=surface(layers[0][0][len(out)],layers[0][1])
        t=v.reshape(ROWS,COLS,3)
        delta=np.zeros((COLS,3))
        for j in range(70,92):
            point=Vector(t[FOLD+1,j])
            near,_,_,d=cloth.find_nearest(point)
            weight=float(soft(1.13,1.37,t[FOLD,j,1]-c[1])*soft(70,78,j)*soft(92,86,j))
            delta[j]=np.array(near-point)*max(0.,1.-.012/max(.001,d))*.57*weight
        for _ in range(3):
            delta=.52*delta+.24*(np.roll(delta,1,axis=0)+np.roll(delta,-1,axis=0))
        fall=soft(7.,.5,np.abs(np.arange(ROWS)-FOLD))
        t+=fall[:,None,None]*delta
        out.append(lay_on(press_folds(v,c),c,field))
    return np.array(out)


def covering(b,w,layers,centers,fields,width,drop):
    # Stations along the warp from the forward brow edge to the back.
    # Each station is a U over the crown, shoulder or lower back.
    u,v=np.meshgrid(np.linspace(-1.,1.,COLS),np.linspace(0.,1.,ROWS))
    a=np.abs(u)
    s=np.sign(u)
    steps=[0,.12,.24,.39,.57,.77,1.]
    cross=[0,.08,.16,.26,.36,.51,.70,.85,1.]
    xk=[[0,.072,.105,.115,.145,.215,.23,.218,.198],
        [0,.071,.11,.13,.172,.247,.294,.301,.305],
        [0,.073,.115,.146,.191,.283,.342,.357,.361],
        [0,.078,.136,.183,.237,.304,.368,.392,.401],
        [0,.064,.124,.192,.251,.319,.375,.403,.413],
        [0,.057,.109,.18,.247,.311,.368,.403,.428],
        [0,.045,.103,.168,.234,.292,.359,.391,.425]]
    yk=[[1.715,1.695,1.633,1.535,1.425,1.292,1.095,.915,.771],
        [1.724,1.7,1.637,1.534,1.429,1.286,1.094,.918,.766],
        [1.646,1.627,1.577,1.499,1.426,1.29,1.11,.91,.746],
        [1.466,1.464,1.444,1.416,1.373,1.259,1.105,.922,.738],
        [1.268,1.267,1.256,1.225,1.191,1.13,1.027,.896,.72],
        [1.02,1.018,1.01,.988,.963,.922,.849,.766,.665],
        [.739,.729,.725,.715,.697,.663,.627,.58,.523]]
    zk=[[.144,.154,.163,.165,.177,.211,.229,.264,.292],
        [.028,.03,.052,.073,.095,.143,.176,.198,.213],
        [-.065,-.062,-.044,-.012,.047,.090,.131,.143,.118],
        [-.123,-.119,-.104,-.084,-.033,.005,.046,.048,.011],
        [-.17,-.17,-.164,-.152,-.112,-.069,-.036,-.037,-.065],
        [-.216,-.214,-.204,-.19,-.162,-.127,-.088,-.08,-.106],
        [-.282,-.277,-.272,-.262,-.239,-.215,-.196,-.178,-.165]]
    def interp(table):
        tmp=np.array([np.interp(a[0],cross,r) for r in table])
        return np.stack([np.interp(v[:,0],steps,t) for t in tmp.T],axis=1)
    x=interp(xk)*s
    y=interp(yk)-(width-2.)*.42*a*a-(drop-1.10)*v
    z=interp(zk)
    crest=soft(.42,.20,v)*soft(.33,.03,a)
    y+=.021*crest
    z-=.032*crest*soft(.085,.24,v)
    # Release more length below both elbows and round the two corners.
    y-=.13*soft(.36,1.,a)*(1.-soft(.22,.72,v))
    y-=.067*soft(1.03,.57,y)
    y-=.160*soft(.62,1.,v)*soft(1.15,.68,a)
    y+=.040*soft(.84,1.,v)*soft(.85,1.,a)
    # Fan out the back corners to leave a monotone span between
    # adjacent warp threads after rounding the hem.
    x+=.022*s*soft(.75,1.,a)*soft(.42,.9,v)
    z+=.03*soft(.39,.88,a)
    for _ in range(3):
        for k in (x,y,z):
            k[:,1:-1]=.25*(k[:,:-2]+k[:,2:])+.5*k[:,1:-1]
            k[1:-1]=.25*(k[:-2]+k[2:])+.5*k[1:-1]
    # The veil shares the wrapped sheet's radial contact and gravity fall.
    result=[]
    for f,(c,field) in enumerate(zip(centers,fields)):
        xyz=np.stack([x,y,z],-1)
        a0=np.arctan2(x,z-.018)
        rr=np.hypot(x,z-.018)
        loose=soft(1.57,1.01,y)
        ripple=.005*(1.-np.cos(13*a0+4.4*y))*loose
        for center in (-2.78,-1.92,-.84,.81,1.67,2.52):
            angle=a0-center+.57*(1.25-y)*np.sign(center)
            ripple+=.036*np.exp(-((angle/.127)**2))*loose
        push=np.maximum(.0,lookup(field,y,a0)+.022-rr)*soft(1.58,1.41,y)
        extra=np.maximum(push,1.12*diffuse(push,3))+ripple
        xyz[:,:,0]+=extra*np.sin(a0)
        xyz[:,:,2]+=extra*np.cos(a0)
        xyz[:,:,1]-=.012*loose
        result.append(xyz.reshape(-1,3)+c-[0,0,.018])
    return np.array(result)


def pairs(body,w,layers,m):
    # Belt and the ends sewn into its knot form the same assembly.
    # Cross-check all six pairs between the four assemblies.
    counts=[]
    for f,pts in enumerate(m):
        trees=[surface(v[f],q) for v,q in [(body,w.faces)]+layers]
        out=surface(pts,Q)
        skin,tunic,belt,tails=trees
        row=[len(skin.overlap(tunic)),sum(len(skin.overlap(t)) for t in (belt,tails)),
             sum(len(tunic.overlap(t)) for t in (belt,tails)),len(out.overlap(skin)),
             len(out.overlap(tunic)),sum(len(out.overlap(t)) for t in (belt,tails)),
             len(out.overlap(out))//2]
        counts.append(row)
    return np.asarray(counts,np.int32)


def dimensions(m):
    # Least-squares flat rectangular fit, in material coordinates. If
    # every row has the same width, the LS minimizer is the mean measured
    # path length. Use true surface paths, not UV bounds or a 3D box.
    grid=m.reshape(len(m),ROWS,COLS,3).astype(float)
    return np.array([np.linalg.norm(np.diff(grid,axis=i),axis=-1).sum(axis=i).mean(1) for i in (2,1)]).T


def main():
    from robe import check_motion
    parser=argparse.ArgumentParser()
    for arg in ('body','garment','output'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    parser.add_argument('--style',choices=('wrap','veil'),default='wrap')
    parser.add_argument('--width',type=float)
    parser.add_argument('--drop',type=float)
    parser.add_argument('--scale',type=float,default=1.)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():
        raise FileExistsError(args.output)
    actors.GNM_DIR=args.gnm
    begin=time.perf_counter()
    veil=args.style=='veil'
    scale=args.scale
    default=(2.,1.10) if veil else (2.60,1.60)
    dims=np.array([scale*default[0] if args.width is None else args.width,
                   scale*default[1] if args.drop is None else args.drop])
    if not np.isfinite(dims).all() or np.min(dims)<=0 or not np.isfinite(scale) or scale<=0:
        raise ValueError('All dimensions must be finite and positive')
    body,w,layers,centers,fields,loop=load(args.body,args.garment,scale)
    for name,mesh in zip(('body','cloth','belt','tails'),[body]+[z[0] for z in layers]):
        check_motion(name,mesh,loop,1.)
    if veil:
        v=covering(body,w,layers,centers,fields,*(dims/scale))
    else:
        v=settle(body,layers,centers,fields,loop,*(dims/scale))
    v=(v*scale).astype(np.float32)
    counts=pairs(body*scale,w,[(x*scale,q) for x,q in layers],v)
    flat=dimensions(v)
    pct=(flat/dims-1.)*100.
    print('Crossings',counts.sum(0),'flat',flat.mean(0),'delta %',pct.mean(0),flush=True)
    if counts.any():
        i,j=np.argwhere(counts)[0]
        label=('skin/tunic','skin/sash','tunic/sash','mantle/skin','mantle/tunic','mantle/sash','mantle/self')[j]
        raise ValueError(f'{label} at frame {i}, {counts[i,j]} face pairs')
    check_motion('mantle',v,loop,scale)
    seconds=time.perf_counter()-begin
    with args.output.open('xb') as fp:
        np.savez_compressed(fp,vertices=v,faces=Q.astype(np.int32),uv=UV.astype(np.float32),selvedges=BORDER,
                            size=dims,overlap=counts,fps=24,loop=loop,flat_metres=flat,
                            flat_error_percent=pct,cpu_wall_seconds=seconds)
    print(len(v),'poses',round(seconds/len(v),4),'seconds/frame')


if __name__=='__main__':
    main()
