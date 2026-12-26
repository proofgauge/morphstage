"""CPU-only look development, contact sheets and 24 Hz film clips."""
from pathlib import Path
import sys,math,argparse,subprocess
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
from actors import ry
from facing import Facing,skin

def fabric(key,col,wool=True):
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    node,link=mat.node_tree.nodes,mat.node_tree.links.new
    bs=node.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1.)
    bs.inputs['Roughness'].default_value=.81 if wool else .65
    bs.inputs['Specular IOR Level'].default_value=.23
    if wool:
        bs.inputs['Sheen Weight'].default_value=.29
        bs.inputs['Sheen Tint'].default_value=(*[min(1.,c*1.5+.14) for c in col],1.)
        uv=node.new('ShaderNodeTexCoord')
        def noise(size,depth):
            n=node.new('ShaderNodeTexNoise')
            n.inputs['Scale'].default_value=size
            n.inputs['Detail'].default_value=depth
            link(uv.outputs['UV'],n.inputs['Vector'])
            return n.outputs['Fac']
        def op(k,x,y):
            n=node.new('ShaderNodeMath')
            n.operation=k
            for i,t in enumerate((x,y)):
                if type(t)==float:n.inputs[i].default_value=t
                else:link(t,n.inputs[i])
            return n.outputs[0]
        waves=[]
        for ax,scale in [('X',301.),('Y',237.)]:
            n=node.new('ShaderNodeTexWave')
            n.bands_direction=ax
            n.inputs['Scale'].default_value=scale
            n.inputs['Distortion'].default_value=1.72
            n.inputs['Detail Scale'].default_value=28.
            link(uv.outputs['UV'],n.inputs['Vector'])
            waves.append(n.outputs['Fac'])
        lift=op('ADD',op('MULTIPLY',*waves),noise(482.,2.))
        bump=node.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.32
        bump.inputs['Distance'].default_value=.00038
        link(lift,bump.inputs['Height'])
        link(bump.outputs['Normal'],bs.inputs['Normal'])
        n=node.new('ShaderNodeValToRGB')
        n.color_ramp.elements[0].color=(*[.77*c for c in col],1.)
        n.color_ramp.elements[1].color=(*[1.17*c for c in col],1.)
        link(noise(43.,2.),n.inputs[0])
        link(n.outputs[0],bs.inputs['Base Color'])
    return mat

def xyz(v,angle,shift):
    q=v@ry(math.radians(angle)).T
    return np.stack([q[:,0]+shift,-q[:,2],q[:,1]],1).astype(np.float32)

def shape(name,p,q,t,m,depth=.0,sub=0):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(p.tolist(),[],q.tolist())
    mesh.materials.append(m)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    if t is not None:
        uv=mesh.uv_layers.new()
        uv.data.foreach_set('uv',np.ascontiguousarray(t,dtype=np.float32).ravel())
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    if sub:
        mod=ob.modifiers.new('Relax the yarn','SUBSURF')
        mod.levels=mod.render_levels=sub
    if depth:
        mod=ob.modifiers.new('Cloth thickness','SOLIDIFY')
        mod.thickness=depth
        mod.offset=0.
    return mesh

