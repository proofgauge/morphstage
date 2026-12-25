"""Fixed chiton boundary graph: paired material allocation and lower join.

Replay the exact previous measured static lines. No skin offsets,
opening repositioning, upper surface, loft, image, or dynamics.
"""
import hashlib
from pathlib import Path
route_path=Path(__file__).resolve().parent/"probe_chiton_shoulder_route.py"
route_source=route_path.read_bytes()
assert hashlib.sha1(("blob %d"%len(route_source)).encode()+bytes(1)+route_source).hexdigest()=="4faf798ea4263d991152b4e310a194a6452b62a0"
exec(compile(route_source,str(route_path),"exec"),globals())
assert joint_pass and initial_report["external_and_material_gate"]
assert all(q is not None and q["pass_line"] for q in shoulder_results.values())
T_ROUTE=time.monotonic()
BUDGET_S=60.
RATIO_LO=Q(92,100);RATIO_HI=Q(108,100)
# Anterior direction from the actual posed torso lateral shoulder axis
# and world-up, sign supported by the actual eye/head joint relation.
# This is an anatomical construction convention, not an ancient
# measured panel orientation. No split position is tuned for length.
up=np.array([0.,1.,0.])
lat=(j["right_shoulder"]-j["left_shoulder"]).copy()
lat-=up*float(lat@up)
assert np.linalg.norm(lat)>1e-6
lat/=np.linalg.norm(lat)
anterior=np.cross(lat,up)
eyec=(j["left_eye"]+j["right_eye"])*.5-j["head"]
eyec-=up*float(eyec@up)
if float(anterior@eyec)<0:anterior=-anterior
assert float(anterior@eyec)>1e-5
print("FRONT_AXIS",json.dumps(dict(torso_lateral_rule="left_to_right_shoulders_projected_horizontal",
 anterior_sign_from_eye_head_joint_m=float(anterior@eyec),anterior_world_positive_z=bool(anterior[2]>0),same_actual_idle=True),allow_nan=False),flush=True)

def find_vertex(ring,p):
 rr=np.asarray(ring,np.float32);pp=np.asarray(p,np.float32)
 ix=np.flatnonzero(np.all(rr==pp,axis=1))
 assert len(ix)==1,("anchor not exactly unique stored ring point",len(ix))
 return int(ix[0])
def cyclic_paths(n,a,b):
 assert 0<=a<n and 0<=b<n and a!=b
 paths=[]
 for step in (1,-1):
  seq=[a]
  while seq[-1]!=b:
   seq.append((seq[-1]+step)%n)
   assert len(seq)<=n
  paths.append(seq)
 edges=[{tuple(sorted(x)) for x in zip(q,q[1:])} for q in paths]
 assert not edges[0]&edges[1] and len(edges[0]|edges[1])==n
 return paths
def split_ring(ring,a,b,body_front,plane_approx=True):
 # Split at existing chosen anchors. The chord separates the two
 # contour arcs; front is the side of the projected anatomical
 # anterior direction, not the longer or shorter side.
 q=np.asarray(ring,np.float32)
 paths=cyclic_paths(len(q),a,b)
 chord=q[b].astype(float)-q[a].astype(float);chord/=np.linalg.norm(chord)
 # Use best-fit plane normal from ordered convex polygon cross
 # sum; retained lower rim need not be perfectly planar, so this
 # classification is an anatomical diagnostic, not a metric reset.
 r=q.astype(float)-q.astype(float).mean(0);normal=np.cross(r,np.roll(r,-1,axis=0)).sum(0)
 assert np.linalg.norm(normal)>1e-12
 normal/=np.linalg.norm(normal)
 perp=np.cross(normal,chord)
 assert np.linalg.norm(perp)>1e-9
 perp/=np.linalg.norm(perp)
 if float(perp@body_front)<0:perp=-perp
 assert abs(float(perp@body_front))>1e-3
 values=(q.astype(float)-q[a].astype(float))@perp
 # A chord of a convex polygon can have an adjacent-edge arc with
 # no interior nodes; the Euclidean midpoint then lies on the split.
 # That ambiguous assignment HOLDs; no alternative split is chosen.
 f=[];bk=[]
 for seq in paths:
  interior=values[seq[1:-1]]
  if len(interior)==0:return None,dict(status="HOLD_empty_interior_arc")
  if float(interior.min())>1e-8:f.append((seq,interior))
  elif float(interior.max())<-1e-8:bk.append((seq,interior))
  else:return None,dict(status="HOLD_arc_chord_side_ambiguous")
 if len(f)!=1 or len(bk)!=1:return None,dict(status="HOLD_no_front_back_partition")
 return {"front":f[0][0],"back":bk[0][0]},dict(status="two_disjoint_oriented_arcs",front_interior_count=len(f[0][1]),back_interior_count=len(bk[0][1]),
     min_anterior_side_margin_mm=min(float(f[0][1].min()),float(-bk[0][1].max()))*1000,
     anterior_direction_alignment=float(perp@body_front))
