"""Render a single 1280-wide, four-phase clay plate in Cycles CPU."""
from pathlib import Path
import sys
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walk import Walker, PICKS
from cut import panels, panel_faces, shirt, dress, tie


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
        noise.inputs['Scale'].default_value = 390
        noise.inputs['Detail'].default_value = 2
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.22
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
        bevel.width = .00155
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


def pose(w, sheet, f, location, skin, fabric):
    p,rot = w.sample(f)
    p[:,2] -= p[0,2]
    coords = w.skin(p,rot)
    faces = w.faces.tolist()
    body = BVHTree.FromPolygons(coords.tolist(),faces,all_triangles=True)
    mesh('GNM Body',coords,faces,skin,location,1)
    top, quads, edges = shirt(p,rot,f)
    top = dress(top,quads,edges,body)
    # The two sleeve strips are sewn onto the same mesh as the shoulder panel.
    assert not body.overlap(BVHTree.FromPolygons(top.tolist(),quads))
    vertices, remap = np.unique(np.asarray(quads).ravel(),return_inverse=True)
    mesh('Upper tunic',top[vertices],remap.reshape(-1,4).tolist(),fabric,location,2,.004)
    for i,indices in enumerate(edges):
        binding('Neck facing' if i==0 else 'Sleeve facing',top[indices],.005 if i==0 else .0036,fabric,location)
    for name, vertices, closed, thickness in panels(p,rot,f,sheet):
        faces = panel_faces(*vertices.shape[:2],closed)
        data = vertices.reshape(-1,3)
        assert not body.overlap(BVHTree.FromPolygons(data.tolist(),faces))
        mesh(name,data,faces,fabric,location,2,thickness)
        if name == 'Below the belt':
            binding('Turned hem',vertices[-1],.0036,fabric,location)
            binding('Hem stitch',.53*vertices[-2]+.47*vertices[-1],.0017,fabric,location)
        if name == 'Folded sash':
            for row in (0,-1):
                binding('Sash edge',vertices[row],.0032,fabric,location)
    center,_ = tie(p,rot,f)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,
               location=location+Vector((center[2],center[0],center[1])))
    knot=bpy.context.object
    knot.name='Sash knot'
    knot.scale=(.030,.043,.032)
    knot.rotation_euler[0]=-.35
    knot.data.materials.append(fabric)
    for poly in knot.data.polygons:
        poly.use_smooth=True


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


def render(cache, dest):
    if dest.exists():
        raise FileExistsError(dest)
    scene=bpy.context.scene
    for item in list(scene.objects):
        item.hide_render=True
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=36
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.cycles.seed=17
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1280
    scene.render.resolution_y=624
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='BW'
    scene.render.image_settings.color_depth='8'
    scene.render.use_stamp=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.14
    world=bpy.data.worlds.new('Studio')
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.44,.44,.44,1)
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
    cam.ortho_scale=WIDTH
    obj=bpy.data.objects.new('Clay study',cam)
    bpy.context.collection.objects.link(obj)
    obj.location=MID+FRONT*9+Vector((0,0,.66))
    aim(obj,MID)
    scene.camera=obj
    light('Window',3.2,3.15,4.9,570,3.1)
    light('Ceiling',-.7,-1.5,4.15,390,3.6)
    light('Bounce',-4,1.6,2.3,105,3.4)
    light('High rim',-2.4,-1.9,3.8,225,2.1)
    cache_data=np.load(cache,allow_pickle=False)['cloth']
    w=Walker()
    for i,f in enumerate(PICKS):
        pose(w,cache_data[f],f,LATERAL*((i-1.5)*WIDTH/4-.017),skin,wool)
    scene.render.filepath=str(dest.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    render(Path(args[0]),Path(args[1]))
