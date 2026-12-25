"""Fixed H=687mm side-seam length and clearance test.

Replay exact failed upper preflight and retain its good opening and
fullness lines. One monotone guide graph per side and one localized
length-determined returned waist curve; no mesh, loft or physics.
"""
import hashlib
from pathlib import Path
p0=Path(__file__).resolve().parent/"probe_chiton_subdivided_upper_surface.py"
raw0=p0.read_bytes()
assert hashlib.sha1(("blob %d"%len(raw0)).encode()+bytes(1)+raw0).hexdigest()=="874e203922c850803c5e7fa8ae1451525ab1fe29"
try:
 exec(compile(raw0,str(p0),"exec"),globals())
except SystemExit as ex0:
 assert ex0.code==0
assert ref_ok and H==.687 and len(side_rows)==2 and all(not q["clear"] for q in side_rows)
H0=Q(687,1000)
T_ROUTE=time.monotonic();BUDGET_S=140.
STEP0=.008
LIMIT_NODES=7000;LIMIT_EDGES=64000;LIMIT_PAIRS=36000;LIMIT_ITER=256;SIDE_BUDGET_S=60.
POLY_STEPS=96
# A numerical smoothness screen, not a measured linen curvature
# limit: no abrupt >60deg local turn, no more than one down-to-up
# vertical reversal, and actual line self-separation must pass.
TURN_SCREEN_DEG=60.
VERTICAL_SIGN_EPS_M=1e-6
def side_grid(a,b,outward,amp0):
 a,b=np.asarray(a,np.float64),np.asarray(b,np.float64)
 chord=b-a;L=float(np.linalg.norm(chord));ex=chord/L
 ey=outward-ex*float(ex@outward)
 assert np.linalg.norm(ey)>1e-9
 ey/=np.linalg.norm(ey)
 # A single search domain: actual previous failed full-height bow
 # lateral amplitude, rounded to 8mm cells, on both sides of the
 # chord. Search guide only with nondecreasing longitudinal station.
 # No alternate plane, radius, offset, or spacing search.
 k=max(2,math.ceil(amp0/STEP0))
 xs=np.array([j*STEP0 for j in range(math.ceil(L/STEP0))]+[L])
 ys=np.arange(-k,k+1)*STEP0
 nx,ny0=len(xs),len(ys)
 if nx*ny0>LIMIT_NODES:return None
 pos=np.array([a+x*ex+y*ey for y in ys for x in xs],np.float32)
 row=int(np.flatnonzero(ys==0)[0]);start=row*nx;goal=row*nx+nx-1
 pos[start]=np.asarray(a,np.float32);pos[goal]=np.asarray(b,np.float32)
 if len(np.unique(pos,axis=0))!=len(pos):return None
 E=[];dirs=((1,0),(0,1),(1,1),(1,-1),(2,1),(2,-1),(1,2),(1,-2))
 for j0 in range(ny0):
  for i in range(nx):
   for di,dj in dirs:
    p,q=i+di,j0+dj
    if 0<=p<nx and 0<=q<ny0:E.append((j0*nx+i,q*nx+p))
 if len(E)>LIMIT_EDGES:return None
 return pos,E,start,goal,xs,ey,dict(chord_m=L,lateral_extent_m=[float(ys[0]),float(ys[-1])],nx=nx,ny=ny0,nodes=len(pos),edges=len(E),spacing_m=STEP0,nondecreasing_longitudinal=True)

