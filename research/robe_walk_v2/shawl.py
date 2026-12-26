"""Wool rectangle over the finished tunic. Metres, Y up, +Z forward."""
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
    k=(j+1)%128
    return (1-v)*((1-u)*field[i,j]+u*field[i,k])+v*((1-u)*field[i+1,j]+u*field[i+1,k])


def load(body,robe):
    w=actors.Porter()
    b=np.load(body,allow_pickle=False)['body']
    g=np.load(robe,allow_pickle=False)
    parts=[(g[k+'_vertices'],g[k+'_faces']) for k in ('cloth','belt','tails')]
    if any(len(v)!=len(b) for v,_ in parts):
        raise ValueError('Animation lengths differ')
    reference=actors.base_pose(w)
    origin=reference[w.labels==0].mean(0)
    centers=b[:,w.labels==0].mean(axis=1)-origin+np.array([0.,0.,.018])
    fields=[]
    mask=(w.labels!=5)&((w.labels<8)|(w.labels>=32))
    for f,v in enumerate(b):
        points=np.concatenate([v[mask]]+[layer[f] for layer,_ in parts])
        fields.append(grid(points-centers[f]))
    return b,w,parts,centers,np.array(fields)


def dress(field,center):
    # One continuous pass, from the left shoulder around the back,
    # under the right arm and across the front, returning over the left arm.
    u,v=np.meshgrid(np.linspace(0.,1.,COLS),np.arange(ROWS))
    down=np.maximum(0.,(v-FOLD)/(NV-FOLD))
    flap=np.maximum(0.,(FOLD-v)/FOLD)
    col=[0,6,11,17,23,30,36,42,48,54,61,68,75,81,86,91,96]
    def line(values):
        return np.interp(u*NU,col,values)
    theta=line([1.76,1.95,2.12,2.41,2.95,3.46,3.85,4.28,4.70,5.12,5.58,6.04,6.49,6.96,7.39,7.78,8.23])
    top=line([1.367,1.471,1.484,1.388,1.272,1.15,1.015,.925,.938,.985,1.154,1.285,1.376,1.440,1.489,1.464,1.316])
    bottom=line([.465,.365,.34,.322,.352,.397,.421,.455,.51,.54,.504,.431,.359,.31,.282,.316,.404])
    for _ in range(3):
        top[:,1:-1]=.5*top[:,1:-1]+.25*(top[:,:-2]+top[:,2:])
        bottom[:,1:-1]=.5*bottom[:,1:-1]+.25*(bottom[:,:-2]+bottom[:,2:])
    right=np.exp(-((theta-4.71)/.82)**4)
    end=soft(7.12,7.72,theta)
    y=top*(1-down)+bottom*down
    y-=flap*(.337-.141*right+.048*np.cos(2.3*theta+.4)+.016*np.sin(theta*5.))
    # A catenary-like drop across the breast, with a diagonal free edge.
    y+=.034*np.sin(2.4*theta+.4)*np.sin(np.pi*down)
    angle=theta+down*(.215*np.sin(1.1*theta)-.26*end)+.235*soft(1.17,1.40,y)*end
    tight=right*soft(.55,.79,y)
    cover=lookup(field,y,angle)
    base=.170+.038*soft(.94,.45,y)-.044*soft(1.11,1.44,y)
    core=np.maximum(cover+.016,base+.068*soft(.46,.94,np.sin(angle))*soft(1.35,.86,y))
    # Concentrate fullness in the long fall from the upper left arm.
    rib=angle*9.+2.9*(1-y)+.86*np.sin(angle*3)
    waves=.023*(1.-np.cos(rib))+.009*(1.-np.cos(angle*15.+3*y))
    waves*=soft(1.24,.46,y)*(.20+.8*np.cos(angle)**2)
    neck=soft(.88,1.12,y)*soft(1.477,1.24,y)
    waves+=neck*(.011*(1.-np.cos(43*y-10*np.sin(angle)-5*np.cos(angle))))
    front=soft(-.04,.62,np.cos(angle))
    pleat=2*np.pi*(2.40*flap+.19*np.sin(7*flap+theta)+.16*np.cos(theta*2.4))
    waves+=.024*(1.-np.cos(pleat))*np.sin(np.pi*flap)**.62*front
    ridge=11.5*angle-13.0*y+3.4*np.sin(2*angle)+1.1*y
    waves+=.021*(1.-np.cos(ridge))*soft(1.42,1.16,y)*soft(.33,.85,y)*(.3+.7*front)
    fullness=waves+.017*soft(.66,.30,y)*np.cos(angle)**2
    valley=21.0*(y-.30*np.sin(angle)-.15*np.cos(angle))
    fullness+=.013*(1.-np.cos(valley))*soft(.2,.93,y)*soft(1.44,1.22,y)*(.3+.7*front)
    radius=core+fullness*(1-.98*tight)+.003*tight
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
    radius+=end*(.033-.008*soft(1.17,1.39,y))+(.022-.005*arm)*outer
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


