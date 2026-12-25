"""One independent lower-edge fullness section, inspired by belted blousing.

Replay fixed clear top boundary and the direct-seam impossibility.
The retained lower remains a separate unchanged layer. No welding,
pressing onto it, cloth surface, loft, image, force, or dynamics.
"""
import hashlib
from pathlib import Path
graph_path=Path(__file__).resolve().parent/"probe_chiton_boundary_material_graph.py"
graph_source=graph_path.read_bytes()
assert hashlib.sha1(("blob %d"%len(graph_source)).encode()+bytes(1)+graph_source).hexdigest()=="a7f0eff4fbcadda23c21c168acd307813d406cf3"
exec(compile(graph_source,str(graph_path),"exec"),globals())
assert top_pass and no_match and world_no_match and lower_split is not None
T_ROUTE=time.monotonic();BUDGET_S=95.
RC_LAYER=Q(602,100000);RC_SKIN=Q(802,100000)
# One explicitly separate overlap station, inside the lower layer's
# vertical extent by the existing 6.02mm construction allowance. It is
# not an ancient measured girdle height or a body/garment contact
# radius. All actual obstacle distances are checked independently.
y0=float(Tposed[:,1].min())-float(RC_LAYER)
C=np.asarray(Tposed,dtype=float).mean(0);C[1]=y0
origin=C.copy();o=qvec(origin)
assert y0<float(Tposed[:,1].min()) and y0>float(full[:,1].min())
ns,nq=cut(origin,np.array([0.,1.,0.]),np.array([1.,0.,0.]),np.array([0.,0.,1.]))
if nq is None:
 print("FULLNESS_RESULT",json.dumps(dict(status="HOLD_no_independent_actual_trunk_cut",actual_station=ns,faces_generated=0)),flush=True)
 raise SystemExit(0)
Pplane=plane_data(nq)
groups,key=slab_components(Pplane,RC_SKIN,nq["face_ids"])
boxes=component_boxes(Pplane,groups,RC_SKIN)
independent,sep=isolation(Pplane,key,groups,boxes)
print("FULLNESS_STATION",json.dumps(dict(y_m=y0,overlap_below_lowest_retained_rim_mm=(float(Tposed[:,1].min())-y0)*1000,
 retained_lower_top_y_range_m=[float(Tposed[:,1].min()),float(Tposed[:,1].max())],
 exact_body_component_connected_and_isolated=independent,actual_skin_cut_faces=len(nq["face_ids"]),witnessed_skin_groups=len(groups),
 target_skin_component=box_record(Pplane,key,groups,boxes),skin_target_separations=sep,
 no_skin_or_layer_geometry_changed=True),allow_nan=False),flush=True)
if not independent:
 print("FULLNESS_RESULT",json.dumps(dict(status="HOLD_unresolved_independent_trunk_radius_component",faces_generated=0)),flush=True);raise SystemExit(0)

def shape_obstacle(name,V,F,rad,origin):
 # For every triangle whose exact vertical interval intersects the
 # radius slab, its Minkowski sum with the radius ball has a possibly
 # nonempty continuous plane section. Every active triangle is
 # considered, no sampling of only vertices/contour.
 vals=np.asarray(V,np.float32);F=np.asarray(F,np.int64)
 used=set(map(int,F.ravel()))
 rel={k:qsub(qvec(vals[k]),origin) for k in used}
 signs={k:slab_sign(p[1],rad*rad) for k,p in rel.items()}
 active=[i for i,tri in enumerate(F) if not (all(signs[int(k)]==1 for k in tri) or all(signs[int(k)]==-1 for k in tri))]
 E=sorted(set(tuple(sorted((int(a),int(b)))) for i in active for a,b in zip(F[i],np.roll(F[i],-1))))
 if not E:return None
 return dict(name=name,rel=rel,edges=E,rad=rad,active=len(active))
def plane_support(obs,d):
 dx,dz=d;w2=dx*dx+dz*dz
 assert w2>0
 rel=obs["rel"];edges=obs["edges"];r=obs["rad"]
 xp={k:dx*rel[k][0]+dz*rel[k][2] for k in set(x for e in edges for x in e)}
 lo=hi=None;count=0
 for a,b in edges:
  rv=edge_support(rel[a][1],rel[b][1],xp[a],xp[b],Q(1),w2,r)
  if rv is None:continue
  lo=rv[0] if lo is None else max(lo,rv[0]);hi=rv[1] if hi is None else max(hi,rv[1]);count+=1
 assert lo is not None and lo<=hi
 return lo,hi,count