def predicate(a,b,obs,ring_edges,allowed_start,allowed_goal,scale,stats,deadline):
 aa,bb=asq(a,scale),asq(b,scale)
 mn=np.minimum(a,b);mx=np.maximum(a,b)
 for name,V0,F,gap,lo,hi in obs:
  margin=(scale*(gap*100+1)+99999)//100000
  band2=Q(gap*100+1,100)**2
  jj=np.flatnonzero(np.all((lo<=mx+margin)&(hi>=mn-margin),axis=1))
  stats["broadphase_pairs"]+=len(jj)
  for k0 in jj:
   if stats["exact_pairs"]>=LIMIT_PAIRS or time.monotonic()>deadline:return None,set()
   k=int(k0);tr=tuple(asq(t,scale) for t in V0[F[k]])
   if not EXACT.norm2(EXACT.area_vector(tr)):
    stats["degenerate"]+=1;return False,set()
   d=np.maximum(0,np.maximum(lo[k]-mx,mn-hi[k]))
   if sum(int(x)**2 for x in d)*100000**2>scale*scale*(gap*100+1)**2:
    stats["aabb_culled"]+=1;continue
   dd=seg_dist2(aa,bb,tr);stats["exact_pairs"]+=1
   if dd<=band2:
    stats["body_blocked" if name=="skin" else "layer_blocked"]+=1
    ends=set()
    if EXACT.point_triangle2(aa,tr)<=band2:ends.add(0)
    if EXACT.point_triangle2(bb,tr)<=band2:ends.add(1)
    return False,ends
 # No line intersection or unresolved near-band with unrelated
 # pre-existing opening/waist segments. Own anchor endpoint only.
 line_band=(scale+99999)//100000 # ceil(0.01mm in metres)
 for name,ring in ring_edges:
  for c,d in zip(ring,np.roll(ring,-1,axis=0)):
   if np.any(np.maximum(c,d)<mn-line_band) or np.any(np.minimum(c,d)>mx+line_band):continue
   cc,dd=asq(c,scale),asq(d,scale)
   dist=EXACT.segment_segment2(aa,bb,cc,dd)
   if dist>Q(1,100)**2:continue
   common=set((aa,bb))&set((cc,dd))
   ok=False
   if len(common)==1:
    p=next(iter(common))
    permitted=(name=="own_arm" and p==allowed_start) or (name=="waist" and p==allowed_goal)
    if permitted:
     u=bb if aa==p else aa;v0=dd if cc==p else cc
     x,y=EXACT.sub(u,p),EXACT.sub(v0,p)
     ok=bool(EXACT.norm2(EXACT.cross(x,y)) or EXACT.dot(x,y)<0)
   if not ok:stats["opening_blocked"]+=1;return False,set()
 return True,set()

