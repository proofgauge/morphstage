# HOLD: final external-budget run produced no complete case; see JSON. Do not adopt.
"""FB1 identified pure-bend gravity equilibrium; no full cloth, wind or fit.
Run offline Blender only for triangle self-overlap query and prior kernel import.
A normalized inextensible cantilever is a deliberately restricted physical mode.
"""
import json
import math
import time
import numpy as np
from mathutils.bvhtree import BVHTree
import sys
from pathlib import Path
if '__file__' in globals():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagnose_measured_cloth_modes as base

G0=9.81
SPAN=.06    # existing 150mm disc minus 90mm support radius, not a cut-out drape model
WIDTH=.05   # numerical strip width, cancels from equilibrium equation
THRESHOLD_DEG=41.5       # standard flexometer chord line; derived from same B, not held out
THRESHOLD_TOL_DEG=.5     # reference bracket, no fit
N_LIST=(32,64)

def eval_energy(theta,lam):
    n=len(theta)-1; h=1./n
    mid=.5*(theta[:-1]+theta[1:])
    d=np.diff(theta)
    weight=h*(1.-(np.arange(n)+.5)*h)
    # Units B*width/span (J). Midpoint segment angles yield exactly this
    # gravitational potential for the piecewise-linear inextensible polygons.
    E=.5*d@d/h-lam*(weight@np.sin(mid))
    grad=np.zeros(n+1)
    z=-.5*lam*weight*np.cos(mid)
    grad[:-1]-=d/h; grad[1:]+=d/h;grad[:-1]+=z;grad[1:]+=z
    diag=np.zeros(n+1);c=.25*lam*weight*np.sin(mid)
    diag[:-1]+=1/h+c;diag[1:]+=1/h+c
    off=-1/h+c
    return float(E),grad,diag,off

def tri_solve(d,b,rhs):
    d=d.copy();r=rhs.copy()
    for i in range(1,len(d)):
        z=b[i-1]/d[i-1];d[i]-=z*b[i-1];r[i]-=z*r[i-1]
    assert np.min(d)>0
    x=r.copy();x[-1]/=d[-1]
    for i in range(len(d)-2,-1,-1):x[i]=(x[i]-b[i]*x[i+1])/d[i]
    return x

def solve(n,span,B):
    q=base.DENSITY*G0
    lam=q*span**3/B
    a=np.zeros(n+1);evals=0
    for it in range(24):
        E,g,d,o=eval_energy(a,lam);evals+=1
        residual=np.max(np.abs(g[1:]))
        if residual<=1e-10:break
        step=tri_solve(d[1:],o[1:],-g[1:])
        scale=1.
        for _ in range(20):
            candidate=a.copy();candidate[1:]+=scale*step
            if candidate.min()>=-1e-12 and candidate.max()<np.pi/2:
                trial=eval_energy(candidate,lam)[0];evals+=1
                if trial<=E+scale*1e-4*(g[1:]@step)+1e-14:
                    a=candidate;break
            scale*=.5
        else:raise RuntimeError("energy line search failed")
    else:raise RuntimeError("stationary point not reached")
    assert a[0]==0 and np.all(np.diff(a)>=-1e-12)
    s=np.arange(n+1)*span/n
    mid=.5*(a[:-1]+a[1:]); ds=span/n
    x=np.r_[0.,np.cumsum(ds*np.cos(mid))]
    z=np.r_[0.,-np.cumsum(ds*np.sin(mid))]
    scale=B*WIDTH/span
    bending=scale*.5*np.diff(a)@np.diff(a)*n
    grav=q*WIDTH*ds*np.sum((z[1:]+z[:-1])/2)
    energy=scale*E
    np.testing.assert_allclose(bending+grav,energy,rtol=1e-11,atol=1e-13)
    gravity_force=q*span*WIDTH
    support_moment=q*WIDTH*ds*np.sum((x[1:]+x[:-1])/2)
    root_gradient_moment=-scale*g[0]
    # Independent infinitesimal whole-strip rotation (preserves bending)
    # has virtual gravitational work equal to moment of the actual mass.
    phi=1e-5
    approx=-scale*(eval_energy(a+phi,lam)[0]-eval_energy(a-phi,lam)[0])/(2*phi)
    np.testing.assert_allclose([root_gradient_moment,approx],support_moment,rtol=2e-8,atol=1e-11)
    # Compare the discrete analytical gradient of a free-angle DOF with
    # a central finite difference at the stationary solution.
    idx=n//2;delta=np.zeros(n+1);delta[idx]=1e-6
    dE=(eval_energy(a+delta,lam)[0]-eval_energy(a-delta,lam)[0])/(2e-6)
    assert abs(dE-g[idx])<1e-7
    return s,x,z,dict(n=n,lambda_dimensionless=lam,span_mm=span*1000,
             newton_iter=it,energy_evals=evals,free_angle_gradient_inf=float(residual),
             energy_J=float(energy),bending_J=float(bending),gravity_J=float(grav),
             tip_run_mm=float(x[-1]*1000),tip_drop_mm=float(-z[-1]*1000),
             chord_angle_deg=math.degrees(math.atan2(-z[-1],x[-1])),
             tip_tangent_deg=math.degrees(a[-1]),root_angle_deg=math.degrees(a[0]),
             vertical_support_reaction_N=float(gravity_force),
             support_moment_Nm=float(support_moment),root_gradient_moment_Nm=float(root_gradient_moment),
             rotation_fd_moment_relative_error=float(abs(approx-support_moment)/support_moment),
             free_angle_fd_gradient_abs_error=float(abs(dE-g[idx])))

