"""Finite CPU synthetic 8x12 triangle-metric membrane diagnostic.
No real GNM geometry is loaded, generated or substituted. Numerical
fixture, analytic tests and exact synthetic halfspace contact only.
No original music/audio, no external assets, no new dependency.
"""
import bpy,numpy as np,math,time,json,os
from mathutils.bvhtree import BVHTree
assert bpy.app.version==(4,3,2) and not bpy.app.online_access
START=time.perf_counter()
CPU_WALL_BUDGET=30.
def check_budget():
 if time.perf_counter()-START>CPU_WALL_BUDGET:
  print("MORPHSTAGE_METRIC_SYNTHETIC_FINAL",json.dumps({"all_gates_pass":False,"hold":"30s combined synthetic CPU wall budget exhausted","elapsed_s":time.perf_counter()-START}),flush=True)
  raise SystemExit(0)
def quant(v):return np.quantile(v,[0,.05,.5,.95,1]).tolist() if len(v) else []
nrow,ncol=12,8;nverts=nrow*ncol
du=dv=.05
u=np.arange(ncol,dtype=float)*du;v=np.arange(nrow,dtype=float)*dv
U,V=np.meshgrid(u,v);uv=np.column_stack([U.ravel(),V.ravel()])
F=[]
for i in range(nrow-1):
 for j in range(ncol-1):
  a=i*ncol+j;b=a+1;c=a+ncol;d=c+1
  F.extend([(a,b,c),(b,d,c)])
F=np.asarray(F,np.int32)
E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
def uv_delta(a,b):return uv[b]-uv[a]
dm1=uv_delta(F[:,0],F[:,1]);dm2=uv_delta(F[:,0],F[:,2])
tri_area=.5*np.abs(dm1[:,0]*dm2[:,1]-dm1[:,1]*dm2[:,0])
rest_e=np.linalg.norm(uv_delta(E[:,0],E[:,1]),axis=1)
vertex_area=np.zeros(nverts);np.add.at(vertex_area,F.ravel(),np.repeat(tri_area/3.,3))
m_area=.18*vertex_area
# Exactly isometric controlled alternating 40-degree folds. Distinct
# artificial material fixture, not a real wardrobe or historical claim.
th=np.deg2rad(np.where(np.arange(ncol-1)%2==0,20.,-20.))
qx=np.r_[0.,np.cumsum(du*np.cos(th))];qz=np.r_[0.,np.cumsum(du*np.sin(th))]
x0=np.concatenate([np.column_stack([qx,np.full(ncol,.8-vv),qz]) for vv in v],axis=0)
x0[:,0]-=qx.mean()
fixed=np.arange(ncol,dtype=np.int32);w=1./m_area;w[fixed]=0.
np.testing.assert_allclose(np.linalg.norm(x0[E[:,0]]-x0[E[:,1]],axis=1),rest_e,rtol=0,atol=1e-12)
def area3(x):
 q=x[F];return .5*np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
np.testing.assert_allclose(area3(x0),tri_area,rtol=0,atol=1e-12)
DT=1./120.;ITERATIONS=8;STEPS=60
AIR_DENSITY=1.225;AIR_SPEED_MAX=2.;DRAG=1.;AIR_DAMPING=.6;FRICTION=.25
MEMBRANE_MODULUS=500.;GRAVITY=np.array([0.,-9.81,0.]);direction=np.array([math.sin(math.radians(40)),0.,math.cos(math.radians(40))])
# Deterministic independent hyperedge coloring for the existing bend and
# synthetic contact stages, not the membrane (global implicit solve).
def color_groups(ids):
 used=np.zeros(nverts,dtype=np.uint64);group=[]
 for j,row in enumerate(ids):
  bits=int(np.bitwise_or.reduce(used[row]));c=0
  while ((bits>>c)&1):c+=1
  assert c<64
  if c==len(group):group.append([])
  group[c].append(j);used[np.unique(row)]|=np.uint64(1)<<np.uint64(c)
 groups=[np.asarray(g,np.int32) for g in group]
 for g in groups:
  unique=np.concatenate([np.unique(ids[i]) for i in g])
  assert len(unique)==len(np.unique(unique))
 return groups
B=[]
for i in range(nrow):
 for j in range(1,ncol-1):B.append((i*ncol+j-1,i*ncol+j,i*ncol+j+1))
for i in range(1,nrow-1):
 for j in range(ncol):B.append(((i-1)*ncol+j,i*ncol+j,(i+1)*ncol+j))
B=np.asarray(B,np.int32);bend_groups=color_groups(B);CHORD_EPS=1e-6
a=uv_delta(B[:,0],B[:,1]);b=uv_delta(B[:,1],B[:,2])
l0=np.linalg.norm(a,axis=1);l1=np.linalg.norm(b,axis=1)
np.testing.assert_allclose(a/l0[:,None],b/l1[:,None],rtol=0,atol=1e-12)
bend_rest=np.full(len(B),CHORD_EPS);h=(l0+l1)*.5;A_b=vertex_area[B[:,1]]*.5
D=.00011968549358315485;bend_compliance=1./(D*A_b/(h*h))
def bend_data(x,ids):
 a=x[ids[:,1]]-x[ids[:,0]];b=x[ids[:,2]]-x[ids[:,1]]
 la=np.linalg.norm(a,axis=1);lb=np.linalg.norm(b,axis=1)
 if min(float(la.min()),float(lb.min()))<1e-9:raise RuntimeError("Degenerate bend material")
 u=a/la[:,None];v=b/lb[:,None];delta=v-u
 value=np.sqrt(np.sum(delta*delta,axis=1)+CHORD_EPS**2);q=delta/value[:,None]
 ga=(q-np.sum(q*u,axis=1)[:,None]*u)/la[:,None];gb=(q-np.sum(q*v,axis=1)[:,None]*v)/lb[:,None]
 return value,np.stack([ga,-ga-gb,gb],axis=1)
