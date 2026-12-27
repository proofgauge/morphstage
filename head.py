"""Portable head data. No renderer required."""
import argparse, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import Base, HOME, ZERO, EMOTIONS, actor, pose_values, shape, ease, unit, linear
from optics import eyes
from pigment import paint
from maps import chart,bake
from fibres import groom, HAIR, BEARD
import numpy as np
from acting import mix,VISEMES,crowns

PIECES=('skin','eye','water','teeth','tongue','hair')
def rot(yaw,pitch,roll=0):
    a,b,c=np.radians([yaw,pitch,roll])
    C,S=np.cos,np.sin
    return (np.array([[1.,0.,0.],[0.,C(b),S(b)],[0.,-S(b),C(b)]])
          @np.array([[C(a),0.,-S(a)],[0.,1.,0.],[S(a),0.,C(a)]])
          @np.array([[C(c),S(c),0.],[-S(c),C(c),0.],[0.,0.,1.]]))
def waterline(base,v,centres,d,blink=0.):
    one=np.arange(20366,20377)
    p=base.p[one]*[-1,1,1]+[.5,0,0]
    other=base.ix[np.argmin(((p[:,None,:]-base.canonical[None])**2).sum(2),1)]
    p=v[np.stack([one,other])].copy()
    p[:,:,2]+=.26-.89*blink
    a=np.linspace(0.,np.pi*2,6,endpoint=False)
    ring=np.stack([a*0,.116*np.sin(a),.122*np.cos(a)],1)
    w=p[:,:,None,:]+ring
    f=np.arange(w.size//3).reshape(w.shape[:-1]);g=np.roll(f,-1,-1)
    q=np.stack([f[:,:-1],f[:,1:],g[:,1:],g[:,:-1]],-1).reshape(-1,4)
    # The caruncle stays in the inner fornix as the globe rotates.
    # Tuck both ends into the canthal tissue and under the sclera.
    from optics import proportions,reach
    uv=np.tile(np.stack(np.meshgrid(a/6.284,np.linspace(0.,1.,len(one))),-1).reshape(-1,2),(2,1))
    verts=w.reshape(-1,3);rgb=np.tile([.195,.137,.103],(len(verts),1))
    grid=np.linspace(0.,1.,9)
    U,V=np.meshgrid(grid,np.array([0.,.20,.39,.56,.72,.87,1.]))
    for side,c,anchor in zip((-1,1),centres,[27247,20596]):
        m=(v[anchor]-c)*[side,1,1]
        span=proportions(d)[1]
        x=-15.47+5.98*U+.40*(.52-V)
        y=-2.50+.16*(m[1]+1.)+10.80*(V-.5)+.19*U
        # The lower rim must sink back into the moving lid even in down gaze.
        # Its edge lies well below the exposed triangular opening.
        z=12.02+.38*np.sin(U*np.pi)-3.68*U**2.35-3.9*blink
        z-=.047*(y+1.9)**2+.24*np.maximum(0.,-y-4.)**2+.08*np.maximum(0.,y)**2
        cap=np.stack([side*(x+reach(x,span)),y,z],2)+c
        ix=np.arange(U.size).reshape(U.shape)+len(verts)
        face=np.stack([ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]],2).reshape(-1,4)
        q=np.vstack((q,face if side==1 else face[:,::-1]))
        verts=np.vstack((verts,cap.reshape(-1,3)))
        tint=.74+.36*U-.05*V
        rgb=np.vstack((rgb,tint.reshape(-1,1)*np.array([.383,.188,.149])))
        uv=np.vstack((uv,np.stack([U,V],2).reshape(-1,2)))
    return dict(water=verts,water_faces=q,water_rgb=rgb,water_uv=uv)

