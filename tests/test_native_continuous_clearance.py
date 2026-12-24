"""Synthetic analytic cases, not authentic skin or art acceptance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_continuous_clearance import ActualTriangles,feature_clearance,at_arc

def test_analytic_triangle_feature_clearance_and_exact_arc_split():
    import numpy as np
    T=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]],float)
    # Exact between-knot crossing, plane projection inside triangle.
    g,t,_=feature_clearance(T,np.array([.2,.2,.01]),np.array([.2,.2,-.02]),.003,.003);assert abs(g[0]+.003)<1.e-12 and abs(t[0]-1/3)<1.e-12
    # Varying radius, fixed height, endpoint maximum.
    g,t,_=feature_clearance(T,np.array([.2,.2,.04]),np.array([.4,.1,.04]),.01,.05);assert abs(g[0]+.01)<1.e-12 and abs(t[0]-1)<1.e-12
    # Negative plane distance outside the triangle cannot create a false collision.
    g,t,_=feature_clearance(T,np.array([.3,-.04,.03]),np.array([.6,-.04,.03]),.01,.01);assert abs(g[0]-.04)<1.e-10
    # Closest vertex with linearly varying radius: compare to independent dense one-dimensional witness.
    a=np.array([-.2,-.1,.01]);b=np.array([-.01,-.2,.03]);u=np.linspace(0.,1.,100001);d=np.linalg.norm(a[None,:]+(b-a)[None,:]*u[:,None],axis=1)-(.001+u*.015)
    g,t,_=feature_clearance(T,a,b,.001,.016);assert abs(g[0]-d.min())<1.e-9
    # Near-parallel face, exact tangency at every sample must not be accepted under EPS.
    g,t,_=feature_clearance(T,np.array([.3,.1,.04]),np.array([.1,.3,.04]),.04,.04);assert abs(g[0])<1.e-12
    # Tangency is uncertain, collision proven by actual point-to-triangle check.
    mock=ActualTriangles({'masks':{'skin':np.ones(3,bool),'head':np.ones(3,bool)},'indices':np.arange(3)},T[0]);assert mock.span(np.array([.3,.1,.04]),np.array([.1,.3,.04]),.04,.04)[0]=='uncertain';assert mock.span(np.array([.3,.1,.04]),np.array([.1,.3,.04]),.05,.05)[0]=='collision';assert mock.span(np.array([2.,2.,.04]),np.array([3.,3.,.04]),.05,.05)[0]=='safe'
    # Exact source arc splitting at 2r.
    p=np.array([[0.,0.,0.],[0.,.001,0.],[0.,.003,0.]]);r=np.array([.00003,.000025,.000015]);x,z,i=at_arc(p,r,2*r[0]);assert i==0 and abs(x[1]-.00006)<1.e-12 and abs(z-.0000297)<1.e-12
