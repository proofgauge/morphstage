"""Static finite-safe shoulder connection in a single predefined graph.

The prior three opening loops, exact body and lower material seed are
replayed byte-identically from the archived verified probe. No opening
repositioning, offset tuning, new garment, image, or dynamics.
"""
import hashlib
from pathlib import Path
prior_path=Path(__file__).resolve().parent/"probe_chiton_forbidden_section.py"
prior=prior_path.read_bytes()
assert hashlib.sha1(("blob %d"%len(prior)).encode()+bytes(1)+prior).hexdigest()=="1c2041468b60345198054a943fba972fc0fb7452"
exec(compile(prior,str(prior_path),"exec"),globals())
assert all(x is not None and x["audit"]["clear"] for x in results.values())
assert initial_report["external_and_material_gate"]

# One predeclared shoulder corridor in the plane through the exact
# stored opening anchor points and world-up. Use existing r=8mm as graph
# spacing, never as the approximation to collision. Node positions are
# stored once in binary32 and every accepted edge is continuous.
T_ROUTE=time.monotonic()
BUDGET_S=140.
STEP=.008
BAND_MM=Q(801,100)
MAX_NODES=4000;MAX_EDGES=48000
MAX_LAZY=256;MAX_EXACT_PAIR=30000;MAX_ROUTE_S=60.
LENGTH_UNIT=10**9 # integer nanometres; length intervals exact
MOVES=((1,0),(0,1),(1,1),(1,-1),(2,1),(2,-1),(1,2),(1,-2))
def length_bounds(a,b,scale):
 # Exact floor/ceil of Euclidean length in integer nanometres.
 d=sum((int(x)-int(y))**2 for x,y in zip(a,b))
 k=math.isqrt((d*LENGTH_UNIT**2)//(scale*scale))
 return k,k if k*k*scale*scale==d*LENGTH_UNIT**2 else k+1

def graph_grid(a,b,V,faces):
 a,b=np.asarray(a,np.float64),np.asarray(b,np.float64)
 d=b-a;L=float(np.linalg.norm(d));ex=d/L
 ey=np.array([0.,1.,0.]);ey-=ex*float(ey@ex)
 if np.linalg.norm(ey)<1e-10:raise ValueError("vertical chord undefined superior plane")
 ey/=np.linalg.norm(ey);ez=np.cross(ex,ey)
 rel=V.astype(float)-a;xx=rel@ex;yy=rel@ey;zz=rel@ez
 xlo=-2*STEP;xhi=math.ceil(L/STEP)*STEP+2*STEP
 # Slab/corridor projection is only a domain-size definition. No
 # safety decision uses these floating projected coordinates.
 cf=faces
 active=(zz[cf].min(1)<=GAP)&(zz[cf].max(1)>=-GAP)&(xx[cf].min(1)<=xhi)&(xx[cf].max(1)>=xlo)
 if not np.any(active):raise ValueError("empty body corridor")
 ymax=float(yy[cf[active]].max())
 # Two fixed cells beyond highest actual nearby face and two cells
 # below chord. Grid includes both exact endpoints, not resnapped.
 xs=np.array(sorted(set([i*STEP for i in range(-2,math.ceil(L/STEP)+3)]+[L])))
 ys=np.arange(-2,max(2,math.ceil(ymax/STEP)+2)+1)*STEP
 ni,nj=len(xs),len(ys)
 if ni*nj>MAX_NODES:raise ValueError("grid node budget")
 p=np.array([a+x*ex+y*ey for y in ys for x in xs],dtype=np.float32)
 ia=int(np.flatnonzero(xs==0)[0]);ib=int(np.flatnonzero(xs==L)[0]);row=int(np.flatnonzero(ys==0)[0])
 start=row*ni+ia;goal=row*ni+ib
 p[start]=np.asarray(a,np.float32);p[goal]=np.asarray(b,np.float32)
 if len(np.unique(p,axis=0))!=len(p):raise ValueError("collapsed stored vertices")
 edges=[]
 for j in range(nj):
  for i in range(ni):
   for di,dj in MOVES:
    k,l=i+di,j+dj
    if 0<=k<ni and 0<=l<nj:
     edges.append(tuple(sorted((j*ni+i,l*ni+k))))
 edges=sorted(set(edges))
 if len(edges)>MAX_EDGES:raise ValueError("edge budget")
 return p,edges,start,goal,dict(x_count=ni,y_count=nj,node_count=len(p),edge_count=len(edges),spacing_m=STEP,actual_body_domain_faces=int(active.sum()),domain_x_extent_m=[float(xs[0]),float(xs[-1])],domain_y_extent_m=[float(ys[0]),float(ys[-1])]),ey
def shortest(adj,weights,blocked_edges,blocked_nodes,start,goal):
 if start in blocked_nodes or goal in blocked_nodes:return None,None
 dist={start:0};parent={};heap=[(0,start)]
 while heap:
  val,i=heapq.heappop(heap)
  if val!=dist[i]:continue
  if i==goal:
   nodes=[i];elist=[]
   while i!=start:
    prev,edge=parent[i];elist.append(edge);nodes.append(prev);i=prev
   return nodes[::-1],elist[::-1]
  for j,e in adj[i]:
   if e in blocked_edges or j in blocked_nodes:continue
   z=val+weights[e]
   if z<dist.get(j,math.inf):
    dist[j]=z;parent[j]=(i,e);heapq.heappush(heap,(z,j))
 return None,None

def exact_route_predicate(a,b,skin,triangles,scale,bblo,bbhi,stats,deadline):
 # Conservative integer-expanded boxes against the entire actual
 # skin. A candidate is either rejected by exact AABB Euclidean lower
 # bound, or exact VF/EE/face crossing. A blocked edge is unusable even
 # if its endpoint samples happen to be clear.
 margin=(scale*801+99999)//100000
 mn=np.minimum(a,b);mx=np.maximum(a,b)
 jj=np.flatnonzero(np.all((bblo<=mx+margin)&(bbhi>=mn-margin),axis=1))
 stats["broadphase_pairs"]+=len(jj)
 aa,bb=asq(a,scale),asq(b,scale)
 band2=BAND_MM**2
 blocked_ends=set()
 for k0 in jj:
  if stats["exact_pairs"]>=MAX_EXACT_PAIR or time.monotonic()>deadline:
   return None,blocked_ends
  k=int(k0)
  delta=np.maximum(0,np.maximum(bblo[k]-mx,mn-bbhi[k]))
  # Compare squared integer-coordinate AABB distance to exact 8.01mm.
  d2=sum(int(x)**2 for x in delta)
  # Even an AABB lower bound beyond the band does not excuse a
  # degenerate *broad-phase candidate* under the previous audit rule.
  tr=tuple(asq(t,scale) for t in skin[triangles[k]])
  if not EXACT.norm2(EXACT.area_vector(tr)):
   stats["degenerate_pairs"]+=1;return False,blocked_ends
  if d2*100000**2>scale*scale*801**2:
   stats["aabb_distance_culled"]+=1;continue
  dd=seg_dist2(aa,bb,tr);stats["exact_pairs"]+=1
  if dd<=band2:
   stats["blocked_pair_lt8" if dd<Q(8)**2 else "blocked_pair_band"]+=1
   # A certified blocked endpoint removes all its incident edges; no
   # heuristic occupancy or assumed sign inside body.
   if EXACT.point_triangle2(aa,tr)<=band2:blocked_ends.add(0)
   if EXACT.point_triangle2(bb,tr)<=band2:blocked_ends.add(1)
   return False,blocked_ends
 return True,blocked_ends

def chord_lower_bound(a,b,skin,triangles,scale,bblo,bbhi):
 aa,bb=asq(a,scale),asq(b,scale)
 chord2=EXACT.norm2(EXACT.sub(bb,aa))
 base=sqrt_bracket(chord2)
 lo,hi=base;witnesses=[];chosen=None
 jj=np.flatnonzero(np.all((bblo<=np.maximum(a,b))&(bbhi>=np.minimum(a,b)),axis=1))
 for k0 in jj:
  k=int(k0);tr=tuple(asq(t,scale) for t in skin[triangles[k]])
  if not EXACT.edge_face_hit(aa,bb,tr):continue
  n=EXACT.area_vector(tr)
  p=EXACT.dot(EXACT.sub(aa,tr[0]),n);q=EXACT.dot(EXACT.sub(bb,tr[0]),n)
  assert p!=q
  t=p/(p-q)
  if not 0<t<1:continue
  A=sqrt_bracket(t*t*chord2+Q(8)**2)
  B=sqrt_bracket((1-t)*(1-t)*chord2+Q(8)**2)
  low,high=A[0]+B[0],A[1]+B[1]
  witnesses.append(t)
  if low>lo:lo=low;chosen=t
  hi=max(hi,high)
 # At any such actual triangle intersection witness, every continuous
 # path must cross its normal-to-chord plane. Its crossing point must
 # be >=8mm from witness. Triangle inequality gives the global lower
 # bound sqrt((t L)^2+r²)+sqrt(((1-t)L)^2+r²).
 return dict(chord_mm=[float(base[0]),float(base[1])],actual_noncoplanar_chord_skin_hits=len(witnesses),global_material_path_lower_bound_mm=float(lo),lower_bound_witness_parameter=None if chosen is None else float(chosen),bound_interval_width_mm=float(hi-lo),not_global_optimum=True)

def no_line_crossings(path,loops):
 # Independent exact closed-segment topology check. Shared seam
 # endpoint with its own opening is allowed, not collinear overlap
 # beyond it. Other intersections and route self-crossings are HOLD.
 vals=[np.asarray(path,np.float32)]+[np.asarray(x,np.float32) for x in loops]
 scale,arrays=grid(*vals)
 pp=arrays[0];rr=arrays[1:]
 def QQ(x):return asq(x,scale)
 def allowed_single_endpoint(a,b,c,d):
  common=set((a,b))&set((c,d))
  if len(common)!=1:return False
  p=next(iter(common));u=b if a==p else a;v=d if c==p else c
  # Two convex segments emanating from the same point: collinear
  # same ray gives forbidden shared interval, otherwise only endpoint.
  du=EXACT.sub(u,p);dv=EXACT.sub(v,p)
  cross=EXACT.cross(du,dv)
  return EXACT.norm2(cross)>0 or EXACT.dot(du,dv)<0
 hits=[]
 for i in range(len(pp)-1):
  a,b=QQ(pp[i]),QQ(pp[i+1])
  for j in range(i+1,len(pp)-1):
   c,d=QQ(pp[j]),QQ(pp[j+1])
   if EXACT.segment_segment2(a,b,c,d)==0 and not (j==i+1 and allowed_single_endpoint(a,b,c,d)):
    hits.append(("self",i,j))
  for n,ring in enumerate(rr):
   for j in range(len(ring)):
    c,d=QQ(ring[j]),QQ(ring[(j+1)%len(ring)])
    if EXACT.segment_segment2(a,b,c,d)==0:
     exempt=(i==0 and n==0 or i==len(pp)-2 and n==1) and allowed_single_endpoint(a,b,c,d)
     if not exempt:hits.append(("opening",n,i,j))
 return dict(nonallowed_intersections=len(hits),examples=hits[:10],clear=not hits)

def route(side,neck,arm,other_arm):
 start_time=time.monotonic();deadline=start_time+MAX_ROUTE_S
 # Same prior endpoint definitions, on the exact same replayed loops.
 b=arm["loop"][int(np.argmax(arm["loop"][:,1]))]
 a=neck["loop"][int(np.argmax((neck["loop"]-neck["center"])@(b-neck["center"])))]
 a,b=np.asarray(a,np.float32),np.asarray(b,np.float32)
 V=idle["body"][skin_source]
 p,E,start,goal,meta,ey=graph_grid(a,b,V,skin_faces)
 assert np.array_equal(p[start],a) and np.array_equal(p[goal],b)
 scale,(Pgrid,Vgrid)=grid(p,V)
 bblo=Vgrid[skin_faces].min(1);bbhi=Vgrid[skin_faces].max(1)
 lower=chord_lower_bound(Pgrid[start],Pgrid[goal],Vgrid,skin_faces,scale,bblo,bbhi)
 print("ROUTE_DOMAIN",json.dumps(dict(side=side,**meta,**lower),allow_nan=False),flush=True)
 adj=defaultdict(list);low=[];high=[]
 for e,(i,j0) in enumerate(E):
  l,h=length_bounds(Pgrid[i],Pgrid[j0],scale)
  assert l>0 and 0<=h-l<=1
  adj[i].append((j0,e));adj[j0].append((i,e));low.append(l);high.append(h)
 for x in adj.values():x.sort()
 blocked_edges=set();blocked_nodes=set();safe_edges=set()
 stats=dict(broadphase_pairs=0,exact_pairs=0,aabb_distance_culled=0,blocked_pair_lt8=0,blocked_pair_band=0,degenerate_pairs=0,evaluated_edges=0,iterations=0)
 status="HOLD_budget";path=None;elist=None
 # Lazy optimistic shortest graph search. Unchecked edges are never
 # claimed safe: they stay in the lower-bound graph until tested.
 # Remove only edges (or their endpoint nodes) proven to violate the
 # fixed gate. If one optimistic minimum route is fully certified,
 # its exact length bracket contains the shortest feasible graph
 # length, even though unrelated edges may remain untested. No
 # geometry, resolution, or parameter is adapted after results.
 for k in range(MAX_LAZY):
  if time.monotonic()>deadline or stats["exact_pairs"]>=MAX_EXACT_PAIR:break
  ids,es=shortest(adj,low,blocked_edges,blocked_nodes,start,goal)
  stats["iterations"]+=1
  if ids is None:
   status="HOLD_no_feasible_path_in_declared_graph";break
  unknown=False
  for eid in es:
   i,j0=E[eid]
   if eid in safe_edges or eid in blocked_edges or i in blocked_nodes or j0 in blocked_nodes:continue
   verdict,ends=exact_route_predicate(Pgrid[i],Pgrid[j0],Vgrid,skin_faces,scale,bblo,bbhi,stats,deadline)
   if verdict is None:
    unknown=True;break
   stats["evaluated_edges"]+=1
   if verdict:safe_edges.add(eid)
   else:
    blocked_edges.add(eid)
    blocked_nodes.update((i,j0)[q] for q in ends)
  if unknown:break
  if all(e in safe_edges for e in es) and not any(i in blocked_nodes for i in ids):
   status="certified_optimistic_minimum_graph_path";path=ids;elist=es;break
 base=dict(side=side,status=status,**stats,blocked_edges=len(blocked_edges),blocked_nodes=len(blocked_nodes),safe_edges=len(safe_edges),unmeasured_edges=len(E)-len(blocked_edges)-len(safe_edges),elapsed_s=time.monotonic()-start_time)
 if path is None:
  print("ROUTE_PATH",json.dumps(base,allow_nan=False),flush=True);return None
 assert path[0]==start and path[-1]==goal and len(path)==len(set(path))
 route=p[path]
 # All candidate route edges were verified continuously, and re-audit
 # the final assembled route independently by prior whole-skin code.
 q=audit_segments(route,False,side+"_shoulder_route")
 crossings=no_line_crossings(route,[neck["loop"],arm["loop"],other_arm["loop"]])
 lo=sum(low[e] for e in elist);hi=sum(high[e] for e in elist)
 assert lo<=hi and hi-lo<=len(elist)
 graph_length=[lo/LENGTH_UNIT*1000,hi/LENGTH_UNIT*1000]
 final_ok=q["clear"] and crossings["clear"]
 print("ROUTE_PATH",json.dumps(dict(**base,segments=len(elist),shortest_graph_length_mm=graph_length,global_material_path_lower_bound_mm=lower["global_material_path_lower_bound_mm"],global_feasible_upper_bound_mm=graph_length[1] if final_ok else None,
    superior_height_over_chord_mm=float(((route.astype(float)-a.astype(float))@ey).max()*1000),finite_full_route=q,opening_and_self_intersections=crossings,
    endpoint_positions_preserved=True,static_line_pass=final_ok,not_global_optimum=True,no_garment_claim=True),allow_nan=False),flush=True)
 return dict(pass_line=final_ok,route=route,lower=lo,upper=hi,global_lower_mm=lower["global_material_path_lower_bound_mm"])
lower_seed_before=P.tobytes();lower_rest_before=walk_rest.tobytes()
shoulder_results={}
for side,other in (("left","right"),("right","left")):
 shoulder_results[side]=route(side,results["neck"],results[side],results[other])
assert P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before
# Simultaneous existence checks of the same two unchanged selected
# polylines, not a second search. Their full finite segment-to-segment
# separation, the retained lower/other layer clearance, and conditional
# material-length account are distinct necessary tests.
joint_pass=False
if all(q is not None and q["pass_line"] for q in shoulder_results.values()):
 L=shoulder_results["left"]["route"];RR=shoulder_results["right"]["route"]
 scl,(LL,RR0)=grid(L,RR)
 mind=min(EXACT.segment_segment2(asq(a,scl),asq(b,scl),asq(c,scl),asq(d,scl))
          for a,b in zip(LL,LL[1:]) for c,d in zip(RR0,RR0[1:]))
 print("ROUTE_PAIR",json.dumps(dict(exact_pairs=(len(LL)-1)*(len(RR0)-1),min_exact_distance_mm=math.sqrt(float(mind)),no_mutual_intersection=mind>0,unchanged_paths=True)),flush=True)
 full=idle_lower["posed"].copy()
 full[source_ids]=P
 retained=[("same_material_lower",full,idle_lower["indices"].reshape(-1,3))]
 for layer in idle["layers"]:
  if layer["name"] in ("belt","sandals_l","sandals_r"):
   retained.append((layer["name"],layer["posed"],layer["indices"].reshape(-1,3)))
 rows=[]
 for side,curve0 in (("left",L),("right",RR)):
  for name,V0,F0 in retained:
   scale,(aa,vv)=grid(np.asarray(curve0,np.float32),np.asarray(V0,np.float32))
   margin=(scale*601+99999)//100000
   bb0=vv[F0].min(1);bb1=vv[F0].max(1)
   candidates=bad=hold=deg=0;minimum=None
   for a,b in zip(aa,aa[1:]):
    mn=np.minimum(a,b)-margin;mx=np.maximum(a,b)+margin
    jj=np.flatnonzero(np.all((bb0<=mx)&(bb1>=mn),axis=1))
    for i in jj:
     tri=tuple(asq(x,scale) for x in vv[F0[i]])
     d2=seg_dist2(asq(a,scale),asq(b,scale),tri)
     candidates+=1;bad+=d2<Q(6)**2;hold+=Q(6)**2<=d2<=Q(601,100)**2
     deg+=not bool(EXACT.norm2(EXACT.area_vector(tri)))
     minimum=d2 if minimum is None else min(minimum,d2)
   rows.append(dict(side=side,layer=name,candidates=candidates,bad=int(bad),band=int(hold),degenerate=int(deg),
     min_candidate_distance_mm=None if minimum is None else math.sqrt(float(minimum)),clear=bad==0 and hold==0 and deg==0))
 print("ROUTE_RETAINED_LAYERS",json.dumps(rows,allow_nan=False),flush=True)
 rings=[]
 for name,q in results.items():
  scale,(pg,)=grid(np.asarray(q["loop"],np.float32))
  bb=[length_bounds(a,b,scale) for a,b in zip(pg,np.roll(pg,-1,axis=0))]
  rings.append((name,sum(x[0] for x in bb),sum(x[1] for x in bb)))
 # Conditional two equal top edges: N+L+R are paired unjoined
 # opening arcs, and each physical shoulder closure contributes
 # one edge on each planar panel. W=(N+L+R)/2 + S_left+S_right.
 ll=sum(x[1] for x in rings);hh=sum(x[2] for x in rings)
 sll=sum(q["lower"] for q in shoulder_results.values());shh=sum(q["upper"] for q in shoulder_results.values())
 width_lo=Q(ll,2)+sll;width_hi=Q(hh,2)+shh
 print("CONDITIONAL_MATERIAL",json.dumps(dict(actual_ring_perimeter_brackets_mm={n:[l/LENGTH_UNIT*1000,h/LENGTH_UNIT*1000] for n,l,h in rings},
    equal_panel_top_edge_for_chosen_routes_mm=[float(width_lo/LENGTH_UNIT*1000),float(width_hi/LENGTH_UNIT*1000)],
    historical_dimension_claim=False,cut_pattern=False),allow_nan=False),flush=True)
 joint_pass=bool(mind>0 and all(row["clear"] for row in rows))
print("ROUTE_RESULT",json.dumps(dict(status="STATIC_SHOULDER_LINES_ONLY" if joint_pass else "HOLD",
  both_static_finite_lines=all(q is not None and q["pass_line"] for q in shoulder_results.values()),joint_routes_and_retained_layers_pass=joint_pass,lower_arrays_byteexact=True,
  same_openings=True,old_lower_material_and_external_gate=initial_report["external_and_material_gate"],loft=False,images=0,dynamics=0,wind=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
