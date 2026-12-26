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
from loom import Porter, at, pattern, edges, ring, HEM, HALF, SLIT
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


def garment(w,robe,p,r):
    cloth=tucked(robe,p,r)
    if not getattr(w,'finish_edges',False):
        return cloth
    # Release sharp folds under the arms and over the sash before adding
    # thickness. Leave the neckline, shoulder seams and skirt untouched.
    s=SHEETS
    u=s[:,6:22,1:-1]
    strength=np.where(np.arange(6,22)<14,.28,.45)[None,:,None,None]
    for _ in range(2):
        mid=cloth[u]
        nearby=(cloth[s[:,6:22,2:]]+cloth[s[:,6:22,:-2]]+
                cloth[s[:,5:21,1:-1]]+cloth[s[:,7:23,1:-1]])*.25
        cloth[u]=mid+strength*(nearby-mid)
        for c in BORDERS[1:3]:
            line=cloth[c]
            cloth[c]+=.15*(.5*(np.roll(line,1,axis=0)+np.roll(line,-1,axis=0))-line)
    # The seam and turned opening are inextensible along their polylines.
    # Project length errors onto the tangent differences. The neck endpoints
    # stay fixed and neither sleeve is attached to an arm bone.
    paths=[s[0,0,HALF-SLIT::-1],s[0,0,HALF+SLIT:]]+[np.r_[c,c[0]] for c in BORDERS[1:3]]
    for _ in range(8):
        for path,goal in zip(paths,(.357,.357,.580,.580)):
            d=np.diff(cloth[path],axis=0)
            lengths=np.linalg.norm(d,axis=1)
            tangent=d/lengths[:,None]
            grad=np.zeros_like(cloth)
            grad[path[1:]]+=tangent
            grad[path[:-1]]-=tangent
            if path[0]!=path[-1]:
                grad[path[0]]=0
            cloth+=grad*((goal-lengths.sum())/np.sum(grad*grad))
    return cloth


def seat_feet(body,vertices):
    # Subdivision can lift a grounded vertex a fraction of a millimetre.
    # Read each actual evaluated sole and compensate its support patch only.
    graph=bpy.context.evaluated_depsgraph_get()
    mesh=body.evaluated_get(graph).data
    flat=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',flat)
    coords=flat.reshape(-1,3)
    adjusted=vertices.copy()
    for sign in (-1,1):
        lowest=coords[sign*coords[:,1]>0,2].min()
        # First airborne sample is over 2 mm clear of the ground.
        if abs(lowest)<.0005:
            mask=(sign*vertices[:,0]>0)&(vertices[:,1]<.13)
            adjusted[mask,1]-=float(lowest)*soft(.130,.040,vertices[mask,1])
    body.data.vertices.foreach_set('co',np.ascontiguousarray(adjusted[:,[2,0,1]],np.float32).ravel())
    body.data.update()


def pose(w,robe,f,offset,skin,wool,body=None):
    p,r=at(w,f)
    robe=garment(w,robe,p,r)
    vertices=w.skin(p,r)
    if body is None:
        body=mesh('GNM Body',vertices,w.faces.tolist(),skin,offset,1)
    else:
        body.data.vertices.foreach_set('co',np.ascontiguousarray(vertices[:,[2,0,1]],np.float32).ravel())
        body.data.update()
    if getattr(w,'finish_edges',False):
        seat_feet(body,vertices)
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
    return body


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