def edge_interval(a,b):
 scale,(p,)=grid(np.asarray([a,b],np.float32))
 lo,hi=length_bounds(p[0],p[1],scale)
 assert hi>0
 return Q(lo,LENGTH_UNIT),Q(hi,LENGTH_UNIT)
def ivsum(rows):
 return sum((q[0] for q in rows),Q(0)),sum((q[1] for q in rows),Q(0))
def iv_mm(iv):return [float(iv[0]*1000),float(iv[1]*1000)]
def midpoint(iv):return (iv[0]+iv[1])/2
def exact_open_edges(name,ring,indices):
 out=[]
 for a,b in zip(indices,indices[1:]):
  p,q=ring[a],ring[b]
  out.append(dict(key=(name,min(a,b),max(a,b)),a=np.asarray(p,np.float32),b=np.asarray(q,np.float32),iv=edge_interval(p,q),paired=False))
 return out
def exact_shoulder_edges(name,path):
 return [dict(key=(name,k),a=np.asarray(a,np.float32),b=np.asarray(b,np.float32),iv=edge_interval(a,b),paired=True)
   for k,(a,b) in enumerate(zip(path,path[1:]))]
def reverse_edges(edges):
 return [dict(**{k:v for k,v in e.items() if k not in ("a","b")},a=e["b"],b=e["a"]) for e in reversed(edges)]
def check_contiguous(edges):
 assert edges and all(np.array_equal(a["b"],b["a"]) for a,b in zip(edges,edges[1:]))
def arc_lengths(ring,paths):
 return {side:ivsum([edge_interval(ring[a],ring[b]) for a,b in zip(seq,seq[1:])]) for side,seq in paths.items()}

# Fixed actual ring vertices; no recomputation of clear endpoints.
rings={k:np.asarray(q["loop"],np.float32) for k,q in results.items()}
SL=shoulder_results["left"]["route"];SR=shoulder_results["right"]["route"]
nl=find_vertex(rings["neck"],SL[0]);nr=find_vertex(rings["neck"],SR[0])
al=find_vertex(rings["left"],SL[-1]);ar=find_vertex(rings["right"],SR[-1])
# The side join starts at the lowest world-up point of each armhole,
# anatomical underarm rule. It is not an arclength-halving search.
bl=int(np.argmin(rings["left"][:,1]));br=int(np.argmin(rings["right"][:,1]))
upper_splits={}
for name,a,b in (("neck",nl,nr),("left",bl,al),("right",ar,br)):
 ring=rings[name]
 p,rec=split_ring(ring,a,b,anterior)
 if p is None:
  print("UPPER_ARCS",json.dumps(dict(name=name,endpoint_indices=[a,b],**rec)),flush=True)
  raise ValueError("anatomical arc assignment HOLD")
 A0=arc_lengths(ring,p)
 upper_splits[name]=p
 print("UPPER_ARCS",json.dumps(dict(name=name,endpoint_indices=[a,b],**rec,
     arc_edge_count={k:len(z)-1 for k,z in p.items()},
     front_mm=iv_mm(A0["front"]),back_mm=iv_mm(A0["back"]),
     actual_ring_mm=iv_mm(ivsum(list(A0.values())))),allow_nan=False),flush=True)
