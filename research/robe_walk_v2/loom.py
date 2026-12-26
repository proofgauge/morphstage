"""Study 02. Two unshaped panels, shared stitches, one cloth solver. Metres, Y up."""
from pathlib import Path
import sys
import math
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from walk import Walker, apply_morphs, PERIOD, FPS, SIDES, soft, unit, align, FRONT

HALF, BELT, HEM, PIT, SLIT = 16, 22, 47, 13, 5
SETTLE, FASTEN = 12, 30


def frame_axes(d,edge):
    a=unit(d)
    b=unit(edge-a*(a@edge))
    return np.stack([a,b,np.cross(a,b)],axis=1)


class Porter(Walker):
    def __init__(self):
        super().__init__()
        lean=apply_morphs(self.a,{"weight":.025,"muscle":.26,"belly":0.})
        # Do not restyle the head, fingers, or feet.
        keep = np.isin(self.labels,[5,6,7,58,59,62,63])
        for _,_,arm in SIDES:
            keep |= (self.labels>=arm+3)&(self.labels<arm+24)
        self.rest[~keep]=lean[~keep]
        weights,index=self.a['skin_weight'],self.a['skin_index']
        for _,_,arm in SIDES:
            h=arm+3
            junction=np.logical_and.reduce([((index==j)&(weights>.12)).any(1) for j in (h-1,h)])
            # In this export the wrist ring sits medial to its bind joint.
            # Register the hand as one rigid piece, easing through the distal
            # forearm. No finger controls or individual finger edits.
            wrist=self.rest[junction].mean(axis=0).astype(float)
            local=(self.labels>=h-1)&(self.labels<arm+24)
            u=soft(wrist[1]+.056,wrist[1]-.010,self.rest[:,1])
            u[self.labels>=h+1]=1.
            self.rest[local]+=u[local,None]*(self.b[h]-wrist)

    def sample(self,frame,blend=1.):
        p,r=super().sample(frame,blend)
        s=math.tau*frame/PERIOD
        b=self.b
        for side,leg,arm in SIDES:
            swing=side*.32*math.cos(s-.18)*blend
            upper=unit(np.array([side*(.46-.074*blend),-math.cos(swing),math.sin(swing)-.09]))
            lower=unit(np.array([side*(.080+.215*(1-blend)+.084*math.exp(-((swing+.04)/.2)**2)),
                                 -math.cos(swing+.21),math.sin(swing+.21)]))
            e,h=arm+2,arm+3
            bone=b[e]-b[e-1]
            r[e-1]=align(bone,upper)
            p[e]=p[e-1]+upper*np.linalg.norm(bone)
            wrist=b[h]
            r[e]=align(wrist-b[e],lower)
            # MCP spread runs from little finger to index, approximately forward.
            # Keep the long axis of the palm aligned with the forearm.
            hand=frame_axes(b[h+9]-b[h],b[h+5]-b[h+17])
            dest=frame_axes(lower,FRONT)
            r[h]=dest@hand.T
            p[h]=p[e]+r[e]@(wrist-b[e])+r[h]@(b[h]-wrist)
            for i in range(h+1,arm+24):
                parent=self.parents[i]
                r[i]=r[h]
                p[i]=p[parent]+r[parent]@(b[i]-b[parent])
        return p,r


def at(w,f,blend=1.):
    p,r=w.sample(f,blend)
    p[:,2]-=p[0,2]
    return p,r


def pattern():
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
                    v=(BELT-row)*(.0248 if row<BELT else .692/(HEM-BELT))
                    rest.append([col*.0236,v,0. if seam else .0001*side])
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


def pin_shape(row,frame):
    # The sash compresses a narrow strip after the cloth has settled.
    t=np.arange(-HALF,3*HALF)*math.pi/(2*HALF)
    u=(row-BELT)/(HEM-BELT)
    gather=soft(SETTLE,FASTEN,frame)
    fold=.005*np.sin(10*t-.75)+.003*np.cos(7*t+.2)
    wave=(.010+.005*(1-u))*(np.cos(7*t+u)+.38*np.cos(4*t-.8+2*u))
    phase=t+.058*math.sin(3*u)
    w=(1-gather)*wave+gather*fold
    x=(.236-.061*gather+w)*np.sin(phase)
    z=.020+(.218-.045*gather+w)*np.cos(phase)
    y=.120-.692*u+.005*np.sin(3*t+.2)*u
    return np.stack([x,y,z],axis=1)


