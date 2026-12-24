"""Final bounded active-set area correction experiment on same true material.
No rest/material gate or production change. CPU budget for active rows remains fixed.
"""
from pathlib import Path
import runpy,hashlib
a=Path(__file__).with_name("diagnose_planar_chiton_distributed_folds.py")
s=a.read_bytes()
assert hashlib.sha1(("blob %d"%len(s)).encode()+bytes(1)+s).hexdigest()=="274ba7aaaa906980b9e70df00b6ebcf1b8948355"
g=runpy.run_path(str(a))

# Use exact verified initialization from the previous independent candidate.
assert g["candidate"]["all_initial_gates_pass"] and g["candidate"]["all_normal_source_n_retained"]==8295, "exact static all-ten gate required before dynamics"
# Explicit alias the verified pose, fixed old scoring populations, and new
# flat material data. No old placed lower geometry is used as new rest.
for name in ("np","math","json","time","hashlib","os","bpy","BVHTree","collide","body_tree","sign","colliders","p_new","Fnew","Enew","rest_len","rest_area","vertex_area_new","mass_new","uv_delta","nrow","ncol","N","report","source_group","skin_vertices","skin_faces","VIEWS","render_path","fixed_indices","quant"):
 globals()[name]=g[name]
assert bpy.app.version==(4,3,2) and not bpy.app.online_access
E=Enew;F=Fnew;rest_e=rest_len;tri_area=rest_area;vertex_area=vertex_area_new;m_area=mass_new
x0=p_new.astype(np.float64).copy();nverts=len(x0)
fixed=fixed_indices.copy()
assert len(fixed)==40 and len(x0)==nrow*ncol and len(F)==2*(nrow-1)*ncol
w=1./m_area;w[fixed]=0.
assert np.count_nonzero(w==0)==40
np.testing.assert_allclose(m_area.sum(),.20531643630270108,rtol=0,atol=1e-12)
edge_lookup={tuple(e):i for i,e in enumerate(E)}
edge_area=np.zeros(len(E),dtype=np.float64)
for f,area0 in zip(F,tri_area,strict=True):
 for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
  edge_area[edge_lookup[tuple(sorted((int(a),int(b))))]]+=area0/3.
assert np.all(edge_area>0) and abs(edge_area.sum()-tri_area.sum())<1e-12
MEMBRANE_MODULUS=500.
edge_compliance=rest_e*rest_e/(MEMBRANE_MODULUS*edge_area)
# Fixed experiment parameters: no resolution search or retuning between arms.
DT=1./120.;ITERATIONS=8;STEPS=60
AIR_DENSITY=1.225;AIR_SPEED_MAX=2.;DRAG=1.;AIR_DAMPING=.6
BEND_ENERGY_J=.002;FRICTION=.25
GRAVITY=np.array([0.,-9.81,0.])
direction=np.array([math.sin(math.radians(40)),0.,math.cos(math.radians(40))])
# Deterministic independent hyperedge groups for sequential XPBD updates.
def color_groups(ids):
 used=np.zeros(nverts,dtype=np.uint64);group=[]
 for j,row in enumerate(ids):
  bits=int(np.bitwise_or.reduce(used[row]))
  color=0
  while ((bits>>color)&1):color+=1
  assert color<64
  if color==len(group):group.append([])
  group[color].append(j)
  used[np.unique(row)]|=np.uint64(1)<<np.uint64(color)
 groups=[np.asarray(g,np.int32) for g in group]
 for g in groups:
  unique=np.concatenate([np.unique(ids[q]) for q in g])
  assert len(unique)==len(np.unique(unique))
 return groups
edge_groups=color_groups(E)

# Actual periodic flat rectangle: material ring and longitudinal
# directions are straight in the unwrapped rest plane, including seams.
# No initial pleat curvature is declared to be rest curvature.
B=[]
for i in range(nrow):
 for c in range(ncol):
  B.append((i*ncol+(c-1)%ncol,i*ncol+c,i*ncol+(c+1)%ncol))
