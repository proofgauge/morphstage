"""Evaluate every phase as rendered, including the outgoing edge 27 -> 0."""
from pathlib import Path
import csv
import sys
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import pose, garment, FACES, plate
from motion import Playback, at, PERIOD
from walk import STEP
from measure import samples, report


def evaluated_tree(ob,graph):
    if ob.matrix_world.is_identity:
        return BVHTree.FromObject(ob,graph)
    ev=ob.evaluated_get(graph)
    data=ev.to_mesh()
    try:
        pts=[tuple(ev.matrix_world@v.co) for v in data.vertices]
        return BVHTree.FromPolygons(pts,[p.vertices[:] for p in data.polygons])
    finally:
        ev.to_mesh_clear()


def verify(cache,table):
    if table.exists():
        raise FileExistsError(table)
    raw=np.load(cache,allow_pickle=False)['cloth']
    if len(raw)!=PERIOD or not np.isfinite(raw).all():
        raise ValueError('Need one complete, finite two-step cycle')
    w=Playback()
    cloth=np.array([garment(w,v,*at(w,i)) for i,v in enumerate(raw)])
    values=samples(w,cloth)
    report(values)
    skin=plate.clay('Clay',.32)
    wool=plate.clay('Wool',.32,True)
    scene=bpy.context.scene
    body=None
    counts=[]
    soles=[]
    for f,v in enumerate(cloth):
        p,r=at(w,f)
        reference=BVHTree.FromPolygons(w.skin(p,r).tolist(),w.faces.tolist(),all_triangles=True)
        tunic=BVHTree.FromPolygons(v.tolist(),FACES.tolist())
        before=set(scene.objects)
        body=pose(w,raw[f],f,Vector((0,0,0)),skin,wool,body)
        pieces=set(scene.objects)-before-{body}
        graph=bpy.context.evaluated_depsgraph_get()
        form=evaluated_tree(body,graph)
        hits={}
        for part in pieces:
            surface=evaluated_tree(part,graph)
            if surface is None:
                raise RuntimeError(part.name)
            count=len(form.overlap(surface))
            if count:
                hits[part.name]=count
        evaluated=body.evaluated_get(graph)
        coords=np.empty(len(evaluated.data.vertices)*3,dtype=np.float32)
        evaluated.data.vertices.foreach_get('co',coords)
        soles.append(coords.reshape(-1,3).copy())
        z=coords[2::3].min()
        counts.append([len(tunic.overlap(reference)),len(tunic.overlap(tunic))//2,
                       sum(hits.values()),len(pieces),float(z)])
        print('Frame',f,counts[-1],hits,flush=True)
        for part in pieces:
            bpy.context.collection.objects.unlink(part)
    data=np.array(counts)
    values['render_floor']=data[:,4]
    for label,sign in [('R',-1),('L',1)]:
        height=np.empty(PERIOD)
        slip=np.zeros(PERIOD)
        for f,surface in enumerate(soles):
            idx=int(np.where(sign*surface[:,1]>0,surface[:,2],np.inf).argmin())
            height[f]=surface[idx,2]
            if values[label+'_phase'][f]<16:
                d=soles[(f+1)%PERIOD][idx,:2].astype(float)-surface[idx,:2]
                d[0]+=2*STEP/PERIOD
                slip[f]=np.linalg.norm(d)
        values[label+'_render_min']=height
        values[label+'_render_drift']=slip
    if any(not np.isfinite(v).all() for v in values.values()):
        raise ValueError('Nonfinite sample')
    header=['frame']+[k if 'phase' in k else k+'_mm' for k in values]
    header+=['skin_panel_hits','panel_self_pairs','finished_skin_hits','clothing_parts']
    with table.open('x',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(header)
        for f in range(PERIOD):
            writer.writerow([f]+[int(v[f]) if 'phase' in k else f'{1000*v[f]:.5f}' for k,v in values.items()]
                            +list(map(int,data[f,:4])))
    if np.any(data[:,:3]) or not np.all(data[:,3]==11):
        raise RuntimeError('Inspect overlaps or missing pieces in the phase table')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    verify(Path(args[0]),Path(args[1]))
