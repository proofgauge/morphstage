"""FB1 independent CPU material-mode and mesh-convergence lab (not equilibrium).
Uses a 30 cm plate on the previous 18 cm pedestal, no GNM or file output.
Run Blender 4.3.2 offline only for independent BVH geometry checks; energy/force is NumPy.
"""
import json
import math
import time

import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

R=.15
R_DISK=.09
DENSITY=.35492                      # FB1, not linen C: kg/m²
B={"warp":201.42e-6,"weft":285.55e-6}  # N*m, visually checked printed Table 2
G=738.                              # N/m, FB1 FAST reported apparent shear
# Measured points. Weft E5 rounds to zero; omit this ambiguous value rather
# than invent a near-origin slope. Relative energies valid only in these intervals.
TENSION={"warp":([.0003,.0013,.0087],[4.91,19.62,98.07]),
         "weft":([.0003,.002],[19.62,98.07])}
PLATE_Z=.0021
TARGET_DC=91.8                      # independent real FB1 shadow %, unfit
MATERIAL_GATE=(.92,1.08)
TOTAL_AREA_TOL=.001
LIMIT_S=45.

def tessellate(n):
    points=[];faces=[]
    for i in range(n+1):
        for j in range(n+1):
            x=(j-n/2)/(n/2);y=(i-n/2)/(n/2)
            if x==0 and y==0: u=v=0.
            elif abs(x)>abs(y):
                theta=np.pi/4*y/x;u,v=x*np.cos(theta),x*np.sin(theta)
            else:
                theta=np.pi/2-np.pi/4*x/y;u,v=y*np.cos(theta),y*np.sin(theta)
            points.append([u*R,v*R])
    for i in range(n):
        for j in range(n):
            a=i*(n+1)+j;b=a+1;c=a+n+2;d=c-1
            faces.extend([(a,b,d),(b,c,d)] if (i+j)%2 else [(a,b,c),(a,c,d)])
    return np.asarray(points,dtype=np.float64),np.asarray(faces,dtype=np.int32)

def flat_rest(uv,f):
    d=(uv[f[:,1:]]-uv[f[:,0,None]]).transpose(0,2,1)
    area=np.linalg.det(d)/2.
    assert (area>0).all()
    # 3x2 matrix F at each triangle = p[face].T @ shape_grad.
    w=np.linalg.inv(d)
    shape_grad=np.concatenate((-w.sum(axis=1,keepdims=True),w),axis=1)
    # Independently reproduce the rest coordinates: rows are the gradients
    # of shape functions, not columns of the inverse.
    np.testing.assert_allclose(np.einsum('fvc,fvu->fcu',uv[f],shape_grad),
                               np.broadcast_to(np.eye(2),(len(f),2,2)),atol=1e-12)
    mass_areas=np.bincount(f.ravel(),np.repeat(area/3,3),minlength=len(uv))
    np.testing.assert_allclose(mass_areas.sum(),area.sum(),rtol=1e-13)
    return area,shape_grad,mass_areas

def tension_integral(mode,strain):
    e,t=map(np.asarray,TENSION[mode])
    if not np.isfinite(strain).all() or strain.min()<e[0]-1e-12 or strain.max()>e[-1]+1e-12:
        raise ValueError("outside measured tension interval; no extrapolation")
    segment=np.clip(np.searchsorted(e,strain,side="right")-1,0,len(e)-2)
    step=strain-e[segment]
    slope=np.diff(t)/np.diff(e)
    initial=np.r_[0.,np.cumsum((t[:-1]+t[1:])*np.diff(e)/2)]
    return t[segment]+slope[segment]*step,initial[segment]+t[segment]*step+.5*slope[segment]*step**2