for i in range(1,nrow-1):
 for c in range(ncol):B.append(((i-1)*ncol+c,i*ncol+c,(i+1)*ncol+c))
B=np.asarray(B,np.int32);bend_groups=color_groups(B)
CHORD_EPS=1e-6
def bend_data(x,ids):
 a=x[ids[:,1]]-x[ids[:,0]]
 b=x[ids[:,2]]-x[ids[:,1]]
 la=np.linalg.norm(a,axis=1);lb=np.linalg.norm(b,axis=1)
 if min(float(la.min()),float(lb.min()))<1e-9:raise RuntimeError("Degenerate bend material")
 u=a/la[:,None];v=b/lb[:,None]
 delta=v-u;value=np.sqrt(np.sum(delta*delta,axis=1)+CHORD_EPS**2)
 q=delta/value[:,None]
 ga=(q-np.sum(q*u,axis=1)[:,None]*u)/la[:,None]
 gb=(q-np.sum(q*v,axis=1)[:,None]*v)/lb[:,None]
 return value,np.stack([ga,-ga-gb,gb],axis=1)

a=uv_delta(B[:,0],B[:,1]);bb=uv_delta(B[:,1],B[:,2])
l0=np.linalg.norm(a,axis=1);l1=np.linalg.norm(bb,axis=1)
assert np.all(l0>0) and np.all(l1>0)
np.testing.assert_allclose(a/l0[:,None],bb/l1[:,None],atol=1e-12,rtol=0)
bend_rest=np.full(len(B),CHORD_EPS)
h=(l0+l1)*.5
A_b=vertex_area[B[:,1]]*.5
# Preserve the previous metric-bend experimental rigidity, NOT a new
# calibration against old-shaped or current 3D rest.
D=.00011968549358315485
bend_compliance=1./(D*A_b/(h*h))
assert np.all(np.isfinite(bend_compliance)) and np.min(bend_compliance)>0.
# Verify gradient on genuine new initial folds, including seam points.
ids=B[np.unique([0,1,ncol-1,ncol,len(B)//3,len(B)//2,2*len(B)//3,len(B)-1])]
cd,grad=bend_data(x0,ids)
maxerr=0.
for j,ii in enumerate(ids):
 for k,v in enumerate(ii):
  for axis in range(3):
   eps=1e-9;plus=x0.copy();minus=x0.copy();plus[v,axis]+=eps;minus[v,axis]-=eps
   num=(bend_data(plus,ids[j:j+1])[0][0]-bend_data(minus,ids[j:j+1])[0][0])/(2*eps)
   maxerr=max(maxerr,float(abs(num-grad[j,k,axis])))
   assert abs(num-grad[j,k,axis])<2e-5
print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMICS_PARAMETERS",json.dumps({"dt_s":DT,"steps":STEPS,"iterations":ITERATIONS,"authored_fps":24,"same_membrane_modulus_n_m":MEMBRANE_MODULUS,"same_metric_bend_rigidity_j":D,"flat_bend_rest_chord":CHORD_EPS,"free_vertices":int(np.count_nonzero(w)),"fixed_original_cut_supports":len(fixed),"material_area_m2":float(tri_area.sum()),"total_material_mass_kg":float(m_area.sum()),"edge_constraints":len(E),"bend_constraints":len(B),"initial_fold_gradient_max_error":maxerr,"same_air_density":AIR_DENSITY,"same_normal_drag":DRAG,"same_damping":AIR_DAMPING,"same_friction_proxy":FRICTION,"wind_max_mps":AIR_SPEED_MAX,"wind_direction_deg":40.,"wind_prefix_zero_through_s":.25,"tested_through_s":.5}),flush=True)
vert_ids=np.repeat(np.arange(nverts,dtype=np.int32)[:,None],3,axis=1)
sample_ids=np.concatenate([vert_ids,np.column_stack([E,E[:,1]]),F])
sample_weights=np.concatenate([np.tile([1.,0.,0.],(nverts,1)),np.tile([.5,.5,0.],(len(E),1)),np.full((len(F),3),1./3)])
sample_groups=color_groups(sample_ids)
adv_area=lambda x: np.linalg.norm(np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]),axis=1)*.5
def force(x,v,wind,t):
 f=np.zeros_like(x)
 q=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]])
 norm=np.linalg.norm(q,axis=1)
 if np.min(norm)<1e-10:raise RuntimeError("Degenerate face during force")
 n=q/norm[:,None]
 u=float(np.interp(t,[0.,.25,.5,.75,1.],[0.,0.,AIR_SPEED_MAX,AIR_SPEED_MAX,0.])) if wind else 0.
 rel=u*direction-v[F].mean(axis=1)
 vn=np.sum(rel*n,axis=1)
 # Face reference area (same material across both arms), direction from
 # actual current surface and relative air, pressure sign independent of winding.
 tri_force=(.5*AIR_DENSITY*DRAG*tri_area*vn*np.abs(vn))[:,None]*n
 for k in range(3):np.add.at(f,F[:,k],tri_force/3)
 return f,u
