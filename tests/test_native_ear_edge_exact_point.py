"""Small exact synthetic checks of the geometry-only rational kernel.
No Blender, no official assets, no filesystem writes.
"""
import ast
from pathlib import Path
from fractions import Fraction
PATH=Path(__file__).with_name("diagnose_native_ear_edge_finite.py")
NAMES={"vf","vsub","vadd","vmul","vdot","exact_finite_triangle_point"}
tree=ast.parse(PATH.read_text())
body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in NAMES]
assert {n.name for n in body}==NAMES and len(body)==len(NAMES)
ns={"Fraction":Fraction}
exec(compile(ast.Module(body=body,type_ignores=[]),str(PATH),"exec"),ns)
exact_finite_triangle_point=ns["exact_finite_triangle_point"]
T=((0.,0.,0.),(1.,0.,0.),(0.,1.,0.))
for p,expected,feat in [((.25,.25,.125),Fraction(1,64),"face"),((.25,-.0625,.125),Fraction(5,256),"edge"),((-.125,-.25,.125),Fraction(3,32),"vertex"),((.25,0.,.125),Fraction(1,64),"edge")]:
 r=exact_finite_triangle_point(p,T);assert r["d2"]==expected and feat in r["features"]
R=exact_finite_triangle_point((.25,.25,0.),((0.,0.,0.),(.5,0.,0.),(1.,0.,0.)));assert R["degenerate"] and R["d2"]==Fraction(1,16)
print("exact finite point tests: 5 passed")