def make(base,d,mood='quiet',amount=1.,blink=0.,squint=0.,talk=.62,yaw=0.,pitch=0.,roll=0.,
         target=None,body=None,far=False,study=False,soft=False,strain=False,viseme='open',following=None,blend=0.,neck_motion=False,lid_follow=None,cheek_lead=0.,small=0.):
    if not 0<=small<=1 or not 0<=cheek_lead<=1:raise ValueError("small / cheek_lead")
    if mood=="joy":d=dict(d,_cheek_lead=cheek_lead)
    if not 0.<=amount<=1.:raise ValueError('amount')
    if small:amount=min(1.,amount+small*amount*(1.-amount)*dict(fear=1.20,surprise=.89,sad=.78,joy=.91,speech=.91).get(mood,0.))
    if lid_follow is not None:d=dict(d,lid_follow=float(lid_follow))
    d=dict(d,_soft=float(soft),_strain=float(strain),_mouth=mix(viseme,following,blend))
    if target is None and body is None:
        target=(.16,1.61,1.40)
        if mood=='sad':target=(.16-.20*amount,1.61-.32*amount,1.40)
        if mood=='fear':target=(.16+.17*amount,1.61+.105*amount,1.40)
    body=base.rest if body is None else body
    if not np.isfinite([yaw,pitch,roll]).all():raise ValueError('non-finite rotation')
    R,scale,origin=base.body_pose(body)
    if scale<.01:raise ValueError('collapsed head')
    turn=rot(yaw,pitch,roll)
    pivot=np.array([0.,-134.,-65.] if neck_motion else [0.,-59.,-74.])
    origin=origin+(pivot-pivot@turn)@R*(.001*scale)
    R=turn@R
    # Translate the cranium relative to the seam, not relative to the camera.
    if d['sex']=='F' and d['hair']!='under':
        origin=origin+np.array([0.,.0135-.005*ease(33.,78.,d['age']),0.])@R*scale
    def world(v):return (v@R)*(.001*scale)+origin
    if target is None:target=world(np.array([160.,6.,1288.]))
    T=(np.asarray(target)-origin)@R.T*1000./scale
    # The orbital centres stay in the skull when the eyebrows rise. Use them
    # for lid travel as well as for the two separate lines of fixation.
    rest,sockets=shape(base,dict(d,_cheek_lead=0.),pose_values('quiet'),study=study)
    if not d.get('_uncaged'):
        from optics import repose
        d=dict(d,_repose=repose(base,d,rest,sockets))
    if mood in ('fear','surprise'):d=dict(d,_sockets=sockets)
    look=unit(T-(sockets if '_sockets' in d else base.centres))
    if not np.isfinite(look).all() or np.min(look[:,2])<.54:raise ValueError('Target outside forward field. Turn the head first.')
    values=pose_values(mood,amount,blink,squint,talk)
    v,c=shape(base,d,values,np.degrees(np.arcsin(look[:,1])),study)
    skin=v[base.ix]
    paint0,rough=paint(base.canonical,d,study)
    out=dict(skin=skin,skin_faces=base.f,skin_uv=base.uv*[.855,1.],skin_corner_uv=chart(base),skin_rgb=linear(paint0),skin_rough=rough,
        source_index=base.ix,neck_index=np.searchsorted(base.ix,base.seam),
        replace_skin_faces=np.flatnonzero(base.keep),centres=c,origin=origin,rotation=R,scale=np.asarray(scale),
        target=np.asarray(target),expression=values,actor=np.array(d['id']),far=np.array(far))
    out.update(eyes(c,d,T,far,study))
    out.update(waterline(base,v,c,d,values[6]))
    if not far:
        sub,inv=np.unique(base.mouth.ravel(),return_inverse=True)
        out.update(tongue=v[sub],tongue_faces=inv.reshape(-1,3),tongue_rgb=np.tile([.145,.026,.022],(len(sub),1)),tongue_uv=base.read('uvs')[sub])
    # Construct guide directions once in this actor's neutral space. Rearticulate
    # their roots on the deformed triangles below, including the neck transition.
    # Otherwise the spacing of two lifting brow/cheek anchors changes curl length.
    sad,shock,fear,joy,pray,speak=values[:6]
    drop=5.28*shock+4.89*fear+d['_mouth'][0]*speak*talk+5.65*joy*(1.-float(soft))+.81*pray*float(strain)
    out.update(crowns(d,rest,drop,far))
    if not far:
        from acting import wet_tissue
        wet_tissue(out,rest,drop)
    d=dict(d,_blink=float(values[6]),_lowering=float(ease(.06,.47,-look[:,1].mean())))
    out.update(groom(base,d,rest[base.ix],far,study))
    if not far and not study:
        from fringe import append
        append(base,d,rest[base.ix],out)
    from lid_edge import brow_surface
    brow_surface(base,skin,out)
    for k in PIECES+('strands','centres'):
        if k in out:out[k]=world(out[k])
    out['radii']*=.001*scale
    # Narrow curve radii for renderers with real filament primitives.
    # The strip half-widths include the optical coverage of each guide's bundle.
    width=out['radii']
    physical=np.array([.041,.046,.041,.036,.028,.022])[out['kind']]
    roots=width[:,0]/(scale*.001)
    physical*=np.clip(np.sqrt(roots/np.array([.15,.103,.068,.071,.048,.031])[out['kind']]),.31,1.)
    out['strand_radii']=width/width[:,:1]*(physical[:,None]*(scale*.001))
    out['axes']=unit(out['target']-out['centres'])
    w=ease(-150,-106,base.canonical[:,1])[:,None]
    if d['sex']=='F':w=ease(-163,-116,base.canonical[:,1])[:,None]
    out['skin']=w*out['skin']+(1.-w)*body[base.ix]
    out['skin'][out['neck_index']]=body[base.seam]
    # The lower beard may attach in the deforming neck band during a turn.
    tri=base.f[out['root_faces']]
    root=np.einsum('nij,ni->nj',out['skin'][tri],out['root_bary'])
    move=root-out['strands'][:,0]
    out['strands']+=move[:,None,:]
    out['hair'].reshape(len(root),-1,3)[:]+=move[:,None,:]
    if not far:
        from folds import build
        fine=build(base,d,skin,values)
        fine['fold_offset']=fine['fold_offset']@R*(.001*scale)
        out.update(fine)
    n=sum((out[k+'_faces'].shape[1]-2)*len(out[k+'_faces']) for k in PIECES if k in out)
    if not far:n+=len(out["fold_tri"])-len(out["fold_replace"])
    if n>(50000 if far else 500000):raise ValueError('LOD budget')
    out['triangles']=np.array(n)
    return {k:np.asarray(x,dtype={'i':np.int32,'f':np.float32}.get(x.dtype.kind,x.dtype)) for k,x in out.items()}