EL=exact_shoulder_edges("shoulder_left",SL)
ER=exact_shoulder_edges("shoulder_right",SR)
TOP={}
for name in ("front","back"):
 TOP[name]=[
    *exact_open_edges("left",rings["left"],upper_splits["left"][name]),
    *reverse_edges(EL),
    *exact_open_edges("neck",rings["neck"],upper_splits["neck"][name]),
    *ER,
    *exact_open_edges("right",rings["right"],upper_splits["right"][name])]
 check_contiguous(TOP[name])
# Every physical opening edge must occur exactly once across these
# two open material top paths. Each physical shoulder edge is an
# exact repeated sewing pair, with opposite panel boundary orientation.
inc=defaultdict(list)
for panel,edges in TOP.items():
 for e in edges:inc[e["key"]].append((panel,e))
assert all(len(uses)==(2 if uses[0][1]["paired"] else 1) for uses in inc.values())
paired=[uses for uses in inc.values() if uses[0][1]["paired"]]
assert len(paired)==len(EL)+len(ER)
for uses in paired:
 assert {x[0] for x in uses}=={"front","back"}
 assert all(np.array_equal(uses[0][1][k],uses[1][1][k]) for k in ("a","b"))
 assert uses[0][1]["iv"]==uses[1][1]["iv"]
assert sum(not uses[0][1]["paired"] for uses in inc.values())==48
SF=ivsum([e["iv"] for e in EL+ER])
AF={p:ivsum([e["iv"] for e in edges if not e["paired"]]) for p,edges in TOP.items()}
TF={p:ivsum([e["iv"] for e in edges]) for p,edges in TOP.items()}
# Since each rest edge ell obeys world_length/1.08 <= ell <=
# world_length/.92, intervals below are conservative outer necessary
# ranges (stored world-length rational interval endpoints).
rest_iv=lambda q:(q[0]/RATIO_HI,q[1]/RATIO_LO)
AFrest={p:rest_iv(q) for p,q in AF.items()}
open_overlap=(max(q[0] for q in AFrest.values()),min(q[1] for q in AFrest.values()))
Srest=rest_iv(SF)
Wnecessary=(open_overlap[0]+Srest[0],open_overlap[1]+Srest[1])
top_possible=open_overlap[0]<=open_overlap[1]
# One exact rational material graph allocation. Shared shoulder
# segment rest length is the midpoint of its actual length interval,
# fixed identically on both rectangles. Scale each panel's unpaired
# opening reference sum to their common mean, not any 3D geometry or
# given world positions. This is explicitly *ours*, and only a small
# boundary strain allocation, not material stiffness or rest reset.
open_ref={p:sum((midpoint(e["iv"]) for e in edges if not e["paired"]),Q(0)) for p,edges in TOP.items()}
open_target=sum(open_ref.values(),Q(0))/2
Sref=sum((midpoint(e["iv"]) for e in EL+ER),Q(0))
W=Sref+open_target
panel_records={};pair_records=defaultdict(list)
for panel,edges in TOP.items():
 scale0=open_target/open_ref[panel]
 x=Q(0);ratios=[]
 for e in edges:
  rest=midpoint(e["iv"])*(1 if e["paired"] else scale0)
  assert rest>0
  ratio=e["iv"][0]/rest,e["iv"][1]/rest
  ratios.append(ratio)
  if e["paired"]:pair_records[e["key"]].append(dict(panel=panel,material_start=x,material_end=x+rest,length=rest))
  x+=rest
 assert x==W
 mn=min(q[0] for q in ratios);mx=max(q[1] for q in ratios)
 panel_records[panel]=dict(edge_count=len(edges),exact_total_width_mm=float(x*1000),actual_top_path_mm=iv_mm(TF[panel]),
   actual_unpaired_open_arcs_mm=iv_mm(AF[panel]),opening_rest_scale=float(scale0),ratio_interval=[float(mn),float(mx)],
   all_boundary_edge_ratios_gate=all(q[0]>=RATIO_LO and q[1]<=RATIO_HI for q in ratios))
