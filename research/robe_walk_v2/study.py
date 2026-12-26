"""Render either the matching grey plate or a whole tracking shot in Cycles CPU."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plate
from plate import mesh, binding
from cut import band, tie, panel_faces
from loom import Porter, at, pattern, edges, ring, HEM
from walk import soft

SHEETS,_,FACES=pattern()
BORDERS=list(edges(SHEETS))


def sash(p,r,f):
    cloth=band(p,r)
    local=(cloth-p[0])@r[0]
    local[:,:,0]*=.955
    local[:,:,2]=.021+(local[:,:,2]-.021)*.922
    buckle,tail=tie(p,r,f)
    shift=r[0]@np.array([.014,0.,-.016])
    u=np.linspace(0.,1.,len(tail))
    tail+=np.outer(.048*soft(.06,1.,u),r[0][:,2])[:,None]
    return local@r[0].T+p[0],buckle+shift,tail+shift


def tucked(robe,p,r):
    # The render sash has finite thickness. Ease the solver's gathered
    # folds under its inner face. No change to the shoulder or free hem.
    cloth=(robe-p[0])@r[0]
    x,y,z=cloth.T
    radius=np.hypot(x,z-.021)
    gather=soft(.009,.069,y)*soft(.188,.147,y)
    scale=1.-gather*np.maximum(0.,1.-.176/np.maximum(radius,.001))
    cloth[:,0]*=scale
    cloth[:,2]=.021+(z-.021)*scale
    return cloth@r[0].T+p[0]


def pose(w,robe,f,offset,skin,wool):
    p,r=at(w,f)
    robe=tucked(robe,p,r)
    mesh('GNM Body',w.skin(p,r),w.faces.tolist(),skin,offset,1)
    mesh('Tunic',robe,FACES.tolist(),wool,offset,2,.0045)
    for name,idx in zip(('Slit','Right cuff','Left cuff','Hem'),BORDERS):
        binding(name,robe[idx],.0036,wool,offset)
    binding('Hemstitch',.53*robe[ring(SHEETS,HEM-1)]+.47*robe[BORDERS[-1]],.0017,wool,offset)
    wrap,knot,end=sash(p,r,f)
    for data,name,closed,t in [(wrap,'Sash',True,.006),(end,'Return',False,.0035)]:
        mesh(name,data.reshape(-1,3),panel_faces(*data.shape[:2],closed),wool,offset,2,t)
    for row in (0,-1):
        binding('Selvedge',wrap[row],.0032,wool,offset)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,
        location=offset+Vector((knot[2],knot[0],knot[1])))
    ob=bpy.context.object
    ob.name='Sash knot'
    ob.scale=(.029,.039,.030)
    ob.rotation_euler[0]=-.35
    ob.data.materials.append(wool)
    for poly in ob.data.polygons:
        poly.use_smooth=True


def camera(az):
    a=math.radians(az)
    plate.LATERAL=Vector((math.cos(a),math.sin(a),0))
    plate.FRONT=Vector((math.sin(a),-math.cos(a),0))


def render(cache,dest,walker=Porter,angle=21,proof=False):
    camera(angle)
    # Reuse the 01 staging, including the exact orthographic projection,
    # lights, standing positions and exposure. Change only the subject.
    plate.Walker=walker
    def put(*args):
        pose(*args)
        if proof:
            bpy.context.scene.cycles.samples=6
    plate.pose=put
    plate.render(cache,dest)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    render(Path(args[0]),Path(args[1]),angle=float(args[2]) if len(args)>2 else 21,
           proof='proof' in args)