def project_edges(x,w,lam):
 for g in edge_groups:
  ids=E[g];a,b=ids[:,0],ids[:,1];d=x[a]-x[b]
  length=np.linalg.norm(d,axis=1)
  if np.min(length)<1e-9:raise RuntimeError("Degenerate edge")
  n=d/length[:,None];C=length-rest_e[g];comp=edge_compliance[g]/DT**2
  dl=(-C-comp*lam[g])/(w[a]+w[b]+comp)
  lam[g]+=dl
  x[a]+=w[a,None]*dl[:,None]*n;x[b]-=w[b,None]*dl[:,None]*n
def project_bends(x,w,lam):
 for g in bend_groups:
  comp=bend_compliance[g]/DT**2
  ids=B[g];value,gradient=bend_data(x,ids)
  C=value-bend_rest[g]
  denom=(w[ids]*np.sum(gradient*gradient,axis=2)).sum(axis=1)+comp
  dl=(-C-comp*lam[g])/denom;lam[g]+=dl
  for k in range(3):x[ids[:,k]]+=w[ids[:,k],None]*dl[:,None]*gradient[:,k]

def contact_batch(x,w,ids,bary,pos,n,violation,accum):
 active=np.flatnonzero(violation>0)
 if not len(active):return 0
 ids=ids[active];bary=bary[active];n=n[active];violation=violation[active]
 denom=(w[ids]*bary*bary).sum(axis=1);good=denom>0
 if not np.any(good):return 0
 ids,bary,n,violation,denom=ids[good],bary[good],n[good],violation[good],denom[good]
 dl=violation/denom
 for k in range(3):
  delta=(w[ids[:,k]]*bary[:,k]*dl)[:,None]*n
  x[ids[:,k]]+=delta
  accum[ids[:,k]]+=delta
 return len(ids)

def fresh_contact_cache():
 return {'point':np.zeros((len(sample_ids),3)), 'distance':np.zeros(len(sample_ids)), 'outside':np.zeros(len(sample_ids),bool), 'exact_queries':0, 'certified_skips':0}

