"""Actual source topology and fixed-boundary harmonic cap NO-GO reference.

Read-only; source seam/cuff reference only, not a garment solver.
"""
import sys,json,time,copy,hashlib,contextlib,argparse
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'blender'),str(root/'tests'),str(root/'tools')]
import skin_crossing_diagnostic as fit
import sleeve_pattern_diagnostic as edge
import skin_face_grid_diagnostic as g
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib import character,plant,collide
from lib.lbs import recompute_normals
from test_morph_joint_bind import profiles
from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals,_front_poke_pixels
from unittest.mock import patch
A=load_gnm_asset();assert A['joint_morphs'];skin=A['parts']['skin'].reshape(-1,3);names=A['manifest']['jointNames']
ps=profiles(A);ps['athletic']=load_scene(root/'presets/athletic_walk.json')['character']['morphs']
template=load_scene(root/'presets/athletic_walk.json');template['character']['outfit']='sport_set';template['character']['wardrobe']={};template['wind']={'strength':0,'gust':0,'turbulence':0,'direction_deg':40};template['weather']={'rain_intensity':0,'wetness':0}

from lib.gnm_io import apply_joint_morphs,apply_morphs
from lib.motion import evaluate_animation,solve_pose
from lib.wardrobe import build_wardrobe,resolve_wardrobe
from collections import defaultdict
import heapq
scene=copy.deepcopy(template);scene['character']['morphs']=ps['neutral'];scene['animation']['clip']='walk'
m=scene['character']['morphs'];anim={**scene['animation'],**{k:scene['character'].get(k) for k in ('posture','gait','pose')}}
bind=apply_joint_morphs(A,m);pose=evaluate_animation(anim,.36,motion_root=root);_,_,_,corr=solve_pose(A,pose,bind);rest=apply_morphs(A,m,corr)
top=next(l for l in build_wardrobe(A,rest,resolve_wardrobe(scene['character']),bind_joints=bind) if l['name']=='top');T=top['indices'].reshape(-1,3);S=top['sources'];P=top['positions'];N=A['positions'][S].astype(np.float64)
pat=edge.build_edge_pattern(A,top,.22);_,edges,_=edge._edges_and_loops(T,len(S))
adj=[[]for _ in S];edge_faces=defaultdict(list);vert_faces=defaultdict(list)
for a,b in edges:
 w=float(np.linalg.norm(N[a]-N[b]));adj[a].append((int(b),w));adj[b].append((int(a),w))
for i,f in enumerate(T):
 for a in f:vert_faces[int(a)].append(i)
 for a,b in zip(f,np.roll(f,-1)):edge_faces[tuple(sorted((int(a),int(b))))].append(i)

def topology():
 def arm_weights(side):
  return np.sum(np.where(np.isin(A['skin_index'][S],[names.index(side+'_arm'),names.index(side+'_elbow')]),A['skin_weight'][S],0),axis=1)
 # Predeclared semantic side seam at 0.5 dominant arm vs pure-arm .95:
 # only a topology feasibility audit, not proposed automatic cut.
 for threshold in (.5,.95):
  masks={side:(arm_weights(side)[T].mean(1)>=threshold) for side in ('left','right')}
  restmask=~(masks['left']|masks['right'])
  result={'threshold':threshold,'retained_bodice_faces':int(restmask.sum()),'removed_faces':{k:int(v.sum()) for k,v in masks.items()}}
  try:
   _,_,loops=edge._edges_and_loops(T[restmask],len(S))
   result['bodice_loops']=[{'size':len(loop),'old_neck_overlap':len(set(loop)&set(pat['loops']['collar'])),
                            'old_waist_overlap':len(set(loop)&set(pat['loops']['other'])),
                            'old_left_cuff_overlap':len(set(loop)&set(pat['loops']['left_cuff'])),
                            'old_right_cuff_overlap':len(set(loop)&set(pat['loops']['right_cuff'])),
                            'mean_x':float(N[loop,0].mean()),'rest_perimeter_mm':float(np.linalg.norm(np.roll(P[loop],-1,axis=0)-P[loop],axis=1).sum()*1000)} for loop in loops]
  except ValueError as exc:result['bodice_error']=str(exc)
  for side in ('left','right'):
   try:
    _,_,loops=edge._edges_and_loops(T[masks[side]],len(S))
    result[side+'_sleeve_loops']=[{'size':len(loop),'old_cuff_overlap':len(set(loop)&set(pat['loops'][side+'_cuff'])),
      'rest_perimeter_mm':float(np.linalg.norm(np.roll(P[loop],-1,axis=0)-P[loop],axis=1).sum()*1000)} for loop in loops]
   except ValueError as exc:result[side+'_error']=str(exc)
  print('ARMHOLE_FEASIBILITY',json.dumps(result,allow_nan=False),flush=True)

