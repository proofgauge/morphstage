"""Two matched half-frames. Stack top and bottom without rescaling for a 1080p proof."""
import argparse, sys, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy, numpy as np
import portrait as P
from anatomy import ease

def neck_update(meshes,data):
    # The head surface includes part of the shoulders. The preview has a
    # stationary torso. Counter-rotate the lower transition in parent space,
    # pin all seam vertices and carry beard roots by their barycentric weights.
    skin=meshes[0].data
    hair=meshes[-1].data
    def initial(me):
        x=np.empty(len(me.vertices)*3,dtype=np.float32)
        me.vertices.foreach_get('co',x)
        return x.reshape(-1,3).astype(float)
    p=initial(skin);h=initial(hair)
    base=np.array([0.,.074,-.059])
    tri=data['skin_faces'][data['root_faces']]
    w=data['root_bary']
    transition=1.-ease(-.150,-.106,p[:,2])
    transition[data['neck_index']]=1.
    def update(z):
        c=math.cos(z);s=math.sin(z)
        back=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        displacement=((p-base)@(back-np.eye(3)))*transition[:,None]
        q=p+displacement
        shift=np.einsum('nij,ni->nj',displacement[tri],w)
        moved=h.reshape(len(w),-1,3)+shift[:,None,:]
        seam=data['neck_index']
        if np.max(abs((q[seam]-base)@back.T+base-p[seam]))>1e-7:
            raise ValueError('moving shoulder seam')
        for mesh,points in [(skin,q),(hair,moved)]:
            mesh.vertices.foreach_set('co',np.ascontiguousarray(points,dtype='f').ravel())
            mesh.update()
    return update

def gallery(data,folder,level,n,samples=6,check=False):
    P.scene(1920,540,samples)
    g=P.G
    lamps=P.setup(0,'day',.33)
    P.clear(lamps)
    def sun(name,direction,energy,angle,tint):
        data=bpy.data.lights.new(name,'SUN')
        data.energy=energy;data.angle=math.radians(angle);data.color=tint
        lamp=P.link(data);lamp.location=direction;P.point(lamp,[0.,0.,0.])
    sun('Window',(-.77,-1.,.74),4.24,14,(1.,.824,.657))
    sun('Rim',(.56,.91,.84),3.69,11,(.81,.865,1.))
    g.camera.data.type='ORTHO'
    g.camera.data.sensor_fit='HORIZONTAL'
    g.camera.data.ortho_scale=3.84
    g.camera.data.shift_y=0.
    g.camera.location=(0.,-4.,-.185)
    P.point(g.camera,(0.,.072,-.185))
    pivots=[]
    for i,k in enumerate('ABCDEFGH'):
        x=(i-3.5)*.48
        cloth=P.shawl();cloth.location.x=x;cloth.scale.x=.868
        with np.load(data/k/(level+'.npz'),allow_pickle=False) as arc:
            arrays=dict(arc)
            meshes=P.install(arrays,maps=data/k)
            update=neck_update(meshes,arrays)
        pivot=bpy.data.objects.new('Axis'+k,None);g.collection.objects.link(pivot)
        pivot.location=(x,.074,-.059)
        for o in meshes:
            o.parent=pivot
            o.location=(0.,-.074,.059)
        pivots.append((pivot,update))
    # The static upper row and frame 0 below have identical poses.
    # This is a rigid turn with a fixed gaze relative to each skull.
    g.cycles.use_animated_seed=False
    g.cycles.seed=9
    folder.mkdir(exist_ok=True,parents=True)
    # Only the central band is used under the two captions in the film.
    if n>1 or check:
        g.render.use_border=True
        g.render.border_min_y=.25;g.render.border_max_y=.90
        g.render.use_crop_to_border=False
    for t in ([0,22,48] if check else range(n)):
        x=ease(4,22,t)-2.*ease(22,48,t)+ease(48,67,t)
        for i,(obj,update) in enumerate(pivots):
            angle=math.radians(24*x*(-1 if i%2 else 1))
            obj.rotation_euler.z=angle
            update(angle)
        P.shot(folder/(level+'%03d.png'%t))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('data',type=Path);a.add_argument('out',type=Path)
    a.add_argument('level',choices=['near','far'])
    a.add_argument('--frames',choices=[1,72],type=int,default=1)
    a.add_argument('--samples',type=int,default=6)
    a.add_argument('--check-turn',action='store_true')
    opt=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    gallery(opt.data,opt.out,opt.level,opt.frames,opt.samples,opt.check_turn)