# Synthetic plane z=max. Same numerical contact sample types and margin
# as genuine body contact, but exactly known analytic halfspace.
PLANE_Z=.045;CLEARANCE=.008
plane_vertices=[[-2.,-1.,PLANE_Z],[2.,-1.,PLANE_Z],[2.,2.,PLANE_Z],[-2.,2.,PLANE_Z]]
plane_tree=BVHTree.FromPolygons(plane_vertices,[(0,1,2),(0,2,3)],all_triangles=True,epsilon=0.)
vert_ids=np.repeat(np.arange(nverts,dtype=np.int32)[:,None],3,axis=1)
sample_ids=np.concatenate([vert_ids,np.column_stack([E,E[:,1]]),F])
sample_weights=np.concatenate([np.tile([1.,0.,0.],(nverts,1)),np.tile([.5,.5,0.],(len(E),1)),np.full((len(F),3),1./3)])
sample_groups=color_groups(sample_ids)
def force(x,v,wind,t):
 f=np.zeros_like(x);q=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]])
 norm=np.linalg.norm(q,axis=1)
 if np.min(norm)<1e-10:raise RuntimeError("Degenerate face")
 n=q/norm[:,None];speed=float(np.interp(t,[0.,.25,.5,.75,1.],[0.,0.,AIR_SPEED_MAX,AIR_SPEED_MAX,0.])) if wind else 0.
 rel=speed*direction-v[F].mean(axis=1);vn=np.sum(rel*n,axis=1)
 tri_force=(.5*AIR_DENSITY*DRAG*tri_area*vn*np.abs(vn))[:,None]*n
 for j in range(3):np.add.at(f,F[:,j],tri_force/3.)
 return f,speed
def project_plane(x,accum):
 hits=0
 for g in sample_groups:
  ids=sample_ids[g];b=sample_weights[g];p=(x[ids]*b[...,None]).sum(axis=1)
  err=p[:,2]-(PLANE_Z-CLEARANCE)
  den=(w[ids]*b*b).sum(axis=1);act=(err>0)&(den>0)
  dl=np.divide(err,den,out=np.zeros_like(err),where=act)
  for j in range(3):
   dz=-w[ids[:,j]]*b[:,j]*dl
   x[ids[:,j],2]+=dz;accum[ids[:,j],2]+=dz
  hits+=int(act.sum())
 return hits

# Simultaneous triangle-metric corotated membrane, local/global implicit
# step. Original flat material UV is the only rest. Fixed SPD matrix
# uses kg/s2 mass term and K [N/m]*A0 [m2]=J material energy. Each F is
# 3x2; closest orthonormal two-frame gives isotropic corotated membrane,
# not a calibrated anisotropic historical linen law.
def make_metric_coefficients():
 a=uv_delta(F[:,0],F[:,1]);b=uv_delta(F[:,0],F[:,2])
 Dm=np.stack([a,b],axis=2)
 assert np.min(np.abs(np.linalg.det(Dm)))>1e-12
 inv=np.linalg.inv(Dm)
 coeff=np.empty((len(F),3,2),np.float64)
 coeff[:,1]=inv[:,0];coeff[:,2]=inv[:,1];coeff[:,0]=-coeff[:,1]-coeff[:,2]
 np.testing.assert_allclose(coeff.sum(axis=1),0.,atol=1e-12,rtol=0)
 return coeff
coeff=make_metric_coefficients()
mat_weight=MEMBRANE_MODULUS*tri_area
def deformation(x):
 return np.einsum("fvc,fvd->fcd",x[F],coeff)
def membrane_local(x):
 FF=deformation(x)
 U,s,Vh=np.linalg.svd(FF,full_matrices=False)
 if np.min(s)<1e-10:raise RuntimeError("Degenerate membrane deformation")
 target=U@Vh
 energy=.5*float(np.sum(mat_weight*np.sum((FF-target)**2,axis=(1,2))))
 return target,s,energy
def membrane_gradient(x):
 target,_,energy=membrane_local(x)
 diff=deformation(x)-target
 local=np.einsum("fvd,fcd->fvc",coeff,diff)*mat_weight[:,None,None]
 gg=np.zeros_like(x)
 for j in range(3):np.add.at(gg,F[:,j],local[:,j])
 return energy,gg
def make_membrane_system():
 tick=time.perf_counter();n=len(x0)
 L=np.zeros((n,n),np.float64)
 for j in range(3):
  for k in range(3):
   z=mat_weight*np.sum(coeff[:,j]*coeff[:,k],axis=1)
   np.add.at(L,(F[:,j],F[:,k]),z)
 assert np.max(np.abs(L-L.T))<1e-9
 H=L+np.diag(m_area/DT**2)
 free=np.flatnonzero(w>0)
 HH=H[np.ix_(free,free)]
 np.linalg.cholesky(HH)  # independent SPD check, not an explicit inverse of singular system
 inv=np.linalg.inv(HH)  # cached finite small/demonstration dense global inverse
 probe=np.sin(np.arange(len(free),dtype=np.float64)*.3)
 err=float(np.linalg.norm(HH@(inv@probe)-probe)/max(np.linalg.norm(probe),1e-15))
 assert err<1e-9
 return H,free,inv,{"free_coordinates":len(free)*3,"factorized_scalar_matrix_size":len(free),"matrix_bytes":int(inv.nbytes),"inverse_solve_relative_residual":err,"factorization_s":time.perf_counter()-tick}