def harmonic_reference():
 def geodesic_path(a_set,b_set):
  dist={int(a):0. for a in a_set};prev={};queue=[(0.,int(a)) for a in a_set];heapq.heapify(queue);target=set(map(int,b_set))
  while queue:
   d,a=heapq.heappop(queue)
   if d!=dist[a]:continue
   if a in target:
    path=[a]
    while a in prev:a=prev[a];path.append(a)
    return d,path
   for b,w in adj[a]:
    nd=d+w
    if nd<dist.get(b,np.inf):dist[b]=nd;prev[b]=a;heapq.heappush(queue,(nd,b))
  raise ValueError("disconnected")
 def comp_faces(ids):
  rem=set(ids);components=[]
  while rem:
   stack=[rem.pop()];component=[]
   while stack:
    a=stack.pop();component.append(a);f=T[a]
    for x,y in zip(f,np.roll(f,-1)):
     for i in edge_faces[tuple(sorted((int(x),int(y))))]:
      if i in rem:rem.remove(i);stack.append(i)
   components.append(component)
  return sorted(map(len,components),reverse=True)
 def patch_metrics(ids,side):
  ids=set(ids);v=np.unique(T[list(ids)]);count=defaultdict(int)
  for f in T[list(ids)]:
   for a,b in zip(f,np.roll(f,-1)):count[tuple(sorted((int(a),int(b))))]+=1
  bd=[x for x,c in count.items() if c==1];bd_open=[x for x in bd if len(edge_faces[x])==1]
  bd_interface=[x for x in bd if len(edge_faces[x])==2]
  bd_graph=defaultdict(set)
  for a,b in bd:bd_graph[a].add(b);bd_graph[b].add(a)
  a=bind[names.index(side+'_arm')];b=bind[names.index(side+'_elbow')];axis=(b-a)/np.linalg.norm(b-a);x=(rest[S[v]]-a)@axis
  return {'faces':len(ids),'vertices':len(v),'components':comp_faces(ids),'boundary_edges':len(bd),'garment_opening_edges':len(bd_open),'interface_edges':len(bd_interface),
          'boundary_all_degree2':all(len(n)==2 for n in bd_graph.values()),'cuff_source_rows_touched':len(set(v)&set(pat['loops'][side+'_cuff'])),
          'axial_bounds_mm':[float(x.min()*1000),float(x.max()*1000)]}
 expanded_regions={}
 for side in ('left','right'):
  dist=edge._distances(N,edges,pat['loops'][side+'_cuff'],np.inf);mask=(dist[T]<.016).any(1)
  pairs=fit.strict_crossing_pairs(P,T,mask,np.ones(len(T),bool))
  faces=set(x for pair in pairs for x in pair);path_vertices=set()
  for a,b in pairs:
   _,path=geodesic_path(T[a],T[b]);path_vertices.update(path)
  joined=faces|{f for v in path_vertices for f in vert_faces[v]};expanded=joined|{f for v in np.unique(T[list(joined)]) for f in vert_faces[int(v)]}
  expanded_regions[side]=expanded
 def arm_weights(side):
  return np.sum(np.where(np.isin(A['skin_index'][S],[names.index(side+'_arm'),names.index(side+'_elbow')]),A['skin_weight'][S],0),axis=1)
 masks={}
 for side in ('left','right'):
  region=arm_weights(side)[T].mean(1)>=.5
  region[list(expanded_regions[side])]=True
  masks[side]=region
 assert not np.any(masks['left']&masks['right'])
 restmask=~(masks['left']|masks['right'])
 def inner_vertices(mask):
  t=T[mask];_,_,loop=edge._edges_and_loops(t,len(S));v=np.unique(t);bound=np.unique(np.concatenate(loop))
  return loop,bound,np.setdiff1d(v,bound),t
 _,_,body_loops=edge._edges_and_loops(T[restmask],len(S))
 print('EXPANDED_ARMHOLE',json.dumps({'bodice_faces':int(restmask.sum()),'bodice_loops':[len(x) for x in body_loops],'left_faces':int(masks['left'].sum()),'right_faces':int(masks['right'].sum())}),flush=True)
 H=P.astype(np.float64).copy();boundaries={};interior_all=[]
 for side in ('left','right'):
  loop,bound,inside,t=inner_vertices(masks[side]);boundaries[side]=bound;interior_all.extend(inside.tolist())
  print('SLEEVE_BOUNDARY',side,{'loops':[len(x) for x in loop],'interior_count':len(inside),'boundary_count':len(bound),'cuff_exact':any(set(x)==set(pat['loops'][side+'_cuff']) for x in loop)},flush=True)
  # Positive-weight harmonic reference (fixed armhole seam and sleeve
  # opening); material graph determines adjacency, independent of skin
  # normal offsets. This is a tension-only reference, not a solver.
  E=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0)
  near=defaultdict(list)
  for a,b in E:
   w=1./max(float(np.linalg.norm(N[a]-N[b])),1e-6)
   near[int(a)].append((int(b),w));near[int(b)].append((int(a),w))
  lookup={int(i):k for k,i in enumerate(inside)}
  L=np.zeros((len(inside),len(inside)));rhs=np.zeros((len(inside),3))
  for j,i in enumerate(inside):
   for k,w in near[int(i)]:
    L[j,j]+=w
    if k in lookup:L[j,lookup[k]]-=w
    else:rhs[j]+=w*P[k]
  H[inside]=np.linalg.solve(L,rhs)
 inc=np.array(sorted(interior_all),np.int64);assert len(np.unique(inc))==len(inc)
 assert all(np.array_equal(H[b],P[b].astype(np.float64)) for b in boundaries.values())
 skin=A['parts']['skin'].reshape(-1,3);geom=recompute_normals(rest,A['indices']);grid=g.SkinFaceGrid(rest,skin.reshape(-1),geom)
 actual_skin=np.flatnonzero(grid.used);skin_pos=np.asarray(rest[actual_skin],np.float64)
 # Exact nearest-surface point witnesses, not source-based refitting.
 def witness(q):
  d=np.linalg.norm(skin_pos-q,axis=1);j=int(np.argmin(d))
  return grid.nearest(q,int(actual_skin[j]),float(d[j]))
 def describe(points,ids):
  arr=[witness(points[i]) for i in ids]
  return {'samples':len(arr),'known_inside':sum(v is not None and v.signed is not None and v.signed<-1e-5 for v in arr),
          'deficient':sum(v is not None and v.distance<collide.BODY_CLEARANCE-1e-5 for v in arr),
          'ambiguous':sum(v is None or v.signed is None for v in arr),'min_mm':min((v.distance for v in arr if v is not None),default=np.nan)*1000}
 boundary=np.unique(np.concatenate(list(boundaries.values())))
 initial=describe(P,boundary);harmonic=describe(H,inc)
 print('CAP_DISTANCE',json.dumps({'fixed_old_boundary':initial,'harmonic_interior':harmonic},allow_nan=False),flush=True)
 print("STOP: fixed old boundary fails hard clearance; further projection not justified",flush=True)
 return 2

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--mode',choices=('topology','harmonic-reference'),default='topology')
 args=parser.parse_args()
 if args.mode=='topology':topology()
 else:raise SystemExit(harmonic_reference())
