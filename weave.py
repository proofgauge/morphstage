"""Two joined wool panels. Pattern, dressing lead-in and CPU cloth solver."""
from pathlib import Path
import sys
import math
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
from actors import soft, FPS, Porter, base_pose

HALF,BELT,HEM,PIT,SLIT=18,22,50,15,5
SETTLE,FASTEN=12,30


class Dimensions:
    def __init__(self,width,drop,waist,scale,opening=.718,weight=.32):
        vals=(width,drop,waist,scale,opening,weight)
        if any(not np.isfinite(v) or v<=0 for v in vals):
            raise ValueError('Positive dimensions required, in metres')
        self.scale=scale
        self.width=width/scale
        self.drop=drop/scale
        self.rise=.546
        self.radius=waist/(math.tau*scale)
        self.skirt=1.+.62*(self.width-.904)
        self.flare=opening/(.718*scale)
        self.extra=.5*(self.width-.904)
        self.mass=weight


def object_for(name, xyz, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz[:,[2,0,1]].tolist(),[],faces)
    mesh.update()
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def key_shapes(obj, samples):
    obj.shape_key_add(name='Rest')
    keys = obj.data.shape_keys
    keys.use_relative = False
    for f, verts in enumerate(samples):
        if f == 0:
            key = keys.key_blocks[0]
        else:
            key = obj.shape_key_add(name=f'Frame{f:03}',from_mix=False)
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', np.ascontiguousarray(verts[:,[2,0,1]],np.float32).ravel())
    # A pair of keys suffices for a constant rate with linear interpolation.
    keys.eval_time = 0
    keys.keyframe_insert(data_path='eval_time',frame=1)
    keys.eval_time = keys.key_blocks[-1].frame
    keys.keyframe_insert(data_path='eval_time',frame=len(samples))
    for c in keys.animation_data.action.fcurves:
        for k in c.keyframe_points:
            k.interpolation='LINEAR'


def pattern(dim):
    # No sleeve pieces, darts or caps. A single unsewn span at the fold is the neck.
    nodes={}
    sheets=[]
    faces=[]
    rest=[]
    for side in (1,-1):
        sheet=[]
        for row in range(HEM+1):
            strip=[]
            for col in range(-HALF,HALF+1):
                seam=(row==0 and abs(col)>=SLIT) or (row>=PIT and abs(col)==HALF)
                key=(row,col,0 if seam else side)
                if key not in nodes:
                    nodes[key]=len(nodes)
                    v=(BELT-row)*(dim.rise/BELT if row<BELT else dim.drop/(HEM-BELT))
                    rest.append([col*dim.width/(2*HALF),v,0. if seam else .0001*side])
                strip.append(nodes[key])
            sheet.append(strip)
        sheet=np.array(sheet)
        sheets.append(sheet)
        for i in range(HEM):
            for j in range(2*HALF):
                q=[sheet[i,j],sheet[i+1,j],sheet[i+1,j+1],sheet[i,j+1]]
                faces.append(q if side==1 else q[::-1])
    return np.array(sheets),np.array(rest),np.array(faces,dtype=int)


def ring(sheets,row):
    a,b=sheets[:,row]
    return np.r_[a[:-1],b[:0:-1]]


def edges(sheets):
    a,b=sheets
    mid=slice(HALF-SLIT,HALF+SLIT)
    yield np.r_[a[0,mid],b[0,::-1][mid]]
    for j in (0,-1):
        yield np.r_[a[:PIT,j],b[PIT:0:-1,j]]
    yield ring(sheets,HEM)


def pin_shape(row,frame,dim):
    # The sash compresses a narrow strip after the cloth has settled.
    t=np.arange(-HALF,3*HALF)*math.pi/(2*HALF)
    u=(row-BELT)/(HEM-BELT)
    gather=soft(SETTLE,FASTEN,frame)
    fold=.005*np.sin(10*t-.75)+.003*np.cos(7*t+.2)
    wave=(.010+.005*(1-u))*(np.cos(7*t+u)+.38*np.cos(4*t-.8+2*u))
    phase=t+.058*math.sin(3*u)
    w=(1-gather)*wave+gather*fold
    x=(.236*dim.skirt*(1-gather)+dim.radius*gather+w)*np.sin(phase)
    z=.020+(.218*dim.skirt*(1-gather)+(dim.radius-.002)*gather+w)*np.cos(phase)
    y=.120-dim.drop*u+.005*np.sin(3*t+.2)*u
    return np.stack([x,y,z],axis=1)