def fitting(sheets,rest):
    # Dressing pose only. Rest lengths come from the flat pattern. All rows
    # away from the waist are free once the solver starts.
    xyz=np.zeros_like(rest)
    for row in range(BELT,HEM+1):
        xyz[ring(sheets,row)]=pin_shape(row,0)+[0.,.890,0.]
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
                y=np.full_like(a,1.139)+.032*np.cos(t)
                z=.006+(.171+.023*side+wav)*side*np.cos(t)+.014*np.cos(t)**2
                point=np.stack([x,y,z],axis=1)
                point=point*(1-u)+u*xyz[sheet[BELT]]
            else:
                u=row/PIT
                # The free outer edge encircles the upper arm. Two adjacent
                # panels meet along the shoulder and again below the arm.
                def curve(values):
                    return np.interp(h,[0,SLIT,8,10,12,14,16],values)
                x0=curve([0,.106,.183,.225,.267,.309,.347])
                y0=curve([1.433 if side==1 else 1.461,1.475,1.462,1.435,1.386,1.318,1.246])
                z0=.012-.028*soft(5,16,h)+side*(.106 if side==1 else .095)*np.sqrt(np.maximum(0.,1-(h/SLIT)**2))
                x1=.192*np.abs(np.sin(t))+.013*np.sin(6*t+1)*np.cos(t)*sign
                y1=1.139+.032*np.cos(t)
                z1=.006+(.171+.023*side+.013*np.sin(6*t+1)*np.cos(t))*side*np.cos(t)+.014*np.cos(t)**2
                puff=math.sin(u*math.pi)
                x=sign*((1-u)*x0+u*x1+.036*puff*soft(4,14,h))
                y=(1-u)*y0+u*y1+.018*puff*(1-soft(9,15,h))
                z=(1-u)*z0+u*z1+side*puff*curve([.032,.091,.092,.096,.1,.103,.108])
                point=np.stack([x,y,z],axis=1)
            xyz[sheet[row]]=point
    return xyz


def solve(dest,walker,cycles=1):
    import bpy
    from drape import object_for,key_shapes
    if dest.exists():
        raise FileExistsError(dest)
    lead=FASTEN+PERIOD
    count=lead+cycles*PERIOD+1
    scene=bpy.context.scene
    scene.render.fps=FPS
    scene.gravity=(0,0,-9.81)
    scene.frame_start,scene.frame_end=1,count
    sheets,rest,faces=pattern()
    # Crop only the collision proxy beyond where fabric can reach.
    mask=(walker.rest[:,1]>.100)&(walker.rest[:,1]<1.55)
    skin=walker.a['parts']['skin'].reshape(-1,3)
    skin=skin[mask[skin].all(axis=1)]
    used,index=np.unique(skin.ravel(),return_inverse=True)
    surface,panels=[],[]
    start=fitting(sheets,rest)
    for f in range(count):
        p,r=at(walker,f-lead,soft(FASTEN+1,FASTEN+16,f))
        surface.append(walker.skin(p,r)[used])
        xyz=start.copy()
        for row in [BELT-1,BELT,BELT+1]:
            xyz[ring(sheets,row)]=p[0]+pin_shape(row,f)@r[0].T
        panels.append(xyz)
    body=object_for('GNM',surface[0],index.reshape(-1,3).tolist())
    key_shapes(body,surface)
    body.modifiers.new('Skin','COLLISION')
    body.collision.thickness_outer=.006
    body.collision.thickness_inner=.002
    body.collision.cloth_friction=1.6
    robe=object_for('Two rectangles',panels[0],faces.tolist())
    key_shapes(robe,panels)
    flat=robe.shape_key_add(name='Unfolded lengths',from_mix=False)
    flat.data.foreach_set('co',np.ascontiguousarray(rest[:,[2,0,1]],np.float32).ravel())
    belt=robe.vertex_groups.new(name='Sash')
    for row,amount in [(BELT-1,.7),(BELT,1.),(BELT+1,.85)]:
        belt.add(ring(sheets,row).tolist(),amount,'REPLACE')
    border=robe.vertex_groups.new(name='Turned hem')
    for row in range(HEM-10,HEM+1):
        border.add(ring(sheets,row).tolist(),float(soft(HEM-11,HEM-2,row)),'REPLACE')
    scene.frame_set(1)
    mod=robe.modifiers.new('Wool','CLOTH')
    c=mod.settings
    c.rest_shape_key=flat
    c.quality=8
    c.mass=.24
    c.tension_stiffness=36
    c.compression_stiffness=32
    c.shear_stiffness=19
    c.bending_stiffness=1.
    c.vertex_group_bending=border.name
    c.bending_stiffness_max=2.15
    c.air_damping=2.
    c.bending_damping=1.1
    c.tension_damping=c.compression_damping=6.
    c.vertex_group_mass=belt.name
    c.pin_stiffness=1.
    hit=mod.collision_settings
    hit.use_collision=hit.use_self_collision=True
    hit.collision_quality=5
    hit.distance_min=.007
    hit.self_distance_min=.008
    hit.self_friction=4.
    mod.point_cache.frame_start=1
    mod.point_cache.frame_end=count
    result=[]
    for f in range(count):
        scene.frame_set(f+1)
        data=robe.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        xyz=np.empty(len(data.vertices)*3,np.float32)
        data.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)[:,[1,2,0]].copy()
        if not np.isfinite(xyz).all() or np.abs(xyz).max()>2.:
            raise ValueError(f'Unstable cloth at {f}')
        if f>=lead:
            result.append(xyz)
        if f%10==0 or f==count-1:
            print('Step',f,'of',count,'neck sleeve hem',
                  np.round([xyz[e,1].mean() for e in edges(sheets)],3),flush=True)
    with dest.open('xb') as stream:
        np.savez_compressed(stream,cloth=np.array(result),fps=FPS)


if __name__=='__main__':
    solve(Path(sys.argv[sys.argv.index('--')+1]),Porter())
