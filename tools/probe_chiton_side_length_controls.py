"""Independent exact side-route predicates/length controls (ours)."""
import ast,types,hashlib,json,math,time
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_side_length.py").read_text()
prior=(root/"probe_chiton_forbidden_section.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(prior)).encode()+bytes(1)+prior).hexdigest() =="1c2041468b60345198054a943fba972fc0fb7452"
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact");exec(compile(raw,"exact","exec"),EXACT.__dict__)
def extract(source,names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
STEP0=.008;LIMIT_NODES=7000;LIMIT_EDGES=64000;LIMIT_PAIRS=36000
POLY_STEPS=96;VERTICAL_SIGN_EPS_M=1e-6;TURN_SCREEN_DEG=60.
extract(prior.decode(),["seg_dist2","asq"])
extract(source,["side_grid","predicate","cubic_points","arc_length","smoothness_line"])
checks=[]
a=np.array([.1,1.,0],np.float32);b=np.array([.1,.6,0],np.float32);out=np.array([1.,0.,0.])
p,E,start,goal,xs,ey,meta=side_grid(a,b,out,.1)
assert np.array_equal(p[start],a) and np.array_equal(p[goal],b)
assert all(u%len(xs)<=v%len(xs) for u,v in E)
checks.append("fixed_endpoint_non_decreasing_guide_graph")
# Scale 100k means one integer .01mm. Use skin and layer cases
# on an exact triangle in z=0, with known distances and bands.
scale=100000;V=np.array([[0,0,0],[2000,0,0],[0,2000,0]],np.int64);F=np.array([[0,1,2]])
def pred(a,b,gap,want,rings=(),allowed_start=None,allowed_goal=None):
 obs=[("skin" if gap==8 else "retained_lower",V,F,gap,V[F].min(1),V[F].max(1))] if gap else []
 s=dict(broadphase_pairs=0,exact_pairs=0,aabb_culled=0,degenerate=0,body_blocked=0,layer_blocked=0,opening_blocked=0)
 a,b=np.array(a,np.int64),np.array(b,np.int64)
 got,ends=predicate(a,b,obs,rings,allowed_start,allowed_goal,scale,s,time.monotonic()+3)
 assert got is want,(a,b,gap,got,s)
for gap in (8,6):
 pred((200,200,gap*100+2),(700,200,gap*100+2),gap,True)
 pred((200,200,gap*100+1),(700,200,gap*100+1),gap,False)
 pred((400,500,-1000),(400,500,1000),gap,False)
checks+=["body_8_02_pass_8_01_HOLD_and_piercing","layer_6_02_pass_6_01_HOLD_and_piercing"]
ring=np.array([[0,0,0],[0,100,0],[-100,100,0],[-100,0,0]],np.int64)
pred((0,0,0),(100,0,0),0,True,[("own_arm",ring)],asq(ring[0],scale),None)
pred((0,0,0),(0,100,0),0,False,[("own_arm",ring)],asq(ring[0],scale),None)
pred((-200,50,0),(100,50,0),0,False,[("other_arm",ring)],None,None)
checks+=["allowed_contact_at_own_anchor","shared_ray_overlap_rejected","unrelated_ring_crossing_rejected"]
A=np.array([0.,.15,0.]);B=np.array([0.,0.,0.]);ta=np.array([0.,-1.,0.]);tb=np.array([-1.,1.,0.]);tb/=np.linalg.norm(tb)
lengths=[arc_length(cubic_points(A,B,ta,tb,t)) for t in np.linspace(0,.687,20)]
assert all(x<=y+1e-14 for x,y in zip(lengths,lengths[1:]))
target=.4;lo,hi=0.,.687
for _ in range(56):
 m=(lo+hi)/2
 if arc_length(cubic_points(A,B,ta,tb,m))<target:lo=m
 else:hi=m
p=cubic_points(A,B,ta,tb,(lo+hi)/2)
assert np.array_equal(p[0],A) and np.array_equal(p[-1],B) and abs(arc_length(p)-target)<1e-12
checks.append("single_material_arclength_root_fixed_endpoints")
# Smooth descending to ascending semicircle with no angular kink;
# sharp reversal plus zigzag is a negative geometric screen.
t=np.linspace(np.pi,0,25)
smooth=np.column_stack([.04*np.cos(t),-.04*np.sin(t),np.zeros_like(t)])
assert smoothness_line(smooth,smooth[-1],out)["pass_screen"]
bad=np.array([[0,1,0],[0,.9,0],[0,1,0],[0,.8,0]],float)
assert not smoothness_line(bad,bad[-1],out)["pass_screen"]
checks+=["numerical_one_return_fold_screen","abrupt_and_repeated_reversal_HOLD"]
print("CONTROLS",json.dumps(dict(passed=len(checks),names=checks)))