def fitting(sheets,rest,dim):
    # Dressing pose only. Rest lengths come from the flat pattern. All rows
    # away from the waist are free once the solver starts.
    xyz=np.zeros_like(rest)
    for row in range(BELT,HEM+1):
        xyz[ring(sheets,row)]=pin_shape(row,0,dim)+[0.,.890,0.]
    col=np.arange(-HALF,HALF+1)/HALF
    t=col*math.pi*.5
    a=abs(col)
    sign=np.sign(col)
    h=a*HALF
    for side,sheet in zip((1,-1),sheets):
        for row in range(BELT):
            if row>=PIT:
                u=(row-PIT)/(BELT-PIT)
                wav=.013*np.sin(6*t+u)*np.cos(t)
                x=(.192+wav)*np.sin(t)
                y=np.full_like(a,1.083)+.065*np.cos(t)
                z=.006+(.171+.023*side+wav)*side*np.cos(t)+.014*np.cos(t)**2
                point=np.stack([x,y,z],axis=1)
                point=point*(1-u)+u*xyz[sheet[BELT]]
            else:
                u=row/PIT
                # The free outer edge encircles the upper arm. Two adjacent
                # panels meet along the shoulder and again below the arm.
                def curve(values):
                    return np.interp(h,[0,SLIT,8,10,13,16,18],values)
                x0=curve([0,.106,.183,.225,.275,.339,.367])+dim.extra*.35*soft(9,18,h)
                y0=curve([1.433 if side==1 else 1.461,1.475,1.462,1.435,1.353,1.194,1.105])-dim.extra*soft(9,18,h)
                z0=.012-.028*soft(5,16,h)+side*(.106 if side==1 else .095)*np.sqrt(np.maximum(0.,1-(h/SLIT)**2))
                x1=.192*np.abs(np.sin(t))+.013*np.sin(6*t+1)*np.cos(t)*sign
                y1=1.083+.065*np.cos(t)
                z1=.006+(.171+.023*side+.013*np.sin(6*t+1)*np.cos(t))*side*np.cos(t)+.014*np.cos(t)**2
                puff=math.sin(u*math.pi)
                x=sign*((1-u)*x0+u*x1+.049*puff*soft(4,16,h))
                y=(1-u)*y0+u*y1+.018*puff*(1-soft(9,15,h))-.036*puff**2*soft(11,18,h)
                z=(1-u)*z0+u*z1+side*puff*curve([.032,.091,.092,.101,.115,.126,.132])*dim.flare
                point=np.stack([x,y,z],axis=1)
            xyz[sheet[row]]=point
    return xyz



def fitted_frames(neutral,body,labels):
    # Estimate a local pelvis frame from corresponding skin points.
    # The rigid-frame fit permits world or treadmill input.
    sel=(labels==0)&(neutral[:,1]>.87)
    shell=neutral[sel].astype(float)
    c=shell.mean(axis=0)
    rot=[]
    center=[]
    for v in body:
        points=v[sel].astype(float)
        centroid=points.mean(axis=0)
        u,_,vt=np.linalg.svd((points-centroid).T@(shell-c))
        u[:,-1]*=np.linalg.det(u@vt)
        r=u@vt
        center.append(centroid+r@(np.array([0.,.890,0.])-c))
        rot.append(r)
    return np.array(center),np.array(rot)


def plan(body,dim,w,loop):
    # Work in scale-normalised metres. Remove global heading and translation
    # once. Avoid a long root translation at a repeating walk's seam.
    b=base_pose(w).astype(float)
    xyz=body.astype(float)/dim.scale
    p,r=fitted_frames(b,xyz,w.labels)
    heading=r[0,:,2].copy()
    yaw=math.atan2(heading[0],heading[2])
    turn=actors.ry(yaw)
    base=np.array([p[0,0],0.,p[0,2]])
    delta=(p-base)@turn
    travel=np.zeros_like(p)
    if len(body)>1 and loop:
        dist=(delta[-1]-delta[0])*len(body)/(len(body)-1)
        dist[1]=0.
        if np.linalg.norm(dist)>.29:
            travel=np.arange(len(body))[:,None]*dist/len(body)
    origin=base+travel@turn.T
    xp=(xyz-origin[:,None])@turn
    pp=(p-origin)@turn
    rr=turn.T@r
    transition=26
    frames=[]
    # Stand while gravity settles the garment. Close the belt. Ease
    # into the actual first pose before exposing any animation frames.
    for f in range(FASTEN+transition+1):
        a=float(soft(FASTEN,FASTEN+transition,f))
        frames.append(((1-a)*b+a*xp[0],(1-a)*np.array([0.,.89,0.])+a*pp[0],(1-a)*np.eye(3)+a*rr[0]))
    frames.extend([frames[-1]]*8)
    begin=len(frames)
    for _ in range(3 if loop else 1):
        frames.extend(zip(xp,pp,rr))
    return frames,begin,p,r,origin,turn


def collider(name,points,faces,distance=.006,friction=1.7):
    ob=object_for(name,points[0],faces.tolist())
    key_shapes(ob,points)
    ob.modifiers.new('Surface','COLLISION')
    ob.collision.thickness_outer=distance
    ob.collision.thickness_inner=.002
    ob.collision.cloth_friction=friction
    return ob


