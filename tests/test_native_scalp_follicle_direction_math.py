"""Independent analytic and dense direct point checks of the rim diagnostic.
No actual assets rendered, no contact-gate changes.
"""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hair_follicle_opening_research import make_opening,TOP_RADIUS,SEGMENTS
from lib.hair_follicle_direction_research import finite_disk_footprint,rim_direction_points,rim_edges_first_span
T=np.asarray([[-.001,-.001,0.],[.001,-.001,0.],[0.,.001,0.]])
root=np.zeros(3);op=make_opening(T,root);normal=np.tile([0.,0.,1.],(3,1));guard=.100001e-6
th=np.arange(SEGMENTS)*(2.*np.pi/SEGMENTS);top=op.center+(TOP_RADIUS*np.column_stack((np.cos(th),np.sin(th))))@op.basis
out=[]
for theta in (5.,20.,35.,60.):
 for angle_z in (0.,17.):
  q=np.radians(theta);az=np.radians(angle_z);axis=np.array([np.cos(q)*np.cos(az),np.cos(q)*np.sin(az),np.sin(q)])
  for taper in (False,True):
   p=np.array([root,.0006*axis]);r=np.array([40.e-6,35.e-6 if taper else 40.e-6]);L=float(np.linalg.norm(p[1]-p[0]))
   ext=finite_disk_footprint(p,r,op)
   if not taper:
    assert abs(ext["forward_interval_um"][0])<1e-10
    assert abs(ext["forward_interval_um"][1]-40./np.sin(q))<1e-9
    assert np.allclose(ext["cross_interval_um"],[-40.,40.],rtol=0.,atol=1.e-9)
   edges=rim_edges_first_span(op,p,r,guard);pts=rim_direction_points(T,op,p,r,normal,guard)
   # Independent direct dense point check per edge, not solving the quadratic.
   for rec,a,b in zip(edges,top,np.roll(top,-1,axis=0)):
    u=np.linspace(0.,1.,2001);x=a+u[:,None]*(b-a)
    s=(x-p[0])@axis;valid=(s>=0.)&(s<=L)
    if rec["tag"]=="clear_relative_first_span" and np.any(valid):
     ds=x[valid]-p[0]-s[valid,None]*axis
     margin=(r[0]+s[valid]*(r[1]-r[0])/L)-np.linalg.norm(ds,axis=1)
     assert margin.max()< -guard
    if rec["tag"]=="definite":
     z=rec["edge_parameter"];x=a+z*(b-a);s=float(np.dot(x-p[0],axis))
     m=float(r[0]+s*(r[1]-r[0])/L-np.linalg.norm(x-p[0]-s*axis))
     assert 0.<s<L and m>guard
     assert abs(rec["disk_inside_margin_um"]-m*1e6)<1.e-8
   if theta in (5.,20.):assert pts["forward"]["tag"]=="definite"
   else:assert not any(e["tag"]=="definite" for e in edges)
   assert pts["backward"]["tag"]=="outside_first_span"
   out.append(dict(angle=theta,azimuth=angle_z,taper=taper,definite_edges=sum(e["tag"]=="definite" for e in edges),
    clear_edges=sum(e["tag"]=="clear_relative_first_span" for e in edges)))
print("PORE_DIRECTION_MATH_SYNTH",json.dumps(dict(cases=len(out),dense_samples_per_edge=2001,records=out,passed=True)))