def membrane_mode(p,tri,area,w,mode):
    # This evaluates only ONE measured mode at a time, not an invented coupled cloth law.
    F=np.einsum('fvc,fvu->fcu',p[tri],w)
    u,v=F[:,:,0],F[:,:,1]
    su=np.linalg.norm(u,axis=1);sv=np.linalg.norm(v,axis=1)
    derivative=np.zeros_like(F)
    if mode in TENSION:
        col=0 if mode=="warp" else 1
        stretch=np.linalg.norm(F[:,:,col],axis=1)
        traction,e=tension_integral(mode,stretch-1)
        derivative[:,:,col]=F[:,:,col]/stretch[:,None]*traction[:,None]
        scalar=stretch-1
    elif mode=="shear":
        c=np.clip((u*v).sum(1)/(su*sv),-1+1e-12,1-1e-12)
        scalar=np.arcsin(c)
        if np.max(np.abs(scalar))>.005:
            raise ValueError("shear tangent experiment only")
        traction=G*scalar;e=.5*G*scalar**2
        q=traction/np.sqrt(1-c*c)
        derivative[:,:,0]=q[:,None]*(v/(su*sv)[:,None]-c[:,None]*u/(su*su)[:,None])
        derivative[:,:,1]=q[:,None]*(u/(su*sv)[:,None]-c[:,None]*v/(sv*sv)[:,None])
    else:
        raise ValueError(mode)
    per=np.einsum('fcu,fvu->fvc',derivative,w)*area[:,None,None]
    grad=np.zeros_like(p)
    np.add.at(grad,tri.ravel(),per.reshape(-1,3))
    return float(area@e),grad,float(area@traction/area.sum()),float(np.max(np.abs(scalar)))

def curvature_stencils(uv,tri):
    links=[set() for _ in uv]
    for a,b,c in tri:
        links[a].update((b,c));links[b].update((a,c));links[c].update((a,b))
    indices=[];centers=[];coefs=[]
    for i,ns in enumerate(links):
        nbr=set(ns)
        for j in list(ns):nbr.update(links[j])
        nbr.discard(i)
        ids=sorted(nbr);delta=uv[ids]-uv[i]
        h=np.max(np.linalg.norm(delta,axis=1));x,y=(delta/h).T
        Q=np.column_stack((x,y,.5*x*x,x*y,.5*y*y))
        assert np.linalg.matrix_rank(Q)==5
        # Normalize coordinates before the local polynomial fit; derivatives
        # transform back to physical material metres, not edge-count units.
        L=np.linalg.pinv(Q)
        L/=np.asarray([h,h,h*h,h*h,h*h])[:,None]
        L=np.column_stack((-L.sum(axis=1),L))
        ids=[i]+ids
        indices.extend(ids);centers.extend([i]*len(ids));coefs.extend(L.T)
    return np.asarray(indices),np.asarray(centers),np.asarray(coefs)

def bend_mode(p,area_v,stencils,mode):
    ids,centers,L=stencils
    q=np.zeros((len(p),5,3),dtype=float)
    np.add.at(q,centers,L[:,:,None]*p[ids,None,:])
    u,v,uu,uv,vv=q.transpose(1,0,2)
    cross=np.cross(u,v);den=np.linalg.norm(cross,axis=1)
    assert den.min()>.99
    normal=cross/den[:,None]
    j,k=(0,2) if mode=="warp" else (1,4)
    d=q[:,j];second=q[:,k];metric=(d*d).sum(1)
    kappa=(normal*second).sum(1)/metric
    E=.5*B[mode]*(area_v*kappa*kappa).sum()
    # Differentiate the fitted normalized normal and material direction exactly;
    # these are modal derivatives, not a complete unknown orthotropic bending tensor.
    gn=second/metric[:,None]
    w=(gn-normal*(normal*gn).sum(1)[:,None])/den[:,None]
    J=np.zeros_like(q);J[:,0]=np.cross(v,w);J[:,1]=np.cross(w,u)
    J[:,j]-=2*kappa[:,None]*d/metric[:,None]
    J[:,k]=normal/metric[:,None]
    J*= (B[mode]*area_v*kappa)[:,None,None]
    gradient=np.zeros_like(p)
    np.add.at(gradient,ids,np.einsum('ij,ijk->ik',L,J[centers]))
    return float(E),gradient,kappa

def affine(uv,mode,k):
    u,v=uv.T
    if mode=="warp": x,y=(1+k)*u,v
    elif mode=="weft": x,y=u,(1+k)*v
    else: x,y=u+np.sin(k)*v,np.cos(k)*v
    return np.column_stack((x,y,np.full_like(x,PLATE_Z)))

def cylinder(uv,mode,k):
    u,v=uv.T
    a,b=(u,v) if mode=="warp" else (v,u)
    main=np.sin(k*a)/k
    z=(1-np.cos(k*a))/k+PLATE_Z
    x,y=(main,b) if mode=="warp" else (b,main)
    return np.column_stack((x,y,z))

def tri_areas(p,f):
    return np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)/2