def lay_on(v,c,field):
    # Four layers where the corners meet. The outer turn can slide on
    # the first turn. Sample the previous surface at the current angle
    # and height to close the gap while leaving two-sided clearance.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t=v.reshape(ROWS,COLS,3)
    quads=Q.reshape(NV,NU,4)
    for r0,r1,j0,j1,pstart,pend in [(FOLD,NV,0,25,0,24),(0,NV,0,25,83,97),(FOLD,NV,72,96,72,97)]:
        surface0=BVHTree.FromPolygons(v.tolist(),quads[r0:r1,j0:j1].reshape(-1,4).tolist())
        jr=slice(pstart,pend)
        a=t[:,jr]-c
        dx=np.zeros(a.shape[:2])
        for i in range(ROWS if pstart==83 else FOLD-1):
            for j,(x,y,z) in enumerate(a[i]):
                if y<.57:
                    continue
                r=math.hypot(x,z)
                direction=Vector((x/r,0.,z/r))
                point=Vector((c[0],y+c[1],c[2]))
                hit,_,_,d=surface0.ray_cast(point+.70*direction,-direction,.68)
                if hit is None:
                    continue
                target=.70-d+.008
                move=target-r
                if pstart==83:
                    # Pull the two thicknesses in together, maintaining
                    # the fold order and leaving only the turned edge proud.
                    if i<FOLD:
                        continue
                    move=max(-.020,move)
                else:
                    move=max(0.,move)
                dx[i,j]=move*float(soft(1.431,1.29,y))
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
    weight=soft(76,84,np.arange(COLS))*soft(95,88,np.arange(COLS))+.64*soft(51,55,np.arange(COLS))*soft(65,59,np.arange(COLS))
    for i in range(6):
        strength=.017*float(soft(6,1,i))*(.51 if i==0 else 1.)
        direction=t[FOLD-i]-c
        direction[:,1]=0.
        direction/=np.maximum(.05,np.linalg.norm(direction,axis=1))[:,None]
        t[FOLD-i]+=strength*weight[:,None]*direction
    return v


def settle(b,layers,centers,fields):
    # Motion of the folded sheet in its wrapped configuration, in metres.
    # Measure stretch along the drape, accounting for the deeper gathers
    # on the short side under the right arm. The flat pattern stays rectangular.
    fitted=np.array([dress(field,c) for field,c in zip(fields,centers)])
    if len(b)>1:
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
    for tick,f in enumerate([0]*12+list(range(len(b)))*(3 if len(b)>1 else 1)):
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
        data=cycle(data,True)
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
            delta[j]=np.array(near-point)*max(0.,1.-.012/max(.001,d))*.41*weight
        for _ in range(3):
            delta=.52*delta+.24*(np.roll(delta,1,axis=0)+np.roll(delta,-1,axis=0))
        fall=soft(7.,.5,np.abs(np.arange(ROWS)-FOLD))
        t+=fall[:,None,None]*delta
        out.append(lay_on(v,c,field))
    return np.array(out)


def check(v,b,w,layers):
    counts=[]
    for f,pts in enumerate(v):
        cloth=surface(pts,Q)
        row=[]
        for x,q in [(b,w.faces)]+layers:
            hit=cloth.overlap(surface(x[f],q))
            row.append(len(hit))
            if hit and len(row)==1:
                print('body labels',f,np.unique(w.labels[q[[j for i,j in hit]]]))
            if hit and len(row)==2:
                print('contact range',f,np.round(pts[Q[[i for i,j in hit]]].mean(1).min(0),3),
                      np.round(pts[Q[[i for i,j in hit]]].mean(1).max(0),3))
        row.append(len(cloth.overlap(cloth))//2)
        counts.append(row)
        print('Overlap',f,row,flush=True)
    return np.array(counts)


def write(file,v,checks):
    with file.open('xb') as out:
        np.savez_compressed(out,vertices=v.astype(np.float32),faces=Q,uv=UV,selvedges=BORDER,
                            size=np.array([2.6,1.6]),overlap=checks)


def main():
    path=argparse.ArgumentParser()
    for arg in ('body','garment','output'):
        path.add_argument(arg,type=Path)
    path.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    args=path.parse_args(sys.argv[sys.argv.index('--')+1:])
    actors.GNM_DIR=args.gnm
    b,w,layers,centers,fields=load(args.body,args.garment)
    v=settle(b,layers,centers,fields).astype(np.float32)
    hits=check(v,b,w,layers)
    print('Totals',hits.sum(0))
    write(args.output,v,hits)


if __name__=='__main__':
    main()
