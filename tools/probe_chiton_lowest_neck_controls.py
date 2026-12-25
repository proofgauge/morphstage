"""Small exact segment/triangle distance controls, no model or motion."""
import ast,types,hashlib,json
from pathlib import Path
from fractions import Fraction as Q
root=Path(__file__).resolve().parent
raw=(root/"probe_triangle_linear_clearance.py").read_bytes()
assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()=="f4c1e472ea62aaf558a54f3b6f82bb769ac2397a"
EXACT=types.ModuleType("exact")
exec(compile(raw,"exact","exec"),EXACT.__dict__)
source=(root/"probe_chiton_lowest_neck_top_connection.py").read_text()
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="seg_dist2"]
assert len(nodes)==1
exec(compile(ast.Module(body=nodes,type_ignores=[]),"segment exact function","exec"),globals())
tri=EXACT.xyz(((0,0,0),(20,0,0),(0,20,0)))
def test(name,a,b,want):
 a,b=tuple(map(Q,a)),tuple(map(Q,b));got=seg_dist2(a,b,tri);assert got==Q(want),(name,got,want)
 return name
tests=[
 test("parallel_inside_projection_9mm",(2,2,9),(7,2,9),81),
 test("edge_face_piercing_interior",(4,5,-10),(4,5,10),0),
 test("coplanar_overlap_endpoints_outside",(-10,5,0),(30,5,0),0),
 test("parallel_projection_cross_endpoints_outside",(-10,5,9),(30,5,9),81),
 test("outside_vertex_distance",(-3,-4,0),(-5,-4,0),25),
 test("exact_8mm_tie",(2,2,8),(7,2,8),64),
 test("7_9mm_under_offset",(2,2,"7.9"),(7,2,"7.9"),Q(79,10)**2),
]
print("CONTROLS",json.dumps(dict(passed=len(tests),names=tests)))
