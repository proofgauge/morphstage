"""Reference CPU renderer. Load NPZ data without a rig or add-on."""
import argparse, sys, time, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy, numpy as np
from mathutils import Vector
G=bpy.context.scene
def scene(width,height,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global G
    G=bpy.context.scene
    G.render.engine='CYCLES'
    G.cycles.device='CPU'
    G.cycles.samples=samples
    G.cycles.use_denoising=True
    G.cycles.use_adaptive_sampling=False
    G.cycles.max_bounces=3
    G.cycles.diffuse_bounces=2
    G.cycles.glossy_bounces=2
    G.cycles.sample_clamp_indirect=3.
    G.render.image_settings.file_format='PNG'
    G.render.image_settings.color_mode='RGB'
    G.render.resolution_x=width;G.render.resolution_y=height;G.render.resolution_percentage=100
    G.view_settings.view_transform='AgX'
    G.view_settings.look='AgX - Medium High Contrast'
    world=bpy.data.worlds.new('Room');G.world=world;world.use_nodes=True
    cam=bpy.data.cameras.new('Camera');cam.clip_start=.005;cam.clip_end=100.
    G.camera=link(cam);cam.sensor_fit='VERTICAL';cam.sensor_height=24
def link(data):
    o=bpy.data.objects.new(data.name,data);G.collection.objects.link(o)
    return o
def point(o,v):
    o.rotation_euler=(Vector(v)-o.location).to_track_quat('-Z','Y').to_euler()
def material(name,col=None,maps=None):
    m=bpy.data.materials.new(name);m.use_nodes=True
    nodes=m.node_tree.nodes;connect=m.node_tree.links.new
    bs=nodes.get('Principled BSDF')
    def val(n,x):bs.inputs[n].default_value=x
    if col is None:
        v=nodes.new('ShaderNodeVertexColor');v.layer_name='tone'
        connect(v.outputs[0],bs.inputs[0])
    else:val('Base Color',(*col,1))
    val('Roughness',.56)
    if name=='skin' and col is None:
        cfg={}
        if maps and (Path(maps)/'materials.json').is_file():
            cfg=json.loads((Path(maps)/'materials.json').read_text(encoding='utf8')).get('surface',{})
        val('Roughness',.62);val('Specular IOR Level',cfg.get('specularLevel',.219))
        val('Subsurface Weight',cfg.get('subsurfaceWeight',.082));val('Subsurface Scale',cfg.get('subsurfaceScale',.001))
        val('Subsurface Radius',(1.,.46,.27))
        if maps:
            def sample(channel):
                im=bpy.data.images.load(str((Path(maps)/('skin_'+channel+'.png')).resolve()),check_existing=True)
                if channel!='color':im.colorspace_settings.name='Non-Color'
                tex=nodes.new('ShaderNodeTexImage');tex.image=im
                return tex.outputs[0]
            connect(sample('color'),bs.inputs[0])
            connect(sample('roughness'),bs.inputs['Roughness'])
            relief=nodes.new('ShaderNodeBump');relief.inputs['Distance'].default_value=cfg.get('heightScale',.00072)
            relief.inputs['Strength'].default_value=cfg.get('bumpStrength',.83)
            connect(sample('height'),relief.inputs['Height'])
            connect(relief.outputs[0],bs.inputs['Normal'])
    if name=='hair':
        cfg=dict(roughness=.665,specularLevel=.10,anisotropy=.35)
        if maps and (Path(maps)/'materials.json').is_file():
            cfg=json.loads((Path(maps)/'materials.json').read_text(encoding='utf8')).get('strands',{})
        val('Roughness',cfg.get('roughness',.525));val('Specular IOR Level',cfg.get('specularLevel',.16))
        val('Anisotropic',cfg.get('anisotropy',.57))
    if name=='teeth':val('Specular IOR Level',.22)
    if name in ('eye','water'):
        val('Roughness',.109);val('Coat Weight',.022);val('Coat Roughness',.065);val('Specular IOR Level',.086)
    return m
def model(name,p,f,tone=None,uv=None,col=None,maps=None):
    m=bpy.data.meshes.new(name)
    vertices=np.ascontiguousarray(p,dtype='f')
    corners=np.ascontiguousarray(f,dtype='i')
    m.vertices.add(len(p));m.vertices.foreach_set('co',vertices.ravel())
    m.loops.add(f.size);m.loops.foreach_set('vertex_index',corners.ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype='i'))
    m.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool));m.update()
    if tone is not None:
        attr=m.color_attributes.new(name='tone',type='FLOAT_COLOR',domain='POINT')
        rgba=np.ones((len(p),4),np.float32);rgba[:,:3]=tone
        attr.data.foreach_set('color',rgba.ravel())
    if uv is not None:
        attr=m.uv_layers.new(name='surface')
        attr.data.foreach_set('uv',np.ascontiguousarray(uv if uv.ndim==3 else uv[f],dtype='f').ravel())
    m.materials.append(material(name,col,maps))
    return link(m)
