"""Free dependency-small synthetic controls for the same-rest diagnostic.

Extract only a fixed list of pure mathematical function definitions from
the sibling research script, without executing its actual GNM setup.
No model files, network or Blender needed for these controls.
"""
import ast,types,hashlib,time,json,numpy as np
from pathlib import Path
from fractions import Fraction as Q
from math import comb,isqrt
from collections import Counter
root=Path(__file__).resolve().parent
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact")
exec(compile(raw,"exact","exec"),EXACT.__dict__)
T0=time.monotonic()
sub,dot,cross=EXACT.sub,EXACT.dot,EXACT.cross
norm2=EXACT.norm2
INTERVAL_DEPTH=5
source=(root/"probe_walk_same_rest_dressing_transition.py").read_text()
names={"grid","box","sweep_int","tri_q","tube","cp","tlist","shared_static","de_casteljau","dot_poly","cross_poly","shared_chord","rational_geometry"}
nodes=[x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name in names]
assert {x.name for x in nodes}==names and len(nodes)==len(names)
exec(compile(ast.Module(body=nodes,type_ignores=[]),"math definitions","exec"),globals())

ok=[]
def ck(name,got,want):
 assert got==want,(name,got,want)
 ok.append(name)
p=np.array([[0,0,0],[10,0,0],[0,10,0],[0,-10,0],[0,4,0],[0,0,8],[-10,-10,0],[4,0,6],[4,4,0]],dtype=np.int64)
ck('shared_edge_coplanar_opposite',shared_static(p,[0,1,2],[0,1,3]),True)
ck('shared_edge_coplanar_overlap',shared_static(p,[0,1,2],[0,1,4]),False)
ck('shared_edge_noncoplanar',shared_static(p,[0,1,2],[0,1,5]),True)
ck('shared_vertex_disjoint_coplanar',shared_static(p,[0,1,2],[0,6,3]),True)
ck('shared_vertex_overlap_coplanar',shared_static(p,[0,1,2],[0,4,8]),False)
ck('shared_vertex_overlap_noncoplanar',shared_static(p,[0,1,2],[0,7,8]),False)
ck('shared_vertex_disjoint_noncoplanar',shared_static(p,[0,1,2],[0,5,6]),True)
ck('shared_edge_chord_translate',shared_chord(p,p+[1,2,3],[0,1,2],[0,1,3]),True)
ck('shared_edge_overlap_HOLD',shared_chord(p,p,[0,1,2],[0,1,4]),False)
ck('shared_vertex_chord_translate',shared_chord(p,p+[1,2,3],[0,1,2],[0,6,3]),True)
ck('shared_vertex_overlap_HOLD',shared_chord(p,p,[0,1,2],[0,4,8]),False)
a=np.array([[0.,0.,0.],[.10,0.,0.],[0.,.10,0.]],np.float32)
walk_rest=a.copy();E=np.array([[0,1],[0,2],[1,2]]);F=np.array([[0,1,2]])
ck('exact_material_static',rational_geometry(a,a)['pass_all'],True)
ck('exact_material_translation',rational_geometry(a,a+np.array([.001,.001,0],np.float32))['pass_all'],True)
ck('material_stretch_rejected',rational_geometry(a,a*1.2)['pass_all'],False)
ck('endpoint_good_mid_degenerate_rejected',rational_geometry(a,-a)['pass_all'],False)
rng=np.random.default_rng(1)
aa=rng.integers(-20,20,(20,3,3));bb=rng.integers(-20,20,(30,3,3))
A=(aa.min(1),aa.max(1));B=(bb.min(1),bb.max(1));m=2
naive={(i,j) for i in range(len(aa)) for j in range(len(bb)) if np.all(A[0][i]-m<=B[1][j]) and np.all(B[0][j]<=A[1][i]+m)}
ck('sweep_all_exact_oracle',set(sweep_int(A,B,m))==naive,True)
naive2={(i,j) for i in range(len(aa)) for j in range(i+1,len(aa)) if np.all(A[0][i]-m<=A[1][j]) and np.all(A[0][j]<=A[1][i]+m)}
ck('sweep_self_exact_oracle',set(sweep_int(A,A,m,True))==naive2,True)
u=EXACT.xyz(((0,0,0),(20,0,0),(0,20,0)))
v=EXACT.translate(u,(Q(0),Q(0),Q(9)))
ck('tube_9mm_clear',tube(u,u,v,v,8),'CLEAR')
v=EXACT.translate(u,(Q(0),Q(0),Q(801,100)))
ck('tube_band_tie_hold',tube(u,u,v,v,8),'HOLD')
v=EXACT.translate(u,(Q(0),Q(0),Q(79,10)))
ck('tube_below_8_violation',tube(u,u,v,v,8),'VIOLATION')
v=EXACT.translate(u,(Q(0),Q(0),Q(10)));w=EXACT.translate(u,(Q(0),Q(0),Q(-30)))
ck('tube_hidden_cross_violation',tube(u,u,v,w,8),'VIOLATION')
print('CONTROLS',json.dumps({'passed':len(ok),'controls':ok,'elapsed':time.monotonic()-T0}))
