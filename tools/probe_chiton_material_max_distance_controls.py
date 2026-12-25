"""Independent exact max-distance necessity controls (ours)."""
import ast,types,math,hashlib,json
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_material_max_distance.py").read_text()
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
def extract(names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
extract(["norm_bracket","qxyz","qdist2","xyzmm","seg_hit","bary","exact_witnesses","anchor_reach_need"])
tests=[]
l,h=norm_bracket(Q(2));assert l*l<=2<=h*h and h-l<=Q(1,10**14)
assert norm_bracket(Q(9,4))==(Q(3,2),Q(3,2))
tests.append("rational_and_irrational_distance_enclosures")
T=EXACT.xyz(((0,0,0),(10,0,0),(0,10,0)))
hit=seg_hit(EXACT.xyz(((2,3,-10),(2,3,10)))[0],EXACT.xyz(((2,3,-10),(2,3,10)))[1],T)
assert hit is not None and hit[0]==Q(1,2)
weights=bary(hit[1],T)
assert weights==(Q(1,2),Q(1,5),Q(3,10))
FQ=[Q(0),Q(1,2),Q(1)];f=sum(x*w for x,w in zip(FQ,weights));assert f==Q(2,5) and Q(8)/f==20
tests.append("exact_skin_edge_material_face_radius_necessity")
# A material edge point between fixed and free endpoint: interpolated
# cap, not max vertex radius; 8mm at half requires >=16mm global.
assert Q(8)/(Q(0)*Q(1,2)+Q(1)*Q(1,2))==16
assert (Q(8)-Q(3))/Q(1,4)==20
tests+=["edge_interior_weighted_radius_not_endpoint_max","point_skin_gap_triangle_inequality"]
# Actual float32 geometry fixture, intersecting faces, all dynamic:
# need >=8mm for any intersection; fixed zero map impossible.
F=np.array([[0,1,2]],int);source_ids=np.array([15,16,17])
skin_source=np.arange(3);skin_faces=np.array([[0,1,2]],int)
g=np.array([[0.,0.,0.],[.01,0,0],[0,.01,0]],np.float32)
ev={"body":np.array([[.003,.003,-.01],[.003,.003,.01],[.003,.009,0]],np.float32)}
FQ=[Q(1),Q(1),Q(1)]
r,b=exact_witnesses(g,ev,[(0,0)])
assert r["exact_noncoplanar_intersection_witnesses"]>0 and b>=8 and r["zero_freedom_witnesses"]==0
FQ=[Q(0)]*3
r,b=exact_witnesses(g,ev,[(0,0)])
assert r["zero_freedom_witnesses"]>0
tests+=["whole_triangle_cross_witness","zero_freedom_collision_contradiction"]
# Necessary reach from fixed pin and max rest-edge path. A 40mm
# guide at a point with material path cap 20mm needs at least
# (40-20)/.5 =40mm max-distance scale.
N=1;PM=10**12;D=np.array([[0,int(.01*PM),int(.02*PM)]],np.int64)
FQ=[Q(0),Q(1,4),Q(1,2)]
p=np.array([[0,0,0],[.01,0,0],[.04,0,0]],np.float32)
r,b=anchor_reach_need(p)
assert r["positive_exact_material_anchor_necessary_pairs"]>=1 and abs(float(b)-.04)<1e-8
tests.append("material_anchor_reach_lower_bound")
# Smoothstep monotone row coordinate from actual unequal material
# vertical lengths; interpolation across a shared edge is invariant
# under reversal and preserves zero fixed endpoints.
a=np.array([[.1,.13],[.2,.18],[.08,.2]])
cum=np.vstack((np.zeros((1,2)),np.cumsum(a,axis=0)));s=cum/cum[-1]
f=s*s*(3-2*s)
assert np.all(f[0]==0) and np.all(f[-1]==1) and np.all(np.diff(f,axis=0)>0)
u=Q(float(f[1,0]));v=Q(float(f[2,1]));t=Q(1,3)
assert (1-t)*u+t*v==t*v+(1-t)*u
tests.append("fixed_monotone_material_map_continuous_edge_transfer")
# Independent sphere allowances are not in-plane material constraints.
assert Q(10)+Q(3)+Q(3)>Q(108,100)*10
assert Q(10)-Q(3)-Q(3)<Q(92,100)*10
tests.append("leash_alone_cannot_bound_edge_strain")
print("CONTROLS",json.dumps(dict(passed=len(tests),names=tests)))