def guide(side,a,b,amp0,outward):
 gp=side_grid(a,b,outward,amp0)
 if gp is None:return None
 pos,E,start,goal,xs,ey,meta=gp
 obstacles=[("skin",idle["body"][skin_source],skin_faces,8),("retained_lower",full,F0,6)]
 obstacles.extend((x["name"],x["posed"],x["indices"].reshape(-1,3),6) for x in idle["layers"] if x["name"] in ("belt","sandals_l","sandals_r"))
 ring_set=[("own_arm",rings[side]),("waist",REFINE),("neck",rings["neck"]),("other_arm",rings["right" if side=="left" else "left"])]
 sc,arr=grid(pos,*[np.asarray(v0,np.float32) for _,v0,_,_ in obstacles],*[np.asarray(r,np.float32) for _,r in ring_set])
 pg=arr[0];obs=[];re=[]
 for (name,_,f0,gap),v0 in zip(obstacles,arr[1:1+len(obstacles)]):
  obs.append((name,v0,f0,gap,v0[f0].min(1),v0[f0].max(1)))
 for (name,_),r in zip(ring_set,arr[1+len(obstacles):]):re.append((name,r))
 adj=defaultdict(list);low=[];high=[]
 for eid,(i,j0) in enumerate(E):
  l,h=length_bounds(pg[i],pg[j0],sc)
  assert l>0;low.append(l);high.append(h)
  adj[i].append((j0,eid))
  # At one longitudinal station permit both transverse directions.
  if i%len(xs)==j0%len(xs):adj[j0].append((i,eid))
 for z in adj.values():z.sort()
 start_time=time.monotonic();deadline=start_time+SIDE_BUDGET_S
 stats=dict(broadphase_pairs=0,exact_pairs=0,aabb_culled=0,degenerate=0,body_blocked=0,layer_blocked=0,opening_blocked=0,iterations=0,tested_edges=0)
 blocked=set();nodes=set();safe=set();path=None;elist=None
 status="HOLD_budget"
 AS=asq(pg[start],sc);BS=asq(pg[goal],sc)
 for _ in range(LIMIT_ITER):
  if time.monotonic()>deadline or stats["exact_pairs"]>=LIMIT_PAIRS:break
  ids,es=shortest(adj,low,blocked,nodes,start,goal);stats["iterations"]+=1
  if ids is None:status="HOLD_no_clear_monotone_guide_in_declared_graph";break
  unknown=False
  for e in es:
   i,j0=E[e]
   if e in safe or e in blocked or i in nodes or j0 in nodes:continue
   q,ends=predicate(pg[i],pg[j0],obs,re,AS,BS,sc,stats,deadline)
   if q is None:unknown=True;break
   stats["tested_edges"]+=1
   if q:safe.add(e)
   else:blocked.add(e);nodes.update((i,j0)[k] for k in ends)
  if unknown:break
  if all(e in safe for e in es) and not any(i in nodes for i in ids):
   path,elist=ids,es;status="certified_guide_graph_minimum";break
 r=dict(side=side,status=status,**meta,**stats,blocked_edges=len(blocked),blocked_nodes=len(nodes),safe_edges=len(safe),elapsed_s=time.monotonic()-start_time)
 if path is None:
  print("SIDE_GUIDE",json.dumps(r,allow_nan=False),flush=True);return None
 result=pos[path];ll=sum(low[e] for e in elist);hh=sum(high[e] for e in elist)
 body=audit_segments(result,False,side+"_side_guide")
 layer=retained_lines(result,False);crossings=no_line_crossings(result,[z[1] for z in ring_set])
 okay=body["clear"] and crossings["clear"] and all(q["clear"] for q in layer)
 print("SIDE_GUIDE",json.dumps(dict(**r,segments=len(elist),shortest_monotone_graph_length_mm=[ll/LENGTH_UNIT*1000,hh/LENGTH_UNIT*1000],
  needed_arc_nominal_surplus_mm=[float(H0*1000-Q(hh,LENGTH_UNIT)*1000),float(H0*1000-Q(ll,LENGTH_UNIT)*1000)],
  old_edge_minimum_arc_mm=float(H0*RATIO_LO*1000),body=body,retained_layers=layer,opening_self=crossings,guide_clear=okay,
  graph_only_not_global_minimum=True),allow_nan=False),flush=True)
 if not okay:return None
 # Greedy exact line-of-sight simplification of the final one-third
 # split's PREFIX only, not a new geometry population. Keeps same
 # split station and tests each shortcut continuously; no clearance
 # offset. Candidate fold is the sole different-tail attempt.
 xcut=float(xs[-1])*2/3
 cutidx=next((i for i,j0 in enumerate(path[1:],1) if float(xs[j0%len(xs)])>=xcut),len(path)-2)
 cutidx=max(1,min(cutidx,len(path)-2));prefix_ids=path[:cutidx+1]
 keep=[prefix_ids[0]];i0=0
 while i0<len(prefix_ids)-1:
  found=False
  for j0 in range(len(prefix_ids)-1,i0,-1):
   v0,_=predicate(pg[prefix_ids[i0]],pg[prefix_ids[j0]],obs,re,AS,BS,sc,stats,deadline)
   if v0 is None:return None
   if v0:
    keep.append(prefix_ids[j0]);i0=j0;found=True;break
  if not found:raise ValueError("adjacent verified guide became blocked")
 return dict(guide=result,prefix=pos[keep],guide_length=(Q(ll,LENGTH_UNIT),Q(hh,LENGTH_UNIT)),xcut=xcut,ey=ey,ring_set=[q[1] for q in ring_set])