def repeated_rect_stencils(n,ny,span,mode,tri):
    # Same least-square model as base.curvature_stencils, but translate on an
    # exact arithmetic regular lattice and reuse identical neighbor patterns.
    count=(n+1)*(ny+1);links=[set() for _ in range(count)]
    for a,b,c in tri:
        links[a].update((b,c));links[b].update((a,c));links[c].update((a,b))
    ids_out=[];centers=[];blocks=[];cache={}
    for i,ns in enumerate(links):
        nbr=set(ns)
        for j in ns:nbr.update(links[j])
        nbr.discard(i);ids=sorted(nbr)
        pattern=tuple((j%(n+1)-i%(n+1),j//(n+1)-i//(n+1)) for j in ids)
        L=cache.get(pattern)
        if L is None:
            d=np.array(pattern,dtype=float)*[span/n,WIDTH/ny]
            if mode=="weft":d=d[:,::-1]*[-1,1]
            h=np.linalg.norm(d,axis=1).max();x,y=(d/h).T
            Q=np.column_stack((x,y,.5*x*x,x*y,.5*y*y))
            assert np.linalg.matrix_rank(Q)==5
            L=np.linalg.pinv(Q)
            L/=np.array([h,h,h*h,h*h,h*h])[:,None]
            L=np.column_stack((-L.sum(1),L))
            L=L.T
            cache[pattern]=L
        ids_out.extend([i]+ids);centers.extend([i]*(len(ids)+1));blocks.append(L)
    return (np.array(ids_out),np.array(centers),np.concatenate(blocks)),len(cache)

def surface_check(s,x,z,mode):
    n=len(s)-1;ny=round(WIDTH/(s[-1]/n))
    uv=[];p=[];faces=[]
    for j in range(ny+1):
        v=WIDTH*j/ny-WIDTH/2
        for i,u in enumerate(s):
            if mode=="warp":
                uv.append([u,v]);p.append([x[i],v,z[i]])
            else:
                # Swap material axes but maintain a right-handed parametrization.
                uv.append([-v,u]);p.append([-v,x[i],z[i]])
    for j in range(ny):
        for i in range(n):
            a=j*(n+1)+i;b=a+1;c=a+n+2;d=c-1
            faces.extend([(a,b,d),(b,c,d)] if (i+j)%2 else [(a,b,c),(a,c,d)])
    uv=np.asarray(uv);p=np.asarray(p);tri=np.asarray(faces)
    A,w,av=base.flat_rest(uv,tri)
    st,stencil_count=repeated_rect_stencils(n,ny,s[-1],mode,tri)
    E,_,_=base.bend_mode(p,av,st,mode)
    # Check the cached dot products reproduce affine coordinates, direction
    # derivatives and the second-order polynomial basis without numerical bias.
    is_,cs,L=st
    x0=uv[is_]-uv[cs];uu,vv=x0.T
    polys=np.column_stack((uu,vv,.5*uu*uu,uu*vv,.5*vv*vv))
    test=np.zeros((len(uv),5,5))
    np.add.at(test,cs,L[:,:,None]*polys[:,None,:])
    np.testing.assert_allclose(test,np.broadcast_to(np.eye(5),test.shape),atol=1e-10)
    area=base.tri_areas(p,tri);r=area/A
    edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    lens=np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)/np.linalg.norm(uv[edges[:,1]]-uv[edges[:,0]],axis=1)
    axis=0 if mode=="warp" else 1
    first=np.arange(0,len(p),n+1)
    rest3=np.column_stack((uv,np.zeros(len(uv))))
    assert np.array_equal(p[first],rest3[first])
    # Ideal clamp occupies the root halfspace: any non-root vertex has x>0.
    # The triangle interior is then strictly in free halfspace, with intended
    # seam-line contact only. No finite clamp/rolling fixture simulated.
    rest_i=np.ones(len(p),dtype=bool);rest_i[first]=False
    assert p[rest_i,axis].min()>0
    tree=BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),dtype=np.int64).reshape(-1,2)
    pairs=pairs[pairs[:,0]<pairs[:,1]]
    self_pairs=int((~np.any(tri[pairs[:,0],:,None]==tri[pairs[:,1],None,:],axis=(1,2))).sum())
    total=area.sum()/A.sum()
    ok=(lens.min()>=.92 and lens.max()<=1.08 and r.min()>=.92 and r.max()<=1.08
        and abs(total-1)<=.001 and self_pairs==0)
    mass=base.DENSITY*av.sum();expected=base.DENSITY*s[-1]*WIDTH
    np.testing.assert_allclose(mass,expected,rtol=1e-12)
    # Gravitational potential independently integrated on triangle centroids.
    gravity=base.DENSITY*G0*(A@p[tri,2].mean(axis=1))
    return dict(vertices=len(p),triangles=len(tri),stencil_unique_patterns=stencil_count,area_m2=float(A.sum()),mass_kg=float(mass),
                edge_ratio=[float(lens.min()),float(lens.max())],face_area_ratio=[float(r.min()),float(r.max())],
                total_area_ratio=float(total),clamp_drift_m=0.,unexpected_halfspace_contact=0,
                self_nonadjacent_overlap=self_pairs,geometry_pass=bool(ok),surface_fit_bend_J=float(E),
                surface_gravity_J=float(gravity))