def point(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

def studio(args,w,h,width,mid):
    scene=bpy.context.scene
    for ob in scene.objects:ob.hide_render=True
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=2
    scene.cycles.seed=12
    scene.render.resolution_percentage=100
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.fps=24
    scene.render.use_persistent_data=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.23
    def light(x,y,z,energy,size,color):
        d=bpy.data.lights.new('Source','AREA')
        d.shape='DISK'
        d.size=size
        d.color=color
        d.energy=energy
        o=bpy.data.objects.new('Source',d)
        bpy.context.collection.objects.link(o)
        o.location=(x,y,z)
        point(o,(0.,0.,mid))
    lamp=args.light=='lamp'
    world=bpy.data.worlds.new('Ambient')
    world.use_nodes=True
    scene.world=world
    n=world.node_tree.nodes['Background']
    n.inputs['Color'].default_value=(.24,.29,.42,1.)
    n.inputs['Strength'].default_value=.13 if lamp else .55
    if lamp:
        light(-1.55,-1.28,1.29,149,.47,(1.,.47,.19))
        light(1.7,.74,2.5,76,1.25,(.65,.75,1.))
        light(1.,-2.,2.,27,2.,(1.,.73,.42))
    else:
        light(-3.9,-2.05,2.61,788,1.32,(1.,.75,.48))
        light(2.3,-3.,4.,219,4.,(.61,.76,1.))
        light(2.,1.8,2.6,373,2.,(1.,.88,.69))
    ground=fabric('Plaster',(.132,.095,.066) if lamp else (.48,.435,.35),False)
    path=[(-15,0),(.98,0)]+[(.98+1.32*math.sin(a),1.32*(1-math.cos(a))) for a in np.linspace(.05,math.pi/2,21)]+[(2.3,10)]
    coords=np.array([(x,y,z) for y,z in path for x in (-25,25)])
    faces=np.array([(i,i+1,i+3,i+2) for i in range(0,len(coords)-2,2)])
    shape('Ground',coords,faces,None,ground)
    cam=bpy.data.cameras.new('Lens')
    cam.type='ORTHO'
    cam.ortho_scale=width
    o=bpy.data.objects.new('Camera',cam)
    bpy.context.collection.objects.link(o)
    o.location=(0.,-9.,mid+.70)
    point(o,(0.,0.,mid))
    scene.camera=o
    return scene

def render(args):
    path=args.output
    if path.exists():raise FileExistsError(path)
    actors.GNM_DIR=args.gnm
    faces=actors.Porter().faces
    b=np.load(args.body)['body']
    with np.load(args.cloth) as z:
        g={k:z[k] for k in z.files}
    movie=path.suffix=='.mp4'
    width=args.width or (3.56 if movie else 4.)
    h=720 if movie else 624
    scene=studio(args,1280,h,width,args.mid)
    paints={'body':fabric('Sculpture',(.33,.211,.153),False)}
    for key,c in [('robe',(.69,.574,.39)),('belt',(.155,.061,.023)),('tails',(.145,.062,.031)),('mantle',(.126,.053,.021)),('veil',(.208,.36,.488))]:
        paints[key]=fabric(key,g.get(key+'_rgb',c))
    prop=None
    if args.prop:
        labels=actors.Porter().labels
        obj=actors.Porter()
        if args.prop=='jar':
            sel=((labels>=11)&(labels<32))|((labels>=35)&(labels<56))
            base=b[:,sel].mean(1)+np.array([0.,0.,.009])
            profile=[(0,-.099),(.054,-.099),(.057,-.096),(.053,-.09),(.065,-.084),
                     (.091,-.062),(.099,-.048),(.099,-.036),(.1045,-.024),(.105,-.012),(.099,-.002),
                     (.086,.006),(.049,.012),(.0483,.032),(.0486,.041),(.051,.059),
                     (.051,.063),(.044,.064),(.041,.060),(.038,.050),(.037,.016),
                     (.033,-.008),(0,-.03)]
        else:
            hand=b[:,(labels>=11)&(labels<32)]
            p=hand.mean(1)
            pick=int(np.argmin(p[:,1]))
            base=p+np.array([.047,-.044,.004])
            base[:pick]=base[pick]
            h=base[pick,1]
            profile=[(0,-h),(.047,-h),(.056,-h+.016),(.061,-.016),
                     (.056,.009),(.036,.029),(.030,.050),(.03,.068),
                     (.024,.074),(.02,.043),(0,-.011)]
        phi=np.arange(64)*2*math.pi/64.
        coords=np.stack([np.stack([rr*np.cos(phi),np.full_like(phi,y),rr*np.sin(phi)],1) for rr,y in profile])
        p=coords.reshape(1,-1,3)+base[:,None,:]
        ix=np.arange(len(profile)*64).reshape(-1,64)
        j=np.roll(ix,-1,1)
        q=np.stack([ix[:-1],ix[1:],j[1:],j[:-1]],2).reshape(-1,4)
        prop=(p,q)
        paints['vessel']=fabric('Fired clay',(.215,.068,.023),False)
    def add(i,angle,dx):
        items=[]
        def item(key,v,q,t=None):
            points=xyz(v[i],angle,dx)
            m=shape(key,points,q,t,paints[key],0 if key in ('body','vessel') else float(g.get('outer_thickness_m' if key in ('veil','mantle') else 'thickness_m',.0024)),int(key!='body'))
            face=Facing(m) if key not in ('body','vessel') and 'thickness_m' in g else None
            items.append((v,m,face))
        if prop is not None:item('vessel',*prop)
        if args.seat:
            v=np.array([[x,y,z] for y in (0.,args.seat) for x,z in
                       ((-.245,-.69),(.245,-.69),(.245,-.300),(-.245,-.300))])
            q=np.array([(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
            o=shape('Stone',xyz(v,angle,dx),q,None,fabric('Rock',(.19,.16,.125),False))
            for p in o.polygons:p.use_smooth=False
        item('body',b,faces)
        for k in ('robe','belt','tails','mantle','veil'):
            if k+'_vertices' in g:item(k,g[k+'_vertices'],g[k+'_faces'],g[k+'_uv'])
        if not movie:
            actor=skin(xyz(b[i],angle,dx),faces)
            for v,m,face in items:
                if face:face.apply(actor,i)
        return items
    def expose(f):
        scene.render.filepath=str(f.resolve())
        bpy.ops.render.render(write_still=True)
    if not movie:
        for j,a in enumerate((0.,42.,180.)):add(args.frame,a,(j-1)*width/3)
        expose(path)
        return
    directory=path.with_suffix('.frames')
    directory.mkdir()
    objs=add(0,args.angle,0.)
    for f in range(len(b)):
        for v,m,face in objs:
            m.vertices.foreach_set('co',xyz(v[f],args.angle,0.).ravel())
            m.update()
        actor=skin(xyz(b[f],args.angle,0.),faces)
        for v,m,face in objs:
            if face:face.apply(actor,f)
        expose(directory/f'{f:04}.png')
    subprocess.run(['ffmpeg','-n','-nostdin','-loglevel','error','-framerate','24','-i',str(directory/'%04d.png'),'-map_metadata','-1','-an','-c:v','libx264','-threads','4','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['body','cloth','output']:p.add_argument(k,type=Path)
    p.add_argument('--gnm',type=Path,default=actors.GNM_DIR)
    p.add_argument('--light',choices=('morning','lamp'),default='morning')
    p.add_argument('--width',type=float)
    p.add_argument('--prop',choices=('jar','jug'))
    p.add_argument('--seat',type=float,default=0.)
    p.add_argument('--mid',type=float,default=.84)
    p.add_argument('--angle',type=float,default=37.)
    p.add_argument('--frame',type=int,default=0)
    p.add_argument('--samples',type=int,default=5)
    render(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