def cubic_points(a,b,ta,tb,lam,n=POLY_STEPS):
 # One cubic localized return fold. Departure tangent equals the
 # last verified guide prefix tangent; arrival tangent points upward
 # and medially into the fixed waist anchor. Identify control length
 # by the single material arclength equation, not by obstacle tuning.
 a,b=np.asarray(a,float),np.asarray(b,float)
 c=a+lam*ta;d=b-lam*tb
 t=np.linspace(0,1,n+1)[:,None];s=1-t
 pts=s**3*a+3*s*s*t*c+3*s*t*t*d+t**3*b
 pts[0]=a;pts[-1]=b
 return pts
def arc_length(p):return float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
def smoothness_line(line,origin,outward):
 z=np.diff(line.astype(float),axis=0);L=np.linalg.norm(z,axis=1)
 if np.any(L<=1e-9):return dict(pass_screen=False,reason="collapsed_line")
 dot=np.sum(z[1:]*z[:-1],axis=1)/(L[1:]*L[:-1])
 turns=np.rad2deg(np.arccos(np.clip(dot,-1,1)))
 signs=[1 if y>VERTICAL_SIGN_EPS_M else -1 for y in z[:,1] if abs(y)>VERTICAL_SIGN_EPS_M]
 seq=[]
 for i in signs:
  if not seq or seq[-1]!=i:seq.append(i)
 extrema=line.astype(float)-origin.astype(float)
 return dict(max_local_turn_deg=float(turns.max(initial=0)),vertical_directions=seq,
   downward_extent_below_waist_mm=float(max(0,float(origin[1])-float(line[:,1].min()))*1000),
   maximum_outward_from_waist_anchor_mm=float((extrema@outward).max()*1000),
   pass_screen=bool(turns.max(initial=0)<=TURN_SCREEN_DEG and seq in ([-1],[-1,1])),
   numerical_screen_only_not_cloth_naturality=True)