def main():
    import bpy
    assert bpy.app.version==(4,3,2) and not bpy.app.online_access
    start=time.monotonic();out=[]
    # Both span choices are fixed before the run: one previous fixture radial
    # span, and the standardized B->length inverse. No optimization of length
    # to hit the reference angle, and no DC target in the solver.
    for case in ("fixed_60mm","FAST_formula_inverse"):
        for mode in ("warp","weft"):
            B=base.B[mode]
            L=SPAN if case=="fixed_60mm" else 2*(B/(base.DENSITY*G0))**(1/3)
            records=[]
            for n in N_LIST:
                if time.monotonic()-start>30:raise TimeoutError("gravity-mode budget")
                s,x,z,r=solve(n,L,B)
                r["surface"]=surface_check(s,x,z,mode)
                r["surface_bend_rel_discrepancy"]=abs(r["surface"]["surface_fit_bend_J"]-r["bending_J"])/r["bending_J"]
                r["surface_grav_rel_discrepancy"]=abs(r["surface"]["surface_gravity_J"]-r["gravity_J"])/abs(r["gravity_J"])
                records.append(r)
            a,b=records
            angle_ref=abs(b["chord_angle_deg"]-THRESHOLD_DEG) if case=="FAST_formula_inverse" else None
            out.append(dict(case=case,direction=mode,B_Nm=B,records=records,
                drop_refinement_relative=float(abs(a["tip_drop_mm"]-b["tip_drop_mm"])/b["tip_drop_mm"]),
                chord_refinement_deg=abs(a["chord_angle_deg"]-b["chord_angle_deg"]),
                FAST_protocol_chord_error_deg=angle_ref,FAST_nominal_reference_inside_half_deg=None if angle_ref is None else angle_ref<=THRESHOLD_TOL_DEG,
                pure_bend_equilibrium_converges=bool(all(x["surface"]["geometry_pass"] for x in records) and abs(a["tip_drop_mm"]-b["tip_drop_mm"])/b["tip_drop_mm"]<.005 and abs(a["chord_angle_deg"]-b["chord_angle_deg"])<.1 and b["surface_bend_rel_discrepancy"]<.01 and b["surface_bend_rel_discrepancy"]<a["surface_bend_rel_discrepancy"])))
            print("GRAVITY_CASE "+json.dumps(out[-1],allow_nan=False),flush=True)
    fixed=out[:2]
    direction_effect=fixed[0]["records"][-1]["tip_drop_mm"]>fixed[1]["records"][-1]["tip_drop_mm"]
    summary=dict(status="PURE_BEND_STATIC_ONLY_HOLD_FULL_CLOTH",
                 all_numerical_pure_bend_converges=all(c["pure_bend_equilibrium_converges"] for c in out),
                 softer_warp_larger_drop=direction_effect,all_FAST_nominal_checks=all(c["FAST_nominal_reference_inside_half_deg"] for c in out[2:]),
                 measured_full_disk_DC_percent=base.TARGET_DC,accepted_full_disk_DC_percent=None,
                 full_disk_equilibrium=False,wind_ran=False,elapsed_s=time.monotonic()-start)
    print("GRAVITY_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
if __name__=="__main__":main()