def shadow_union(p,f,res):
    span=.36;cell=span/res; covered=np.zeros((res,res),dtype=bool)
    for t in p[f,:2]:
        xy=(t+span/2)/cell-.5
        lo=np.maximum(0,np.ceil(xy.min(0)).astype(int));hi=np.minimum(res-1,np.floor(xy.max(0)).astype(int))
        if np.any(hi<lo):continue
        y,x=np.ogrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];qs=[]
        for a,b in zip(xy,np.roll(xy,-1,axis=0)):
            qs.append((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))
        covered[lo[1]:hi[1]+1,lo[0]:hi[0]+1] |= np.logical_or(np.logical_and.reduce([q>=-1e-10 for q in qs]),np.logical_and.reduce([q<=1e-10 for q in qs]))
    return float((covered.sum()*cell*cell-math.pi*R_DISK**2)/(math.pi*(R*R-R_DISK**2))*100)

def support_bvh():
    angles=np.arange(96)*2*np.pi/96
    xy=np.column_stack((np.cos(angles)*R_DISK,np.sin(angles)*R_DISK))
    p=np.vstack((np.column_stack((xy,np.zeros(96))),np.column_stack((xy,np.full(96,-.1))),[[0,0,0],[0,0,-.1]]))
    f=[]
    for i in range(96):
        j=(i+1)%96
        f.extend([(96*2,i,j),(96*2+1,j+96,i+96),(i,i+96,j+96),(i,j+96,j)])
    return BVHTree.FromPolygons(p.tolist(),f,all_triangles=True)
def static_geometry(p,uv,tri,area,center,support,e0,edges):
    A=tri_areas(p,tri);q=A/area
    e=np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)/e0
    r=A.sum()/area.sum()
    pin=np.linalg.norm(p[center]-np.r_[uv[center],PLATE_Z])
    # For these prescribed modes every cloth point has z>=2.1 mm by vertex
    # and affine triangle convexity, proving separation from entire support.
    assert p[:,2].min()>0
    mesh=BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True)
    count=len(mesh.overlap(support))
    self_count=sum(a<b and set(tri[a]).isdisjoint(tri[b]) for a,b in mesh.overlap(mesh))
    limits=MATERIAL_GATE
    good=(e.min()>=limits[0] and e.max()<=limits[1] and q.min()>=limits[0] and q.max()<=limits[1]
          and abs(r-1)<=TOTAL_AREA_TOL and pin<.0001 and count==0 and self_count==0)
    return dict(edge_ratio=[float(e.min()),float(e.max())],face_ratio=[float(q.min()),float(q.max())],
                total_area_ratio=float(r),pin_drift_mm=float(pin*1000),fixture_triangle_overlap=count,
                fixture_inside_sample_count=0,self_nonadjacent_overlap=self_count,min_z_mm=float(1000*p[:,2].min()),metric_contact_pass=bool(good))

def check_force(eval_fn,shape,x,step,area,expected_traction):
    p=shape(x);energy,grad,traction,_=eval_fn(p)
    p0,p1=shape(x-step),shape(x+step)
    e0=eval_fn(p0)[0];e1=eval_fn(p1)[0]
    finite=(e1-e0)/(2*step);virtual=(grad*(p1-p0)/(2*step)).sum()
    expect=area*expected_traction
    err=lambda y:abs(y-expect)/max(abs(expect),1e-12)
    assert err(finite)<.0001 and err(virtual)<.0001 and abs(traction-expected_traction)/expected_traction<.0001
    return dict(energy_J=energy,traction_N_per_m=traction,expected_N_per_m=expected_traction,
                force_finite_difference_N=finite,force_virtual_work_N=float(virtual),max_relative_error=float(max(err(finite),err(virtual))),force_resultant_N=float(np.linalg.norm(grad.sum(0))))

