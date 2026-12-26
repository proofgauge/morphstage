"""Fit sleeves after large elbow motion. Keep the original garment interface."""
import sys
from pathlib import Path
import argparse
import time
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from robe import read_body,check_motion,collect,save,validate
from weave import actors,pattern,soft,Dimensions,Porter,cloth_pass
from garb import surface


def bones(w,pose):
    # Recover each arm segment from the corresponding GNM skin. Work
    # from surface samples so imported sequences do not need a rig.
    def locate(i):
        valid=(w.labels==i)&(w.a['skin_weight'].max(1)>.89)
        a=w.rest[valid].astype(float)
        b=pose[valid].astype(float)
        u,_,vt=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)))
        u[:,-1]*=np.linalg.det(u@vt)
        return (w.b[i:i+2]-a.mean(0))@(u@vt)+b.mean(0)
    return [(locate(i),locate(i+1)) for i in (9,33)]


def sleeves(w,b,seq,mesh,force):
    # Keep both cut edges of a lifted sleeve around the upper arm.
    # The armpit stays continuous with the side seam. Retain the folds
    # of the simulated panel below the amount needed for articulation.
    for f,(body,v) in enumerate(zip(b,seq)):
        arms=bones(w,body)
        for sign,((shoulder,elbow),(elbow2,wrist)) in zip((-1,1),arms):
            axis=actors.unit(.5*(elbow+elbow2)-shoulder)
            lift=max(soft(-.57,-.08,axis[1]),soft(.38,.79,np.hypot(axis[0]*.60,axis[2])))
            reach=soft(.20,.64,axis[2])
            weight=max(lift,reach)
            if weight<.01:
                continue
            rot=actors.align(np.array([0.,-1.,0.]),axis)
            across=rot@np.array([sign,0.,0.])
            fore=rot@np.array([0.,0.,1.])
            reach_length=.222-.044*soft(-.30,.40,axis[1])
            for side,s in zip((1,-1),mesh):
                for j in range(12):
                    i=np.arange(16)
                    a=np.pi*i/15
                    if side==-1 and j==0:
                        i=i[1:-1]
                        a=a[1:-1]
                    elif side==-1:
                        i=i[1:]
                        a=a[1:]
                    ids=s[i,j if sign<0 else -1-j]
                    hang=soft(11,2,j)
                    radius=(.111+.016*np.sin(a)**2+.006*np.cos(5*a-.23*j))[:,None]
                    along=reach_length-.025*j+.018*np.sin(a)**2
                    x=shoulder+along[:,None]*axis+radius*(np.cos(a[:,None])*across+side*np.sin(a[:,None])*fore)
                    x[:,1]-=.013*np.sin(a)**2
                    blend=weight*hang
                    v[ids]=(1.-blend)*v[ids]+blend*x
            # Distribute pull at the underarm across six rows instead
            # of stretching the faces joining cuff and side seam.
            for sheet,side in zip(mesh,(1,-1)):
                for j in range(0 if side==1 else 1,8):
                    idx=sheet[15:22,j if sign<0 else -j-1]
                    for t in range(1,6):
                        u=t/6.
                        v[idx[t]]+=weight*soft(8,2,j)*((1-u)*v[idx[0]]+u*v[idx[-1]]-v[idx[t]])


def under_wrap(parts,mesh,scale):
    # Lift the loose sleeve away from the wrap at the back. Gather
    # the body of the tunic inside the sash, retaining a short blouson.
    for v,belt in zip(parts['cloth'][0],parts['belt'][0]):
        c=belt[:2508].mean(0)
        for sheet in mesh:
            j=sheet[9:16]
            y=v[j,1]-c[1]
            a=soft(.107,.048,y/scale)
            v[j,1]+=np.maximum(0.,.086*scale-y)*a
        j=mesh[:,18:27].reshape(-1)
        pos=v[j]-c
        r=np.hypot(pos[:,0],pos[:,2])
        target=np.percentile(np.hypot(belt[:2508,0]-c[0],belt[:2508,2]-c[2]),1)-.008*scale
        d=soft(.093,.054,abs(pos[:,1])/scale)*np.maximum(0.,1.-target/np.maximum(r,.001))
        for k in (0,2):
            v[j,k]-=d*pos[:,k]


def solve_contacts(body,w,parts):
    for f,b in enumerate(body):
        skin=surface(b,w.faces)
        for name,(seq,q,uv) in parts.items():
            v=seq[f]
            for it in range(20):
                hits=skin.overlap(surface(v,q))
                if not hits:
                    break
                left,right=np.asarray(hits).T
                if it==19:
                    print(name,f,len(hits),'joint',np.unique(w.labels[w.faces[left]]),'face',right.min(),right.max(),flush=True)
                ids=np.unique(q[right])
                for j in ids:
                    point=Vector(v[j])
                    near,n,_,_=skin.find_nearest(point)
                    d=n.dot(point-near)
                    if d<.010+.0007*it:
                        v[j]+=np.array(n)*min(.023,.010+.0007*it-d)