def shawl(bust=False):
    n=96
    q=np.linspace(0.,np.pi*2,n,endpoint=False)[None]
    ring=np.array([[.029,.034,-.134],[.049,.061,-.123],[.106,.107,-.138],[.139,.121,-.146],[.200,.137,-.172],[.229,.143,-.193],[.257,.149,-.246],[.274,.16,-.449],[.247,.14,-.702],[.272,.164,-1.1],[.30,.188,-1.8]])
    if bust:
        ring=np.vstack([ring[:7],[.226,.138,-.31],[.19,.125,-.36],[.124,.10,-.40],[.117,.094,-.409],[.113,.09,-.414]])
    A,B,Z=np.split(ring,3,axis=1)
    fold=.008*np.sin(6*q+Z*19)+.003*np.cos(17*q+Z*29)+.01*np.cos(4*q)
    z=Z+(-.017*np.cos(q)+.005*np.cos(3*q-.2)+.003*np.sin(q*7))*np.clip((Z+.403)/.122,0,1)
    p=np.stack([(A+fold)*np.sin(q),.076-(B+fold)*np.cos(q),z],2)
    a=np.arange(len(ring)*n).reshape(-1,n);b=np.roll(a,-1,1)
    f=np.stack([a[:-1],a[1:],b[1:],b[:-1]],2).reshape(-1,4)
    o=model('wool',p.reshape(-1,3),f,col=(.071,.093,.097))
    mod=o.modifiers.new('weave','SUBSURF');mod.levels=1;mod.render_levels=2
    if bust:
        for rad,z0,z1,col in [(.149,-.45,-.397,(.066,.049,.032)),(.159,-.468,-.449,(.22,.133,.068)),(.134,-1.86,-.466,(.049,.056,.06))]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=rad,depth=z1-z0,location=(0.,.076,.5*(z0+z1)))
            obj=bpy.context.object
            obj.data.materials.append(material('plinth',col))
            bevel=obj.modifiers.new('rim','BEVEL');bevel.width=.004;bevel.segments=3
    return o
def install(d,bare=False,maps=None):
    if 'fold_tri' in d:
        from folds import refined
        d=refined(d)
    objects=[]
    if bool(d.get('tiny',False)):maps=None
    centre=np.array([0.,1.604,.112])
    for k in ('skin','eye','teeth','tongue','water','hair'):
        if k not in d or (bare and k=='hair'):continue
        p=(d[k]-centre)[:,[0,2,1]]*[1.,-1.,1.]
        rgb=d[k+'_rgb'];col=None
        if bare and k=='skin':rgb=None;col=(.37,.188,.095)
        objects.append(model(k,p,d[k+'_faces'],rgb,d['skin_corner_uv'] if k=='skin' else None,col,maps if k in ('skin','hair') and not bare else None))
    return objects
def light(name,p,strength,w,color):
    L=bpy.data.lights.new(name,'AREA');L.energy=strength;L.shape='DISK';L.size=w;L.color=color
    o=link(L);o.location=p;point(o,[0,.054,-.023]);return o