def project_contacts(x,w,accum,cache):
 hits_body=hits_other=0
 for g in sample_groups:
  ids=sample_ids[g];weights=sample_weights[g]
  p=(x[ids]*weights[...,None]).sum(axis=1)
  n=np.zeros_like(p);violation=np.zeros(len(p))
  contact_faces=np.full(len(p),-1,dtype=np.int32);signed_face=np.zeros(len(p));oriented_normal=np.zeros_like(p)
  # Conservative, exact geometric broad-phase: distance to a fixed triangle
  # set is 1-Lipschitz. If the last query was outside and its distance exceeds
  # the margin plus displacement, this sample cannot have reached the skin.
  # No collision candidates near the contact zone are skipped.
  displacement=np.linalg.norm(p-cache['point'][g],axis=1)
  skip=cache['outside'][g] & (cache['distance'][g]>collide.BODY_CLEARANCE+displacement+1e-7)
  cache['certified_skips']+=int(skip.sum());cache['exact_queries']+=int((~skip).sum())
  for i in np.flatnonzero(~skip):
   v=p[i];hit,no,face,dist=body_tree.find_nearest(tuple(v))
   if face is None:raise RuntimeError("Missing actual body triangle")
   outward=np.asarray(no,dtype=np.float64)*sign[face]
   delta=v-np.asarray(hit,dtype=np.float64)
   # Euclidean distance with actual oriented triangle side (not tangential
   # dot distance). Nearest points on edges may have skewed face normals.
   # This makes the above Lipschitz certificate meaningful.
   outside=float(delta@outward)>=0.
   d=float(dist) if outside else -float(dist)
   cache['point'][g[i]]=v;cache['distance'][g[i]]=float(dist);cache['outside'][g[i]]=outside
   if d<collide.BODY_CLEARANCE:
    dl=float(np.linalg.norm(delta))
    if dl>1e-10:
     n[i]=delta/dl if outside else -delta/dl
    else:n[i]=outward
    violation[i]=collide.BODY_CLEARANCE-d
    contact_faces[i]=int(face);signed_face[i]=d;oriented_normal[i]=outward
  hits_body+=contact_batch(x,w,ids,weights,p,n,violation,accum)
  for name,tree,mn,mx in colliders:
   p=(x[ids]*weights[...,None]).sum(axis=1)
   bounds=np.all((p>=mn-.006)&(p<=mx+.006),axis=1)
   if not np.any(bounds):continue
   n=np.zeros_like(p);violation=np.zeros(len(p))
   for i in np.flatnonzero(bounds):
    hit,no,face,dist=tree.find_nearest(tuple(p[i]),.006)
    if face is None or dist>=.006:continue
    delta=p[i]-np.asarray(hit,dtype=np.float64)
    ss=float(np.linalg.norm(delta))
    if ss<=1e-10:
     # Orientation fallback only at exact zero distance, not a missing geometry substitution.
     normal=np.asarray(no,dtype=np.float64)
     initial_point=(x0[ids[i]]*weights[i,:,None]).sum(axis=0)
     if (initial_point-np.asarray(hit,dtype=np.float64))@normal<0:normal=-normal
    else:normal=delta/ss
    n[i]=normal;violation[i]=.006-ss
   hits_other+=contact_batch(x,w,ids,weights,p,n,violation,accum)
 return hits_body,hits_other
def step(x,v,m,w,wind,time_s,cache):
 f,speed=force(x,v,wind,time_s)
 newv=np.exp(-AIR_DAMPING*DT)*(v+DT*(GRAVITY+f/m[:,None]))
 before=x.copy();x=x+DT*newv;x[fixed]=x0[fixed]
 PHASES.append(phase_mat(x,"prediction",0))
 lam=np.zeros(len(E));lb=np.zeros(len(B));accum=np.zeros_like(x)
 contact_b=contact_g=0
 for iteration in range(ITERATIONS):
  project_edges(x,w,lam)
  PHASES.append(phase_mat(x,"edge",iteration+1))
  project_bends(x,w,lb)
  PHASES.append(phase_mat(x,"local_pair_bend",iteration+1))
  project_total_material_area(x,w)
  PHASES.append(phase_mat(x,"aggregate_area",iteration+1))
  cb,cg=project_contacts(x,w,accum,cache);contact_b+=cb;contact_g+=cg
  x[fixed]=x0[fixed]
  PHASES.append(phase_mat(x,"contact_and_support",iteration+1))
 v=(x-before)/DT
 # Bounded velocity-level tangential friction proxy based on net contact
 # correction; same coefficient in both arms, not calibrated material friction.
 mag=np.linalg.norm(accum,axis=1);active=np.flatnonzero(mag>1e-12)
 if len(active):
  n=accum[active]/mag[active,None]
  normal_v=np.sum(v[active]*n,axis=1)
  tangent=v[active]-normal_v[:,None]*n
  tv=np.linalg.norm(tangent,axis=1)
  scale=np.maximum(0.,1.-FRICTION*mag[active]/DT/np.maximum(tv,1e-12))
  v[active]=np.maximum(0.,normal_v)[:,None]*n+scale[:,None]*tangent
 v[fixed]=0.
 if not np.isfinite(x).all() or not np.isfinite(v).all() or np.max(np.abs(x))>5.:
  raise RuntimeError("Simulation escaped bounded reference")
 return x,v,(contact_b,contact_g),speed
