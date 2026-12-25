"""Independent small controls for the continuous forbidden section.

The actual GNM benchmark is separate; this extracts only audited
geometric functions and uses our own rational fixtures.
"""
import ast,types,hashlib,json,math,random
from collections import defaultdict,Counter
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_forbidden_section.py").read_text()
names={"qvec","qdot","qsub","qcross","qscale","qsum","sqrt_bracket","root_cmp","slab_sign","edge_support","slab_components","component_edges","support","component_boxes","isolation","controls"}
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
assert set(n.name for n in nodes)==names
SQRT_SCALE=10**14
exec(compile(ast.Module(body=nodes,type_ignores=[]),"support functions","exec"),globals())
tests=controls()
rng=random.Random(8213)
tri_count=0;point_checks=0
# Independent barycentric samples verify that no actual disk in the
# sampled exact triangle violates its continuous support interval upper
# bound; these are regression controls, not a proof by dense sampling.
for j in range(48):
 tri=[tuple(Q(rng.randrange(-12,13),4) for _ in range(3)) for k in range(3)]
 d=(Q(rng.randrange(-4,5)),Q(rng.randrange(-4,5)),Q(0))
 if d==(0,0,0):d=(Q(1),Q(0),Q(0))
 w2=qdot(d,d);rad=Q(1)
 x=[qdot(d,p) for p in tri]
 bds=[edge_support(tri[a][2],tri[b][2],x[a],x[b],Q(1),w2,rad) for a,b in ((0,1),(1,2),(2,0))]
 bds=[s for s in bds if s is not None]
 if not bds:continue
 hi=max(s[1] for s in bds);tri_count+=1
 for a in range(17):
  for b in range(17-a):
   c=16-a-b
   p=tuple((a*tri[0][k]+b*tri[1][k]+c*tri[2][k])/16 for k in range(3))
   if abs(p[2])>rad:continue
   residual=hi-qdot(d,p)
   assert residual>=0 and residual*residual>=w2*(rad*rad-p[2]*p[2]),(j,a,b,residual)
   point_checks+=1
assert tri_count>=30 and point_checks>=1000
def set_geometry(points,faces):
 global v,f,VQ
 VQ={i:tuple(map(Q,p)) for i,p in enumerate(points)}
 v=np.array(points,float);f=np.asarray(faces,np.int64)
 return dict(o=(Q(0),)*3,n=(Q(0),Q(0),Q(1)),n2=Q(1),U=(Q(1),Q(0),Q(0)),W=(Q(0),Q(1),Q(0)),u2=Q(1),w2=Q(1),z={k:p[2] for k,p in VQ.items()})
P=set_geometry([(0,0,-2),(0,1,2),(2,0,0),(-2,0,0),(2,1,Q(1,2)),(3,0,0),(10,0,0),(11,0,0),(10,1,0),(0,0,2),(1,0,2),(0,1,2)],
 [(0,1,2),(0,1,3),(2,4,5),(6,7,8),(9,10,11)])
groups,key=slab_components(P,Q(1),[0,1])
assert sorted(sorted(x) for x in groups.values())==[[0,1,2],[3]]
boxes=component_boxes(P,groups,Q(1))
ok,rows=isolation(P,key,groups,boxes)
assert ok and len(rows)==1 and rows[0]["certified_lower_gap_mm"]>0
tests.append("edge_and_vertex_slab_connectivity_offslab_excluded_and_far_group_isolated")
for shift,want in ((Q(39,10),False),(Q(4),False),(Q(41,10),True)):
 P=set_geometry([(0,0,0),(2,0,0),(0,2,0),(shift,0,0),(shift+2,0,0),(shift,2,0)],[(0,1,2),(3,4,5)])
 groups,key=slab_components(P,Q(1),[0])
 assert len(groups)==2
 good,rows=isolation(P,key,groups,component_boxes(P,groups,Q(1)))
 assert good==want and rows[0]["separated"]==want,(shift,good,rows)
tests+=["overlap_between_unshared_pieces_HOLD","exact_touch_between_unshared_pieces_HOLD","separated_between_unshared_pieces_certified"]
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="seg_dist2"]
exec(compile(ast.Module(body=nodes,type_ignores=[]),"exact distance","exec"),globals())
tri=EXACT.xyz(((0,0,0),(20,0,0),(0,20,0)))
for label,a,b,want in [
 ("parallel",(2,2,9),(7,2,9),81),("piercing",(4,5,-10),(4,5,10),0),
 ("coplanar",(-10,5,0),(30,5,0),0),("parallel_crossing",(-10,5,9),(30,5,9),81),
 ("outside_vertex",(-3,-4,0),(-5,-4,0),25),("exact_8mm_tie",(2,2,8),(7,2,8),64),
 ("under_8mm",(2,2,"7.9"),(7,2,"7.9"),Q(79,10)**2)]:
 assert seg_dist2(tuple(map(Q,a)),tuple(map(Q,b)),tri)==want
 tests.append(label)
print("CONTROLS",json.dumps(dict(passed=len(tests),names=tests,synthetic_triangles=tri_count,exact_barycentric_disk_checks=point_checks)))