def support_loop(directions,heights):
 # Intersections in exact rational 2D, relative to same plane origin.
 n=len(directions)
 pts=[]
 for i in range(n):
  a,b=directions[i-1];c,d=directions[i]
  h,k=heights[i-1],heights[i]
  det=a*d-b*c
  if det==0:return None
  p=((h*d-b*k)/det,(a*k-h*c)/det)
  if any(u*p[0]+v*p[1]>g for (u,v),g in zip(directions,heights)):return None
  pts.append(p)
 if len(set(pts))!=n:return None
 return pts

# Map one ordered fullness cell to each true lower boundary source
# edge. The front/back path partition is the previous anatomical one.
# This is an angular/layout correspondence, explicitly no stitch/weld.
N=len(Tposed);assert N==40
panel_by_edge={}
for panel,idx in lower_split.items():
 for a,b in zip(idx,idx[1:]):
  k=tuple(sorted((a,b)));assert k not in panel_by_edge;panel_by_edge[k]=panel
assert len(panel_by_edge)==N
panel_for=[panel_by_edge[tuple(sorted((i,(i+1)%N)))] for i in range(N)]
assert Counter(panel_for)=={"front":20,"back":20}
RIM=[qvec(x) for x in Tposed]
D=[]
for i in range(N):
 a,b=RIM[i],RIM[(i+1)%N]
 D.append(((a[0]+b[0])/2-o[0],(a[2]+b[2])/2-o[2]))
det=[a*d-b*c for (a,b),(c,d) in zip(D,D[1:]+D[:1])]
# Actual ordered source station directions; no direction search.
if not (all(x>0 for x in det) or all(x<0 for x in det)):
 print("FULLNESS_RESULT",json.dumps(dict(status="HOLD_lower_station_direction_not_cyclic",faces_generated=0)),flush=True);raise SystemExit(0)
obstacles=[shape_obstacle("skin_trunk",v,f[groups[key]],RC_SKIN,o),
           shape_obstacle("retained_lower",full,F0,RC_LAYER,o)]
for layer in idle["layers"]:
 if layer["name"] in ("belt","sandals_l","sandals_r"):
  q=shape_obstacle(layer["name"],layer["posed"],layer["indices"].reshape(-1,3),RC_LAYER,o)
  if q is not None:obstacles.append(q)
assert all(q is not None for q in obstacles)
heights=[];support_errors=[];support_owner=Counter()
for d in D:
 vals=[plane_support(q,d) for q in obstacles]
 k=max(range(len(vals)),key=lambda k:vals[k][1])
 heights.append(vals[k][1]);support_errors.append(float(max(z[1] for z in vals)-max(z[0] for z in vals)))
 support_owner[obstacles[k]["name"]]+=1
B0=support_loop(D,heights)
print("FULLNESS_BASE",json.dumps(dict(support_directions=N,support_owners=dict(support_owner),obstacles=[dict(name=q["name"],active_faces=q["active"],edges=len(q["edges"]),construction_radius_mm=float(q["rad"]*1000)) for q in obstacles],
    max_support_bound_gap_m=max(support_errors),valid_outer_support_polygon=B0 is not None,
    existing_8_6_clearance_unchanged=True,one_angular_cell_per_retained_top_edge=True),allow_nan=False),flush=True)
if B0 is None:
 print("FULLNESS_RESULT",json.dumps(dict(status="HOLD_redundant_or_invalid_fixed_support_lines",faces_generated=0)),flush=True);raise SystemExit(0)
B=np.array([[float(x+o[0]),float(o[1]),float(z+o[2])] for x,z in B0],np.float32)
assert len(np.unique(B,axis=0))==N
# The top boundary's exact previously allocated width W is immutable.
# For each independent panel lower edge, allocate rest length to one
# ordered fullness cell proportionally to its *outer anchor chord*
# reference. The corresponding retained lower material edge is not
# remapped, merged, compressed, or given the same metric.
base_refs=[midpoint(edge_interval(a,b)) for a,b in zip(B,np.roll(B,-1,axis=0))]
base_iv=[edge_interval(a,b) for a,b in zip(B,np.roll(B,-1,axis=0))]
base_total={p:sum((x for x,k in zip(base_refs,panel_for) if k==p),Q(0)) for p in ("front","back")}
rest=[W*x/base_total[k] for x,k in zip(base_refs,panel_for)]
assert all(sum((x for x,k in zip(rest,panel_for) if k==p),Q(0))==W for p in ("front","back"))
# One symmetric outward V per angular cell. If a nominal rest arc is
# already shorter than its chord, no such zero-strain V exists.
if any(x<q[1] for x,q in zip(rest,base_iv)):
 print("FULLNESS_RESULT",json.dumps(dict(status="HOLD_chord_exceeds_material_cell_without_strain",
   base_panel_mm={p:float(z*1000) for p,z in base_total.items()},fixed_top_width_mm=float(W*1000),
   violating_cells=sum(x<q[1] for x,q in zip(rest,base_iv)),faces_generated=0),allow_nan=False),flush=True);raise SystemExit(0)