# Nonadjacent triangle overlap diagnostics on actual authored output frames.
# BVH overlap provides a discrete surface test, not continuous self collision.
def overlaps(x):
 cloth=BVHTree.FromPolygons(x.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 count=0
 for i,j in cloth.overlap(cloth):
  if i<j and not np.any(F[i,:,None]==F[j,None,:]):count+=1
 others={name:len(cloth.overlap(tree)) for name,tree,_,_ in colliders}
 return count,int(len(cloth.overlap(body_tree))),others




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

PHASES=[]
def phase_mat(x,label,k):
 ll,ar=measure_strain(x);rr=ll/rest_e;aa=ar/tri_area
 return {"phase":label,"iteration":k,"edge_min":float(rr.min()),"edge_max":float(rr.max()),"compressed":int((rr<.92).sum()),"extended":int((rr>1.08).sum()),"face_area_min":float(aa.min()),"face_area_max":float(aa.max()),"face_area_outside":int(((aa<.92)|(aa>1.08)).sum()),"total_area_ratio":float(ar.sum()/tri_area.sum())}

# One limited starting-response comparison: same prior 120Hz/8 sweeps,
# same 24fps authored frames, same declared pulse through the ramp, stops
# at .5 s. No retuning. Both arms replay from the exact passed planar
# initialization. The full .75/1s hold/decay and movement are NOT tested.
def measure_material(x):
 lengths=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)
 ratio=lengths/rest_e
 ff=x[F]
 ar=.5*np.linalg.norm(np.cross(ff[:,1]-ff[:,0],ff[:,2]-ff[:,0]),axis=1)
 ra=ar/tri_area
 return {"edge_min":float(ratio.min()),"edge_max":float(ratio.max()),"compressed":int((ratio<.92).sum()),"extended":int((ratio>1.08).sum()),"area_min":float(ra.min()),"area_max":float(ra.max()),"area_outside_8pct":int(((ra<.92)|(ra>1.08)).sum()),"area_total_ratio":float(ar.sum()/tri_area.sum()),"fixed_support_max_mm":float(np.linalg.norm(x[fixed]-x0[fixed],axis=1).max()*1000)}
def measure_frame(p):
 pp=p.astype(np.float32)
 old_body=[collide.penetration_stats(q,g["surface"],c) for q,c in zip([pp,pp[E].mean(1),pp[F].mean(1)],[.001,0.,0.],strict=True)]
 ss,body,others=overlaps(pp)
 return {"old_body_sample_v_e_f":old_body,"triangle_body_overlap":body,"triangle_self_overlap":ss,"triangle_other_layer_overlaps":others,"min_hem_y":float(pp[-ncol:,1].min()),"hem_displacement_rms_mm":float(np.sqrt(np.mean(np.sum((pp[-ncol:]-x0[-ncol:])**2,axis=1)))*1000)}