Hmat,free,invH,sysstat=make_membrane_system()
pin_term=Hmat[np.ix_(free,fixed)]@x0[fixed]
print("MORPHSTAGE_METRIC_SYSTEM",json.dumps(sysstat),flush=True)
PD_STATS=[]
def implicit_membrane(y):
 # One implicit membrane sub-step using the predicted inertial target.
 # 8 local/global iterations, all material triangles in one SPD solve;
 # subsequent existing bend/contact are explicitly operator-split, not
 # hidden modifications of inertia target or extra membrane iterations.
 x=y.copy();x[fixed]=x0[fixed]
 objective=[]
 def value(x,mem):return float(mem+.5*np.sum((m_area/DT**2)*np.sum((x-y)**2,axis=1)))
 for i in range(ITERATIONS):
  target,s,mem=membrane_local(x)
  prev=value(x,mem)
  local=np.einsum("fvd,fcd->fvc",coeff,target)*mat_weight[:,None,None]
  rhs=(m_area/DT**2)[:,None]*y
  for j in range(3):np.add.at(rhs,F[:,j],local[:,j])
  trial=x.copy();trial[free]=invH@(rhs[free]-pin_term)
  trial[fixed]=x0[fixed]
  _,sing,mem1=membrane_local(trial);after=value(trial,mem1)
  if after>prev+1e-9*max(1.,prev):raise RuntimeError("Nonmonotonic exact local/global membrane objective")
  objective.append({"iteration":i+1,"objective_before_j":prev,"objective_after_j":after,"min_singular":float(sing.min()),"max_singular":float(sing.max())})
  x=trial
 PD_STATS.append(objective)
 return x

# Local exact mass-weighted two-leg tangent, with global nonlinear
# material-edge/area acceptance after each disjoint bend group. Unlike
# the rejected global PCG, only a 2x2 system per triplet. Same flat bend
# energy and material compliance; no extra body targets, no retuning.
LOCAL_STATS=[]
PAIR_TOL=1e-4
MAX_PAIR_RETRACT=3
MAX_GROUP_BACKTRACK=7
def solve2(a,b,c,r,s):
 # PSD [[a,b],[b,c]], exact inverse for full rank; Moore-Penrose
 # rank-one limit when one constraint is redundant. No damping term.
 tr=a+c;det=a*c-b*b
 full=det>1e-12*tr*tr
 u=np.divide(c*r-b*s,det,out=np.zeros_like(r),where=full)
 v=np.divide(a*s-b*r,det,out=np.zeros_like(r),where=full)
 rank=(~full)&(tr>1e-20)
 u[rank]=(a[rank]*r[rank]+b[rank]*s[rank])/(tr[rank]**2)
 v[rank]=(b[rank]*r[rank]+c[rank]*s[rank])/(tr[rank]**2)
 return u,v
def legs(p):
 a=p[:,0]-p[:,1];b=p[:,1]-p[:,2]
 l=np.linalg.norm(a,axis=1);m=np.linalg.norm(b,axis=1)
 if np.any((l<=1e-10)|(m<=1e-10)):raise RuntimeError("Degenerate bend pair")
 return a/l[:,None],b/m[:,None],l,m
def jmat(p,weights):
 n,m,l,r=legs(p)
 a=weights[:,0]+weights[:,1];c=weights[:,1]+weights[:,2]
 b=-weights[:,1]*np.sum(n*m,axis=1)
 return n,m,l,r,a,b,c
def projected_gradient(p,weights,grad):
 n,m,l,r,a,b,c=jmat(p,weights)
 move=weights[...,None]*grad
 rhs1=np.sum(n*(move[:,0]-move[:,1]),axis=1)
 rhs2=np.sum(m*(move[:,1]-move[:,2]),axis=1)
 u,v=solve2(a,b,c,rhs1,rhs2)
 g=grad.copy();g[:,0]-=u[:,None]*n;g[:,1]+=u[:,None]*n-v[:,None]*m;g[:,2]+=v[:,None]*m
 g[weights==0]=0
 actual=weights[...,None]*g
 linear_res=np.stack([np.sum(n*(actual[:,0]-actual[:,1]),axis=1),np.sum(m*(actual[:,1]-actual[:,2]),axis=1)],axis=1)
 return g,linear_res
def retract_pairs(trial,weights,target1,target2,reference1,reference2):
 for j in range(MAX_PAIR_RETRACT+1):
  n,m,l,r,a,b,c=jmat(trial,weights)
  e1=l-target1;e2=r-target2
  error=max(float(np.max(np.abs(e1)/reference1)),float(np.max(np.abs(e2)/reference2)))
  if error<=PAIR_TOL or j==MAX_PAIR_RETRACT:return trial,error,j
  u,v=solve2(a,b,c,e1,e2)
  trial[:,0]-=weights[:,0,None]*u[:,None]*n
  trial[:,1]+=weights[:,1,None]*(u[:,None]*n-v[:,None]*m)
  trial[:,2]+=weights[:,2,None]*v[:,None]*m