pair_error=max(abs(a["length"]-b["length"]) for a,b in pair_records.values())
assert pair_error==0
# Record two separate material-x seam start/end allocations. No
# physically different edges are welded by array index or x equality.
seam_rows=[]
for name in ("shoulder_left","shoulder_right"):
 keys=[key for key in pair_records if key[0]==name]
 rr={}
 for p in ("front","back"):
  vals=[v for k in keys for v in pair_records[k] if v["panel"]==p]
  rr[p]=[float(min(a["material_start"] for a in vals)*1000),float(max(a["material_end"] for a in vals)*1000)]
 # Each key has two exact equal length intervals; opposite panel
 # boundary orientation is assigned before any face construction.
 rr["sewn_edge_pairs"]=len(keys);rr["paired_length_difference_mm"]=0
 seam_rows.append(dict(name=name,**rr))
top_pass=top_possible and all(p["all_boundary_edge_ratios_gate"] for p in panel_records.values()) and pair_error==0
print("TOP_MATERIAL_GRAPH",json.dumps(dict(status="BOUNDARY_ONLY_PASS" if top_pass else "HOLD",
    front_back=panel_records,actual_shoulders_total_mm=iv_mm(SF),shared_shoulder_rest_outer_mm=iv_mm(Srest),
    opening_rest_outer_mm={k:iv_mm(q) for k,q in AFrest.items()},common_open_rest_outer_mm=iv_mm(open_overlap),
    equal_panel_width_necessary_outer_mm=iv_mm(Wnecessary),chosen_top_equal_panel_width_mm=float(W*1000),
    paired_material_seam_intervals=seam_rows,paired_segment_count=len(paired),unpaired_opening_edges_once=48,
    exact_equal_width=True,paired_material_edge_length_max_error_mm=0,upper_boundary_only=True),allow_nan=False),flush=True)

# Actual retained lower mesh: topology identifies its true upper
# boundary, not the interior 40-pin row of the dynamic 400-band.
full=idle_lower["posed"].copy();full[source_ids]=P
F0=idle_lower["indices"].reshape(-1,3)
inc0=Counter(tuple(sorted((int(a),int(b)))) for tri in F0 for a,b in zip(tri,np.roll(tri,-1)))
boundary=defaultdict(set)
for (a,b),n in inc0.items():
 if n==1:boundary[a].add(b);boundary[b].add(a)
assert all(len(x)==2 for x in boundary.values())
rem=set(boundary);loops0=[]
while rem:
 a=min(rem);prev=None;here=a;seq=[a];rem.remove(a)
 while True:
  nxt=next(q for q in sorted(boundary[here]) if q!=prev)
  if nxt==a:break
  assert nxt in rem;rem.remove(nxt);seq.append(nxt);prev,here=here,nxt
 loops0.append(seq)
assert len(loops0)==2 and sorted(len(q) for q in loops0)==[40,40]
top_idx=max(loops0,key=lambda q:float(full[q,1].mean()))
assert set(top_idx)==set(range(40))
pin_idx=[int(k) for k in source_ids[:40]]
assert not set(pin_idx)&set(boundary)
assert all(inc0[tuple(sorted((a,b)))]==2 for a,b in zip(pin_idx,pin_idx[1:]+pin_idx[:1]))
# Stored material on top ring belongs to retained idle rows; never
# substitute a different pose's material. The active pin cut is the
# immutable walk-rest ring, an interior support, not a sewing boundary.
Trest=np.asarray(idle_lower["positions"][top_idx],np.float32)
Tposed=np.asarray(full[top_idx],np.float32)
P0=np.asarray(P[:40],np.float32);R0=np.asarray(walk_rest[:40],np.float32)
def ring_length(q):
 return ivsum([edge_interval(a,b) for a,b in zip(q,np.roll(q,-1,axis=0))])
