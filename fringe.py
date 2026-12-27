"""Short isolated hairs outside the dense temple. Existing guides keep their indices."""
import numpy as np
from anatomy import unit,ease,linear
from pigment import regions

def append(base,d,face,out):
    # The narrow transition often lies BETWEEN two vertices. Sample inside
    # the triangles, then evaluate the distance to the boundary per candidate.
    swept=d['hair'] in ('coil','wreath','under')
    if d.get('classic') or (not swept and d['hair'] not in ('curl','straight')):return
    rng=np.random.default_rng(87011+d['seed'])
    f=base.f
    u,v,w=base.canonical[f].transpose(1,0,2)
    a,b,c=((u+v+w)/3).T
    theta=np.arctan2(abs(a-.2),c+76.)
    valid=(abs(a)>36)&(theta>.53)&(theta<1.36)&(b>-24)&(b<70)
    if swept:
        valid=((b>30)&(b<76)&(theta<1.14))|((abs(a)>42)&(b>-28)&(b<56)&(theta<1.26))|((b<-19)&(b>-94)&(theta>1.64))
    else:
        valid|=((b>35)&(b<86)&(theta<1.04))|((b<-6)&(b>-91)&(theta>1.41))
    weight=np.linalg.norm(np.cross(v-u,w-u),axis=1)*valid
    ix=rng.choice(len(f),26000,p=weight/weight.sum())
    bary=rng.dirichlet([1.,1.,1.],len(ix))
    def at(array):return np.einsum('nij,ni->nj',array[f[ix]],bary)
    p=at(base.canonical)
    x,y,z=p.T
    t=np.arctan2(abs(x-.2),z+76.)
    now=regions(p,d)[0]
    def toward(width):
        q=p.copy()
        q[:,2]-=width
        q[:,1]+=.47*width
        return regions(q,d)[0]
    band=(.69*toward(5.)+.23*toward(8.8)+.08*toward(13.))*(1.-now)**1.66
    band*=ease(.58,.87,t)*ease(1.34,1.18,t)*ease(-23.,3.,y)*ease(65.,46.,y)
    band*=.7+.26*np.sin(.46*y+.35*z+.01*d['seed'])
    closeness=toward(5.)
    fringe=toward(8.)*(1.-now)**1.54
    rear=ease(1.37,1.85,t)*ease(-3.,-20.,y)*ease(-91.,-72.,y)
    if not swept:
        band+=fringe*(1.12*ease(28.,44.,y)*ease(1.23,.82,t)+.55*rear)
    if swept:
        ribbon=(.62*toward(7.)+.31*toward(13.)+.07*toward(19.))*(1.-now)**1.43
        temple=ease(.68,.96,t)*ease(1.28,1.14,t)*ease(-27.,-7.,y)*ease(38.,9.,y)
        border=ease(27,49,y)*ease(1.17,.8,t)
        nape=ease(1.62,2.1,t)*np.exp(-((y+34.)/16.)**2)
        band=(ribbon*(border+temple*1.55)+.31*nape+.115*temple)*(1+.38*np.sin(.57*x+.29*y))
        band+=.86*fringe*rear
        band*=ease(77,68,abs(x))
        band*=ease(1.,6.,abs(x))+.05
        if d['hair']=='under':band*=ease(-3,38,y)*ease(1.36,.8,t)
    pick=rng.choice(len(p),1740 if swept else 608,replace=False,p=band/band.sum())
    ix=ix[pick];bary=bary[pick]
    root=at(face);n=unit(at(base.norm));x,y,z=p[pick].T
    N=len(pick)
    noise=rng.random((9,N))
    down=ease(47.,12.,y)
    back=np.stack([np.sign(x)*(.32+noise[1]*.29),.87-1.65*down+noise[2]*1.08,-.91-.54*noise[0]],1)
    if swept:
        sides=np.sign(x)
        low=ease(39.,15.,y)
        back=np.stack([sides*(.23+.73*noise[1]),1.31-3.2*low+.67*noise[2],-.88+.53*low+noise[0]*.5],1)
    back[:,0]+=.73*(noise[4]-.5)
    back[:,1]-=.44*rear[pick]
    tangent=unit(back-(back*n).sum(1)[:,None]*n)
    side=unit(np.cross(n,tangent))
    q=np.linspace(0.,1.,11)[None,:,None]
    def col(a):return a[:,None,None]
    length=(2.55+7.3*noise[3])*(.48+.40*closeness[pick])
    if swept:
        length=(4.25+8.5*noise[3])*(.59+.54*closeness[pick])*(1.+1.14*low)
    wave=q*np.sin(col(noise[4])*4.+q*4.7)
    path=root[:,None,:]+col(length)*(tangent[:,None,:]*q+.27*side[:,None,:]*wave)
    path+=n[:,None,:]*((.45+col(noise[5]))*np.sin(2.46*q)+.31*q)
    widths=((.032+.063*noise[6])*(.69+.31*closeness[pick]))[:,None]*(1.-.955*q[0,:,0]**1.4)
    if swept:
        path+=n[:,None,:]*col(.8+1.7*low)*np.sin(2.83*q)
        widths*=1.05
        if d['hair']=='under':
            widthcap=.51+.36*noise[1]
            path=root[:,None,:]+(path-root[:,None,:])*col(widthcap)
            widths*=.92
    axis=unit(np.cross(n[:,None,:],unit(np.gradient(path,axis=1))))
    strip=np.stack([path-widths[:,:,None]*axis,path+widths[:,:,None]*axis],2)
    idx=np.arange(N*22).reshape(N,11,2)+len(out['hair'])
    faces=np.stack([idx[:,:-1,0],idx[:,:-1,1],idx[:,1:,1],idx[:,1:,0]],-1).reshape(-1,4)
    color=d['dark'][None,:]*(.97+.43*noise[7][:,None])
    color+=(.22*(1.-closeness[pick]))[:,None]*(d['skin']-color)
    gray=noise[8]<(.41 if d['beard']=='salt' else np.clip((d['age']-40.)/49.,0,.77))
    color[gray]=[.62,.589,.53]
    color=linear(color)
    items=dict(kind=np.zeros(N,dtype=np.int8),root_faces=ix,root_bary=bary,strands=path,radii=widths,
        fibre_color=color,hair=strip.reshape(-1,3),hair_faces=faces,
        hair_rgb=np.repeat((color[:,None,:]*(.61+.47*q)).reshape(-1,3),2,0),
        hair_uv=np.tile(out['hair_uv'][:22],(N,1)))
    for k,data in items.items():out[k]=np.concatenate([out[k],data])
