"""Independent static/scalar audit of 4a1f6e0. No Blender or human assets.
Synthetic plane is only an analytic direction/guard control, not full contact.
Run from checkout: python tests/audit_native_ear_catmull_tangent.py
"""
import numpy as np,types,math,hashlib,json
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(path,sha):
    data=(ROOT/path).read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    return data.decode()
maths=types.SimpleNamespace()
exec(read('tests/native_dense_contact_math.py','f8699d643d0a77a89981b425850c4cf3ba486b99'),maths.__dict__)
continuous=types.SimpleNamespace(EPS=1e-7,numeric_margin=lambda *x: max(1.e-9,64*np.finfo(float).eps*max(1,*[float(np.max(np.abs(v))) for v in x])))
def bit_equal(a,b):return np.ascontiguousarray(a,dtype=np.float32).tobytes()==np.ascontiguousarray(b,dtype=np.float32).tobytes()
def angle(v,n):return float(np.degrees(np.arcsin(np.clip(np.dot(v,n)/np.linalg.norm(v),-1.,1.))))
class Plane:
 def span(self,p,q,r0,r1):
  g0,g1=p[2]-r0,q[2]-r1
  t,g=(0.,g0) if g0<=g1 else (1.,g1)
  return ("collision" if g < -(1.e-7+1.e-9) else "safe" if g > 1.e-7+1.e-9 else "uncertain"),t,g
T=Plane()
candidate=read('tests/diagnose_native_ear_catmull_tangent.py','2a35d9b8855b9a770cb069f1110d228cb325a17a')
start=candidate.index('TARGET_EXTRA_M=1.e-6'); stop=candidate.index('# Keep exact original eight controls')
exec(compile(candidate[start:stop],'exact candidate functions','exec'))
# Independent cubic Hermite basis, uniform Catmull endpoint duplication.
def hermite(q):
 x=q.astype(np.float64)
 res=[]
 for k in range(7):
  a,b=x[k],x[k+1]
  m=(x[k+1]-x[max(0,k-1)])/2
  n=(x[min(7,k+2)]-x[k])/2
  for u in np.arange(12)/12.:
   res.append((2*u**3-3*u**2+1)*a+(u**3-2*u**2+u)*m+(-2*u**3+3*u**2)*b+(u**3-u**2)*n)
 return np.asarray(res+[x[-1]],np.float32)
t=Fraction(1,12)
A_hermite=(t**3-2*t*t+t)*Fraction(1,2)+(-2*t**3+3*t*t)
A_code=Fraction(1,2)*(t+4*t*t-3*t**3)
assert A_hermite==A_code==Fraction(7,128)
print("COEFFICIENT",A_hermite,float(A_hermite))
tri=np.array([[0.,0.,0.],[.04,0.,0.],[0.,.04,0.]])
n=np.array([0.,0.,1.]);r=np.linspace(50e-6,12e-6,8,dtype=np.float32)
def make(root,theta,step):
 theta=math.radians(theta)
 v=np.array([math.cos(theta),0.,math.sin(theta)])
 p=(np.asarray(root)+np.arange(8)[:,None]*step*v).astype(np.float32)
 old=hermite(p);rad=hermite(r)
 assert old.shape==(85,3) and rad.shape==(85,) and bit_equal(old[::12],p)
 q,info=source_elevation_candidate(p,r,old,rad,tri,n,p[0].astype(float))
 return p,old,rad,q,info
p,old,rad,q,info=make([.01,.01,0],23.,.004)
assert info['status']=='proposed'
new=hermite(q);s0=2.*rad[0];link=new[1].astype(float)-new[0].astype(float);L=np.linalg.norm(link)
x=new[0].astype(float)+link*s0/L
g=x[2]-(rad[0]+(rad[1]-rad[0])*s0/L)
assert g>1.e-7 and bit_equal(p[np.r_[0,2:8]],q[np.r_[0,2:8]]) and bit_equal(old[36:],new[36:])
good,guard=shape_measured(old,new,rad,n,info)
print("INTERIOR",info['required'],g*1e6,guard['failed'],guard['first_length_delta_um'],guard['arc_ratio'],guard['curvature_min_m']>=guard['curvature_floor_m'])
assert not good and 'turn' in guard['failed'] # strict turn control rejects this constructed straight line
p,old,rad,q,info=make([.03999,.000001,0],23.,.004)
assert info['status']=='source_face_edge_HOLD' and bit_equal(p,q)
print("EDGE",info['status'])
p,old,rad,q,info=make([.01,.01,0],23.,.001)
assert info['status']=='boundary_not_first_link_HOLD' and bit_equal(p,q)
print("SHORT",info['status'])
p,old,rad,q,info=make([.01,.01,0],50.,.004)
assert info['status']=='not_first_link_boundary_collision' and bit_equal(p,q)
print("ALREADY_SAFE",info['status'])
try:
 old[1,0]=np.nan
 source_elevation_candidate(p,r,old,rad,tri,n,p[0].astype(float))
except ValueError: pass
else: raise AssertionError("NaN not rejected")
print("NONFINITE_REJECTED")

p,old,rad,q,info=make([.01,.01,0],29.,.004)
assert info['status']=='proposed'
z=hermite(q)
good,guard=shape_measured(old,z,rad,n,info)
print("SMALL_POSITIVE",info['required'],guard['failed'],guard['arc_ratio'],guard['max_added_turn_deg'],guard['first_length_delta_um'])
assert good

# Verify the stored aggregate and row-level scalar evidence independently,
# without evaluating a single human model or reading unavailable geometry.
data=json.loads(read('docs/native-ear-catmull-tangent-results.json','8c8e39743268d6963f46a6c79637ce7f77b53dcd'))
rows=data['kept_rows']
assert len(rows)==len({row['pool_id'] for row in rows})==149
for row in rows:
 x=row['shape']
 assert x['unchanged_fixed_knots'] and x['unchanged_after_third_knot'] and x['strict_half_um_root']
 assert x['shift_knot1_mm']<=.75 and x['max_shift_mm']<=8.
 assert .98<=x['arc_ratio']<=1.02 and x['max_added_turn_deg']<=12. and x['turn_total_pass']
 assert x['new_angle']<=60. and x['added_angle']<=30.
 assert x['curvature_min_m']>=x['curvature_floor_m'] and x['first_length_delta_um']<=.1 and not x['failed']
assert np.sum([x['radius_spans'] for x in rows],axis=0).tolist()==[12512,0,4]
assert np.sum([x['old_counts'] for x in rows],axis=0).tolist()==[4,2,16,118,0]
assert sum(any(x['old_counts']) for x in rows)==89
assert sum(x['source_status']=='source_inside_then_out' for x in rows)==78
assert [x['pool_id'] for x in rows if any(x['radius_spans'][1:])]==[610]
for k in ('n','radius_clear','radius_collisions','radius_uncertain_only','root_HOLD','hard_HOLD','old_fail_rows'):
 final=data['final']
 assert final['all'][k]==final['stable'][k]+final['relocated'][k]
 assert final['all'][k]==final['kept'][k]+final['unchanged'][k]
print('149 scalar evidence rows / aggregate internally consistent; no rerun of actual 163')
