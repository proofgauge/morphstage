"""Independent arithmetic and arc-partition controls (ours, no model)."""
import ast,hashlib,json,math
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parent
source=(root/"probe_chiton_boundary_material_graph.py").read_text()
prior=(root/"probe_chiton_shoulder_route.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(prior)).encode()+bytes(1)+prior).hexdigest()=="4faf798ea4263d991152b4e310a194a6452b62a0"
section=(root/"probe_chiton_forbidden_section.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(section)).encode()+bytes(1)+section).hexdigest()=="1c2041468b60345198054a943fba972fc0fb7452"
def extract(source,names):
 nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in names]
 assert set(n.name for n in nodes)==set(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"verified functions","exec"),globals())
LENGTH_UNIT=10**9
extract(section.decode(),["grid"])
extract(prior.decode(),["length_bounds"])
extract(source,["find_vertex","cyclic_paths","split_ring","edge_interval","ivsum","iv_mm","midpoint","exact_open_edges","exact_shoulder_edges","reverse_edges","check_contiguous","arc_lengths","ring_length"])
checks=[]
# Asymmetric front/back polygon, boundary endpoint identity not
# force-halved by index or length. Reverse stored order must preserve
# which arc is anterior.
r=np.array([(-1,0,0),(-.7,0,1),(.7,0,1),(1,0,0),(.6,0,-.4),(-.6,0,-.4)],np.float32)
front=np.array([0.,0.,1.])
p,rec=split_ring(r,0,3,front)
assert p["front"]==[0,1,2,3] and p["back"]==[0,5,4,3]
A=arc_lengths(r,p)
assert A["front"][0]>A["back"][1]
checks.append("asymmetric_anatomical_partition")
rr=r[::-1].copy();a=find_vertex(rr,r[0]);b=find_vertex(rr,r[3])
p2,rec=split_ring(rr,a,b,front)
A2=arc_lengths(rr,p2)
assert A2==A
checks.append("reversed_polygon_same_anatomical_arcs")
p3,_=split_ring(r,0,1,front)
assert p3 is None
checks.append("single_edge_arc_ambiguous_HOLD")
# Each physical opening edge once; reversed edge orientation preserves
# key identity and exact length. Shared shoulder is exact paired.
ef=exact_open_edges("loop",r,p["front"]);eb=exact_open_edges("loop",r,p["back"])
assert len(set(x["key"] for x in ef+eb))==len(r)
assert all(np.array_equal(a["a"],b["b"]) and np.array_equal(a["b"],b["a"]) and a["iv"]==b["iv"] for a,b in zip(ef,reverse_edges(ef)[::-1]))
check_contiguous(ef);check_contiguous(eb)
assert ring_length(r)==ivsum([e["iv"] for e in ef+eb])
checks.append("opening_edge_partition_and_reverse_exact")
S=exact_shoulder_edges("shoulder",np.array([[0.,0.,0.],[.03,.04,0.],[.03,.04,.02]],np.float32))
T=reverse_edges(S);assert set(x["key"] for x in S)==set(x["key"] for x in T)
assert all(a["iv"]==b["iv"] for a,b in zip(S,T[::-1]))
checks.append("same_world_shoulder_edges_equal_paired_material_reference")
# Independent exact material-length necessity derived from existing
# rest edge ratio bounds, not a mesh or cloth material model.
lo=Q(92,100);hi=Q(108,100)
def necessary(front,back,shared):
 return shared/hi+max(front,back)/hi,shared/lo+min(front,back)/lo
F,B,S=Q(300),Q(320),Q(200)
open_target=(F+B)/2;W=S+open_target
assert lo<=F/open_target<=hi and lo<=B/open_target<=hi
a,b=necessary(F,B,S);assert a<=W<=b
assert 2*W==1020
checks.append("equal_width_boundary_assignment_with_shared_seam")
lower_rest=Q(800);lower_world=Q(800)
assert lower_rest/2<a and lower_world/(2*lo)<a
assert lower_world/(2*a)<lo
checks.append("incompatible_fixed_lower_even_with_world_edge_allowance")
a,b=necessary(Q(200),Q(300),Q(200));assert a>b
checks.append("excess_asymmetry_no_equal_top_width")
print("CONTROLS",json.dumps(dict(passed=len(checks),names=checks)))