FOLD=[];amp=[];ratios=[];cell_records=[];outside=True
for i,(a,b,ell,d) in enumerate(zip(B,np.roll(B,-1,axis=0),rest,D)):
 aq,bq=qvec(a),qvec(b);d2=qdot(qsub(bq,aq),qsub(bq,aq))
 aa2=(ell*ell-d2)/4
 assert aa2>=0
 lo,hi=sqrt_bracket(aa2);height=midpoint((lo,hi));amp.append((lo,hi))
 chord=b.astype(float)-a.astype(float)
 perp=np.array([chord[2],0.,-chord[0]])
 if float(perp@np.array([float(d[0]),0.,float(d[1])]))<0:perp=-perp
 perp/=np.linalg.norm(perp)
 tip=np.asarray((a.astype(float)+b.astype(float))/2+float(height)*perp,np.float32)
 FOLD.extend((a,tip))
 # Prescribed two equal rest subsegments; independent exact stored
 # geometry length bounds verify the unchanged edge ratio gate.
 ia=edge_interval(a,tip);ib=edge_interval(tip,b)
 ra,rb=(ia[0]/(ell/2),ia[1]/(ell/2)),(ib[0]/(ell/2),ib[1]/(ell/2))
 ratios.extend((ra,rb))
 tipxy=qsub(qvec(tip),o)
 if d[0]*tipxy[0]+d[1]*tipxy[2]<=heights[i]:outside=False
 lower_len=edge_interval(Trest[i],Trest[(i+1)%N])
 cell_records.append(dict(source_ring_edge_index=i,panel=panel_for[i],
    lower_retained_rest_edge_mm=iv_mm(lower_len),upper_cell_rest_mm=float(ell*1000),
    upper_cell_to_lower_rest_length_interval=[float(ell/lower_len[1]),float(ell/lower_len[0])],
    base_chord_mm=iv_mm(base_iv[i]),fold_amplitude_mm=iv_mm((lo,hi)),
    actual_two_segment_arc_mm=iv_mm(ivsum([ia,ib])),edge_ratio_interval=[float(min(ra[0],rb[0])),float(max(ra[1],rb[1]))]))
FOLD=np.asarray(FOLD,np.float32)
assert len(np.unique(FOLD,axis=0))==len(FOLD)==2*N
actual_panel={}
for panel in ("front","back"):
 iv=ivsum([edge_interval(FOLD[2*i],FOLD[2*i+1]) for i in range(N) if panel_for[i]==panel]+
          [edge_interval(FOLD[2*i+1],FOLD[(2*i+2)%(2*N)]) for i in range(N) if panel_for[i]==panel])
 actual_panel[panel]=dict(rest_mm=float(W*1000),actual_arc_mm=iv_mm(iv),
      base_chord_total_mm=iv_mm(ivsum([q for i,q in enumerate(base_iv) if panel_for[i]==panel])),
      actual_arc_to_rest_ratio_interval=[float(iv[0]/W),float(iv[1]/W)])
mat_pass=outside and all(q[0]>=RATIO_LO and q[1]<=RATIO_HI for q in ratios)
print("FULLNESS_MATERIAL",json.dumps(dict(panel=actual_panel,lower_total_rest_mm=iv_mm(Lrest),upper_width_per_equal_panel_mm=float(W*1000),
  upper_total_rest_excess_over_lower_rest_mm=[float((2*W-Lrest[1])*1000),float((2*W-Lrest[0])*1000)],
  actual_outward_fold_amplitude_mm=[float(min(x[0] for x in amp)*1000),float(max(x[1] for x in amp)*1000)],
  ring_segments=len(FOLD),exact_rest_upper_width_each=True,upper_to_lower_station_mapping="ordered_nonsewn_angular_cells",
  sewing_pairs=0,welds=0,all_tips_outward=outside,edge_ratio_interval=[float(min(q[0] for q in ratios)),float(max(q[1] for q in ratios))],
  edge_gate=mat_pass,cells=cell_records,no_surface_metric_claim=True),allow_nan=False),flush=True)

