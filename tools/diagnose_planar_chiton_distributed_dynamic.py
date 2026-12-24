"""One fixed gravity/pulse start on exact distributed planar material.
No production solver update, raw asset transfer or dependency.
"""
from pathlib import Path
import runpy,hashlib
p=Path(__file__).with_name("diagnose_planar_chiton_distributed_folds.py")
src=p.read_bytes()
assert hashlib.sha1(("blob %d"%len(src)).encode()+bytes(1)+src).hexdigest()=="274ba7aaaa906980b9e70df00b6ebcf1b8948355"
g=runpy.run_path(str(p))

# Use exact verified initialization from the previous independent candidate.
assert g["candidate"]["all_initial_gates_pass"] and g["candidate"]["all_normal_source_n_retained"]==8295, "exact static all-ten gate required before dynamics"
# Explicit alias the verified pose, fixed old scoring populations, and new
# flat material data. No old placed lower geometry is used as new rest.
for name in ("np","math","json","time","hashlib","os","bpy","BVHTree","collide","body_tree","sign","colliders","p_new","Fnew","Enew","rest_len","rest_area","vertex_area_new","mass_new","uv_delta","nrow","ncol","N","report","source_group","skin_vertices","skin_faces","VIEWS","render_path","fixed_indices"):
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
print("MORPHSTAGE_DISTRIBUTED_DYNAMICS_PARAMETERS",json.dumps({"dt_s":DT,"steps":STEPS,"iterations":ITERATIONS,"authored_fps":24,"same_membrane_modulus_n_m":MEMBRANE_MODULUS,"same_metric_bend_rigidity_j":D,"flat_bend_rest_chord":CHORD_EPS,"free_vertices":int(np.count_nonzero(w)),"fixed_original_cut_supports":len(fixed),"material_area_m2":float(tri_area.sum()),"total_material_mass_kg":float(m_area.sum()),"edge_constraints":len(E),"bend_constraints":len(B),"initial_fold_gradient_max_error":maxerr,"same_air_density":AIR_DENSITY,"same_normal_drag":DRAG,"same_damping":AIR_DAMPING,"same_friction_proxy":FRICTION,"wind_max_mps":AIR_SPEED_MAX,"wind_direction_deg":40.,"wind_prefix_zero_through_s":.25,"tested_through_s":.5}),flush=True)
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
 lam=np.zeros(len(E));lb=np.zeros(len(B));accum=np.zeros_like(x)
 contact_b=contact_g=0
 for iteration in range(ITERATIONS):
  project_edges(x,w,lam)
  project_bends(x,w,lb)
  cb,cg=project_contacts(x,w,accum,cache);contact_b+=cb;contact_g+=cg
  x[fixed]=x0[fixed]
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
   x,v,hits,speed=step(x,v,m_area,w,wind,(k-1)*DT,cache);cumulative+=hits
  else:speed=0.
  p=x.astype(np.float32)
  mt=measure_material(p.astype(np.float64))
  mt.update({"step":k,"time_s":k*DT,"wind_speed_mps":speed})
  trace.append(mt)
  if k in (1,2,3,4,5):
   print("MORPHSTAGE_DISTRIBUTED_EARLY_MATERIAL",json.dumps({"wind":wind,**mt},allow_nan=False,separators=(",",":")),flush=True)
  if k<=30:
   if not wind:prefix.append((x.copy(),v.copy()))
   else:
    np.testing.assert_array_equal(x,prefix[k][0]);np.testing.assert_array_equal(v,prefix[k][1])
  if k%5==0:
   m=measure_frame(p);m.update({"step":k,"time_s":k*DT,"cumulative_contact_projections":cumulative.tolist()})
   frames.append(m)
   print("MORPHSTAGE_DISTRIBUTED_DYNAMIC_FRAME",json.dumps({"wind":wind,**mt,**m},allow_nan=False,separators=(",",":")),flush=True)
  if k==30 and not wind or k==60:
   snapshots[(wind,k)]=p.copy()
   full,montage=report("new_flat_wind_"+str(wind)+"_step_"+str(k),p,F,E,rest_e,tri_area,mt["fixed_support_max_mm"]/1000.)
   full["wind"]=wind;full["step"]=k
   full_reports.append((full,montage))
   print("MORPHSTAGE_DISTRIBUTED_DYNAMIC_CHECKPOINT",json.dumps(full,allow_nan=False,separators=(",",":")),flush=True)
  if k==30 and wind:
   # State is byte-exact with the zero arm at the same clock; all
   # full source/triangle/coverage results apply identically.
   assert np.array_equal(p,snapshots[(False,30)])
 first_edge=next((q["step"] for q in trace if q["compressed"] or q["extended"]),None)
 first_area=next((q["step"] for q in trace if q["area_outside_8pct"] or abs(q["area_total_ratio"]-1.)>.001),None)
 first_contact=next((q["step"] for q in frames if any(r[0] for r in q["old_body_sample_v_e_f"]) or q["triangle_body_overlap"] or q["triangle_self_overlap"] or any(q["triangle_other_layer_overlaps"].values())),None)
 arm={"wind":wind,"internal_states":len(trace),"authored_frames":len(frames),"first_failed_edge_step":first_edge,"first_failed_extra_area_step":first_area,"first_failed_body_self_other_contact_frame_step":first_contact,"edge_min":min(q["edge_min"] for q in trace),"edge_max":max(q["edge_max"] for q in trace),"internal_compressed_event_count":sum(q["compressed"] for q in trace),"internal_extended_event_count":sum(q["extended"] for q in trace),"true_area_min":min(q["area_min"] for q in trace),"true_area_max":max(q["area_max"] for q in trace),"area_outside_event_count":sum(q["area_outside_8pct"] for q in trace),"max_total_area_error":max(abs(q["area_total_ratio"]-1.) for q in trace),"support_max_mm":max(q["fixed_support_max_mm"] for q in trace),"final_contact_projections":cumulative.tolist(),"exact_body_BVH_queries":cache["exact_queries"],"certified_body_BVH_skips":cache["certified_skips"],"elapsed_s":time.perf_counter()-start}
 all_run.append(arm)
 print("MORPHSTAGE_DISTRIBUTED_DYNAMIC_ARM",json.dumps(arm,allow_nan=False,separators=(",",":")),flush=True)
