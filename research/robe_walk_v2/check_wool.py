"""Check both the stored surfaces and the thickened Blender meshes used for the clay passes."""
import argparse
import csv
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors
import show as studio
from wool import pairs,load
from robe import check_motion


def rendered(body,faces,garment,outer,f,materials):
    scene=bpy.context.scene
    pre=set(scene.objects)
    studio.draw(body,faces,garment,outer,f,Vector((0,0,0)),21.,materials)
    obs=set(scene.objects)-pre
    dg=bpy.context.evaluated_depsgraph_get()
    sets={name:[] for name in ('outer','skin','cloth','belt','tails')}
    classes={'GNM':'skin','cloth':'cloth','belt':'belt','tails':'tails','Turned edge':'cloth',
             'Woven edge':'belt','Mantle':'outer','Edge':'outer'}
    for ob in obs:
        obj=ob.evaluated_get(dg)
        mesh=obj.to_mesh()
        mesh.calc_loop_triangles()
        v=np.empty(3*len(mesh.vertices),np.float32)
        q=np.empty(3*len(mesh.loop_triangles),np.int32)
        mesh.vertices.foreach_get('co',v)
        mesh.loop_triangles.foreach_get('vertices',q)
        key=classes[ob.name.split('.')[0]]
        sets[key].append(BVHTree.FromPolygons(v.reshape(-1,3).tolist(),q.reshape(-1,3).tolist(),all_triangles=True))
        obj.to_mesh_clear()
    assert all(sets.values()) and len(sets['outer'])==5
    count=[sum(len(a.overlap(b)) for a in sets['outer'] for b in sets[layer])
           for layer in ('skin','cloth','belt','tails')]
    for ob in obs:
        bpy.context.collection.objects.unlink(ob)
    return count


def main(args):
    actors.GNM_DIR=args.gnm
    b,w,layers,_,_,loop=load(args.body,args.garment,1.)
    g=studio.load(args.garment)
    m=studio.load(args.outer)
    v=m['vertices']
    if len(b)!=len(v):
        raise ValueError('Body and mantle have different lengths')
    check_motion('mantle',v,loop,1.)
    raw=pairs(b,w,layers,v)
    if not np.array_equal(m['overlap'],raw):
        raise ValueError('Stored overlap counts do not match the geometry')
    mats=[studio.clay(k,.5,k!='skin') for k in ('skin','wool','sash','mantle')]
    rows=[]
    for f in range(len(b)):
        shell=rendered(b,w.faces.tolist(),g,m,f,mats)
        step=v[(f+1)%len(b)]-v[f]
        prev=v[f]-v[f-1]
        if not loop and f in (0,len(v)-1):
            step=prev=np.zeros_like(prev)
        norm=lambda x:np.linalg.norm(x,axis=1)
        jump=.5*(norm(step)+norm(prev)-norm(step+prev))
        rows.append([f,*raw[f],*shell,round(1000*float(jump.max()),3),round(500*float(norm(step-prev).max()),3)])
        if any(shell):
            print('With thickness',f,shell,flush=True)
    with args.output.open('x',encoding='ascii',newline='') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow(['screen_frame','source_frame','skin_tunic','skin_sash','tunic_sash',
                         'mantle_skin','mantle_tunic','mantle_sash','self',
                         'render_skin','render_tunic','render_sash','render_tails',
                         'max_reversal_mm','max_midpoint_residual_mm'])
        for f,row in enumerate(rows*args.repeat):
            writer.writerow([f,*row])
    for row in rows:
        if any(row[1:12]):
            raise ValueError(f'Mantle intersection at source frame {row[0]}')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ('body','garment','outer','output'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--gnm',type=Path,default=Path('assets/gnm'))
    parser.add_argument('--repeat',type=int,choices=(1,2),default=1)
    main(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
