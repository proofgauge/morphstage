"""Test the exact diagonal (0,2) used by the preview rasterizer."""
from pathlib import Path
import ctypes as ct
import numpy as np

lib = ct.CDLL(str(Path(__file__).with_name('contact.so')))
ptr = ct.c_void_p
lib.make_tree.argtypes = (ct.c_int,ptr)
lib.make_tree.restype = ptr
lib.release.argtypes = (ptr,)
lib.release.restype = None
lib.refit.argtypes = (ptr,ptr)
lib.refit.restype = None
lib.audit.argtypes = (ptr,ptr,ptr,ct.c_int)
lib.audit.restype = ct.c_int


def triangles(faces):
    faces = np.asarray(faces)
    if (faces.ndim != 2 or len(faces) == 0 or faces.shape[1] not in (3, 4)
            or faces.dtype.kind not in "iu" or faces.min() < 0
            or faces.max() > np.iinfo(np.int32).max):
        raise ValueError('expected indexed triangles or quads')
    if faces.shape[1] == 3:
        return np.ascontiguousarray(faces,np.int32)
    return np.ascontiguousarray(faces[:,[0,1,2,0,2,3]].reshape(-1,3),np.int32)


class Surface:
    def __init__(self, faces):
        self.tree = None
        self.v = None
        self.faces = triangles(faces).copy()
        self.max_index = self.faces.max()
        self.tree = lib.make_tree(len(self.faces),self.faces.ctypes.data)

    def update(self, points):
        v = np.ascontiguousarray(points,np.float32)
        if v.shape[1:]!=(3,) or len(v)<=self.max_index or not np.isfinite(v).all():
            raise ValueError('bad vertices')
        self.v = v
        lib.refit(self.tree,self.v.ctypes.data)
        return self

    def hits(self, other, cap=0):
        if self.v is None or other.v is None:
            raise ValueError('update both meshes first')
        ids = np.empty((cap,2),np.int32)
        n = lib.audit(self.tree,other.tree,ids.ctypes.data,cap)
        return n,ids[:n]

    def __del__(self):
        if self.tree:
            lib.release(self.tree)


def seat(height):
    v = np.array([[x,y,z] for y in [height-.04,height] for x,z in
                  [(-.245,-.592),(.245,-.592),(.245,-.290),(-.245,-.290)]])
    f = np.array([(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
    return v,f,None


class Audit:
    def __init__(self):
        self.meshes = {}

    def frame(self, parts, debug=False):
        tab = {}
        seen = {}
        for name,(v,f,uv) in parts.items():
            if name not in self.meshes or not np.array_equal(self.meshes[name].faces,triangles(f)):
                self.meshes[name] = Surface(f)
            x = self.meshes[name].update(v)
            tab[name+'_floor_mm'] = round(float(x.v[:,1].min())*1000,4)
            if name not in ('body','seat'):
                seen[name] = x
            for key,y in seen.items():
                count,pairs = x.hits(y,10000 if debug else 0)
                tab[name+'_'+key+'_pairs'] = count
                if count and debug:
                    indices = x.faces[pairs[:,0]]
                    other = y.faces[pairs[:,1]]
                    print(name,key,count,'ids',indices.min(),indices.max(),other.min(),other.max(),
                          'xyz',x.v[indices].min((0,1)).round(3),x.v[indices].max((0,1)).round(3))
            seen[name] = x
        return tab
