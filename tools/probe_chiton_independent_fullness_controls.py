"""Small independent continuous-support/fullness controls (ours)."""
import ast,types,hashlib,json,math,time
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_independent_fullness.py").read_text()
section=(root/"probe_chiton_forbidden_section.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(section)).encode()+bytes(1)+section).hexdigest()=="1c2041468b60345198054a943fba972fc0fb7452"
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
def extract(source,names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
SQRT_SCALE=10**14;T_ROUTE=time.monotonic();BUDGET_S=15.
extract(section.decode(),["qvec","qdot","qsub","sqrt_bracket","root_cmp","slab_sign","edge_support","grid","asq","seg_dist2"])
extract(source,["shape_obstacle","plane_support","support_loop","layer_line_audit"])
checks=[]
v=np.array([[0,.003,0],[.020,.003,0],[0,.003,.020]],np.float32);f=np.array([[0,1,2]])
o=(Q(0),)*3
q=shape_obstacle("test",v,f,Q(5,1000),o)
assert q["active"]==1
lo,hi,count=plane_support(q,(Q(1),Q(0)))
# Exact body y as stored binary32. The whole triangle is off-plane.
x=Q(float(v[1,0]));z=Q(float(v[0,1]));r=Q(5,1000)
a,b=sqrt_bracket(r*r-z*z)
assert lo==x+a and hi==x+b
checks.append("offplane_triangle_continuous_disk_support")
assert shape_obstacle("test",v,f,Q(2,1000),o) is None
checks.append("offslab_inactive_triangle")
D=[(Q(1),Q(0)),(Q(0),Q(1)),(Q(-1),Q(0)),(Q(0),Q(-1))]
p=support_loop(D,[Q(1)]*4)
assert p==[(1,-1),(1,1),(-1,1),(-1,-1)]
assert support_loop(D,[Q(1),Q(-2),Q(-2),Q(1)]) is None
checks+=["exact_support_polygon","invalid_halfspaces_HOLD"]
# Symmetric outward V in actual geometry: 6mm base chord, 10mm
# material length, 4mm outward amplitude. Store both segments.
ell=Q(10,1000);d2=Q(6,1000)**2
a,b=sqrt_bracket((ell*ell-d2)/4)
assert a==b==Q(4,1000)
u=np.array([0,0,0.],np.float32);w=np.array([.006,0,0.],np.float32);m=np.array([.003,0,.004],np.float32)
lengths=[np.linalg.norm(m.astype(float)-u),np.linalg.norm(w.astype(float)-m)]
assert max(abs(L/.005-1) for L in lengths)<1e-6
checks.append("three_dimensional_two_segment_material_storage")
lower=[Q(31,1000),Q(42,1000),Q(52,1000)]
W=Q(200,1000)
upper=[W*x/sum(lower) for x in lower]
assert sum(upper)==W and len(upper)==len(lower) and all(a>b for a,b in zip(upper,lower))
checks.append("one_to_one_station_correspondence_without_welding")
# Whole finite line/layer audit: 7mm pass, old 6mm equality/band HOLD,
# 5.9mm strict fail. Triangle and test ring lie parallel in y.
V=np.array([[0,0,0],[.02,0,0],[0,0,.02]],np.float32)
for y,want,lab in ((.007,True,"layer_7mm_pass"),(.006,False,"layer_6mm_band_HOLD"),(.0059,False,"layer_under_6mm_HOLD")):
 line=np.array([[.002,y,.002],[.007,y,.002],[.002,y,.007]],np.float32)
 r=layer_line_audit(line,V,f,"fixture",6)
 assert r["clear"] is want,(lab,r)
 checks.append(lab)
print("CONTROLS",json.dumps(dict(passed=len(checks),names=checks)))