def simulate(name,blank,faces,group_rows,count,mass,bend,hem_rows=None,clips=None,quality=8):
    scene=bpy.context.scene
    scene.render.fps=FPS
    scene.gravity=(0,0,-9.81)
    scene.frame_start,scene.frame_end=1,count
    robe=object_for(name,blank[0],faces.tolist())
    key_shapes(robe,blank)
    if clips is not None:
        flat=robe.shape_key_add(name='Pattern',from_mix=False)
        flat.data.foreach_set('co',np.ascontiguousarray(clips[:,[2,0,1]],np.float32).ravel())
    group=robe.vertex_groups.new(name='Support')
    for nodes,amount in group_rows:
        group.add(np.asarray(nodes).reshape(-1).tolist(),amount,'REPLACE')
    if hem_rows is not None:
        border=robe.vertex_groups.new(name='Turned edge')
        for row,amount in hem_rows:
            border.add(row.tolist(),amount,'REPLACE')
    scene.frame_set(1)
    mod=robe.modifiers.new('Woven wool','CLOTH')
    c=mod.settings
    if clips is not None:
        c.rest_shape_key=flat
    c.quality=quality
    c.mass=mass
    c.tension_stiffness=42
    c.compression_stiffness=34
    c.shear_stiffness=19
    c.bending_stiffness=bend
    if hem_rows is not None:
        c.vertex_group_bending=border.name
        c.bending_stiffness_max=5.6
    c.air_damping=2.1
    c.bending_damping=1.1
    c.tension_damping=c.compression_damping=6.
    c.vertex_group_mass=group.name
    c.pin_stiffness=1.
    hit=mod.collision_settings
    hit.use_collision=hit.use_self_collision=True
    hit.collision_quality=5
    hit.distance_min=.006
    hit.self_distance_min=.007
    hit.self_friction=5.
    if name=='Ties':
        hit.distance_min=.003
        hit.self_distance_min=.002
        hit.self_friction=2.
        c.air_damping=3.
    mod.point_cache.frame_start=1
    mod.point_cache.frame_end=count
    result=[]
    for f in range(count):
        scene.frame_set(f+1)
        data=robe.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        xyz=np.empty(len(data.vertices)*3,np.float32)
        data.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)[:,[1,2,0]].copy()
        if not np.isfinite(xyz).all() or np.max(np.abs(xyz-blank[f]))>4.:
            raise ValueError(f'{name} unstable at solver frame {f}')
        result.append(xyz)
        if f%30==0:
            print(name,f,count,flush=True)
    bpy.context.collection.objects.unlink(robe)
    return np.array(result)


def cloth_pass(body,w,dim,loop):
    s,rest,faces=pattern(dim)
    frames,begin,p,r,origin,turn=plan(body,dim,w,loop)
    mask=(w.rest[:,1]>.025)&(w.rest[:,1]<1.55)
    skin=w.a['parts']['skin'].reshape(-1,3)
    skin=skin[mask[skin].all(axis=1)]
    used,index=np.unique(skin.ravel(),return_inverse=True)
    surface=[x[0][used] for x in frames]
    start=fitting(s,rest,dim)
    data=[]
    for f,(_,center,rot) in enumerate(frames):
        v=start.copy()
        for row in (BELT-1,BELT,BELT+1):
            v[ring(s,row)]=center+pin_shape(row,f,dim)@rot.T
        data.append(v)
    ob=collider('Skin',surface,index.reshape(-1,3))
    pins=[(ring(s,row),k) for row,k in ((BELT-1,.70),(BELT,1.),(BELT+1,.85))]
    border=[(ring(s,j),float(soft(HEM-16,HEM-6,j))) for j in range(HEM-15,HEM+1)]
    cloth=simulate('Tunic',data,faces,pins,len(data),dim.mass,.74,border,rest)
    bpy.context.collection.objects.unlink(ob)
    return cloth[begin:],p,r,origin,turn


def cycle(data,loop):
    if not loop:
        if len(data)<3:
            return data.astype(float)
        a=np.pad(data.astype(float),((1,1),(0,0),(0,0)),mode='edge')
        return .56*a[1:-1]+.22*(a[2:]+a[:-2])
    n=len(data)//3
    indices=np.arange(n)
    window=n*.39
    ahead=.5*(1-np.sin(np.minimum(indices/window,1.)*np.pi/2))
    behind=.5*(1-np.sin(np.minimum((n-indices)/window,1.)*np.pi/2))
    blend=data[n:2*n]*(1-ahead-behind)[:,None,None]
    blend+=data[2*n:3*n]*ahead[:,None,None]+data[:n]*behind[:,None,None]
    return .56*blend+.22*(np.roll(blend,1,axis=0)+np.roll(blend,-1,axis=0))
