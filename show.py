"""CPU Cycles clay studies. Use the exact body and garment arrays from robe.py."""
from pathlib import Path
import argparse
import bpy
import sys
import subprocess
from mathutils import Vector
import numpy as np
import math

sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
from actors import ry, PICKS
from weave import edges, pattern, Dimensions

AZ = math.radians(21.)
LATERAL = Vector((math.cos(AZ),math.sin(AZ),0))
FRONT = Vector((math.sin(AZ),-math.cos(AZ),0))
MID = Vector((0,0,.835))
WIDTH = 4.03


def clay(name, value, wool=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes,links = mat.node_tree.nodes,mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs['Base Color'].default_value=(value,value,value,1)
    shader.inputs['Roughness'].default_value=.88 if wool else .69
    shader.inputs['Specular IOR Level'].default_value=.24
    if wool:
        shader.inputs['Sheen Weight'].default_value=.18
        tex = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 238
        noise.inputs['Detail'].default_value = 2
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.32
        bump.inputs['Distance'].default_value=.00068
        links.new(tex.outputs['Object'],noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat


def mesh(name, coords, faces, mat, offset, smooth=0, depth=0.):
    m = bpy.data.meshes.new(name)
    m.from_pydata(coords[:,[2,0,1]].tolist(),[],faces)
    m.update()
    m.materials.append(mat)
    m.polygons.foreach_set("use_smooth",np.ones(len(m.polygons),dtype=bool))
    obj = bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(obj)
    obj.location = offset
    if smooth:
        sub = obj.modifiers.new('Relax woven edges','SUBSURF')
        sub.levels = sub.render_levels = smooth
    if depth:
        shell = obj.modifiers.new('Fabric thickness','SOLIDIFY')
        shell.thickness = depth
        shell.offset = -.12
        shell.use_rim = True
        bevel = obj.modifiers.new('Folded edges','BEVEL')
        bevel.width = min(.00155,.38*depth)
        bevel.segments = 2
        bevel.angle_limit = .91
    return obj


def binding(name, points, radius, mat, offset, closed=True):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=radius
    curve.bevel_resolution=2
    curve.resolution_u=3
    spline=curve.splines.new('NURBS')
    spline.points.add(len(points)-1)
    for v,co in zip(spline.points,points):
        v.co=(co[2],co[0],co[1],1)
    spline.order_u=3
    spline.use_cyclic_u=closed
    spline.use_endpoint_u=not closed
    obj=bpy.data.objects.new(name,curve)
    curve.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    obj.location=offset


def aim(obj,target):
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()


def light(name,x,y,h,power,size):
    data=bpy.data.lights.new(name,'AREA')
    data.shape='DISK'
    data.size=size
    data.energy=power
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=LATERAL*x+FRONT*y+Vector((0,0,h))
    aim(obj,MID)


def stage(movie,proof):
    scene=bpy.context.scene
    for item in list(scene.objects):
        item.hide_render=True
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=4 if proof else (6 if movie else 27)
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.seed=17
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1280
    scene.render.resolution_y=720 if movie else 624
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='BW'
    scene.render.image_settings.color_depth='8'
    scene.render.use_stamp=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.14
    scene.render.fps=24
    scene.render.use_persistent_data=True
    world=bpy.data.worlds.new('Studio')
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.335,.335,.335,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.48
    skin=clay('Clay',.32)
    wool=clay('Wool',.32,True)
    backdrop=clay('Background',.66)
    # A continuous cyclorama keeps the grounding shadows visible.
    strip=[(-14.,0.),(1.65,0.)]
    for a in np.linspace(.02,math.pi/2,32):
        strip.append((1.65+1.6*math.sin(a),1.6-1.6*math.cos(a)))
    strip.append((3.25,9))
    verts=[tuple(x*LATERAL-y*FRONT+Vector((0,0,z))) for y,z in strip for x in (-16.,16.)]
    stage=bpy.data.meshes.new('Cove')
    stage.from_pydata(verts,[],[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)])
    stage.materials.append(backdrop)
    for poly in stage.polygons:
        poly.use_smooth=True
    bpy.context.collection.objects.link(bpy.data.objects.new('Cove',stage))
    cam=bpy.data.cameras.new('Clay study')
    cam.type='ORTHO'
    cam.ortho_scale=3.42 if movie else WIDTH
    obj=bpy.data.objects.new('Clay study',cam)
    bpy.context.collection.objects.link(obj)
    obj.location=MID+FRONT*9+Vector((0,0,.66))
    aim(obj,MID)
    scene.camera=obj
    light('Window',3.2,3.15,4.9,610,2.5)
    light('Ceiling',-.7,-1.5,4.15,325,3.6)
    light('Bounce',-4,1.6,2.3,69,3.4)
    light('High rim',-2.4,-1.9,3.8,225,2.1)
    return scene,skin,wool,clay('Sash fabric',.25,True),clay('Mantle wool',.155,True)


def draw(body,faces,garment,extra,f,offset,angle,materials):
    skin,wool,sash,mantle=materials
    transform=ry(math.radians(21.-angle)).T
    mesh('GNM',body[f]@transform,faces,skin,offset)
    for key,material,thick in [('cloth',wool,.0044),('belt',sash,.0028),('tails',sash,.003)]:
        v=garment[key+'_vertices'][f]@transform
        q=garment[key+'_faces'].tolist()
        mesh(key,v,q,material,offset,1,thick)
        if key=='cloth':
            s,_,_=pattern(Dimensions(.904,.764,1.1,1))
            for j,e in enumerate(edges(s)):
                binding('Turned edge',v[e],.0033 if j<3 else .0042,wool,offset)
        elif key=='belt':
            for ends in (v[:209],v[11*209:12*209]):
                binding('Woven edge',ends,.0019,sash,offset,False)
    if extra is not None:
        v=extra['vertices'][f]@transform
        mesh('Mantle',v,extra['faces'].tolist(),mantle,offset,1,.0025)
        for path in extra['selvedges']:
            binding('Edge',v[path[path>=0]],.00123,mantle,offset,False)


def load(path):
    with np.load(path,allow_pickle=False) as data:
        return {key:data[key] for key in data.files}


def stool(angle,mat):
    # One low stone slab, in the same world coordinates as the actor.
    transform=ry(math.radians(21.-angle)).T
    coords=np.array([[x,y,z] for y in (0.,.309) for x,z in
                     ((-.247,-.70),(.247,-.70),(.247,-.300),(-.247,-.300))])
    faces=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]
    ob=mesh('Seat',coords@transform,faces,mat,Vector((0,0,0)))
    for p in ob.data.polygons:
        p.use_smooth=False
    bevel=ob.modifiers.new('Stone edge','BEVEL')
    bevel.width=.010
    bevel.segments=4


