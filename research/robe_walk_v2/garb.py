"""Cloth finishing, double-wrapped sash, simulated free ends and corner UVs."""
import numpy as np
import math
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from weave import (BELT,HEM,HALF,SLIT,PIT,pattern,ring,edges,simulate,cycle,collider,soft)


def surface(v,faces):
    return BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=(faces.shape[1]==3))


def free_of_skin(v,tree,clearance=.008):
    for i,x in enumerate(v):
        point=Vector(x)
        loc,n,idx,d=tree.find_nearest(point,.024)
        if loc is None:
            continue
        gap=n.dot(point-loc)
        if gap<clearance:
            v[i]+=(clearance-gap)*np.array(n)


def finish(body,raw,p,r,origin,turn,w,dim,loop):
    cloth=cycle(raw,loop)@turn.T+origin[:,None]
    s,flat,faces=pattern(dim)
    # Compensate for the extra flex of a long skirt below the shins.
    # Transfer part of the forward velocity through the turned hem, tapering
    # to zero at the knee, sides and back. Recheck contact afterwards.
    if loop:
        hem=s[0,HEM-8:,:]
        axis=turn[:,2]
        span=(cloth[:,hem]-p[:,None,None,:])@axis
        reach=soft(0.,8.,np.arange(9))[:,None]*soft(.07,.185,span)
        velocity=.5*(np.roll(span,-1,axis=0)-np.roll(span,1,axis=0))
        cloth[:,hem]+=(reach*np.clip(.78*velocity,-.019,.024))[...,None]*axis
    cuff=list(edges(s))[1:3]
    seams=[s[0,0,HALF-SLIT::-1],s[0,0,HALF+SLIT:]]
    paths=seams+[np.r_[c,c[0]] for c in cuff]
    lengths=[np.median(np.linalg.norm(np.diff(raw[:,path],axis=1),axis=-1).sum(1)) for path in paths]
    for f,v in enumerate(cloth):
        # Ease folds through the footprint of the two wraps.
        local=(v-p[f])@r[f]
        x,y,z=local.T
        radius=np.hypot(x,z-.020)
        gather=soft(.013,.064,y)*soft(.19,.148,y)*soft(.246,.211,radius)
        gather[s[:,:PIT]]=0.
        weight=1-gather*np.maximum(0.,1-(dim.radius+.001)/np.maximum(radius,.001))
        local[:,0]*=weight
        local[:,2]=.020+(z-.020)*weight
        v[:]=local@r[f].T+p[f]
        tree=surface(body[f]/dim.scale,w.faces)
        for _ in range(3):
            u=s[:,3:BELT,1:-1]
            mean=.25*(v[s[:,3:BELT,2:]]+v[s[:,3:BELT,:-2]]+v[s[:,2:BELT-1,1:-1]]+v[s[:,4:BELT+1,1:-1]])
            v[u]+=.36*(mean-v[u])
            for c in cuff:
                v[c]+=.145*(.5*(np.roll(v[c],1,axis=0)+np.roll(v[c],-1,axis=0))-v[c])
            for j in (0,-1):
                d=s[0,PIT+1:BELT,j]
                v[d]+=.32*((v[s[0,PIT:BELT-1,j]]+v[s[0,PIT+2:BELT+1,j]]+
                            v[s[0,PIT+1:BELT,1 if j==0 else -2]]+v[s[1,PIT+1:BELT,1 if j==0 else -2]])*.25-v[d])
        # Project each turned path onto a fixed length without pinning it
        # to an elbow. Use measured cloth lengths after the dressing pass.
        for it in range(9):
            for j,path in enumerate(paths):
                d=np.diff(v[path],axis=0)
                dl=np.maximum(np.linalg.norm(d,axis=1),1e-7)
                tangent=d/dl[:,None]
                grad=np.zeros_like(v)
                grad[path[1:]]+=tangent
                grad[path[:-1]]-=tangent
                if j<2:
                    grad[path[0]]=0.
                target=lengths[j]*(1. if j<2 else .948)
                v+=grad*((target-dl.sum())/max(.01,np.sum(grad*grad)))
            if it in (1,8):
                free_of_skin(v,tree)
    return cloth