def setup(angle,mode,span=.331):
    a=np.radians(angle)
    u=np.array([np.sin(a),-np.cos(a),0.]);v=np.array([np.cos(a),np.sin(a),0.])
    at=np.array([0.,.071,-.017-.28*max(span-.34,0.)])
    distance=max(1.05,span*2.4)
    at[2]=-.017
    G.camera.location=at+u*distance+[0.,0.,.035]
    point(G.camera,at)
    G.camera.data.shift_y=-.27*max(span-.34,0.)/span
    G.camera.data.lens=24*distance/span
    L=[]
    def add(x,y,z,E,s,c):L.append(light('source',x*v+y*u+[0.,.071,z],E,s,c))
    if mode=='morning':
        add(-.52,.59,.29,9.9,.32,(1.,.739,.491))
        add(.46,.41,.26,2.11,.63,(.62,.768,1.))
        add(.16,-.48,.38,6.4,.26,(1.,.774,.61))
        env=(.20,.23,.27)
    elif mode=='sky':
        add(-.21,.83,.57,8.3,1.28,(.744,.853,1.))
        # A small bright opening inside the same cool window.
        add(-.15,.74,.043,1.03,.049,(.777,.871,1.))
        env=(.135,.164,.203)
    elif mode=='lamp':
        # Still one small lamp. The shallower angle leaves a real catchlight
        # under both upper lids without changing exposure or room fill.
        add(-.215,.453,.097,2.80,.071,(1.,.743,.509))
        env=(.098,.113,.15)
    elif mode=='day':
        add(-.34,.72,.67,15.,.57,(1.,.958,.877))
        add(.52,-.33,.49,4.3,.57,(.92,.953,1.))
        env=(.261,.29,.326)
    elif mode=='shade':
        add(.17,.5,.65,13.,.95,(.81,.866,1.))
        env=(.356,.392,.43)
    elif mode=='crease':
        add(-.405,.315,.21,4.75,.165,(1.,.94,.82))
        env=(.21,.235,.278)
    elif mode=='rim':
        add(.245,-.443,.254,21.,.24,(1.,.8,.62))
        env=(.29,.34,.38)
    else:raise ValueError(mode)
    G.world.node_tree.nodes['Background'].inputs[0].default_value=(*env,1.)
    # Independent, camera-only studio sweep. The lamps above still light the face.
    nt=G.world.node_tree
    nodes=nt.nodes
    def node(name):return nodes.new('ShaderNode'+name)
    def wire(a,b):nt.links.new(a,b)
    if not nodes.get('Sweep'):
        ray=node('LightPath')
        coord=node('TexCoord')
        tex=node('TexNoise')
        wire(coord.outputs['Window'],tex.inputs['Vector'])
        tex.inputs['Scale'].default_value=3.6;tex.inputs['Detail'].default_value=4.3
        dist=node('VectorMath');dist.operation='DISTANCE'
        wire(coord.outputs['Window'],dist.inputs[0]);dist.inputs[1].default_value=(.24,.62,0.)
        blend=node('Math');blend.operation='MULTIPLY_ADD';blend.inputs[1].default_value=-.49
        wire(tex.outputs[0],blend.inputs[0]);wire(dist.outputs['Value'],blend.inputs[2])
        ramp=node('ValToRGB');ramp.name='Sweep';wire(blend.outputs[0],ramp.inputs[0])
        bg=node('Background');wire(ramp.outputs[0],bg.inputs[0])
        choose=node('MixShader')
        wire(ray.outputs['Is Camera Ray'],choose.inputs[0])
        wire(nodes['Background'].outputs[0],choose.inputs[1]);wire(bg.outputs[0],choose.inputs[2])
        wire(choose.outputs[0],nodes.get('World Output').inputs[0])
    r=nodes['Sweep'].color_ramp.elements
    r[0].color=(.137,.157,.16,1.) if mode!='lamp' else (.063,.047,.034,1.)
    r[1].color=(.024,.035,.045,1.) if mode!='lamp' else (.004,.006,.011,1.)
    return L
def clear(objects):
    for o in objects:
        ob=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if isinstance(ob,bpy.types.Mesh):
            m=ob.materials[0];bpy.data.meshes.remove(ob);bpy.data.materials.remove(m)
        else:bpy.data.lights.remove(ob)
def shot(path):
    G.render.filepath=str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('data',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--light',default='morning')
    ap.add_argument('--angle',type=float,default=16)
    ap.add_argument('--span',type=float,default=.334)
    ap.add_argument('--size',type=int,nargs=2,default=[620,710])
    ap.add_argument('--samples',type=int,default=8)
    ap.add_argument('--maps',type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene(*a.size,a.samples)
    with np.load(a.data,allow_pickle=False) as d:objs=install(dict(d),maps=a.maps)
    shawl()
    for mode in a.light.split(','):
        lights=setup(a.angle,mode,a.span)
        shot(a.out.with_stem(a.out.stem+'_'+mode) if ',' in a.light else a.out)
        clear(lights)
if __name__=='__main__':main()