def render(args):
    dest=args.output
    if dest.exists():
        raise FileExistsError(dest)
    body=load(args.body)['body']
    garment=load(args.garment)
    extra=load(args.outer) if args.outer else None
    faces=actors.load_gnm_asset(args.gnm)['parts']
    faces=np.concatenate([faces[key].reshape(-1,3) for key in ('skin','eye','teeth','tongue')]).tolist()
    movie=dest.suffix.lower()=='.mp4'
    scene,*mats=stage(movie,args.proof)
    if args.action=='sit':
        stool(args.angle,clay('Stone',.24))
    if args.action=='lift':
        scene.camera.data.ortho_scale=3.69
        scene.camera.location.z+=.096
    def expose(file):
        scene.render.filepath=str(file.resolve())
        bpy.ops.render.render(write_still=True)
    if not movie:
        views=[(0,90),(0,51),(0,-90)] if args.views else [(f,args.angle) for f in PICKS]
        for j,(f,a) in enumerate(views):
            offset=LATERAL*((j-.5*(len(views)-1))*WIDTH/len(views)-.017)
            draw(body,faces,garment,extra,f,offset,a,mats)
        expose(dest)
        return
    folder=dest.with_suffix('.frames')
    folder.mkdir()
    repeat=args.repeat
    for f in range(len(body)):
        pre=set(scene.objects)
        draw(body,faces,garment,extra,f,Vector((0,0,0)),args.angle,mats)
        expose(folder/f'{f:04}.png')
        for ob in set(scene.objects)-pre:
            bpy.context.collection.objects.unlink(ob)
        print('Rendered',f,flush=True)
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-n','-framerate','24',
                    '-stream_loop',str(repeat-1),'-i',str(folder/'%04d.png'),
                    '-frames:v',str(len(body)*repeat),'-map_metadata','-1','-an',
                    '-c:v','libx264','-threads','4','-pix_fmt','yuv420p','-crf','16',
                    '-movflags','+faststart',str(dest)],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['body','garment','output']:
        p.add_argument(name,type=Path)
    p.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    p.add_argument('--angle',type=float,default=21.)
    p.add_argument('--outer',type=Path)
    p.add_argument('--repeat',type=int,choices=[1,2],default=1)
    p.add_argument('--action',choices=('wrap','sit','lift','pray'),default='wrap')
    p.add_argument('--views',action='store_true')
    p.add_argument('--proof',action='store_true')
    render(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