def side_candidate(side):
 k=0 if side=="left" else -1
 a,b=np.asarray(T["front"][k],np.float32),np.asarray(BB["front"][k],np.float32)
 outward=-lat if side=="left" else lat
 prior_amp=float(np.linalg.norm(M["front"][k]-(a.astype(float)+b.astype(float))/2))
 q=guide(side,a,b,prior_amp,outward)
 if q is None:
  print("SIDE_FOLD",json.dumps(dict(side=side,status="HOLD_no_certified_guide",faces=0)),flush=True);return None
 # Use single measured guide if length already matches the gate;
 # otherwise one lower-third cubic overhang stores the prescribed H.
 Lg=q["guide_length"]
 if Lg[0]>=H0*RATIO_LO and Lg[1]<=H0*RATIO_HI:
  p=q["guide"];kind="guide_within_material_length_gate";rec={}
 else:
  prefix=q["prefix"];A0=np.asarray(prefix[-1],np.float64);B0=b.astype(float)
  prefix_iv=ivsum([edge_interval(x,y) for x,y in zip(prefix,prefix[1:])])
  wanted=H0-midpoint(prefix_iv)
  if float(wanted)<=float(np.linalg.norm(B0-A0)) or len(prefix)<2:
   print("SIDE_FOLD",json.dumps(dict(side=side,status="HOLD_incompatible_remaining_tail_material")),flush=True);return None
  ta=A0-prefix[-2].astype(float);ta/=np.linalg.norm(ta)
  tb=np.array([0.,1.,0.])-outward;tb/=np.linalg.norm(tb)
  if ta[1]>=-1e-6:
   print("SIDE_FOLD",json.dumps(dict(side=side,status="HOLD_nondownward_prefix_tangent")),flush=True);return None
  # For fixed t samples, segment differences are affine in lambda;
  # sum of Euclidean norms is convex and lambda=0 traverses the
  # straight chord monotonically, a global minimum. Thus bisection
  # of length on [0,H] is a one-dimensional monotone material solve,
  # never an obstruction response or alternative fold search.
  lo=0.;hi=float(H0);target=float(wanted)
  if arc_length(cubic_points(A0,B0,ta,tb,hi))<target:
   print("SIDE_FOLD",json.dumps(dict(side=side,status="HOLD_length_root_not_bracketed")),flush=True);return None
  for z in range(56):
   m=(lo+hi)*.5
   if arc_length(cubic_points(A0,B0,ta,tb,m))<target:lo=m
   else:hi=m
  lam=(lo+hi)/2;tail=np.asarray(cubic_points(A0,B0,ta,tb,lam),np.float32)
  assert np.array_equal(tail[0],prefix[-1]) and np.array_equal(tail[-1],b)
  p=np.concatenate((prefix[:-1],tail));kind="one_lower_third_return_fold"
  rec=dict(prefix_segments=len(prefix)-1,prefix_length_mm=iv_mm(prefix_iv),
     tail_chord_mm=float(np.linalg.norm(B0-A0))*1000,tail_material_target_mm=float(wanted*1000),
     fixed_handle_length_mm=lam*1000,tail_polyline_segments=POLY_STEPS,target_root_not_contact_tuning=True)
 # Exact rest distribution along the actual chosen spatial line,
 # with sum precisely the unchanged flat side material H.
 lens=[edge_interval(x,y) for x,y in zip(p,p[1:])]
 total=ivsum(lens);refs=[midpoint(iv) for iv in lens]
 if any(x==0 for x in refs):
  print("SIDE_FOLD",json.dumps(dict(side=side,status="HOLD_degenerate_material_edge")),flush=True);return None
 rest_side=[H0*x/sum(refs,Q(0)) for x in refs]
 assert sum(rest_side,Q(0))==H0
 ratio=[(iv[0]/rl,iv[1]/rl) for iv,rl in zip(lens,rest_side)]
 material=all(lo>=RATIO_LO and hi<=RATIO_HI for lo,hi in ratio)
 body=audit_segments(p,False,side+"_final_length_preserving_side")
 layers=retained_lines(p,False)
 cross0=no_line_crossings(p,q["ring_set"])
 selfc=check_line_self(p,False)
 quality=smoothness_line(p,b,outward)
 passed=material and body["clear"] and all(x["clear"] for x in layers) and cross0["clear"] and selfc["clear"] and quality["pass_screen"]
 print("SIDE_FOLD",json.dumps(dict(side=side,status="STATIC_LINE_SCREEN_PASS" if passed else "HOLD",kind=kind,**rec,
 actual_line_arc_mm=iv_mm(total),fixed_rest_height_mm=float(H0*1000),segments=len(p)-1,
 edge_ratio_interval=[float(min(x[0] for x in ratio)),float(max(x[1] for x in ratio))],
 material_line_pass=material,body=body,retained_layers=layers,opening_crossings=cross0,self_line=selfc,shape_screen=quality,
 same_exact_endpoints=np.array_equal(p[0],a) and np.array_equal(p[-1],b),pass_line=passed,no_upper_surface_claim=True),allow_nan=False),flush=True)
 return dict(path=p,pass_line=passed)
answers={side:side_candidate(side) for side in ("left","right")}
joint0=False
if all(q is not None and q["pass_line"] for q in answers.values()):
 sc,(a,b)=grid(answers["left"]["path"],answers["right"]["path"])
 nearest=min(EXACT.segment_segment2(asq(x,sc),asq(y,sc),asq(u,sc),asq(v0,sc)) for x,y in zip(a,a[1:]) for u,v0 in zip(b,b[1:]))
 joint0=nearest>Q(1,100)**2
 print("SIDE_PAIR",json.dumps(dict(pairs=(len(a)-1)*(len(b)-1),min_distance_mm=math.sqrt(float(nearest)),clear=joint0)),flush=True)
assert P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before
print("SIDE_LENGTH_RESULT",json.dumps(dict(status="STATIC_SIDE_LINES_ONLY" if joint0 else "HOLD",
 both_line_screens_pass=joint0,fixed_rest_height_mm=float(H0*1000),same_opening_and_fullness_endpoints=True,lower_arrays_byteexact=True,
 no_upper_faces=0,images=0,wind=0,dynamics=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