def grid_uv(rows,cols,start=0,rect=(0,0,1,1),reverse=False):
    y,x=np.mgrid[0:rows-1,0:cols-1]
    a=(y*cols+x).ravel()
    q=np.stack([a,a+cols,a+cols+1,a+1],axis=1)
    uv=np.stack([(q%cols)/(cols-1),1-(q//cols)/(rows-1)],axis=-1)
    uv=uv*np.array(rect[2:])+np.array(rect[:2])
    if reverse:
        q,uv=q[:,::-1],uv[:,::-1]
    return q+start,uv


def tunic_uv():
    return np.concatenate([grid_uv(HEM+1,2*HALF+1,rect=(j*.5+.005,.005,.49,.99),reverse=j==1)[1] for j in range(2)])


KNOT=-.49


def sash(dim):
    # One open narrow strip travels twice around the waist. It droops,
    # crosses itself and pinches into two short opposing knot folds.
    rows,cols=12,209
    u,t=np.meshgrid(np.linspace(0,1,rows),np.linspace(0,4*math.pi,cols),indexing='ij')
    a=t+KNOT
    layer=soft(1.65*np.pi,2.25*np.pi,t)
    nip=np.exp(-((np.sin(t*.5))/.158)**2)
    width=(.055+.009*np.sin(2*a+.8)+.007*np.sin(a-2*layer))*(1-.44*nip)
    height=.090+.030*layer+.012*np.sin(a-.7)+.007*np.sin(2*a+2.9*layer)+.006*np.cos(3*a-.6)
    y=height+(.5-u)*width+.003*np.cos(6*a+4*u)
    rad=dim.radius+.012+.010*layer+.0025*np.cos(4.5*np.pi*u+2.9*np.sin(2*a))+.0035*(2*u-1)**4
    rad+=.003*np.sin(5*a+u)+.006*nip
    strip=np.stack([rad*np.sin(a),y,.020+rad*np.cos(a)],axis=-1)
    pts=[strip.reshape(-1,3)]
    f,uv=grid_uv(rows,cols,rect=(.005,.005,.99,.58))
    faces=[f]
    texture=[uv]
    normal=np.array([math.sin(KNOT),0.,math.cos(KNOT)])
    tan=np.array([math.cos(KNOT),0.,-math.sin(KNOT)])
    up=np.array([0.,1.,0.])
    for j,ang in enumerate((.58,-.72)):
        b,v=np.meshgrid(np.linspace(-1,1,16),np.arange(24)*math.tau/24,indexing='ij')
        axis=tan*math.cos(ang)+up*math.sin(ang)
        side=up*math.cos(ang)-tan*math.sin(ang)
        scale=(1.-.45*b*b+.11*np.sin(11*b+v))
        mid=normal*(dim.radius+.028+j*.010)+np.array([0.,.100,.020])
        coords=mid+.047*b[:,:,None]*axis+.024*(scale*np.cos(v))[:,:,None]*side+.018*(scale*np.sin(v))[:,:,None]*normal
        q,uv=grid_uv(16,25,rect=(j*.5+.005,.60,.49,.39))
        faces.append(q//25*24+q%25%24+sum(map(len,pts)))
        pts.append(coords.reshape(-1,3))
        texture.append(uv)
    return np.concatenate(pts),np.concatenate(faces),np.concatenate(texture)


def ends(dim):
    normal=np.array([math.sin(KNOT),0.,math.cos(KNOT)])
    tangent=np.array([math.cos(KNOT),0.,-math.sin(KNOT)])
    pts,faces,tex,pins=[],[],[],[]
    for j,(drop,side) in enumerate(((.206,-1),(.153,1))):
        u,v=np.meshgrid(np.linspace(0,1,17),np.linspace(-1,1,7),indexing='ij')
        center=normal*(dim.radius+.046+.009*j)+np.array([0.,.102,.020])
        across=side*(.021+.014*u)+.021*v+.006*np.sin(u*4.+j)
        height=-drop*u+.008*u*v*side
        depth=.0038*np.sin(v*4+u*2)+.071*np.sin(u*1.4)
        strip=center+across[:,:,None]*tangent+depth[:,:,None]*normal+height[:,:,None]*np.array([0.,1.,0.])
        offset=sum(map(len,pts))
        f,uv=grid_uv(17,7,offset,(.005+j*.5,.005,.49,.99))
        pts.append(strip.reshape(-1,3))
        faces.append(f)
        tex.append(uv)
        pins.extend([(np.arange(offset,offset+7),1.),(np.arange(offset+7,offset+14),.88)])
    return np.concatenate(pts),np.concatenate(faces),np.concatenate(tex),pins


def tail_pass(cloth,p,r,origin,turn,faces,belt,dim,loop):
    # In the same moving frame as the dress. The free ends have inertia,
    # collide with the tunic and the wrap and share only two rows with the knot.
    local,quads,uv,pins=ends(dim)
    belt_v,belt_f,_=belt
    n=len(cloth)
    ids=[0]*16+list(range(n))*(3 if loop else 1)
    start=[(local@r[i].T+p[i]-origin[i])@turn for i in ids]
    skin=[(cloth[i]-origin[i])@turn for i in ids]
    wrap=[(belt_v[i]-origin[i])@turn for i in ids]
    col=collider('Robe contact',skin,faces,.004,2.)
    band=collider('Belt contact',[v[:12*209] for v in wrap],belt_f[:11*208],.003,2.)
    data=simulate('Ties',start,quads,pins,len(ids),.105,.22,quality=7)
    bpy.context.collection.objects.unlink(col)
    bpy.context.collection.objects.unlink(band)
    tail=cycle(data[16:],loop)@turn.T+origin[:,None]
    for f,v in enumerate(tail):
        # Follow the actual creases beneath each strip, including after
        # combining neighbouring cycles at the loop boundary.
        trees=(surface(cloth[f],faces),surface(belt_v[f,:12*209],belt_f[:11*208]))
        for tree in trees:
            free_of_skin(v,tree,.006)
    return tail,quads,uv
