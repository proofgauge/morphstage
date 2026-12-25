"""Small mathematical controls for subdivision/material chart (ours)."""
import ast,types,math,hashlib,json,bisect
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_subdivided_upper_surface.py").read_text()
prior=(root/"probe_chiton_forbidden_section.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(prior)).encode()+bytes(1)+prior).hexdigest()=="1c2041468b60345198054a943fba972fc0fb7452"
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
def extract(source,names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
extract(prior.decode(),["qvec","qdot","qsub"])
extract(source,["ceilq","lerp32","chain","sample_chain","midcolumn","shared_static"])
checks=[]
mean=Q(40,1000);ds=Q(207,1000);ell=Q(328,1000)
n=ceilq(ds/mean)
assert n==6 and ds/n<=mean and ds/(n-1)>mean and sum([ell/(2*n)]*(2*n))==ell
checks.append("minimum_fixed_subdivision_preserves_original_cell_material")
a=np.array([0.,0.,0.],np.float32);b=np.array([.207,0.,0.],np.float32)
assert np.array_equal(lerp32(a,b,Q(0)),a) and np.array_equal(lerp32(a,b,Q(1)),b)
assert len(np.unique([lerp32(a,b,Q(i,n)) for i in range(n+1)],axis=0))==n+1
checks.append("stored_anchor_endpoints_unchanged")
W=Q(1)
p=np.array([[0.,0.,0.],[.4,.1,0],[.8,.1,0]],np.float32)
C=chain(p,[Q(2,5),Q(3,5)])
q=sample_chain(C,[Q(0),Q(2,5),Q(1)])
assert np.array_equal(p,q)
checks.append("material_corners_exact")
# Same local seam subdivisions at differently offset material coordinates.
front=Q(1,5);back=Q(1,4);length=Q(1,3)
local={Q(0),Q(1,10),length}
xf={front+x for x in local};xb={back+x for x in local}
assert sorted(x-front for x in xf)==sorted(x-back for x in xb) and xf!=xb
checks.append("paired_local_seam_not_global_x")
H=1.
t=np.array([0.,.6,0.],np.float32);b=np.array([0.,0.,0.],np.float32)
m=midcolumn(t,b,np.array([1.,0.,0.]))
assert abs(float(np.linalg.norm(m-t)+np.linalg.norm(m-b))-H)<1e-10 and m[0]>0
checks.append("column_material_length_geometric_seed")
V=np.array([[0,0,0],[1,0,0],[0,1,0],[0,-1,0],[1,1,0]],np.int64)
assert shared_static(V,[0,1,2],[0,1,3])
assert not shared_static(V,[0,1,2],[0,1,4])
checks+=["shared_edge_opposite_sides_clear","shared_edge_same_side_overlap_HOLD"]
# Numerical face-area gradient direction independent of the mesh
# algorithm: move one free vertex deterministically toward rest area.
t=np.array([[0.,0.,0.],[1.,0.,0.],[0.,2.,0.]])
n=np.cross(t[1]-t[0],t[2]-t[0]);area=np.linalg.norm(n)/2;n/=np.linalg.norm(n)
g=.5*np.cross(t[0]-t[1],n) # vertex 2 gradient
v0=t[2]-(area-.5)/float(g@g)*g
A=.5*np.linalg.norm(np.cross(t[1]-t[0],v0-t[0]))
assert abs(A-.5)<1e-12
checks.append("single_free_vertex_area_constraint_sign")
print("CONTROLS",json.dumps(dict(passed=len(checks),names=checks)))
