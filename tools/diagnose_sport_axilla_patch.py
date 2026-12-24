"""Read-only source topology map for a future axillary material patch.

This diagnoses a region; it does not alter the garment or create a pattern.
"""
import sys,json,time,copy,hashlib,contextlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'blender'),str(root/'tests'),str(root/'tools')]
import skin_crossing_diagnostic as fit
import sleeve_pattern_diagnostic as edge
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
for side in ('left','right'):
 dist=edge._distances(N,edges,pat['loops'][side+'_cuff'],np.inf);mask=(dist[T]<.016).any(1)
 pairs=fit.strict_crossing_pairs(P,T,mask,np.ones(len(T),bool))
 faces=set(x for pair in pairs for x in pair);paths=[];path_vertices=set()
 for a,b in pairs:
  d,path=geodesic_path(T[a],T[b]);paths.append(d);path_vertices.update(path)
 joined=faces|{f for v in path_vertices for f in vert_faces[v]};expanded=joined|{f for v in np.unique(T[list(joined)]) for f in vert_faces[int(v)]}
 row={'side':side,'pairs':len(pairs),'source_geodesic_between_facing_faces_mm':(np.quantile(paths,[0,.25,.5,.75,1])*1000).tolist(),
      'culprit_patch':patch_metrics(faces,side),'joined_patch':patch_metrics(joined,side),'one_ring':patch_metrics(expanded,side)}
 print('PATCH_TOPOLOGY',json.dumps(row,allow_nan=False),flush=True)