def run():
    assert bpy.app.version==(4,3,2) and not bpy.app.online_access
    start=time.monotonic();support=support_bvh();out=[]
    for n in [20,40]:
        if time.monotonic()-start>LIMIT_S:raise TimeoutError("bounded convergence lab")
        uv,f=tessellate(n);A,w,av=flat_rest(uv,f);a=A.sum();center=(n//2)*(n+1)+n//2
        st=curvature_stencils(uv,f)
        edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
        e0=np.linalg.norm(uv[edges[:,1]]-uv[edges[:,0]],axis=1)
        # Use measured intervals only. Small strains are chosen independent of DC
        # and lie inside the already retained overall area bound for these modes.
        modes={}
        for mode,k in (("warp",.0008),("weft",.00065),("shear",.002)):
            if mode=="shear": target=G*k
            else: target=float(np.interp(k,*TENSION[mode]))
            modes[mode]=check_force(lambda p:membrane_mode(p,f,A,w,mode),lambda x:affine(uv,mode,x),k,1e-7,a,target)
        bends={}
        for mode in ("warp","weft"):
            k=2.;h=1e-4
            p=cylinder(uv,mode,k)
            energy,grad,kap=bend_mode(p,av,st,mode)
            p0,p1=cylinder(uv,mode,k-h),cylinder(uv,mode,k+h)
            num=(bend_mode(p1,av,st,mode)[0]-bend_mode(p0,av,st,mode)[0])/(2*h)
            virt=(grad*(p1-p0)/(2*h)).sum()
            expect=.5*B[mode]*k*k
            # Check objective invariance of both energy and modal gradient.
            Q=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
            Er,Gr,_=bend_mode(p@Q.T+[.16,-.22,.4],av,st,mode)
            assert abs(Er-energy)<1e-10 and np.max(np.abs(Gr-grad@Q.T))<1e-8
            deriv_expected=B[mode]*k*a
            bends[mode]=dict(
                energy_J=energy,normalized_energy_Jpm2=energy/a,expected_energy_Jpm2=expect,
                energy_relative_error=float(abs(energy/a-expect)/expect),curvature_area_mean_per_m=float(av@kap/a),
                curvature_minmax_per_m=[float(kap.min()),float(kap.max())],
                derivative_finite_diff_Jm=num,derivative_virtual_work_Jm=float(virt),expected_derivative_Jm=deriv_expected,
                gradient_fd_relative_error=float(abs(virt-num)/abs(num)),
                moment_relative_error=float(abs(virt-deriv_expected)/abs(deriv_expected)),
                resultant_force_N=float(np.linalg.norm(grad.sum(0))),
                static_geometry=static_geometry(p,uv,f,A,center,support,e0,edges),
                prescribed_dc_512_percent=shadow_union(p,f,512),prescribed_dc_256_percent=shadow_union(p,f,256))
            assert bends[mode]["gradient_fd_relative_error"]<1e-5
        rec=dict(resolution=n,vertices=len(uv),triangles=len(f),rest_area_m2=a,
                 mass_kg=float((av*DENSITY).sum()),nominal_mass_kg=math.pi*R*R*DENSITY,
                 mass_polygon_error_relative=float(abs(a-math.pi*R*R)/(math.pi*R*R)),
                 lumped_mass_sum_error_relative=float(abs((av*DENSITY).sum()-a*DENSITY)/(a*DENSITY)),
                 tensile_shear_modes=modes,cylindrical_modes=bends,elapsed_s=time.monotonic()-start)
        out.append(rec)
        print("MATERIAL_RESOLUTION "+json.dumps(rec,allow_nan=False),flush=True)
    # Independent expected projected area of the cylinder disc from a
    # 1-D quadrature; no source photo or observed target used in the geometry.
    theta=np.linspace(-np.pi/2,np.pi/2,100001)
    proj=np.trapz(2*R*R*np.cos(theta)**2*np.cos(2*R*np.sin(theta)),theta)
    dc=(proj-np.pi*R_DISK**2)/(np.pi*(R**2-R_DISK**2))*100
    summary={"status":"MODAL_CONVERGENCE_ONLY_HOLD_FULL_MATERIAL","exact_prescribed_cylinder_dc_percent":float(dc),
             "measured_equilibrium_dc_percent":TARGET_DC,"accepted_equilibrium_dc":None,
             "modes_converge":all(out[1]['cylindrical_modes'][d]['energy_relative_error']<out[0]['cylindrical_modes'][d]['energy_relative_error'] and out[1]['cylindrical_modes'][d]['energy_relative_error']<.005 and out[1]['cylindrical_modes'][d]['moment_relative_error']<.005 for d in B),
             "geometry_pass_both":all(x['cylindrical_modes'][d]['static_geometry']['metric_contact_pass'] for x in out for d in B),
             "full_static_drape_pass":False,"dynamics_ran":False,"elapsed_s":time.monotonic()-start}
    print("MATERIAL_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
if __name__=="__main__":run()
