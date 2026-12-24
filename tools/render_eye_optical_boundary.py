"""Private eye optical-boundary study, derived only from official local masks.
No replacement mesh, copied image, texture or simulated missing geometry.
The official pupil/iris groups remain the calibration/validation authority.
"""
from pathlib import Path
import argparse, math,sys
from unittest.mock import patch
import bpy,numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'blender'))
from lib import character,plant
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.gnm_scene import GnmScene,add_ground
from lib.lighting import setup_lighting,apply_view_grade
from lib.render import configure_render


from tools.eye_optical_coordinates import calibrate_eye_optics as angular_calibration


def make_study(obj,asset,radial_study=False):
    local,thresholds,bands=angular_calibration(asset)
    print('source angular separation',bands,'chosen common boundaries',thresholds,flush=True)
    original_polygons=[p.material_index for p in obj.data.polygons]
    attr=obj.data.attributes.new(name='MS_EyeLocalOptical',type='FLOAT_VECTOR',domain='POINT')
    attr.data.foreach_set('vector',local.ravel())
    original_mats=list(obj.data.materials)
    assert len(original_mats)==3
    mat=bpy.data.materials.new('Local_Eye_Boundary_Study');mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links;nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial')
    opt=nodes.new('ShaderNodeAttribute');opt.attribute_name=attr.name
    normalized=nodes.new('ShaderNodeVectorMath');normalized.operation='NORMALIZE'
    links.new(opt.outputs['Vector'],normalized.inputs[0])
    sep=nodes.new('ShaderNodeSeparateXYZ');links.new(normalized.outputs['Vector'],sep.inputs[0])
    def angular_weight(angle):
        n=nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP'
        links.new(sep.outputs['Z'],n.inputs['Value'])
        n.inputs['From Min'].default_value=math.cos(math.radians(angle+.08))
        n.inputs['From Max'].default_value=math.cos(math.radians(angle-.08))
        n.inputs['To Min'].default_value=0.;n.inputs['To Max'].default_value=1.
        return n.outputs['Result']
    color_factor=None
    if radial_study:
        def mathnode(op, a, b=None):
            n=nodes.new('ShaderNodeMath');n.operation=op
            for i,x in enumerate((a,b)):
                if x is None: continue
                if isinstance(x,(int,float)): n.inputs[i].default_value=x
                else: links.new(x,n.inputs[i])
            return n.outputs[0]
        def ramp(value, minimum, maximum, low, high, smooth=False):
            n=nodes.new('ShaderNodeMapRange');n.clamp=True
            n.interpolation_type='SMOOTHERSTEP' if smooth else 'LINEAR'
            links.new(value,n.inputs['Value'])
            for k,x in [('From Min',minimum),('From Max',maximum),('To Min',low),('To Max',high)]:
                n.inputs[k].default_value=x
            return n.outputs['Result']
        xy=nodes.new('ShaderNodeCombineXYZ');links.new(sep.outputs['X'],xy.inputs['X']);links.new(sep.outputs['Y'],xy.inputs['Y'])
        angular=nodes.new('ShaderNodeVectorMath');angular.operation='NORMALIZE';links.new(xy.outputs[0],angular.inputs[0])
        localdir=nodes.new('ShaderNodeSeparateXYZ');links.new(angular.outputs[0],localdir.inputs[0])
        angle=mathnode('ARCCOSINE',sep.outputs['Z'])
        radial=ramp(angle,math.radians(thresholds[0]),math.radians(thresholds[1]),0,1)
        def anisotropic_noise(scale, radial_scale, detail):
            v=nodes.new('ShaderNodeCombineXYZ')
            links.new(localdir.outputs['X'],v.inputs['X']);links.new(localdir.outputs['Y'],v.inputs['Y'])
            links.new(mathnode('MULTIPLY',radial,radial_scale),v.inputs['Z'])
            n=nodes.new('ShaderNodeTexNoise');n.noise_dimensions='3D';n.inputs['Scale'].default_value=scale
            n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.62
            links.new(v.outputs[0],n.inputs['Vector'])
            return n.outputs['Fac']
        streak=anisotropic_noise(18,.12,2.2)
        lower=anisotropic_noise(5,.25,1.7)
        fine_factor=ramp(streak,.25,.75,.67,1.30)
        coarse_factor=ramp(lower,.25,.75,.88,1.12)
        collarette=mathnode('ADD',.40,mathnode('MULTIPLY',mathnode('SUBTRACT',lower,.5),.20))
        collarette_distance=mathnode('ABSOLUTE',mathnode('SUBTRACT',radial,collarette))
        collarette_factor=ramp(collarette_distance,0,.13,.86,1.,True)
        edge_factor=ramp(radial,.83,1.,1.,.78,True)
        color_factor=mathnode('MULTIPLY',mathnode('MULTIPLY',fine_factor,coarse_factor),
                             mathnode('MULTIPLY',collarette_factor,edge_factor))
    shaders=[]
    for region,m in enumerate(original_mats):
        prev=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b=nodes.new('ShaderNodeBsdfPrincipled')
        for inp in prev.inputs:
            target=b.inputs.get(inp.name)
            if target is not None and hasattr(inp,'default_value'):
                assert not inp.is_linked
                target.default_value=inp.default_value
        if region==1 and color_factor is not None:
            mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs['Fac'].default_value=1.
            mix.inputs[1].default_value=b.inputs['Base Color'].default_value
            links.new(color_factor,mix.inputs[2]);links.new(mix.outputs[0],b.inputs['Base Color'])
        shaders.append(b.outputs['BSDF'])
    a=nodes.new('ShaderNodeMixShader');links.new(angular_weight(thresholds[1]),a.inputs[0])
    links.new(shaders[0],a.inputs[1]);links.new(shaders[1],a.inputs[2])
    b=nodes.new('ShaderNodeMixShader');links.new(angular_weight(thresholds[0]),b.inputs[0])
    links.new(a.outputs[0],b.inputs[1]);links.new(shaders[2],b.inputs[2]);links.new(b.outputs[0],out.inputs[0])
    # Preserve exact mesh topology and positions; only route to one continuous material.
    obj.data.materials.clear();obj.data.materials.append(mat)
    for face in obj.data.polygons:face.material_index=0
    return original_polygons


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pack',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--radial-study',action='store_true',help='Illustrative, unaccepted pigment variation; otherwise original authored colors')
    ap.add_argument('--threads',type=int,default=2)
    args=ap.parse_args()
    if not 1<=args.threads<=64: raise ValueError('Threads must be in 1..64')
    asset=load_gnm_asset(args.pack)
    if asset['manifest'].get('sourceWeightsSha256') != '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353':
        raise ValueError('Requires the verified pinned official Body 4.0 runtime')
    s=load_scene(ROOT/'presets/athletic_walk.json')
    s['animation'].update(clip='idle',fps=1,duration=1,life={'saccade':False,'blink':False,'breath':False})
    s['character']['pose']={'left_eye':{'yaw':5,'flex':3},'right_eye':{'yaw':5,'flex':3}}
    s['render'].update(width=1024,height=1024,samples=24,format='png_seq',device='CPU')
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    with patch.object(character,'get_asset',lambda:asset),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
        b=GnmScene();_,_,e=b.build(s,0.)
    for obj in b.objects.values():
        if 'hair' in obj.name.lower() or 'beard' in obj.name.lower():obj.hide_render=True
    eye=b.objects[b._prefix(e['id'],'eye')]
    coords=np.empty(len(eye.data.vertices)*3,np.float32);eye.data.vertices.foreach_get('co',coords)
    indices=np.empty(len(eye.data.polygons)*3,np.int32);eye.data.polygons.foreach_get('vertices',indices)
    make_study(eye,asset,args.radial_study)
    verify=np.empty_like(coords);eye.data.vertices.foreach_get('co',verify);assert np.array_equal(coords,verify)
    verify_i=np.empty_like(indices);eye.data.polygons.foreach_get('vertices',verify_i);assert np.array_equal(indices,verify_i)
    add_ground(s);light=s['lighting'];setup_lighting(light,None,float(light.get('hdri_strength',.6)),'photoreal');apply_view_grade(light)
    v=e['body'][asset['masks']['head']];lo=v.min(0);hi=v.max(0);mid=(lo+hi)/2
    target=Vector((float(mid[0]-.012),float(-mid[2]),float(mid[1]+.002)))
    cd=bpy.data.cameras.new('MatchedSkinStudy');cd.lens=58;cd.sensor_fit='VERTICAL';cd.sensor_height=24
    cam=bpy.data.objects.new('MatchedSkinStudy',cd);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
    angle=math.radians(23);dist=.48
    cam.location=target+Vector((math.sin(angle)*dist,-math.cos(angle)*dist,.005));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    configure_render(s,out);bpy.context.scene.cycles.seed=492
    bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=args.threads
    bpy.context.scene.render.filepath=str(out/('radial-fiber-study.png' if args.radial_study else 'continuous-boundary.png'));bpy.ops.render.render(write_still=True)

if __name__=='__main__':main()