def layer_line_audit(line,V,faces,name,gap_mm):
 sc,(p,vv)=grid(np.asarray(line,np.float32),np.asarray(V,np.float32))
 faces=np.asarray(faces,int);lo=vv[faces].min(1);hi=vv[faces].max(1)
 margin=(sc*(gap_mm*100+1)+99999)//100000
 # gap_mm=6; the above is ceil(0.00601 m*sc).
 lower=Q(gap_mm)**2;band=Q(gap_mm*100+1,100)**2
 candidates=bad=hold=deg=checked=0;minimum=None
 for a,b in zip(p,np.roll(p,-1,axis=0)):
  mn=np.minimum(a,b)-margin;mx=np.maximum(a,b)+margin
  cand=np.flatnonzero(np.all((lo<=mx)&(hi>=mn),axis=1));candidates+=len(cand)
  for k in cand:
   if checked>=6000 or time.monotonic()-T_ROUTE>BUDGET_S:break
   tr=tuple(asq(t,sc) for t in vv[faces[k]])
   d2=seg_dist2(asq(a,sc),asq(b,sc),tr);checked+=1
   bad+=d2<lower;hold+=lower<=d2<=band;deg+=not bool(EXACT.norm2(EXACT.area_vector(tr)))
   minimum=d2 if minimum is None else min(minimum,d2)
 return dict(name=name,candidates=candidates,checked=checked,below_gap=int(bad),band=int(hold),degenerate=int(deg),
     unchecked=candidates-checked,min_candidate_distance_mm=None if minimum is None else math.sqrt(float(minimum)),
     clear=checked==candidates and not (bad or hold or deg))
body_check=audit_segments(FOLD,True,"independent_fullness_ring")
layers_check=[layer_line_audit(FOLD,full,F0,"retained_lower",6)]
for layer in idle["layers"]:
 if layer["name"] in ("belt","sandals_l","sandals_r"):
  layers_check.append(layer_line_audit(FOLD,layer["posed"],layer["indices"].reshape(-1,3),layer["name"],6))
# Exact spatial finite self contact for nonadjacent line segments;
# adjacent all share their one topological endpoint, not a weld.
sc,(pp,)=grid(FOLD)
pairs=bad=band=overlap_adj=0;minself=None
for i in range(len(pp)):
 a,b=asq(pp[i],sc),asq(pp[(i+1)%len(pp)],sc)
 for k in range(i+1,len(pp)):
  c,d=asq(pp[k],sc),asq(pp[(k+1)%len(pp)],sc)
  if k==i+1 or (i==0 and k==len(pp)-1):
   common=set((a,b))&set((c,d));assert len(common)==1
   p=next(iter(common));u=b if a==p else a;w=d if c==p else c
   x,z=EXACT.sub(u,p),EXACT.sub(w,p)
   if EXACT.norm2(EXACT.cross(x,z))==0 and EXACT.dot(x,z)>0:overlap_adj+=1
   continue
  D2=EXACT.segment_segment2(a,b,c,d);pairs+=1
  if D2==0:bad+=1
  elif D2<=Q(1,100)**2:band+=1
  minself=D2 if minself is None else min(minself,D2)
selfc=dict(nonadjacent_pairs=pairs,nonadjacent_zero=bad,nonadjacent_uncertainty_band=band,
 adjacent_overlap=overlap_adj,min_exact_nonadjacent_mm=math.sqrt(float(minself)),clear=not any((bad,band,overlap_adj)))
print("FULLNESS_CLEARANCE",json.dumps(dict(body=body_check,retained_layers=layers_check,self_line=selfc,
    actual_overlap_plane_below_lower_rim=True,old_lower_arrays_byteexact=P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before),allow_nan=False),flush=True)
assert P.tobytes()==lower_seed_before and walk_rest.tobytes()==lower_rest_before
line_pass=mat_pass and body_check["clear"] and selfc["clear"] and all(x["clear"] for x in layers_check)
print("FULLNESS_RESULT",json.dumps(dict(status="STATIC_FULLNESS_LINE_ONLY_PASS_GARMENT_HOLD" if line_pass else "HOLD_fullness_line",
    static_storage_line_pass=line_pass,upper_width_preserved=True,lower_separately_retained=True,no_weld_or_press=True,
    full_surface_material_area_not_proven=True,belt_load_path_not_proven=True,old_8_6_thresholds_unchanged=True,faces_generated=0,images=0,loft=False,wind=0,dynamics=0,
    elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
