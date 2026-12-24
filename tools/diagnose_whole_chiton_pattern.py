"""Whole chiton: flat sewing topology and dimensional screening; not a drape solver.
Run at repository root with an authorized GNM *local* pack. Emits only aggregate scalars.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.cwd() / "blender"))
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.wardrobe import resolve_wardrobe, _hem_y

def hull_perimeter(pts):
    pts = sorted(set(map(tuple, np.asarray(pts, dtype=float))))
    if len(pts) < 3:
        raise ValueError("incomplete section")
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2:
                a,b=out[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0:
                    break
                out.pop()
            out.append(p)
        return out
    hull=np.array(half(pts)[:-1]+half(pts[::-1])[:-1])
    return float(np.linalg.norm(hull-np.roll(hull,1,axis=0),axis=1).sum())

def transverse(points,faces,normal,origin,ex,ey):
    # Exact linear interpolation on sampled triangle cuts; hull conservative for that cut.
    tris=points[faces]; d=((tris-origin)*normal).sum(axis=2)
    hit=(d.min(1)<0) & (d.max(1)>0)
    p,d=tris[hit],d[hit]; cross=[]
    for i,j in ((0,1),(1,2),(2,0)):
        ok=(d[:,i]>=0)!=(d[:,j]>=0)
        t=d[ok,i]/(d[ok,i]-d[ok,j])
        cross.append(p[ok,i]+t[:,None]*(p[ok,j]-p[ok,i]))
    q=np.concatenate(cross)
    return hull_perimeter(np.column_stack((q@ex,q@ey)))

def skin_dimensions():
    a=load_gnm_asset()
    assert a['manifest']['sourceWeightsSha256']=='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
    assert (a['manifest']['vertexCount'],a['manifest']['triangleCount'],a['manifest']['jointCount'])==(37105,74000,64)
    c=load_scene(Path('presets/studio_turntable.json'))['character']
    c['outfit']='greek_chiton'; c['wardrobe']={'modesty_mode':'youtube_safe','fabric':'linen'}
    w=resolve_wardrobe(c)
    j=dict(zip(a['manifest']['jointNames'],a['joint_bind'].astype(float)))
    v=a['positions'].astype(float);  # Neutral source skin and neutral bind joints only.
    f=a['parts']['skin'].reshape(-1,3)
    names=np.array(a['manifest']['jointNames'])[a['skin_index'][np.arange(len(v)),np.argmax(a['skin_weight'],axis=1)]]
    sel=np.unique(f); head=v[sel[np.isin(names[sel],['head','left_eye','right_eye'])]]
    head_perim=hull_perimeter(head[:,[0,2]])
    arms=[]
    for side in ['left','right']:
        arm,elbow=j[side+'_arm'],j[side+'_elbow']
        ax=elbow-arm; ax=ax/np.linalg.norm(ax)
        ex=np.cross(ax,[0,0,1]); ex/=np.linalg.norm(ex); ey=np.cross(ax,ex)
        keep=np.isin(names,[side+'_arm',side+'_elbow'])
        armf=f[np.all(keep[f],axis=1)]
        arms.append(max(transverse(v,armf,ax,arm+(elbow-arm)*t,ex,ey) for t in np.linspace(.3,.85,8)))
    trunk=np.isin(names,['hips','spine_1','spine_2','spine_3','neck','left_leg','right_leg','left_shoulder','right_shoulder'])
    trunkf=f[np.all(trunk[f],axis=1)]
    samples=[transverse(v,trunkf,np.array([0,1,0]),np.array([0,y,0]),np.array([1,0,0]),np.array([0,0,1]))
             for y in np.linspace(j['hips'][1]-.08,j['spine_3'][1]+.065,27)]
    shoulder=np.linalg.norm(j['left_arm']-j['right_arm'])
    width=shoulder+sum(np.linalg.norm(j[s+'_elbow']-j[s+'_arm']) for s in ['left','right'])
    hy=_hem_y(w['hem_length'],j['hips'][1])
    height=j['neck'][1]-hy+.085 # ours: initial blouse allowance, not a fitted vertical distance
    return dict(panel_width_m=width,panel_height_m=height,hem_target_y_m=hy,head_silhouette_m=head_perim,
                sampled_upper_arm_m=arms,sampled_trunk_max_m=max(samples),shoulder_joint_span_m=shoulder,
                neck_opening_m=head_perim+2*math.pi*.008+.04,shoulder_join_m=.025)

def topology(d):
    W,H,N,b=[d[k] for k in ('panel_width_m','panel_height_m','neck_opening_m','shoulder_join_m')]
    ny=max(2,round(H/.035)); faces=[]; rest=[]; sides=[]; uppers=[]
    # Each panel uses its own physical metre grid. Do not glue panels in 2D or use stitch positions as world pins.
    for side,fraction in enumerate([.55,.45]):
        neck=fraction*N; arm=(W-neck-2*b)/2
        lengths=[arm,b,neck,b,arm]
        counts=[max(1,round(z/.035)) for z in lengths]
        assert min(lengths)>0
        xb=np.cumsum([0]+lengths); xb[-1]=W
        x=np.concatenate([np.linspace(xb[k],xb[k+1],n,endpoint=False) for k,n in enumerate(counts)]+[[W]])
        y=np.linspace(0,H,ny+1); xx,yy=np.meshgrid(x,y)
        offset=len(rest); grid=np.arange(offset,offset+xx.size).reshape(xx.shape)
        rest.extend(zip(xx.ravel(),yy.ravel())); per=[]
        for i in range(ny):
            for k in range(len(x)-1):
                a,b0,c,e=grid[i,k],grid[i,k+1],grid[i+1,k+1],grid[i+1,k]
                tris=[(a,b0,e),(b0,c,e)] if (i+k)%2 else [(a,b0,c),(a,c,e)]
                per.extend([t[::-1] if side else t for t in tris])
        faces+=per; sides.append([grid[:,0],grid[:,-1]])
        k=np.cumsum([0]+counts)
        uppers.append([grid[-1,k[1]:k[2]+1],grid[-1,k[3]:k[4]+1]])
    pairs=[]
    for g0,g1 in zip(sides[0]+uppers[0],sides[1]+uppers[1]):
        assert len(g0)==len(g1); pairs+=list(zip(g0,g1))
    F=np.array(faces); uv=np.array(rest); uf=list(range(len(rest)))
    def root(i):
        while uf[i]!=i:
            uf[i]=uf[uf[i]]; i=uf[i]
        return i
    for x,y in pairs:
        uf[root(y)]=root(x)
    physical=np.array([root(i) for i in range(len(rest))]); Fp=physical[F]
    ED=Counter(); orient=Counter(); adj=defaultdict(set)
    for a,b0,c in Fp:
        for x,y in [(a,b0),(b0,c),(c,a)]:
            assert x!=y
            k=tuple(sorted((x,y)));ED[k]+=1;orient[k]+=1 if x<y else -1
            adj[x].add(y);adj[y].add(x)
    assert set(ED.values())=={1,2} and all(orient[e]==0 for e,n in ED.items() if n==2)
    def groups(g):
        seen=set(); out=[]
        for i in g:
            if i in seen: continue
            todo=[i]; group=set([i]);seen.add(i)
            while todo:
                u=todo.pop()
                for n in g[u]-seen:
                    todo.append(n);seen.add(n);group.add(n)
            out.append(group)
        return out
    assert len(groups(adj))==1
    boundary=defaultdict(set)
    for (x,y),n in ED.items():
        if n==1:boundary[x].add(y);boundary[y].add(x)
    assert all(len(ns)==2 for ns in boundary.values())
    loops=groups(boundary); chi=len(set(physical))-len(ED)+len(F)
    assert len(loops)==4 and chi==-2
    # Independently sum material-space boundary lengths, then compare to four intended openings.
    keylen=defaultdict(list)
    for i,j in [(0,1),(1,2),(2,0)]:
        for a,b0,l in zip(Fp[:,i],Fp[:,j],np.linalg.norm(uv[F[:,i]]-uv[F[:,j]],axis=1)):
            keylen[tuple(sorted((a,b0)))].append(l)
    looplength=sorted(sum(keylen[tuple(sorted((x,y)))][0] for x in loop for y in boundary[x] if x<y) for loop in loops)
    arm_loop=W-.5*N-2*b
    np.testing.assert_allclose(looplength,sorted([N,arm_loop,arm_loop,2*W]),rtol=1e-12,atol=1e-12)
    assert max(max(ll)-min(ll) for ll in keylen.values())<1e-10
    v1=uv[F[:,1]]-uv[F[:,0]];v2=uv[F[:,2]]-uv[F[:,0]]
    area=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])/2
    np.testing.assert_allclose(area.sum(),2*W*H)
    masses=np.bincount(Fp.ravel(),np.repeat(area*.1211/3,3))
    masses=masses[masses>0]
    return dict(nodes_unsewn=len(uv),nodes_sewn=len(masses),material_faces=len(F),chi=chi,loop_count=len(loops),
                measured_loop_lengths_m=looplength,arm_opening_m=arm_loop,area_m2=area.sum(),sample_C_mass_kg=masses.sum(),
                sample_C_weight_N=masses.sum()*9.81,side_stitch_rows=ny+1,shoulder_world_pins=0,
                projected_head_margin_m=N-d['head_silhouette_m'],sampled_arm_margin_m=arm_loop-max(d['sampled_upper_arm_m']),
                sampled_trunk_margin_m=2*W-d['sampled_trunk_max_m'],
                uniform_vs_tributary_mass_range=[float(masses.mean()/masses.max()),float(masses.mean()/masses.min())])
if __name__=='__main__':
    d=skin_dimensions()
    r=topology(d)
    r['dimension_screen_pass']=all(r[k]>0 for k in ('projected_head_margin_m','sampled_arm_margin_m','sampled_trunk_margin_m'))
    print(json.dumps({'dimensions':d,'topology':r,'drape_run':False,'contact_pass':None},allow_nan=False,indent=2))
