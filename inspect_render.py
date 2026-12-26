"""Audit the visible shells in Blender after subdivision and Solidify, at 24 Hz."""
import bpy,sys,csv,argparse
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wardrobe import ac,read
from cinema import shape
from facing import Facing,skin,coords
from mathutils.bvhtree import BVHTree

def inspect(a):
    ac.GNM_DIR=a.gnm
    w=ac.Playback()
    rows=[]
    mat=bpy.data.materials.new('Shell')
    for pair in a.clips:
        k,_,archive=pair.partition('=')
        folder=a.extra if a.extra and k in ('chair','down','stoop') else a.folder
        b=read(folder/(k+'-body.npz'))
        z=np.load(archive or a.folder/(k+'.npz'),allow_pickle=False)
        names=[key for key in ('robe','belt','veil','mantle') if key+'_vertices' in z]
        fits={}
        for key in names:
            q=z[key+'_faces']
            v=z[key+'_vertices']
            m=shape(key,v[0],q,None,mat,float(z['thickness_m' if key in ('robe','belt') else 'outer_thickness_m']),1)
            fits[key]=(Facing(m),v,m)
        first=0
        peak=0.
        errors=[]
        for i,pose in enumerate(b):
            actor=skin(pose,w.faces)
            row=[k,i]
            for key in names:
                fit,v,m=fits[key]
                m.vertices.foreach_set('co',v[i].ravel())
                m.update()
                try:
                    count,n,move=fit.apply(actor,i)
                    first+=count
                    peak=max(peak,move)
                    hits=BVHTree.FromObject(fit.obj,bpy.context.evaluated_depsgraph_get()).overlap(actor[0])
                    if hits:raise ValueError('final intersections '+str(len(hits)))
                    low=float(coords(fit.mesh)[:,1].min()*1000)
                    if low<0:raise ValueError('render floor '+str(low))
                    row.extend((count,len(hits),round(move,5),round(low,5)))
                except ValueError as err:
                    errors.append((key,i,str(err)))
                    row.extend(('','fail','',''))
            rows.append(row+['']*(14-len(row)))
        print(k,len(b),first,round(peak,3),len(errors),errors[:6],flush=True)
    if any('fail' in r for r in rows):raise ValueError('visible skin contacts')
    with a.report.open('x',encoding='ascii',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','frame']+[name+'_'+field for name in ('robe','belt','outer') for field in ('raw_shell_skin_pairs','resolved_shell_skin_pairs','peak_motion_mm','floor_mm')])
        w.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('clips',nargs='+')
    p.add_argument('--extra',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    inspect(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
