"""Render one two-step cycle to PNG frames and repeat it exactly twice in H.264."""
from pathlib import Path
import sys
import math
import subprocess
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plate
from study import pose, camera
from loom import Porter, FPS, PERIOD
from walk import STEP


def track(cache,dest,walker=Porter,proof=False):
    if dest.exists():
        raise FileExistsError(dest)
    directory=dest.with_suffix('.frames')
    directory.mkdir()
    sheets=np.load(cache,allow_pickle=False)['cloth']
    camera(21)
    w=walker()
    scene=bpy.context.scene
    for item in list(scene.objects):
        item.hide_render=True
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=3 if proof else 16
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=2
    scene.cycles.seed=17
    scene.render.fps=FPS
    scene.render.resolution_percentage=40 if proof else 100
    scene.render.resolution_x=1280
    scene.render.resolution_y=720
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='BW'
    scene.render.image_settings.color_depth='8'
    scene.render.use_stamp=False
    scene.render.use_persistent_data=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.14
    world=bpy.data.worlds.new('Sky')
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.44,.44,.44,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.48
    skin=plate.clay('Clay',.32)
    wool=plate.clay('Wool',.32,True)
    floor=plate.clay('Ground',.66)
    # Narrow ground joints, one per step, give a world-space reference for stance.
    seam=plate.clay('Joint',.35)
    strip=[(-14.,0.),(1.65,0.)]
    for a in np.linspace(.02,math.pi/2,32):
        strip.append((1.65+1.6*math.sin(a),1.6-1.6*math.cos(a)))
    strip.append((3.25,9))
    verts=[tuple(x*plate.LATERAL-y*plate.FRONT+Vector((0,0,z))) for y,z in strip for x in (-16.,16.)]
    stage=bpy.data.meshes.new('Cove')
    stage.from_pydata(verts,[],[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)])
    stage.materials.append(floor)
    for poly in stage.polygons:
        poly.use_smooth=True
    bpy.context.collection.objects.link(bpy.data.objects.new('Cove',stage))
    tracks=[]
    for j in range(-6,9):
        points=np.array([(x,.0002,z) for x,z in [(-1.7,0),(-1.7,.009),(.85,.009),(.85,0)]])
        ob=plate.mesh('Flagstone',points,[(0,1,2,3)],seam,Vector((0,0,0)))
        tracks.append((ob,STEP*j+.25))
    cam=bpy.data.cameras.new('Walk')
    cam.type='ORTHO'
    cam.ortho_scale=3.40
    obj=bpy.data.objects.new('Walk',cam)
    bpy.context.collection.objects.link(obj)
    mid=plate.MID+plate.LATERAL*.105
    obj.location=mid+plate.FRONT*9+Vector((0,0,.72))
    plate.aim(obj,mid)
    scene.camera=obj
    plate.light('Window',3.2,3.15,4.9,570,3.1)
    plate.light('Ceiling',-.7,-1.5,4.15,390,3.6)
    plate.light('Bounce',-4,1.6,2.3,105,3.4)
    plate.light('High rim',-2.4,-1.9,3.8,225,2.1)
    body=None
    for f in range(PERIOD):
        for ob,x in tracks:
            ob.location.x=x-2*STEP*f/PERIOD
        pre=set(scene.objects)
        body=pose(w,sheets[f],f,Vector((0,0,0)),skin,wool,body)
        scene.render.filepath=str((directory/f'{f:03}.png').resolve())
        bpy.ops.render.render(write_still=True)
        for actor in set(scene.objects)-pre-{body}:
            bpy.context.collection.objects.unlink(actor)
        print('Walk frame',f,flush=True)
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate',str(FPS),
                    '-stream_loop','1','-i',str(directory/'%03d.png'),'-frames:v',str(2*PERIOD),
                    '-an','-map_metadata','-1','-c:v','libx264','-threads','4','-crf','16',
                    '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    track(Path(args[0]),Path(args[1]),proof='proof' in args)
