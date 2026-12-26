"""Blender Cloth on two equal rectangular widths joined at the sides."""
import sys
from pathlib import Path
import math
import numpy as np
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walk import Walker, PERIOD, FPS, soft, ry

N, ROWS = 64, 26
SETTLE = 25
LEAD = SETTLE + PERIOD
COUNT = LEAD + PERIOD + 1


def grid(n, rows):
    return [(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n)
            for i in range(rows-1) for j in range(n)]


def person(frame, walker):
    # Enter from standing, then sample a continuous walk in a co-moving frame.
    elapsed = frame - LEAD
    p, r = walker.sample(elapsed, soft(SETTLE-1,SETTLE+15,frame))
    p[:,2] -= p[0,2]
    return p, r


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


def blank(frame, p, r):
    # Two half-perimeters are the front and back panels. Ring spacing is
    # constant across the pattern. Cinch the first two rows after settling.
    theta = np.arange(N)*math.tau/N
    cloth = []
    tighten = float(soft(4,20,frame))
    for row in range(ROWS):
        u = row/(ROWS-1)
        gather = tighten * (1-soft(.018,.19,u))
        phi = theta + .058*math.sin(3*u)
        wav = (.010 + .005*(1-u))*(np.cos(7*theta+u)+.38*np.cos(4*theta-.8+2*u))
        x = (.236-.052*gather+wav*(1-.84*gather))*np.sin(phi)
        z = .020 + (.218-.030*gather+wav*(1-.83*gather))*np.cos(phi)
        y = .120 - .692*u + .005*np.sin(3*theta+.2)*u
        xyz = np.column_stack([x,y,z])
        cloth.append(p[0]+xyz @ r[0].T)
    return np.concatenate(cloth)


def run(dest):
    assert not dest.exists()
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.gravity = (0,0,-9.81)
    scene.frame_start = 1
    scene.frame_end = COUNT
    w = Walker()
    # Use the posed GNM skin itself, preserving patella shape and stride.
    body = (w.labels<4) | (w.labels>=56)
    mask = body & (w.rest[:,1]>.11) & (w.rest[:,1]<1.21)
    faces = w.faces[mask[w.faces].all(axis=1)]
    used, inverse = np.unique(faces.ravel(), return_inverse=True)
    surface = []
    fabric = []
    for f in range(COUNT):
        p,r = person(f,w)
        surface.append(w.skin(p,r)[used])
        fabric.append(blank(f,p,r))
    collider = object_for('Walking form',surface[0],inverse.reshape(-1,3).tolist())
    key_shapes(collider,surface)
    collider.modifiers.new('Body contact','COLLISION')
    collider.collision.thickness_outer = .006
    collider.collision.thickness_inner = .002
    collider.collision.cloth_friction = 3.0
    robe = object_for('Tunic below girdle', fabric[0], grid(N, ROWS))
    key_shapes(robe, fabric)
    group = robe.vertex_groups.new(name='Girdle')
    group.add(list(range(N)),1.,'REPLACE')
    group.add(list(range(N,2*N)),.85,'REPLACE')
    scene.frame_set(1)
    mod = robe.modifiers.new('Fulled wool','CLOTH')
    cfg = mod.settings
    cfg.quality = 8
    cfg.mass = .24
    cfg.tension_stiffness = 36
    cfg.compression_stiffness = 32
    cfg.shear_stiffness = 19
    cfg.bending_stiffness = 1.0
    cfg.air_damping = 2.0
    cfg.bending_damping = 1.1
    cfg.tension_damping = 6
    cfg.compression_damping = 6
    cfg.vertex_group_mass = group.name
    cfg.pin_stiffness = 1.
    hit = mod.collision_settings
    hit.use_collision = True
    hit.collision_quality = 5
    hit.distance_min = .007
    hit.use_self_collision = True
    hit.self_distance_min = .008
    hit.self_friction = 4.
    mod.point_cache.frame_start=1
    mod.point_cache.frame_end=COUNT
    all_cloth = []
    for f in range(COUNT):
        scene.frame_set(1+f)
        graph = bpy.context.evaluated_depsgraph_get()
        verts = robe.evaluated_get(graph).data.vertices
        xyz = np.empty(3*len(verts),np.float32)
        verts.foreach_get('co',xyz)
        xyz = xyz.reshape(ROWS,N,3)[:,:,[1,2,0]].copy()
        if not (np.isfinite(xyz).all() and np.max(np.abs(xyz)) < 2.):
            raise ValueError(f'Unstable drape on frame {f}')
        if f>=LEAD:
            all_cloth.append(xyz)
        if f%10==0 or f>=LEAD:
            print('Cloth',f-LEAD,'hem min/mean/max',np.round([xyz[-1,:,1].min(),xyz[-1,:,1].mean(),xyz[-1,:,1].max()],3),
                  'front',round(float(xyz[17:,:,2].max()),3),flush=True)
    with dest.open('xb') as file:
        np.savez_compressed(file, cloth=np.array(all_cloth), fps=FPS)


if __name__ == '__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