prefix=[]
snapshots={};full_reports=[];all_run=[]
for wind in (False,True):
 x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache();cumulative=np.zeros(2,dtype=np.int64)
 trace=[];frames=[];start=time.perf_counter()
 for k in range(STEPS+1):
  if k:
   PHASES.clear()
   local_start=len(LOCAL_STATS)
   area_start=len(AREA_RECORDS)
   x,v,hits,speed=step(x,v,m_area,w,wind,(k-1)*DT,cache);cumulative+=hits
  else:speed=0.
  p=x.astype(np.float32)
  mt=measure_material(p.astype(np.float64))
  mt.update({"step":k,"time_s":k*DT,"wind_speed_mps":speed})
  trace.append(mt)

  if k:
   ls=LOCAL_STATS[local_start:]
   info={"wind":wind,"step":k,"accepted_groups":sum(q["accepted_groups"] for q in ls),"rejected_groups":sum(q["rejected_groups"] for q in ls),"max_tangent_relative":max(q["max_pair_tangent_residual_relative"] for q in ls),"max_retraction_relative":max(q["max_pair_retraction_relative"] for q in ls),"bend_energy_j":energy_all(x),"bend_elapsed_s":sum(q["elapsed_s"] for q in ls)}
   print("MORPHSTAGE_ACTIVE_AREA_FULL_PAIR_SUMMARY",json.dumps(info,allow_nan=False,separators=(",",":")),flush=True)
   arstat=AREA_RECORDS[area_start:]
   print("MORPHSTAGE_ACTIVE_AREA_CONSTRAINT_STEP",json.dumps({"wind":wind,"step":k,"active":sum(q["active"] for q in arstat),"accepted":sum(q["accepted"] for q in arstat),"max_delta_mm":max(q["max_delta_mm"] for q in arstat),"phases":arstat},allow_nan=False,separators=(",",":")),flush=True)
   failed=mt["compressed"] or mt["extended"] or mt["area_outside_8pct"] or abs(mt["area_total_ratio"]-1.)>.001 or mt["fixed_support_max_mm"]>0
   if failed:
    full,im=report("local_pair_first_failed_step_"+str(k),p,F,E,rest_e,tri_area,mt["fixed_support_max_mm"]/1000.)
    print("MORPHSTAGE_ACTIVE_AREA_FULL_FIRST_FAILURE",json.dumps({"wind":wind,"step":k,"material":mt,"full_contact_source_views":full,"actual_solver_phases":PHASES,"local_pair":info,"aggregate_area_records":arstat,"no_later_trajectory_claim":True,"early_stop":True},allow_nan=False,separators=(",",":")),flush=True)
    raise SystemExit(0)

  if k in (1,2,3,4,5):
   print("MORPHSTAGE_ACTIVE_AREA_FULL_EARLY_MATERIAL",json.dumps({"wind":wind,**mt},allow_nan=False,separators=(",",":")),flush=True)
  if k<=30:
   if not wind:prefix.append((x.copy(),v.copy()))
   else:
    np.testing.assert_array_equal(x,prefix[k][0]);np.testing.assert_array_equal(v,prefix[k][1])
  if k%5==0:
   m=measure_frame(p);m.update({"step":k,"time_s":k*DT,"cumulative_contact_projections":cumulative.tolist()})
   frames.append(m)
   print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMIC_FRAME",json.dumps({"wind":wind,**mt,**m},allow_nan=False,separators=(",",":")),flush=True)
  if k==30 and not wind or k==60:
   snapshots[(wind,k)]=p.copy()
   full,montage=report("new_flat_wind_"+str(wind)+"_step_"+str(k),p,F,E,rest_e,tri_area,mt["fixed_support_max_mm"]/1000.)
   full["wind"]=wind;full["step"]=k
   full_reports.append((full,montage))
   print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMIC_CHECKPOINT",json.dumps(full,allow_nan=False,separators=(",",":")),flush=True)
  if k==30 and wind:
   # State is byte-exact with the zero arm at the same clock; all
   # full source/triangle/coverage results apply identically.
   assert np.array_equal(p,snapshots[(False,30)])
 first_edge=next((q["step"] for q in trace if q["compressed"] or q["extended"]),None)
 first_area=next((q["step"] for q in trace if q["area_outside_8pct"] or abs(q["area_total_ratio"]-1.)>.001),None)
 first_contact=next((q["step"] for q in frames if any(r[0] for r in q["old_body_sample_v_e_f"]) or q["triangle_body_overlap"] or q["triangle_self_overlap"] or any(q["triangle_other_layer_overlaps"].values())),None)
 arm={"wind":wind,"internal_states":len(trace),"authored_frames":len(frames),"first_failed_edge_step":first_edge,"first_failed_extra_area_step":first_area,"first_failed_body_self_other_contact_frame_step":first_contact,"edge_min":min(q["edge_min"] for q in trace),"edge_max":max(q["edge_max"] for q in trace),"internal_compressed_event_count":sum(q["compressed"] for q in trace),"internal_extended_event_count":sum(q["extended"] for q in trace),"true_area_min":min(q["area_min"] for q in trace),"true_area_max":max(q["area_max"] for q in trace),"area_outside_event_count":sum(q["area_outside_8pct"] for q in trace),"max_total_area_error":max(abs(q["area_total_ratio"]-1.) for q in trace),"support_max_mm":max(q["fixed_support_max_mm"] for q in trace),"final_contact_projections":cumulative.tolist(),"exact_body_BVH_queries":cache["exact_queries"],"certified_body_BVH_skips":cache["certified_skips"],"elapsed_s":time.perf_counter()-start}
 all_run.append(arm)
 print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMIC_ARM",json.dumps(arm,allow_nan=False,separators=(",",":")),flush=True)