def low_pose(parts,action,scale):
    # Ground and seat in the starting reference frame. Carry the loose
    # rear panel forward to the rounded front of the low platform, then
    # let it gather between the seat and the back of the thighs.
    belt=parts['belt'][0]
    tails=parts['tails'][0]
    for i,v in enumerate(parts['cloth'][0]):
        sink=(belt[0,:,1].mean()-belt[i,:,1].mean())/scale
        x,y,z=v.T/scale
        if action=='sit':
            lift=soft(.18,.402,sink)
            for a in (belt[i],tails[i]):
                a+=scale*lift*np.array([0.,.077,.006])
            # The leading edge of the platform is at -0.30 m. Guide
            # the lower skirt over its lip before gravity pulls it down.
            h=soft(.36,.295,y)*soft(-.160,-.298,z)
            z+=h*np.maximum(0.,-.270-z)
            y+=soft(-.236,-.291,z)*np.maximum(0.,.314-y)*soft(.214,.306,y)
        else:
            # Deflect the two tails as the hands travel inward. Keep
            # their sewn roots fixed and let the free ends swing back.
            sweep=soft(.025,.077,sink)*soft(.202,.119,sink)
            along=np.repeat(np.linspace(0,1,17),7)
            tails[i,:,0]+=.096*sweep*np.tile(soft(0.,.76,along),2)*scale
            # Allow room ahead of the kneecaps for the pooled hem.
            z+=soft(.117,-.030,y)*np.maximum(0.,.051-z)*soft(-.35,-.07,z)
        floor=.005+.009*(.5+.5*np.sin(51*x+22*z))**2
        z+=np.maximum(0.,floor-y)*(.77 if action=='pray' else .39)
        y=np.maximum(y,floor)
        v[:]=np.stack([x,y,z],axis=1)*scale


def repair(body,w,parts,action,dim):
    mesh,_,_=pattern(dim)
    seq=parts['cloth'][0]
    if action in ('reach','pray','lift'):
        sleeves(w,body,seq,mesh,action)
    if action in ('wrap','reach'):
        under_wrap(parts,mesh,dim.scale)
    if action in ('sit','pray'):
        low_pose(parts,action,dim.scale)
    if action in ('lift','sit','pray'):
        # Damp rapid loading of the cuff and the instant of contact
        # with the low seat. Enforce body clearance after damping.
        for _ in range(2):
            seq[1:-1]=.60*seq[1:-1]+.20*(seq[2:]+seq[:-2])
    solve_contacts(body,w,parts)
    if action in ('lift','sit','pray'):
        for _ in range(3):
            for seq,_,_ in parts.values():
                seq[1:-1]=.55*seq[1:-1]+.225*(seq[2:]+seq[:-2])
        solve_contacts(body,w,parts)
    return parts


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('body',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    parser.add_argument('--loop',action='store_true',help='repeat a complete in-place cycle without duplicate end frame')
    for k,default,help_text in [('width',.904,'flat width of a panel'),('drop',.764,'length below belt'),
                               ('waist',1.100,'circumference inside sash'),('scale',1.,'body scale from 1.70 m'),
                               ('opening',.718,'nominal arm opening circumference'),('weight',.32,'cloth mass setting')]:
        parser.add_argument('--'+k,type=float,default=default,help=help_text)
    parser.add_argument('--action',choices=['wrap','reach','lift','pray','sit'],default='wrap')
    parser.add_argument('--input',type=Path,help='refit an existing robe.py result')
    args=parser.parse_args(argv)
    if args.output.exists():
        raise FileExistsError(args.output)
    started=time.perf_counter()
    actors.GNM_DIR=args.gnm
    body=read_body(args.body)
    w=Porter()
    dim=Dimensions(args.width,args.drop,args.waist,args.scale,args.opening,args.weight)
    check_motion('Body',body,args.loop,dim.scale)
    if args.input:
        g=np.load(args.input,allow_pickle=False)
        parts={k:tuple(g[k+'_'+suffix] for suffix in ('vertices','faces','uv')) for k in ('cloth','belt','tails')}
    else:
        result=cloth_pass(body,w,dim,args.loop)
        parts=collect(body,w,dim,args.loop,result)
    repair(body,w,parts,args.action,dim)
    counts=validate(body,w,parts,args.loop,dim.scale)
    save(args.output,parts,counts,args.loop,time.perf_counter()-started)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
