"""Resolve short-range skin contact on Blender's actual two-sided wool."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

def skin(p,q):
    return BVHTree.FromPolygons(p.tolist(),q.tolist(),all_triangles=True),p,q

def coords(m):
    v=np.empty(3*len(m.vertices),np.float32)
    m.vertices.foreach_get('co',v)
    return v.reshape(-1,3)

def object_of(m):
    return next(o for o in bpy.context.scene.objects if o.data==m)

class Facing:
    """Carry both faces of a solidified quad together, including at the cuff."""
    def __init__(self,mesh):
        self.source=object_of(mesh)
        self.source.hide_render=True
        self.depth=float(self.source.modifiers[-1].thickness)
        g=bpy.context.evaluated_depsgraph_get()
        self.mesh=m=bpy.data.meshes.new_from_object(self.source.evaluated_get(g),depsgraph=g)
        self.obj=bpy.data.objects.new('Dressed surface',m)
        bpy.context.collection.objects.link(self.obj)
        n=len(m.vertices)//2
        self.n=n
        f=np.empty(len(m.loops),np.int32)
        m.loops.foreach_get('vertex_index',f)
        self.quads=f.reshape(-1,4)%n
        e=np.empty(2*len(m.edges),np.int32)
        m.edges.foreach_get('vertices',e)
        a,b=e.reshape(-1,2).T
        h=(a<n)&(b<n)
        self.a,self.b=np.r_[a[h],b[h]],np.r_[b[h],a[h]]
        self.degree=np.bincount(self.a,minlength=n).clip(1)
    def apply(self,body,frame):
        body,points,tri=body
        g=bpy.context.evaluated_depsgraph_get()
        base=coords(self.source.evaluated_get(g).data)
        n=self.n
        assert len(base)==2*n
        centre=.5*(base[:n]+base[n:])
        half=.5*(base[:n]-base[n:])
        if abs(np.max(np.linalg.norm(half,axis=1))-.5*self.depth)>.0001:
            raise ValueError('Solidify vertex correspondence changed')
        shift=np.zeros_like(centre)
        a,b=self.a,self.b
        first=None
        for j in range(17):
            p=base.copy()
            p[:n]+=shift
            p[n:]+=shift
            self.mesh.vertices.foreach_set('co',p.ravel())
            self.mesh.update()
            g=bpy.context.evaluated_depsgraph_get()
            mesh=BVHTree.FromObject(self.obj,g)
            hits=mesh.overlap(body)
            if first is None:first=len(hits)
            if not hits:
                return first,j,float(np.linalg.norm(shift,axis=1).max())*1000.
            ids=np.unique(self.quads[np.array(hits)[:,0]])
            move=np.zeros_like(shift)
            for i in ids:
                x=centre[i]+shift[i]
                y,normal,_,_=body.find_nearest(x)
                delta=np.dot(x-y,normal)
                dist=abs(np.dot(half[i],normal))
                move[i]=np.asarray(normal)*np.clip(.00052+dist-delta,.00028,.003)
            if j>=4:
                # When a face spans a fingertip, closest normals at its
                # corners can point away from one another. Honour the
                # supporting plane of the unsmoothed, fitted garment.
                if j==4:
                    m=self.source.data
                    guide=BVHTree.FromPolygons(coords(m).tolist(),[tuple(f.vertices) for f in m.polygons])
                load=np.zeros(n)
                impulse=np.zeros_like(move)
                for fa,fb in hits:
                    corners=self.quads[fa]
                    material=centre[corners]+shift[corners]
                    u=points[tri[fb]]
                    t=u.mean(0)
                    anchor,_,_,r=guide.find_nearest(t)
                    if r<1.e-7:continue
                    direction=(np.asarray(anchor)-t)/r
                    depth=np.max(u@direction)-np.min(material@direction)+self.depth*.5+.00035
                    impulse[corners]+=direction*np.clip(depth,.0003,.004)
                    load[corners]+=1.
                move[ids]=impulse[ids]/load[ids,None].clip(1)
            # Distribute pressure to the surrounding stitches while
            # maintaining the two opposite faces at full separation.
            z=move
            for it in range(2):
                nbr=np.stack([np.bincount(a,weights=z[b,h],minlength=n) for h in range(3)],1)/self.degree[:,None]
                z=.72*nbr+.28*z
                z[ids]+=.56*move[ids]
            shift+=z
        raise ValueError('visible skin contact at frame '+str(frame)+' pairs '+str(len(hits)))
