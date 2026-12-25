"""One bounded sewn upper geometry after distributing waist fullness.

Replay the exact independent-layer line fixture, then subdivide the
fixed support chords once and construct one actual rectangular
material-chart candidate only if its complete finite boundary passes.
Numerical geometric fitting, no empirical fabric force claim.
"""
import hashlib
from pathlib import Path
fullness_path=Path(__file__).resolve().parent/"probe_chiton_independent_fullness.py"
fullness_raw=fullness_path.read_bytes()
assert hashlib.sha1(("blob %d"%len(fullness_raw)).encode()+bytes(1)+fullness_raw).hexdigest()=="90a2081e8d5059ce13ff2a42a3a749fea5e3fd28"
exec(compile(fullness_raw,str(fullness_path),"exec"),globals())
assert line_pass and top_pass and joint_pass and no_match and world_no_match
T_ROUTE=time.monotonic();BUDGET_S=120.
import bisect
# Existing support geometry and each original cell's exact proposed
# rest length are frozen. A single subdivision rule bounds subchord
# length by the measured mean of all original support chords.
mean_ref=sum(base_refs,Q(0))/N
def ceilq(q):return -((-q.numerator)//q.denominator)
def lerp32(a,b,t):
 if t==0:return np.asarray(a,np.float32).copy()
 if t==1:return np.asarray(b,np.float32).copy()
 return np.asarray([float(x+(y-x)*t) for x,y in zip(qvec(a),qvec(b))],np.float32)
pieces={};amp2=[];ratio2=[];counts=[];refs2=[]
for i,(a,b,ell,d) in enumerate(zip(B,np.roll(B,-1,axis=0),rest,D)):
 n=max(1,ceilq(base_iv[i][1]/mean_ref))
 assert n<=64
 counts.append(n);pts=[];L0=[]
 for k in range(n):
  p=lerp32(a,b,Q(k,n));q=lerp32(a,b,Q(k+1,n))
  l=ell/n
  d2=qdot(qsub(qvec(q),qvec(p)),qsub(qvec(q),qvec(p)))
  if l*l<=d2:raise ValueError("HOLD subcell material shorter than actual stored chord")
  lo,hi=sqrt_bracket((l*l-d2)/4);amp2.append((lo,hi))
  chord=q.astype(float)-p.astype(float);perp=np.array([chord[2],0.,-chord[0]])
  if float(perp@np.array([float(d[0]),0.,float(d[1])]))<0:perp=-perp
  perp/=np.linalg.norm(perp)
  tip=np.asarray((p.astype(float)+q.astype(float))/2+float(midpoint((lo,hi)))*perp,np.float32)
  ti=qsub(qvec(tip),o)
  assert d[0]*ti[0]+d[1]*ti[2]>heights[i]
  pts.extend((p,tip));L0.extend((l/2,l/2))
  for u,z in ((p,tip),(tip,q)):
   q0=edge_interval(u,z);ratio2.append((q0[0]/(l/2),q0[1]/(l/2)))
  refs2.append(edge_interval(p,q))
 pts.append(np.asarray(b,np.float32))
 assert sum(L0,Q(0))==ell
 pieces[i]=(np.asarray(pts,np.float32),L0)
REFINE=np.concatenate([pieces[i][0][:-1] for i in range(N)])
assert len(np.unique(REFINE,axis=0))==len(REFINE)
ref_mat=all(a>=RATIO_LO and b<=RATIO_HI for a,b in ratio2)
def check_line_self(p,closed=True):
 sc,(p,)=grid(np.asarray(p,np.float32))
 lin=list(zip(p,np.roll(p,-1,axis=0))) if closed else list(zip(p,p[1:]))
 n=len(lin);rows=[(asq(a,sc),asq(b,sc)) for a,b in lin]
 bad=band=overlap=checked=0;minimum=None
 for i,(a,b) in enumerate(rows):
  for j0,(c,d) in enumerate(rows[i+1:],i+1):
   if j0==i+1 or (closed and i==0 and j0==n-1):
    common=set((a,b))&set((c,d))
    if len(common)!=1:overlap+=1;continue
    p0=next(iter(common));u=b if a==p0 else a;w=d if c==p0 else c
    x,z=EXACT.sub(u,p0),EXACT.sub(w,p0)
    if EXACT.norm2(EXACT.cross(x,z))==0 and EXACT.dot(x,z)>0:overlap+=1
    continue
   dd=EXACT.segment_segment2(a,b,c,d);checked+=1
   if dd==0:bad+=1
   elif dd<=Q(1,100)**2:band+=1
   minimum=dd if minimum is None else min(minimum,dd)
 return dict(nonadjacent_pairs=checked,below_or_overlap_zero=bad,uncertainty_band=band,adjacent_overlap=overlap,min_nonadjacent_mm=None if minimum is None else math.sqrt(float(minimum)),clear=not any((bad,band,overlap)))
def retained_lines(p,closed):
 # Exact old 6 mm plus its .01 mm HOLD band against all retained
 # layer triangles; segment count respects open/closed topology.
 out=[];obs=[("lower",full,F0)]
 obs.extend((layer["name"],layer["posed"],layer["indices"].reshape(-1,3)) for layer in idle["layers"] if layer["name"] in ("belt","sandals_l","sandals_r"))
 for name,c,f0 in obs:
  scale,(a,b)=grid(p,np.asarray(c,np.float32));f0=np.asarray(f0,int)
  lo=b[f0].min(1);hi=b[f0].max(1);margin=(scale*601+99999)//100000
  edges=zip(a,np.roll(a,-1,axis=0)) if closed else zip(a,a[1:])
  cand=checked=bad=band=deg=0;minimum=None
  for x,y in edges:
   u=np.minimum(x,y)-margin;w=np.maximum(x,y)+margin
   idx=np.flatnonzero(np.all((lo<=w)&(hi>=u),axis=1));cand+=len(idx)
   for k in idx:
    if checked>=6000 or time.monotonic()-T_ROUTE>BUDGET_S:break
    tr=tuple(asq(t,scale) for t in b[f0[k]])
    dd=seg_dist2(asq(x,scale),asq(y,scale),tr);checked+=1
    bad+=dd<Q(6)**2;band+=Q(6)**2<=dd<=Q(601,100)**2;deg+=not bool(EXACT.norm2(EXACT.area_vector(tr)))
    minimum=dd if minimum is None else min(minimum,dd)
  out.append(dict(name=name,candidates=cand,checked=checked,bad=int(bad),band=int(band),degenerate=int(deg),min_candidate_mm=None if minimum is None else math.sqrt(float(minimum)),clear=cand==checked and not any((bad,band,deg))))
 return out
body0=audit_segments(REFINE,True,"subdivided_fullness")
layers0=retained_lines(REFINE,True);self0=check_line_self(REFINE)
ref_ok=ref_mat and body0["clear"] and self0["clear"] and all(q["clear"] for q in layers0)
print("REFINED_FULLNESS",json.dumps(dict(mean_measured_base_chord_mm=float(mean_ref*1000),
 original_cells=N,subcells=sum(counts),source_cell_subdivision_counts=counts,maximum_subchord_mm=max(float(q[1]*1000) for q in refs2),
 amplitudes_mm=[float(min(x[0] for x in amp2)*1000),float(max(x[1] for x in amp2)*1000)],
 edge_ratio_interval=[float(min(x[0] for x in ratio2)),float(max(x[1] for x in ratio2))],
 actual_ring_arc_mm=iv_mm(ivsum([edge_interval(a,b) for a,b in zip(REFINE,np.roll(REFINE,-1,axis=0))])),
 exact_rest_width_each_mm=float(W*1000),no_weld_to_lower=True,body=body0,retained_layers=layers0,self_line=self0,pass_line=ref_ok,
 elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
if not ref_ok:
 print("UPPER_SURFACE_RESULT",json.dumps(dict(status="HOLD_subdivided_boundary",faces=0)),flush=True);raise SystemExit(0)

def chain(points,lengths):
 assert len(points)==len(lengths)+1 and all(x>0 for x in lengths)
 cum=[Q(0)]
 for x in lengths:cum.append(cum[-1]+x)
 assert cum[-1]==W
 return np.asarray(points,np.float32),cum
def top_chain(panel):
 es=TOP[panel];pts=[es[0]["a"]]+[e["b"] for e in es]
 L=[midpoint(e["iv"])*(1 if e["paired"] else open_target/open_ref[panel]) for e in es]
 return chain(pts,L)
def bottom_chain(panel):
 idx=lower_split[panel];parts=[];lengths=[]
 for a,b in zip(idx,idx[1:]):
  if b==(a+1)%N:pp,ll=pieces[a]
  else:
   assert a==(b+1)%N
   pp,ll=pieces[b];pp=pp[::-1];ll=ll[::-1]
  if parts:assert np.array_equal(parts[-1][-1],pp[0])
  parts.append(pp);lengths.extend(ll)
 return chain(np.concatenate([parts[0]]+[p[1:] for p in parts[1:]]),lengths)
TCH={p:top_chain(p) for p in ("front","back")}
BCH={p:bottom_chain(p) for p in ("front","back")}
def sample_chain(ch,xs):
 pts,ss=ch;out=[]
 for x in xs:
  if x==ss[-1]:out.append(pts[-1]);continue
  i=bisect.bisect_right(ss,x)-1
  assert 0<=i<len(pts)-1
  t=(x-ss[i])/(ss[i+1]-ss[i])
  out.append(lerp32(pts[i],pts[i+1],t))
 return np.asarray(out,np.float32)

# Independent material x grids. Include every actual top/bottom
# corner and a fixed maximum 50mm regular interval (ours numerical
# discretisation). Local-arclength shoulder interval union adds
# exactly corresponding subdivisions despite different global x.
nreg=max(1,ceilq(W/Q(50,1000)))
X={p:set(TCH[p][1]+BCH[p][1]+[W*k/nreg for k in range(nreg+1)]) for p in ("front","back")}
seams={}
for name in ("shoulder_left","shoulder_right"):
 for panel in ("front","back"):
  vals=[q for k,v0 in pair_records.items() if k[0]==name for q in v0 if q["panel"]==panel]
  seams[(name,panel)]=(min(a["material_start"] for a in vals),max(a["material_end"] for a in vals))
 af,bf=seams[(name,"front")];ab,bb=seams[(name,"back")]
 assert bf-af==bb-ab
 local={x-af for x in X["front"] if af<=x<=bf}|{x-ab for x in X["back"] if ab<=x<=bb}
 X["front"].update(af+x for x in local);X["back"].update(ab+x for x in local)
X={k:sorted(v0) for k,v0 in X.items()}
for panel,xs in X.items():
 if min(b-a for a,b in zip(xs,xs[1:]))<Q(1,10**9):
  print("UPPER_SURFACE_RESULT",json.dumps(dict(status="HOLD_material_grid_near_coincident_exact_breakpoints",panel=panel,faces=0)),flush=True);raise SystemExit(0)
T={p:sample_chain(TCH[p],X[p]) for p in X};BB={p:sample_chain(BCH[p],X[p]) for p in X}
for k in (0,-1):
 assert np.array_equal(T["front"][k],T["back"][k]) and np.array_equal(BB["front"][k],BB["back"][k])
# Height is one measured top-to-bottom maximum chord, rounded upward
# to the next millimetre; it is our geometry budget, not a historical
# dimension or tuned cloth parameter.
dmax=max(float(np.linalg.norm(T[p].astype(float)-BB[p].astype(float),axis=1).max()) for p in X)
H=math.ceil(dmax*1000)/1000
assert math.isfinite(H) and H>0
ny=max(2,2*math.ceil(H/.14));Y=np.linspace(0,H,ny+1)
if sum(2*ny*(len(x)-1) for x in X.values())>18000:
 print("UPPER_SURFACE_RESULT",json.dumps(dict(status="HOLD_mesh_budget",material_x_counts={p:len(x) for p,x in X.items()},rows=ny+1,faces=0)),flush=True);raise SystemExit(0)
# Shared side paths chosen once from endpoints, using the same H
# and outward lateral direction to hold their material arclength.
def midcolumn(t,b,direction):
 chord=t.astype(float)-b.astype(float);L=np.linalg.norm(chord,axis=-1)
 if np.any(L<=1e-10) or np.any(L>H+1e-9):raise ValueError("column length invalid")
 tangent=chord/L[...,None]
 D0=direction-np.sum(direction*tangent,axis=-1)[...,None]*tangent
 n0=np.linalg.norm(D0,axis=-1)
 if np.any(n0<=1e-9):raise ValueError("undefined outward column direction")
 D0/=n0[...,None]
 rise=np.sqrt(np.maximum(0,(H/2)**2-(L/2)**2))
 return (t.astype(float)+b.astype(float))/2+D0*rise[...,None]
M={};side_rows=[]
for panel in X:
 frac=np.array([float(x/W) for x in X[panel]])
 D0=-np.cos(math.pi*frac)[:,None]*lat+(1 if panel=="front" else -1)*np.sin(math.pi*frac)[:,None]*anterior
 D0[0]=-lat;D0[-1]=lat
 M[panel]=midcolumn(T[panel],BB[panel],D0)
for i,name in ((0,"left"),(-1,"right")):
 assert np.array_equal(M["front"][i],M["back"][i])
 line=np.asarray([T["front"][i],M["front"][i],BB["front"][i]],np.float32)
 q=audit_segments(line,False,name+"_side_line")
 other=retained_lines(line,False)
 rings0=[rings[name],REFINE,rings["neck"],rings["right" if name=="left" else "left"]]
 cross0=no_line_crossings(line,rings0)
 side_rows.append(dict(side=name,body=q,retained_layers=other,forbidden_opening_intersections=cross0,
     actual_side_arc_mm=iv_mm(ivsum([edge_interval(a,b) for a,b in zip(line,line[1:])])),
     rest_side_height_mm=H*1000,clear=q["clear"] and cross0["clear"] and all(x["clear"] for x in other)))
print("UPPER_FIXED_BOUNDARY",json.dumps(dict(H_m=H,max_column_chord_m=dmax,W_mm=float(W*1000),material_x_counts={p:len(x) for p,x in X.items()},
 vertical_rows=ny+1,minimum_x_step_mm=min(float(b-a)*1000 for xs in X.values() for a,b in zip(xs,xs[1:])),
 paired_shoulders_exact_local_arclength=True,side_lines=side_rows),allow_nan=False),flush=True)
if not all(x["clear"] for x in side_rows):
 print("UPPER_SURFACE_RESULT",json.dumps(dict(status="HOLD_side_boundary_not_finite_clear",faces=0,no_surface_claim=True)),flush=True);raise SystemExit(0)

# One actual sewn pair of 2D rectangular reference charts, with a
# two-segment column initialization and a bounded deterministic metric
# projection. No force, stiffness, damping, skin-wrap or body push.
uvs=[];world=[];faces=[];grids={};fixed0=[]
for p in ("front","back"):
 xs=np.array([float(x) for x in X[p]]);nx=len(xs)
 ij=np.arange(len(world),len(world)+(ny+1)*nx).reshape(ny+1,nx);grids[p]=ij
 yy=Y/H
 matx,maty=np.meshgrid(xs,Y);uvs.extend(np.column_stack((matx.ravel(),maty.ravel())))
 v3=np.stack([(1-2*t)*BB[p]+2*t*M[p] if t<=.5 else (2-2*t)*M[p]+(2*t-1)*T[p] for t in yy],axis=0).astype(np.float32)
 v3[0]=BB[p];v3[-1]=T[p]
 world.extend(v3.reshape(-1,3))
 fixed0.extend(ij[0].tolist()+ij[-1].tolist()+ij[:,0].tolist()+ij[:,-1].tolist())
 for y in range(ny):
  for x in range(nx-1):
   a,b,c,d=ij[y,x],ij[y,x+1],ij[y+1,x+1],ij[y+1,x]
   ff=[(a,b,d),(b,c,d)] if (x+y)%2 else [(a,b,c),(a,c,d)]
   faces.extend([z if p=="front" else z[::-1] for z in ff])
uv=np.asarray(uvs,np.float64);P3=np.asarray(world,np.float32);MF=np.asarray(faces,np.int64)
parent=list(range(len(P3)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
def join(a,b):
 a,b=find(int(a)),find(int(b))
 if a!=b:parent[max(a,b)]=min(a,b)
pairs=[]
for k in (0,-1):
 pairs.extend(zip(grids["front"][:,k],grids["back"][:,k]))
side_pair_count=len(pairs)
for name in ("shoulder_left","shoulder_right"):
 af,bf=seams[(name,"front")];ab,bb=seams[(name,"back")]
 ff=[(x-af,i) for i,x in enumerate(X["front"]) if af<=x<=bf]
 bk=[(x-ab,i) for i,x in enumerate(X["back"]) if ab<=x<=bb]
 assert [q[0] for q in ff]==[q[0] for q in bk]
 pairs.extend((grids["front"][-1,i],grids["back"][-1,j0]) for (_,i),(_,j0) in zip(ff,bk))
for a,b in pairs:
 assert np.array_equal(P3[a],P3[b]),("noncoincident_exact_seam",float(np.linalg.norm(P3[a]-P3[b])))
 join(a,b)
phys=np.array([find(k) for k in range(len(P3))]);used,inv=np.unique(phys,return_inverse=True)
V0=P3[used].astype(float);Fp=inv[MF]
fixed=np.zeros(len(V0),bool);fixed[inv[np.asarray(fixed0,int)]]=True
assert not np.any((Fp[:,0]==Fp[:,1])|(Fp[:,1]==Fp[:,2])|(Fp[:,0]==Fp[:,2]))
incidence=Counter();orient=Counter();edges=defaultdict(list);bg=defaultdict(set);adj=defaultdict(set)
for tri,mat in zip(Fp,MF):
 for a,b,ma,mb in zip(tri,np.roll(tri,-1),mat,np.roll(mat,-1)):
  k=tuple(sorted((int(a),int(b))))
  incidence[k]+=1;orient[k]+=1 if a<b else -1
  edges[k].append(float(np.linalg.norm(uv[ma]-uv[mb])))
  adj[int(a)].add(int(b));adj[int(b)].add(int(a))
assert set(incidence.values())=={1,2} and all(orient[k]==0 for k,n in incidence.items() if n==2)
for (a,b),n in incidence.items():
 if n==1:bg[a].add(b);bg[b].add(a)
def comps(graph):
 rem=set(graph);out=[]
 while rem:
  a=rem.pop();todo=[a];group=[a]
  while todo:
   for z in graph[todo.pop()]:
    if z in rem:rem.remove(z);todo.append(z);group.append(z)
  out.append(group)
 return out
assert len(comps(adj))==1 and all(len(x)==2 for x in bg.values())
loops=comps(bg);chi=len(V0)-len(edges)+len(Fp)
assert len(loops)==4 and chi==-2
shared_error=max(max(x)-min(x) for x in edges.values())
assert shared_error<1e-9
E=np.array(list(edges),int);L0=np.array([x[0] for x in edges.values()])
q=uv[MF[:,1]]-uv[MF[:,0]];r=uv[MF[:,2]]-uv[MF[:,0]]
A0=abs(q[:,0]*r[:,1]-q[:,1]*r[:,0])*.5
assert L0.min()>0 and A0.min()>0 and abs(float(A0.sum())-2*float(W)*H)<1e-8
print("UPPER_PLANAR_TOPOLOGY",json.dumps(dict(material_vertices=len(uv),sewn_vertices=len(V0),faces=len(Fp),true_edges=len(E),
 boundary_loop_count=len(loops),euler=chi,side_sewing_pairs=side_pair_count,shoulder_sewing_pairs=len(pairs)-side_pair_count,
 original_reference_area_m2=float(A0.sum()),minimum_material_edge_mm=float(L0.min()*1000),shared_material_edge_max_error_m=shared_error,
 fixed_boundary_vertices=int(fixed.sum()),independent_lower_sewing_pairs=0),allow_nan=False),flush=True)
def material_metrics(V):
 le=np.linalg.norm(V[E[:,1]]-V[E[:,0]],axis=1);er=le/L0
 tri=V[Fp];ar=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);rr=ar/A0
 ratio=float(ar.sum()/A0.sum())
 return dict(edge_min=float(er.min()),edge_max=float(er.max()),edge_out=int(np.sum((er<.92)|(er>1.08))),
   area_min=float(rr.min()),area_max=float(rr.max()),area_out=int(np.sum((rr<.92)|(rr>1.08))),
   total_area_ratio=ratio,degenerate_faces=int(np.sum(ar<1e-14)),
   pass_all=bool(np.all((er>=.92)&(er<=1.08)) and np.all((rr>=.92)&(rr<=1.08)) and abs(ratio-1)<=.001 and np.all(ar>=1e-14)))
initial_m=material_metrics(V0)
# 16 fixed alternating geometric Jacobi projections of individual
# rest-edge lengths and rest face areas, all fixed boundary vertices
# immutable. No dt, gravity, guessed cloth moduli, force or offset.
# Fail on degeneracy/nonfiniteness; do not choose best iteration.
V=V0.copy();free=(~fixed).astype(float)
ec=free[E].sum(1)
eweight=np.zeros(len(V));np.add.at(eweight,E[:,0],free[E[:,0]]);np.add.at(eweight,E[:,1],free[E[:,1]])
fweight=np.zeros(len(V))
for k in range(3):np.add.at(fweight,Fp[:,k],free[Fp[:,k]])
history=[]
for it in range(16):
 D=V[E[:,1]]-V[E[:,0]];ll=np.linalg.norm(D,axis=1)
 if np.any(ll<1e-12):raise ValueError("HOLD collapsed edge in geometric projection")
 active=ec>0
 corr=np.zeros_like(D);corr[active]=D[active]*((ll[active]-L0[active])/(ll[active]*ec[active]))[:,None]
 accum=np.zeros_like(V)
 np.add.at(accum,E[:,0],corr*free[E[:,0],None]);np.add.at(accum,E[:,1],-corr*free[E[:,1],None])
 V+=accum/np.maximum(eweight,1)[:,None]
 tri=V[Fp];cross0=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm0=np.linalg.norm(cross0,axis=1)
 if np.any(norm0<1e-14):raise ValueError("HOLD collapsed face in geometric projection")
 normal0=cross0/norm0[:,None]
 grads=np.stack([.5*np.cross(tri[:,1]-tri[:,2],normal0),.5*np.cross(tri[:,2]-tri[:,0],normal0),.5*np.cross(tri[:,0]-tri[:,1],normal0)],axis=1)
 grads*=free[Fp][...,None]
 denom=np.sum(grads*grads,axis=(1,2));mult=np.zeros(len(Fp));z=denom>1e-18
 mult[z]=(.5*norm0[z]-A0[z])/denom[z]
 acc=np.zeros_like(V)
 for k in range(3):np.add.at(acc,Fp[:,k],-mult[:,None]*grads[:,k])
 V+=acc/np.maximum(fweight,1)[:,None]
 assert np.array_equal(V[fixed],V0[fixed]) and np.isfinite(V).all()
 if it in (3,7,15):history.append(dict(iteration=it+1,**material_metrics(V)))
Pfinal=V.astype(np.float32)
assert np.array_equal(Pfinal[fixed],V0[fixed].astype(np.float32))
mt=material_metrics(Pfinal.astype(float))
print("UPPER_SURFACE_MATERIAL",json.dumps(dict(initial=initial_m,fixed_iteration_history=history,final_binary32=mt,
 boundary_bit_exact=True,selected_final_not_best=True,geometry_projection_only=True),allow_nan=False),flush=True)

# Full existing finite static diagnostic; no reduction to vertex-only
# samples and no false pass on budget/ambiguity. No new physics.
obs=[("skin",idle["body"][skin_source],skin_faces,.008),("retained_lower",full,F0,.006)]
obs.extend((x["name"],x["posed"],x["indices"].reshape(-1,3),.006) for x in idle["layers"] if x["name"] in ("belt","sandals_l","sandals_r"))
reports=[]
for name,verts0,faces0,gap0 in obs:
 cand=FAST.sweep(Pfinal[Fp].astype(float),verts0[faces0].astype(float),gap0+FBASE.DISTANCE_BAND+FBASE.GEOM_EPS)
 if len(cand)>50000 or time.monotonic()-T_ROUTE>100.:
  reports.append(dict(name=name,candidates=len(cand),status="HOLD_budget"));continue
 rr,sm=FAST.audit(Pfinal,Fp,verts0,faces0,gap0)
 reports.append(dict(name=name,candidates=len(rr),strict=sm["contact_counts"].get("strict_interior_cross",0),
   bad=sum(z["contact"]!="separated" or z["clearance"]!="diagnostic_separated" for z in rr.values()),contacts=sm["contact_counts"],clearance=sm["clearance_counts"]))
print("UPPER_SURFACE_FINITE",json.dumps(reports,allow_nan=False),flush=True)
def shared_static(p,Aids,Bids):
 shared=sorted(set(Aids)&set(Bids))
 if len(shared)==3:return False
 pa=tuple(p[shared[0]].tolist())
 if len(shared)==2:
  e=EXACT.sub(tuple(p[shared[1]].tolist()),pa)
  a=EXACT.sub(tuple(p[next(i for i in Aids if i not in shared)].tolist()),pa)
  b=EXACT.sub(tuple(p[next(i for i in Bids if i not in shared)].tolist()),pa)
  n=EXACT.cross(e,a);m=EXACT.cross(e,b)
  return bool(EXACT.norm2(n) and EXACT.norm2(m) and (EXACT.norm2(EXACT.cross(n,m)) or EXACT.dot(n,m)<0))
 if len(shared)!=1:raise ValueError("expected shared vertex")
 a,b=[EXACT.sub(tuple(p[i].tolist()),pa) for i in Aids if i not in shared]
 c,d=[EXACT.sub(tuple(p[i].tolist()),pa) for i in Bids if i not in shared]
 n,m=EXACT.cross(a,b),EXACT.cross(c,d)
 if not EXACT.norm2(n) or not EXACT.norm2(m):return False
 def inside(v,x,y,N):
  return EXACT.dot(EXACT.cross(v,y),N)>=0 and EXACT.dot(EXACT.cross(x,v),N)>=0
 line=EXACT.cross(n,m)
 if EXACT.norm2(line):
  minus=tuple(-x for x in line)
  return not any(inside(v,a,b,n) and inside(v,c,d,m) for v in (line,minus))
 return not (any(inside(v,c,d,m) for v in (a,b)) or any(inside(v,a,b,n) for v in (c,d)))
sskey=FAST.sweep(Pfinal[Fp].astype(float),Pfinal[Fp].astype(float),FBASE.DISTANCE_BAND+FBASE.GEOM_EPS,same_mesh=True)
if len(sskey)>50000 or time.monotonic()-T_ROUTE>115.:
 selfr=dict(candidate_pairs=len(sskey),status="HOLD_budget",pass_all=False)
else:
 scale,(ip,)=grid(Pfinal);boxes=box(ip,ip,Fp);intkeys=sweep_int(boxes,boxes,(scale*10001+999999999)//1000000000+1,True)
 assert set(sskey).issubset(set(intkeys))
 counts0=Counter();unrelated=[]
 for a,b in intkeys:
  if time.monotonic()-T_ROUTE>115.:counts0["unchecked"]+=1;continue
  x,y=Fp[a].tolist(),Fp[b].tolist()
  if set(x)&set(y):counts0["shared_exact_clear" if shared_static(ip,x,y) else "shared_HOLD"]+=1
  else:unrelated.append((a,b))
 for i in range(0,len(unrelated),256):
  batch=unrelated[i:i+256]
  if time.monotonic()-T_ROUTE>115.:counts0["unrelated_unchecked"]+=len(batch);continue
  a,b=np.asarray(batch,int).T
  z,_=FAST.batched(Pfinal[Fp[a]],Pfinal[Fp[b]],0.,np.zeros(len(a),int))
  for q in z:counts0["unrelated_clear" if q["contact"]=="separated" and q["clearance"]=="diagnostic_separated" else "unrelated_HOLD"]+=1
 selfr=dict(candidate_pairs=len(intkeys),classes=dict(counts0),pass_all=not any(v for k,v in counts0.items() if k not in ("shared_exact_clear","unrelated_clear")))
print("UPPER_SURFACE_SELF",json.dumps(selfr,allow_nan=False),flush=True)
assert P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before
static_ok=mt["pass_all"] and selfr["pass_all"] and all("bad" in q and q["bad"]==0 for q in reports)
print("UPPER_SURFACE_RESULT",json.dumps(dict(status="STATIC_GEOMETRY_ONLY_NOT_CLOTH" if static_ok else "HOLD",faces=len(Fp),actual_upper_surface_generated=True,
 material_pass=mt["pass_all"],finite_body_and_retained_pass=all("bad" in q and q["bad"]==0 for q in reports),self_pass=selfr["pass_all"],
 old_lower_arrays_byteexact=True,no_lower_sewing=True,modesty_coverage_not_established=True,physical_material_unproven=True,
 signed_interior_not_tested=True,images=0,wind=0,dynamics=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
