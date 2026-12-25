"""Independent route-predicate and graph-optimality controls (ours)."""
import ast,types,hashlib,json,math,heapq,time,itertools
from collections import defaultdict
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
root=Path(__file__).resolve().parent
prior=(root/"probe_chiton_forbidden_section.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(prior)).encode()+bytes(1)+prior).hexdigest()=="1c2041468b60345198054a943fba972fc0fb7452"
source=(root/"probe_chiton_shoulder_route.py").read_text()
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
def extract(source,names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
SQRT_SCALE=10**14;LENGTH_UNIT=10**9;BAND_MM=Q(801,100);MAX_EXACT_PAIR=30000
extract(prior.decode(),["sqrt_bracket","seg_dist2","asq","grid"])
extract(source,["length_bounds","shortest","exact_route_predicate","chord_lower_bound","no_line_crossings"])
names=[]
# Stored integer coordinate scale of 100k means one grid tick .01mm.
scale=100000
skin=np.array([[0,0,0],[2000,0,0],[0,2000,0]],np.int64)
tri=np.array([[0,1,2]],np.int64)
lo=skin[tri].min(1);hi=skin[tri].max(1)
def pred(label,a,b,want,ends=(),limit=0,deg=False):
 p=np.asarray(a,np.int64);q=np.asarray(b,np.int64)
 stats=dict(broadphase_pairs=0,exact_pairs=limit,aabb_distance_culled=0,blocked_pair_lt8=0,blocked_pair_band=0,degenerate_pairs=0)
 S=skin if not deg else np.zeros_like(skin)
 got,blocked=exact_route_predicate(p,q,S,tri,scale,S[tri].min(1),S[tri].max(1),stats,time.monotonic()+5.)
 assert got is want and blocked==set(ends),(label,got,blocked,stats)
 names.append(label);return stats
pred("parallel_9mm", (200,200,900),(700,200,900),True)
pred("8mm_equality_HOLD",(200,200,800),(700,200,800),False,(0,1))
pred("8_01mm_band_equality_HOLD",(200,200,801),(700,200,801),False,(0,1))
pred("8_02mm_pass",(200,200,802),(700,200,802),True)
pred("7_9mm_bad_endpoint",(200,200,790),(200,200,950),False,(0,))
pred("interior_piercing_endpoints_clear",(400,500,-1000),(400,500,1000),False)
s=pred("exact_AABB_diagonal_lower_bound",(-600,-600,0),(-600,-700,0),True)
assert s["aabb_distance_culled"]==1
pred("candidate_resource_HOLD",(200,200,800),(700,200,800),None,limit=MAX_EXACT_PAIR)
pred("degenerate_candidate_HOLD",(100,100,100),(200,200,200),False,deg=True)
names.append("length_3_4_5_exact")
assert length_bounds((0,0,0),(300,400,0),scale)==(5000000,5000000)
a,b=length_bounds((0,0,0),(1,1,0),scale)
assert a*a*scale**2<=2*LENGTH_UNIT**2<=b*b*scale**2 and b-a==1
names.append("irrational_length_bracket")
w=chord_lower_bound(np.array([400,500,-1000]),np.array([400,500,1000]),skin,tri,scale,lo,hi)
assert w["actual_noncoplanar_chord_skin_hits"]==1 and w["lower_bound_witness_parameter"]==.5
assert abs(w["global_material_path_lower_bound_mm"]-2*math.sqrt(164))<1e-10
names.append("actual_crossing_witness_global_lower_bound")
# Independent exhaustive simple path enumeration of a tiny weighted
# graph. Removing only exact invalid edges/nodes preserves an optimistic
# lower bound; the final fully known path closes the graph bracket.
E=[(0,1),(1,3),(0,2),(2,3),(1,2),(2,4),(4,3)]
W=[2,2,3,4,1,9,9]
A=defaultdict(list)
for i,(p,q) in enumerate(E):A[p].append((q,i));A[q].append((p,i))
def exhaustive(blocked_edges,blocked_nodes):
 best=None
 for count in range(0,4):
  for mid in itertools.permutations([1,2,4],count):
   nodes=(0,*mid,3)
   if any(i in blocked_nodes for i in nodes):continue
   total=0
   for a,b in zip(nodes,nodes[1:]):
    ids=[e for j,e in A[a] if j==b and e not in blocked_edges]
    if not ids:break
    total+=min(W[e] for e in ids)
   else:best=total if best is None else min(best,total)
 return best
for be in (set(),{1},{1,2},{0,2}):
 for bn in (set(),{1},{2},{1,2}):
  nodes,edges=shortest(A,W,be,bn,0,3)
  got=None if edges is None else sum(W[e] for e in edges)
  assert got==exhaustive(be,bn),(be,bn,got)
names.append("16_exact_exhaustive_small_graph_shortest_controls")
r0=np.array([[0.,0.,0.],[-.01,0,0],[-.01,-.01,0],[0,-.01,0]],np.float32)
r1=np.array([[.04,0.,0.],[.05,0,0],[.05,-.01,0],[.04,-.01,0]],np.float32)
r2=r1+np.array([0,0,.1],np.float32)
p=np.array([[0,0,0],[.02,.02,0],[.04,0,0]],np.float32)
assert no_line_crossings(p,[r0,r1,r2])["clear"]
names.append("own_ring_endpoint_only_pass")
p=np.array([[0,0,0],[-.01,0,0],[.02,.02,0],[.04,0,0]],np.float32)
assert not no_line_crossings(p,[r0,r1,r2])["clear"]
names.append("shared_ray_overlap_HOLD")
p=np.array([[0,0,0],[.03,.03,0],[.01,.03,0],[.04,0,0]],np.float32)
assert not no_line_crossings(p,[r0,r1,r2])["clear"]
names.append("nonadjacent_self_cross_HOLD")
print("CONTROLS",json.dumps(dict(passed=len(names),names=names)))