zero=snapshots[(False,60)];pulse=snapshots[(True,60)]
delta=(pulse-zero).astype(np.float64);free=w>0
hem=delta[-ncol:];hem_rms=float(np.sqrt(np.mean(np.sum(hem**2,axis=1)))*1000)
hem_wind=float(np.mean(hem@direction)*1000)
arms_ok=all(q["first_failed_edge_step"] is None and q["first_failed_extra_area_step"] is None and q["first_failed_body_self_other_contact_frame_step"] is None and q["support_max_mm"]==0 for q in all_run)
checkpoint_ok=all(q["all_initial_gates_pass"] for q,_ in full_reports)
causal={"shared_prefix_through_step_30_bit_exact":True,"hem_mean_forward_wind_response_delta_mm":hem_wind,"hem_rms_pulse_minus_zero_mm":hem_rms,"all_free_vertices_rms_pulse_minus_zero_mm":float(np.sqrt(np.mean(np.sum(delta[free]**2,axis=1)))*1000),"positive_mean_hem_wind_response":hem_wind>0.,"pulse_ramp_cause_only":True}
print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMIC_FINAL",json.dumps({"static_initial_pass":True,"all_internal_and_authored_gates_pass":arms_ok,"all_three_full_checkpoint_gates_pass":checkpoint_ok,"causal":causal,"limited_start_response_all_gates_pass":arms_ok and checkpoint_ok and hem_wind>0.,"not_tested":"full pulse hold/stop, movement, natural garment aesthetics, production or Studio parity"},allow_nan=False),flush=True)
from test_gnm_visual_diagnostic import _png
montage=np.concatenate([im for _,im in full_reports],axis=0);png=_png(montage)
print("MORPHSTAGE_ACTIVE_AREA_FULL_DYNAMIC_RASTER",json.dumps({"shape":list(montage.shape),"sha256":hashlib.sha256(png).hexdigest(),"rows":[["zero_and_pulse",30],["zero",60],["pulse",60]],"views":VIEWS}),flush=True)
if render_path is not None:
 target=render_path.parent/"planar-active-area-dynamic-coverage.png"
 if target.exists() or target.is_symlink():raise FileExistsError(target)
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as out:out.write(png)