Lrest=ring_length(Trest);Lworld=ring_length(Tposed)
Lpin=ring_length(P0);Lpinrest=ring_length(R0)
# Actual side locations on the fixed lower ring from torso lateral
# anatomy (left negative along left-to-right axis, right positive).
Lcenter=Tposed.astype(float).mean(0);s=(Tposed.astype(float)-Lcenter)@lat
ia=int(np.argmin(s));ib=int(np.argmax(s))
lower_split,lr=split_ring(Tposed,ia,ib,anterior)
if lower_split is not None:
 lower_arcs={k:dict(rest_mm=iv_mm(q),posed_mm=iv_mm(arc_lengths(Tposed,lower_split)[k])) for k,q in arc_lengths(Trest,lower_split).items()}
else:lower_arcs={}
# True one-to-one no-gather seam: identical paired material boundary
# length requires 2W == rest circumference. Also, even without that
# equality, all upper edge ratios >=.92 require 2W <= posed
# circumference/.92 if the entire upper bottom edge lies once on
# the fixed lower cut. (Gather/pleat topology is a different future
# construction; cannot counterfeit this by many-to-one index weld.)
Wlower=(Lrest[0]/2,Lrest[1]/2)
Wlower_world_max=Lworld[1]/(2*RATIO_LO)
gap=Wnecessary[0]-Wlower[1]
world_gap=Wnecessary[0]-Wlower_world_max
no_match=gap>0 or Wlower[0]>Wnecessary[1]
world_no_match=world_gap>0
ratio_upper_max=Lworld[1]/(2*Wnecessary[0])
# Side edges require at least straight endpoint length/1.08 in their
# shared rest material. Do not invent a valid route or choose height.
sides=[]
for side,start,end in (("left",rings["left"][bl],Tposed[ia]),("right",rings["right"][br],Tposed[ib])):
 q=edge_interval(start,end)
 sides.append(dict(side=side,chord_mm=iv_mm(q),rest_length_necessary_lower_mm=float(q[0]/RATIO_HI*1000),safe_route_not_constructed=True))
# Verify fixed full top rim skin distance separately from previous
# dynamic-band lower gate; it is not a candidate upper or an edited cut.
top_rim=audit_segments(Tposed,True,"retained_lower_true_upper_rim")
print("LOWER_MATERIAL_GRAPH",json.dumps(dict(topological_boundary_loops=[len(q) for q in loops0],true_upper_boundary_vertices=len(top_idx),
    true_top_rest_circumference_mm=iv_mm(Lrest),true_top_posed_circumference_mm=iv_mm(Lworld),front_back_lower_partition=lr,lower_arc_lengths=lower_arcs,
    pin_row_is_interior=True,internal_40_pin_rest_circumference_mm=iv_mm(Lpinrest),internal_40_pin_posed_circumference_mm=iv_mm(Lpin),
    direct_identical_rest_seam_width_mm=iv_mm(Wlower),even_world_edge_min_ratio_allows_width_at_most_mm=float(Wlower_world_max*1000),
    upper_necessary_width_outer_mm=iv_mm(Wnecessary),equal_rest_width_disjoint=no_match,rest_width_gap_lower_bound_mm=float(gap*1000),
    world_width_disjoint_even_allowing_existing_strain=world_no_match,world_width_gap_lower_bound_mm=float(world_gap*1000),
    largest_possible_upper_bottom_world_to_rest_ratio=float(ratio_upper_max),required_ratio_at_least=float(RATIO_LO),
    side_seam_necessary_chords=sides,old_retained_top_rim_skin_audit=top_rim,not_gather_or_pleat_model=True),allow_nan=False),flush=True)
assert P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before
print("MATERIAL_GRAPH_RESULT",json.dumps(dict(status="HOLD_direct_fixed_lower_sewing_infeasible" if (no_match or world_no_match) else "HOLD_other_surface_constraints_unproven",
 top_boundary_material_graph_pass=top_pass,paired_shoulders_exact=True,direct_equal_panel_fixed_lower_necessary_gate=not(no_match or world_no_match),
 old_dynamic_lower_material_and_external_gate=initial_report["external_and_material_gate"],old_lower_arrays_byteexact=True,
 upper_faces_generated=0,upper_mesh_generated=False,loft=False,images=0,wind=0,dynamics=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