def oracle():
 # Independent explicit 2x9 SVD, unequal inverse masses, pins,
 # and two collinear redundant leg rows. Compare displacement,
 # not unconstrained gradient at fixed coordinates.
 p=np.array([[[0.,0.,0.],[.5,.2,.1],[.9,.6,.3]],[[0.,0.,0.],[.5,0.,0.],[1.,0.,0.]],[[0.,0.,0.],[.5,.2,.1],[.9,.6,.3]]])
 weights=np.array([[.5,2.,1.3],[0.,1.,0.],[0.,1.,2.]])
 raw=np.array([[[.3,-.2,.1],[.4,.2,-.3],[.1,.4,.2]],[[.1,.2,.1],[.2,-.4,.1],[.3,.2,.4]],[[.1,.2,.1],[.2,-.4,.1],[.3,.2,.4]]])
 got,res=projected_gradient(p,weights,raw)
 maxerr=0.
 for i in range(len(p)):
  n,m,_,_=legs(p[i:i+1]);J=np.zeros((2,9))
  J[0,:3]=n[0];J[0,3:6]=-n[0];J[1,3:6]=m[0];J[1,6:]= -m[0]
  W=np.repeat(weights[i],3);rr=W*raw[i].ravel()
  ref=rr-W*(J.T@np.linalg.pinv((J*W)@J.T,rcond=1e-12)@(J@rr))
  maxerr=max(maxerr,float(np.max(np.abs(ref-(weights[i,:,None]*got[i]).ravel()))))
  np.testing.assert_allclose(ref,(weights[i,:,None]*got[i]).ravel(),rtol=0,atol=1e-12)
 np.testing.assert_allclose(res,0,rtol=0,atol=1e-12)
 # Finite two-edge retraction preserves pinned endpoints exactly.
 n,m,l,r=legs(p);trial=p+(.005*weights[...,None]*got)
 q,err,steps=retract_pairs(trial.copy(),weights,l,r,l,r)
 assert err<=PAIR_TOL and np.array_equal(q[weights==0],p[weights==0])
 print("MORPHSTAGE_LOCAL_PAIR_ORACLE",json.dumps({"svd_cases":len(p),"includes_rank1":True,"max_weighted_displacement_error":maxerr,"max_tangent_residual":float(np.max(np.abs(res))),"finite_pair_retraction_error":err,"retraction_iterations":steps}),flush=True)
oracle()
def energy_all(x):
 val,_=bend_data(x,B)
 return .5*float(np.sum((val-bend_rest)**2/bend_compliance))
def measure_strain(x):
 length=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)
 p=x[F];area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
 return length,area
def project_bends(x,w,lam):
 start=time.perf_counter()
 accepted=[];rejected=0;tries=0;maxres=0.;maxret=0.;maxdelta=0.;energy_start=energy_all(x)
 for group in bend_groups:
  ids=B[group];weights=w[ids];old=x[ids].copy()
  value,grad=bend_data(x,ids)
  gt,res=projected_gradient(old,weights,grad)
  comp=bend_compliance[group]/DT**2
  den=np.sum(weights*np.sum(gt*gt,axis=2),axis=1)+comp
  dl=(-(value-bend_rest[group])-comp*lam[group])/den
  proposal=weights[...,None]*dl[:,None,None]*gt
  # The actual raw differential displacement is tangent to both
  # adjacent structural legs, independent of arbitrary gradient scale.
  n,m,l,r=legs(old)
  t1=np.sum(n*(proposal[:,0]-proposal[:,1]),axis=1)
  t2=np.sum(m*(proposal[:,1]-proposal[:,2]),axis=1)
  rel=max(float(np.max(np.abs(t1)/l0[group])),float(np.max(np.abs(t2)/l1[group])))
  maxres=max(maxres,rel)
  before_l,before_a=measure_strain(x);energy0=energy_all(x)
  low=np.minimum(before_l,.92*rest_e);high=np.maximum(before_l,1.08*rest_e)
  alow=np.minimum(before_a,.92*tri_area);ahigh=np.maximum(before_a,1.08*tri_area)
  total_bound=max(abs(float(before_a.sum()/tri_area.sum())-1.),.001)
  group_ok=False
  for i in range(MAX_GROUP_BACKTRACK+1):
   alpha=2.**(-i);tries+=1
   q=old+alpha*proposal
   try:q,err,_=retract_pairs(q,weights,l,r,l0[group],l1[group])
   except RuntimeError:continue
   if err>PAIR_TOL:continue
   y=x.copy();y[ids.ravel()]=q.reshape(-1,3)
   ll,ar=measure_strain(y)
   ok=(np.all(ll>=low-1e-10) and np.all(ll<=high+1e-10) and np.all(ar>=alow-1e-10) and np.all(ar<=ahigh+1e-10) and abs(float(ar.sum()/tri_area.sum())-1.)<=total_bound+1e-10)
   if not ok or energy_all(y)>energy0+1e-12:continue
   maxdelta=max(maxdelta,float(np.linalg.norm(q-old,axis=2).max()*1000))
   maxret=max(maxret,err);accepted.append(alpha)
   x[:]=y;lam[group]+=alpha*dl;group_ok=True;break
  if not group_ok:rejected+=1
 assert np.array_equal(x[fixed],x0[fixed])
 LOCAL_STATS.append({"groups":len(bend_groups),"accepted_groups":len(accepted),"rejected_groups":rejected,"accepted_alpha":quant(accepted),"tries":tries,"max_pair_tangent_residual_relative":maxres,"max_pair_retraction_relative":maxret,"max_group_vertex_displacement_mm":maxdelta,"energy_before_j":energy_start,"energy_after_j":energy_all(x),"elapsed_s":time.perf_counter()-start})