zero=snapshots[(False,60)];pulse=snapshots[(True,60)]
delta=(pulse-zero).astype(np.float64);free=w>0
hem=delta[-ncol:];hem_rms=float(np.sqrt(np.mean(np.sum(hem**2,axis=1)))*1000)
hem_wind=float(np.mean(hem@direction)*1000)
arms_ok=all(q["first_failed_edge_step"] is None and q["first_failed_extra_area_step"] is None and q["first_failed_body_self_other_contact_frame_step"] is None and q["support_max_mm"]==0 for q in all_run)
checkpoint_ok=all(q["all_initial_gates_pass"] for q,_ in full_reports)
causal={"shared_prefix_through_step_30_bit_exact":True,"hem_mean_forward_wind_response_delta_mm":hem_wind,"hem_rms_pulse_minus_zero_mm":hem_rms,"all_free_vertices_rms_pulse_minus_zero_mm":float(np.sqrt(np.mean(np.sum(delta[free]**2,axis=1)))*1000),"positive_mean_hem_wind_response":hem_wind>0.,"pulse_ramp_cause_only":True}
print("MORPHSTAGE_DISTRIBUTED_DYNAMIC_FINAL",json.dumps({"static_initial_pass":True,"all_internal_and_authored_gates_pass":arms_ok,"all_three_full_checkpoint_gates_pass":checkpoint_ok,"causal":causal,"limited_start_response_all_gates_pass":arms_ok and checkpoint_ok and hem_wind>0.,"not_tested":"full pulse hold/stop, movement, natural garment aesthetics, production or Studio parity"},allow_nan=False),flush=True)
from test_gnm_visual_diagnostic import _png
montage=np.concatenate([im for _,im in full_reports],axis=0);png=_png(montage)
print("MORPHSTAGE_DISTRIBUTED_DYNAMIC_RASTER",json.dumps({"shape":list(montage.shape),"sha256":hashlib.sha256(png).hexdigest(),"rows":[["zero_and_pulse",30],["zero",60],["pulse",60]],"views":VIEWS}),flush=True)
if render_path is not None:
 target=render_path.parent/"planar-distributed-fold-dynamic-coverage.png"
 if target.exists() or target.is_symlink():raise FileExistsError(target)
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as out:out.write(png)