def cli():
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--table',type=Path,default=HOME/'cast.csv')
    ap.add_argument('--actor',default='A')
    ap.add_argument('--body',type=Path)
    ap.add_argument('--frame',type=int,default=0)
    for k in ['age','build','bone','wave']:ap.add_argument('--'+k,type=float)
    ap.add_argument('--skin')
    ap.add_argument('--hair',choices=HAIR)
    ap.add_argument('--beard',choices=BEARD)
    ap.add_argument('--mood',choices=EMOTIONS,default='quiet')
    for k,v in [('yaw',0.),('pitch',0.),('roll',0.),('blink',0.),('squint',0.),('talk',.62),('amount',1.)]:ap.add_argument('--'+k,type=float,default=v)
    ap.add_argument('--target',type=float,nargs=3)
    ap.add_argument('--small',type=float,default=0.)
    ap.add_argument('--lid-follow',type=float)
    ap.add_argument('--classic',action='store_true')
    ap.add_argument('--soft',action='store_true')
    ap.add_argument('--strain',action='store_true')
    ap.add_argument('--viseme',choices=VISEMES,default='open')
    ap.add_argument('--following',choices=VISEMES)
    ap.add_argument('--blend',type=float,default=0.)
    ap.add_argument('--far',action='store_true')
    ap.add_argument('--study',action='store_true')
    ap.add_argument('--maps',type=int,default=0)
    a=ap.parse_args()
    base=Base(a.gnm)
    d=actor(a.actor,a.table,classic=a.classic,**{k:getattr(a,k) for k in ['age','build','bone','skin','wave','hair','beard']})
    body=None
    if a.body:
        with np.load(a.body,allow_pickle=False) as src:
            body=src['body']
            if body.ndim==3:body=body[a.frame]
    obj=make(base,d,body=body,**{k:getattr(a,k) for k in ['mood','amount','blink','squint','talk','yaw','pitch','roll','target','far','study','soft','strain','viseme','following','blend','lid_follow','small']})
    a.out.parent.mkdir(exist_ok=True,parents=True)
    if a.maps:bake(base,d,a.out.parent,a.maps)
    np.savez(a.out,**obj)
    print(a.actor,int(obj['triangles']),len(obj['strands']),a.out)
if __name__=='__main__':cli()