# One coupled aggregate material-area inequality, using original flat
# area and actual triangle area gradients. No calibrated new elastic
# coefficient: this is an experimental hard inextensible-area safety
# constraint active ONLY outside the unchanged +/-0.1% total area gate.
# It is applied in the same position/velocity update and 8-iteration
# membrane / local bend / actual contact solve, not post-render scaling.
AREA_RECORDS=[]
AREA_LIMIT=.001
A0=float(tri_area.sum())
def aggregate_area_gradient(x):
 q=x[F];a=q[:,0];b=q[:,1];c=q[:,2]
 cross=np.cross(b-a,c-a);ln=np.linalg.norm(cross,axis=1)
 if np.min(ln)<1e-12:raise RuntimeError("Degenerate true fabric area")
 n=cross/ln[:,None]
 gb=.5*np.cross(c-a,n);gc=.5*np.cross(n,b-a);ga=-gb-gc
 grad=np.zeros_like(x)
 for j,g0 in enumerate((ga,gb,gc)):
  np.add.at(grad,F[:,j],g0)
 return .5*float(ln.sum()),grad
def area_oracle():
 value,gradient=aggregate_area_gradient(x0)
 np.testing.assert_allclose(gradient.sum(axis=0),0.,atol=1e-11,rtol=0)
 max_error=0.
 # Independent central differences on actual material positions including
 # a fixed support and free interior/hem (no raw geometry emitted).
 indices=[int(fixed[0]),int(ncol),int(len(x0)//2),int(len(x0)-2)]
 for k in indices:
  for ax in range(3):
   eps=1e-7;a=x0.copy();b=x0.copy();a[k,ax]+=eps;b[k,ax]-=eps
   num=(aggregate_area_gradient(a)[0]-aggregate_area_gradient(b)[0])/(2.*eps)
   error=abs(num-gradient[k,ax]);max_error=max(max_error,float(error))
   assert error<5e-8
 shifted=x0+np.array([.47,-.23,.12])
 got,_=aggregate_area_gradient(shifted)
 assert abs(got-value)<1e-12
 print("MORPHSTAGE_AREA_ORACLE",json.dumps({"actual_gradient_cases":len(indices)*3,"max_gradient_error_m":max_error,"translation_invariant":True,"sum_gradient_zero":True,"initial_area_ratio":value/A0,"hard_aggregate_tolerance":AREA_LIMIT}),flush=True)
area_oracle()

# Last candidate: condition the aggregate area correction by a SMALL
# mass-weighted tangent of actual material constraints that the current
# finite area proposal would otherwise violate. No full structural PCG
# and no unbounded active-set iteration. Original material/physics gates
# and unchanged 0.1% aggregate activation stay binding.
ACTIVE_ROUNDS=4
MAX_ACTIVE=128
ACTIVE_RETRACT=2
ACTIVE_REL_TOL=1e-6
def face_gradients(x):
 q=x[F];p=q[:,1]-q[:,0];r=q[:,2]-q[:,0]
 cross=np.cross(p,r);ln=np.linalg.norm(cross,axis=1)
 if np.min(ln)<1e-12:raise RuntimeError("Degenerate true material triangle")
 n=cross/ln[:,None];gb=.5*np.cross(r,n);gc=.5*np.cross(n,p)
 return np.stack([-gb-gc,gb,gc],axis=1)
def active_rows(x,edge_ids,face_ids):
 # Each row acts in its own true material relative units. Scaling by the
 # material reference improves conditioning without changing the tangent.
 J=np.zeros((len(edge_ids)+len(face_ids),len(x)*3))
 if len(edge_ids):
  pair=E[edge_ids];d=x[pair[:,0]]-x[pair[:,1]];length=np.linalg.norm(d,axis=1)
  if np.min(length)<1e-10:raise RuntimeError("Degenerate active edge")
  gradient=d/length[:,None]/rest_e[edge_ids,None]
  r=np.arange(len(edge_ids))
  for ax in range(3):
   J[r,pair[:,0]*3+ax]=gradient[:,ax]
   J[r,pair[:,1]*3+ax]=-gradient[:,ax]
 if len(face_ids):
  idx=F[face_ids];gr=face_gradients(x)[face_ids]/tri_area[face_ids,None,None]
  r=np.arange(len(face_ids))+len(edge_ids)
  for j in range(3):
   for ax in range(3):
    J[r,idx[:,j]*3+ax]=gr[:,j,ax]
 return J
def small_psd(A,rhs):
 eig,Q=np.linalg.eigh(A)
 cutoff=max(float(eig[-1]),1e-30)*1e-12
 good=eig>cutoff
 z=Q.T@rhs
 mul=np.divide(z,eig,out=np.zeros_like(z),where=good)
 lam=Q@mul
 err=float(np.max(np.abs(A@lam-rhs)))
 return lam,int(np.count_nonzero(good)),err
def project_area_gradient(g,W,J):
 # W has zero pinned weights. Uniform W rescaling cancels from actual
 # correction and prevents unit scaling from distorting the small solve.
 w0=W/np.mean(W[W>0]);wr=np.repeat(w0,3);gg=g.ravel()
 if not len(J):
  v=wr*gg
  return v.reshape(g.shape),{"rank":0,"solve_error":0.,"tangent_raw_residual":0.}
 A=(J*wr)@J.T;rhs=J@(wr*gg)
 lam,rank,error=small_psd(A,rhs)
 v=wr*(gg-J.T@lam)
 return v.reshape(g.shape),{"rank":rank,"solve_error":error,"tangent_raw_residual":float(np.max(np.abs(J@v)))}
def active_oracle():
 # Actual mass projection versus independent pseudoinverse, including
 # duplicate active constraints and pinned position. Target area
 # differential is exactly achieved in admissible tangent direction.
 g=np.array([[.3,-.4,.2],[.6,.2,-.1],[-.1,.3,.5]])
 W=np.array([0.,.7,2.3]);J=np.array([[1.,0,0,-1,0,0,0,0,0],[0,0,0,0,1,0,0,-1,0],[1.,0,0,-1,0,0,0,0,0]])
 wr=np.repeat(W/np.mean(W[W>0]),3);rhs=J@(wr*g.ravel());A=(J*wr)@J.T
 ref=wr*(g.ravel()-J.T@np.linalg.pinv(A,rcond=1e-12)@rhs)
 got,info=project_area_gradient(g,W,J)
 np.testing.assert_allclose(got.ravel(),ref,rtol=0,atol=1e-12)
 np.testing.assert_allclose(J@got.ravel(),0,rtol=0,atol=1e-12)
 C=.015;den=float(np.sum(g*got));delta=-C*got/den
 assert den>0 and abs(float(np.sum(g*delta))+C)<1e-12
 assert np.all(delta[0]==0)
 print("MORPHSTAGE_ACTIVE_AREA_ORACLE",json.dumps({"duplicate_rows":True,"nonuniform_mass_and_pin":True,"pseudoinverse_max_error":float(np.max(np.abs(got.ravel()-ref))),"active_tangent_residual":float(np.max(np.abs(J@delta.ravel()))),"target_area_linear_error":float(abs(np.sum(g*delta)+C)),**info}),flush=True)
active_oracle()
def blocked_constraints(l,ar,low,high,alow,ahigh):
 return np.flatnonzero((l<low-1e-10)|(l>high+1e-10)),np.flatnonzero((ar<alow-1e-10)|(ar>ahigh+1e-10))
def active_retract(y,edge_ids,face_ids,ll0,ar0,W):
 # Small active-only nonlinear retraction toward the CURRENT active
 # measure, not a new material rest. All original material gates are
 # independently checked after finite trial. No global mesh rescale.
 if len(edge_ids)+len(face_ids)==0:return y,0.,0
 wr=np.repeat(W/np.mean(W[W>0]),3)
 error=math.inf
 for j in range(ACTIVE_RETRACT+1):
  ll,ar=measure_strain(y)
  residual=np.r_[(ll[edge_ids]-ll0[edge_ids])/rest_e[edge_ids],(ar[face_ids]-ar0[face_ids])/tri_area[face_ids]]
  error=float(np.max(np.abs(residual)))
  if error<=ACTIVE_REL_TOL or j==ACTIVE_RETRACT:return y,error,j
  J=active_rows(y,edge_ids,face_ids);A=(J*wr)@J.T
  lam,rank,err=small_psd(A,residual)
  candidate=y-(wr*(J.T@lam)).reshape(y.shape);candidate[fixed]=x0[fixed]
  if not np.isfinite(candidate).all():return y,error,j
  y=candidate
 return y,error,ACTIVE_RETRACT
def project_total_material_area(x,w):
 before=x.copy();area,grad=aggregate_area_gradient(before)
 ratio=area/A0;error=abs(ratio-1.)
 stat={"active":error>AREA_LIMIT,"before_area_ratio":ratio,"after_area_ratio":ratio,"accepted":False,"alpha":0.,"max_delta_mm":0.,"attempts":[],"active_rounds":[]}
 if error<=AREA_LIMIT:
  AREA_RECORDS.append(stat);return
 C=area-A0
 ll0,ar0=measure_strain(before)
 low=np.minimum(ll0,.92*rest_e);high=np.maximum(ll0,1.08*rest_e)
 alow=np.minimum(ar0,.92*tri_area);ahigh=np.maximum(ar0,1.08*tri_area)
 edge_ids=np.zeros(0,np.int32);face_ids=np.zeros(0,np.int32)
 proposal=None
 # Grow only constraints that the actual proposed finite step violates.
 # Treat both compression and extension, and actual faces: never simply
 # delete difficult constraints. Tangent projection uses their local
 # current measures. If active count gets large, explicitly reject
 # within finite CPU budget, not silently drop constraints.
 for r in range(ACTIVE_ROUNDS+1):
  if len(edge_ids)+len(face_ids)>MAX_ACTIVE:
   stat["budget_exceeded"]=True;proposal=None;break
  J=active_rows(before,edge_ids,face_ids)
  direction,info=project_area_gradient(grad,w,J)
  den=float(np.sum(grad*direction))
  if not np.isfinite(den) or den<=1e-20:
   stat["no_admissible_area_direction"]=True;proposal=None;break
  proposal=-C*direction/den
  stat["active_rounds"].append({"round":r,"active_edges":len(edge_ids),"active_faces":len(face_ids),"active_rank":info["rank"],"small_solve_error":info["solve_error"],"linear_area_target_error_m2":float(abs(np.sum(proposal*grad)+C)),"relative_active_tangent_residual":float(np.max(np.abs(J@proposal.ravel()))) if len(J) else 0.,"proposal_max_mm":float(np.linalg.norm(proposal,axis=1).max()*1000)})
  trial=before+proposal;trial[fixed]=x0[fixed]
  ll,ar=measure_strain(trial)
  ei,fi=blocked_constraints(ll,ar,low,high,alow,ahigh)
  new_e=np.union1d(edge_ids,ei).astype(np.int32);new_f=np.union1d(face_ids,fi).astype(np.int32)
  stat["active_rounds"][-1].update({"actual_full_trial_blocking_edges":int(len(ei)),"actual_full_trial_blocking_faces":int(len(fi))})
  if len(new_e)==len(edge_ids) and len(new_f)==len(face_ids):break
  if r==ACTIVE_ROUNDS:break  # same projected direction; exact final guard below
  edge_ids,face_ids=new_e,new_f
 if proposal is None:
  AREA_RECORDS.append(stat);return
 stat["active_edge_count"]=len(edge_ids);stat["active_face_count"]=len(face_ids)
 stat["proposal_max_mm"]=float(np.linalg.norm(proposal,axis=1).max()*1000)
 for j in range(MAX_GROUP_BACKTRACK+1):
  alpha=2.**(-j);y=before+alpha*proposal;y[fixed]=x0[fixed]
  # Bound nonlinear active-measure retraction to two small solves.
  y,retract_err,nr=active_retract(y,edge_ids,face_ids,ll0,ar0,w)
  ll,ar=measure_strain(y);new_ratio=float(ar.sum()/A0);new_err=abs(new_ratio-1.)
  ei,fi=blocked_constraints(ll,ar,low,high,alow,ahigh)
  bounds=len(ei)==len(fi)==0
  stat["attempts"].append({"alpha":alpha,"ratio":new_ratio,"material_edge_face_nonregression":bounds,"active_retraction_relative":retract_err,"active_retraction_steps":nr,"blocked_edges":int(len(ei)),"blocked_faces":int(len(fi))})
  if bounds and retract_err<=ACTIVE_REL_TOL and new_err<error-1e-12:
   x[:]=y;stat.update({"accepted":True,"alpha":alpha,"after_area_ratio":new_ratio,"max_delta_mm":float(np.linalg.norm(y-before,axis=1).max()*1000)})
   break
 assert np.array_equal(x[fixed],x0[fixed])
 AREA_RECORDS.append(stat)

# Analytic independent metric energy/traction/gradient/rigid invariance.
flat=np.column_stack([uv[:,0],.8-uv[:,1],np.zeros(nverts)])
FF=deformation(flat)
np.testing.assert_allclose(np.einsum("fci,fcj->fij",FF,FF),np.broadcast_to(np.eye(2),(len(F),2,2)),rtol=0,atol=1e-12)
_,_,flat_energy=membrane_local(flat)
turn=.413;R=np.array([[math.cos(turn),-math.sin(turn),0.],[math.sin(turn),math.cos(turn),0.],[0.,0.,1.]])
rigid=flat@R.T+np.array([.3,-.4,.1])
np.testing.assert_allclose(np.einsum("fci,fcj->fij",deformation(rigid),deformation(rigid)),np.broadcast_to(np.eye(2),(len(F),2,2)),rtol=0,atol=1e-12)
# In affine uniaxial stretch eps with zero warp/shear, exact corotated
# continuum traction is K * eps * width, nodal boundary force partition
# by strip tributary width. Interior forces cancel.
eps=.02;stretch=flat.copy();stretch[:,1]=.8-(1.+eps)*uv[:,1]
energy,gradient=membrane_gradient(stretch)
expected_energy=.5*MEMBRANE_MODULUS*float(tri_area.sum())*eps*eps
assert abs(energy-expected_energy)<1e-12
widths=np.full(ncol,du);widths[[0,-1]]*=.5
expected=np.zeros_like(stretch)
expected[:ncol,1]=MEMBRANE_MODULUS*eps*widths
expected[-ncol:,1]=-MEMBRANE_MODULUS*eps*widths
np.testing.assert_allclose(gradient,expected,rtol=0,atol=1e-10)
# Independent finite differences on 12 nontrivial posed coordinate
# perturbations, including warp, weft, shear and out-of-plane terms.
rng=np.random.default_rng(8);probe=stretch+rng.uniform(-.0007,.0007,stretch.shape)
E0,grad=membrane_gradient(probe);maxerr=0.
for i in [0,13,49,95]:
 for ax in range(3):
  h=1e-7;p=probe.copy();q=probe.copy();p[i,ax]+=h;q[i,ax]-=h
  num=(membrane_local(p)[2]-membrane_local(q)[2])/(2*h)
  maxerr=max(maxerr,float(abs(num-grad[i,ax])))
  assert abs(num-grad[i,ax])<2e-7
Er,gr=membrane_gradient(probe@R.T+np.array([.12,.6,-.24]))
assert abs(Er-E0)<1e-12;np.testing.assert_allclose(gr,grad@R.T,rtol=0,atol=1e-9)
# Verify exact metric system against direct dense solve for a fixed RHS.
A=Hmat[np.ix_(free,free)];rhs=np.cos(np.arange(len(free))*0.371)
np.testing.assert_allclose(invH@rhs,np.linalg.solve(A,rhs),rtol=0,atol=1e-10)
# Independent synthetic plane contact oracle: intentionally penetrate one
# free actual test vertex; apply same mass sample projector and verify.
test=x0.copy();target=PLANE_Z-CLEARANCE;test[-1,2]=target+.002
acc=np.zeros_like(test);hits=project_plane(test,acc)
assert hits>0 and np.max(test[:,2]-target)<1e-12 and np.array_equal(test[fixed],x0[fixed])
print("MORPHSTAGE_METRIC_ANALYTIC",json.dumps({"sheet_8x12":True,"vertices":nverts,"faces":len(F),"area_m2":float(tri_area.sum()),"mass_kg":float(m_area.sum()),"flat_metric_energy_j":flat_energy,"exact_affine_strain":eps,"expected_traction_n":float(MEMBRANE_MODULUS*eps*(ncol-1)*du),"measured_traction_n":float(-gradient[-ncol:,1].sum()),"expected_membrane_energy_j":expected_energy,"actual_membrane_energy_j":energy,"gradient_max_finite_diff_error_n":maxerr,"rigid_invariance":True,"direct_global_solve":True,"synthetic_contact_oracle":True,"synthetic_contact_projections":hits}),flush=True)
check_budget()
def step_metric(x,v,wind,t):
 f,speed=force(x,v,wind,t)
 newv=np.exp(-AIR_DAMPING*DT)*(v+DT*(GRAVITY+f/m_area[:,None]))
 prev=x.copy();y=x+DT*newv;y[fixed]=x0[fixed]
 # Simultaneous membrane substep, then unchanged local-pair bending,
 # active area correction and true synthetic plane contact split.
 x=implicit_membrane(y)
 mem_l,mem_a=measure_strain(x)
 lb=np.zeros(len(B));accum=np.zeros_like(x);contact=0
 for i in range(ITERATIONS):
  project_bends(x,w,lb);project_total_material_area(x,w);contact+=project_plane(x,accum);x[fixed]=x0[fixed]
 vv=(x-prev)/DT
 mag=np.linalg.norm(accum,axis=1);active=np.flatnonzero(mag>1e-12)
 if len(active):
  n=accum[active]/mag[active,None];normal_v=np.sum(vv[active]*n,axis=1)
  tangent=vv[active]-normal_v[:,None]*n;tv=np.linalg.norm(tangent,axis=1)
  scale=np.maximum(0.,1.-FRICTION*mag[active]/DT/np.maximum(tv,1e-12))
  vv[active]=np.maximum(0.,normal_v)[:,None]*n+scale[:,None]*tangent
 vv[fixed]=0.
 assert np.isfinite(x).all() and np.isfinite(vv).all()
 return x,vv,contact,speed,{"membrane_edge_min":float(np.min(mem_l/rest_e)),"membrane_edge_max":float(np.max(mem_l/rest_e)),"membrane_total_area_ratio":float(mem_a.sum()/tri_area.sum())}
def metric_check(p):
 ll,ar=measure_strain(p);rr=ll/rest_e;aa=ar/tri_area
 return {"edge_min":float(rr.min()),"edge_max":float(rr.max()),"compressed":int((rr<.92).sum()),"extended":int((rr>1.08).sum()),"area_min":float(aa.min()),"area_max":float(aa.max()),"area_outside":int(((aa<.92)|(aa>1.08)).sum()),"total_area_ratio":float(ar.sum()/tri_area.sum()),"pin_error":float(np.max(np.linalg.norm(p[fixed]-x0[fixed],axis=1))),"plane_min_gap_m":float(np.min(PLANE_Z-p[:,2]))}
prefix=[];ends={};arms=[]
for wind in (False,True):
 x=x0.copy();vel=np.zeros_like(x);frames=[];contacts=0
 for k in range(STEPS+1):
  check_budget()
  if k:
   x,vel,hit,speed,mem=step_metric(x,vel,wind,(k-1)*DT);contacts+=hit
  else:mem={};speed=0.
  if k<=30:
   if not wind:prefix.append((x.copy(),vel.copy()))
   else:
    np.testing.assert_array_equal(x,prefix[k][0]);np.testing.assert_array_equal(vel,prefix[k][1])
  mm=metric_check(x)
  good=not (mm["compressed"] or mm["extended"] or mm["area_outside"] or abs(mm["total_area_ratio"]-1.)>.001 or mm["pin_error"] or mm["plane_min_gap_m"]<CLEARANCE-1e-7)
  if k%5==0 or not good:
   tree=BVHTree.FromPolygons(x.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
   self0=sum(1 for i,j in tree.overlap(tree) if i<j and not np.any(F[i,:,None]==F[j,None,:]))
   plane0=len(tree.overlap(plane_tree))
   good=good and self0==plane0==0
   record={"wind":wind,"step":k,"time_s":k*DT,**mm,**mem,"self_overlap":self0,"plane_overlap":plane0,"cumulative_contact_projections":contacts,"gate":bool(good)}
   print("MORPHSTAGE_METRIC_SYNTHETIC_FRAME",json.dumps(record,allow_nan=False),flush=True)
   frames.append(record)
  if not good:
   print("MORPHSTAGE_METRIC_SYNTHETIC_FINAL",json.dumps({"all_gates_pass":False,"hold":"first actual material or synthetic contact failure","wind":wind,"step":k,"material":mm,"elapsed_s":time.perf_counter()-START,"real_gnm_not_tested":True}),flush=True)
   raise SystemExit(0)
 ends[wind]=x.copy()
 arms.append({"wind":wind,"completed_steps":STEPS,"authored_frames":len(frames),"contact_projections":contacts})
delta=ends[True]-ends[False];hem=delta[-ncol:]
response=float(np.mean(hem@direction)*1000)
good=response>0
print("MORPHSTAGE_METRIC_SYNTHETIC_FINAL",json.dumps({"all_gates_pass":bool(good),"hold":None if good else "wind causal direction failed","arms":arms,"prefix_bit_exact":True,"mean_hem_wind_response_mm":response,"hem_response_rms_mm":float(np.sqrt(np.mean(np.sum(hem**2,axis=1)))*1000),"elapsed_s":time.perf_counter()-START,"real_gnm_not_tested":True,"all_true_internal_material_contact_gates_pass":True}),flush=True)
