"""Rejected sport-edge thickness experiment: offline actual GNM diagnostics only.

No production renderer, physical shell, scene or asset is modified. See
 docs/sport-folded-edge-no-go.md. Requires already prepared official GNM pack.
"""
import argparse
import sys,json,time,copy,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'blender'),str(root/'tests'),str(root/'tools')]
from lib import sport_folded_edge as edge
import skin_crossing_diagnostic as fit
import skin_face_grid_diagnostic as g
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib import character,plant,collide
from lib.lbs import recompute_normals
from test_morph_joint_bind import profiles
from test_cloth_collision import _assert_outside_body,_assert_layers,_collision_normals,_front_poke_pixels
from unittest.mock import patch
A=load_gnm_asset();assert A['joint_morphs'];skin=A['parts']['skin'].reshape(-1,3)
ps=profiles(A);ps['athletic']=load_scene(root/'presets/athletic_walk.json')['character']['morphs'];ps['weight_only_heavy']={**ps['short_heavy'],'belly':0.};ps['belly_only_low_weight']={**ps['short_heavy'],'weight':.15}
template=load_scene(root/'presets/athletic_walk.json');template['character']['outfit']='sport_set';template['character']['wardrobe']={};template['wind']={'strength':0,'gust':0,'turbulence':0,'direction_deg':40};template['weather']={'rain_intensity':0,'wetness':0}

def cross_mesh(p,t,q,u):
 points=np.concatenate([p,q],axis=0);tri=np.concatenate([t,u+len(p)],axis=0);mask=np.arange(len(tri))<len(t)
 return set((x,y-len(t)) for x,y in fit.strict_crossing_pairs(points,tri,mask,~mask))

def geometry(p,Q,pattern):
 U=pattern['indices'];nt=pattern['outer_face_count'];no=pattern['outer_points'];nr=pattern['return_face_count'];V=U[:nt]
 a0=np.cross(p[V[:,1]]-p[V[:,0]],p[V[:,2]]-p[V[:,0]])
 a1=np.cross(Q[V[:,1]]-Q[V[:,0]],Q[V[:,2]]-Q[V[:,0]])
 len0=np.linalg.norm(a0,axis=1);len1=np.linalg.norm(a1,axis=1)
 flip=int((np.einsum('ij,ij->i',a0,a1)<0).sum())
 return {'flips':flip,'new_degenerate':int(((len1<=1e-12)&(len0>1e-12)).sum()),'min_area_ratio':float((len1[len0>1e-12]/len0[len0>1e-12]).min())}

def paired_witnesses(e, old, new, support):
 body=e['body'];geo=recompute_normals(body,A['indices']);fg=g.SkinFaceGrid(body,A['parts']['skin'],geo)
 radius=collide.BODY_CLEARANCE+1e-7
 def aabb_near(points):
  result=np.zeros(len(points),bool);r=radius
  start=np.floor((points-r)/fg.CELL).astype(np.int64);end=np.floor((points+r)/fg.CELL).astype(np.int64)
  for k,(q,a,b) in enumerate(zip(points,start,end)):
   candidates=set()
   for x in range(a[0],b[0]+1):
    for y in range(a[1],b[1]+1):
     for z in range(a[2],b[2]+1):candidates.update(fg.buckets.get((x,y,z),()))
   if candidates:
    i=np.fromiter(candidates,np.int64)
    result[k]=np.any(np.all(fg.lower[i]<=q+r,axis=1)&np.all(fg.upper[i]>=q-r,axis=1))
  return result
 old=np.asarray(old,np.float64);new=np.asarray(new,np.float64)
 delta=np.linalg.norm(new-old,axis=1);assert np.max(delta)<collide.BODY_CLEARANCE
 near=aabb_near(old)|aabb_near(new)
 # No face AABB within an 8 mm cube is a strict conservative distance
 # lower bound. The old-to-new segment is <1.3 mm, so a far pair cannot
 # cross any skin face, regardless of old signed-face ambiguity.
 # For every potentially close point, use exact nearest triangle search.
 def exact(points):
  source=support[near];assert np.all(fg.used[source]);q=points[near]
  distance=np.linalg.norm(body[source].astype(np.float64)-q[:,None],axis=2);k=np.argmin(distance,axis=1)
  bound=distance[np.arange(len(q)),k];seed=source[np.arange(len(q)),k]
  result=np.full((len(points),2),np.nan)
  for j,x,i,r in zip(np.flatnonzero(near),q,seed,bound):
   v=fg.nearest(x,int(i),float(r))
   if v is not None:result[j]=v.distance,np.nan if v.signed is None else v.signed
  return result
 return exact(old),exact(new),near,delta

def measure_threshold(e,p,Q,pattern,active):
 U=pattern['indices'];nt=pattern['outer_face_count'];no=pattern['outer_points'];nr=pattern['return_face_count']
 # All active outer faces and the newly connected opening walls. The return
 # positions are exactly the old refined surface, separately checked for
 # strict intersections, not counted twice in paired distances.
 changed=np.concatenate([U[:nt][active],U[nt+nr:]])
 edge_ids=np.unique(np.sort(np.concatenate([changed[:,[0,1]],changed[:,[1,2]],changed[:,[2,0]]]),axis=1),axis=0)
 vertex_ids=np.unique(changed)
 old=np.concatenate([p,p[pattern['inside_points']]])
 old_pts=np.concatenate([old[vertex_ids],old[edge_ids].mean(1),old[changed].mean(1)])
 new_pts=np.concatenate([Q[vertex_ids],Q[edge_ids].mean(1),Q[changed].mean(1)])
 top=next(l for l in e['layers'] if l['name']=='top')
 source=top['sources'];outer_source=np.stack([source[pattern['start']],source[pattern['end']]],axis=1)
 display_source=np.concatenate([outer_source,outer_source[pattern['inside_points']]])
 v_support=np.repeat(display_source[vertex_ids],3,axis=1)
 e_support=np.concatenate([display_source[edge_ids].reshape(-1,4),display_source[edge_ids[:,0]]],axis=1)
 f_support=display_source[changed].reshape(-1,6)
 support=np.concatenate([v_support,e_support,f_support])
 a,b,near,delta=paired_witnesses(e,old_pts,new_pts,support)
 deficient0=a[:,0]<collide.BODY_CLEARANCE-1e-5;deficient1=b[:,0]<collide.BODY_CLEARANCE-1e-5
 inside0=a[:,1]<-1e-5;inside1=b[:,1]<-1e-5
 report={'samples':len(a),'exact_pairs':int(near.sum()),'certified_far_pairs':int((~near).sum()),
         'max_movement_mm':float(delta.max()*1000),'distance_deficit_old':int(deficient0.sum()),'distance_deficit_new':int(deficient1.sum()),
         'new_deficit':int((deficient1&~deficient0).sum()),'inside_old_exact_subset':int(inside0.sum()),'inside_new_exact_subset':int(inside1.sum()),
         'new_inside':int((inside1&~inside0).sum()),'old_min_mm_exact_subset':float(np.nanmin(a[near,0])*1000) if near.any() and np.isfinite(a[near,0]).any() else None,
         'new_min_mm_exact_subset':float(np.nanmin(b[near,0])*1000) if near.any() and np.isfinite(b[near,0]).any() else None,
         'old_far_min_bound_mm':8.0,'new_far_min_bound_mm':8.0,
         'missing_old':int((near&np.isnan(a[:,0])).sum()),'missing_new':int((near&np.isnan(b[:,0])).sum()),
         'new_missing':int((near&(np.isnan(a[:,0])|np.isnan(b[:,0]))).sum()),
         'ambiguous_old_exact_subset':int((near&np.isnan(a[:,1])).sum()),'ambiguous_new_exact_subset':int((near&np.isnan(b[:,1])).sum())}
 bad=np.flatnonzero(deficient1&~deficient0);report['new_deficit_examples']=[{'sample':int(i),'support_sources':support[i].tolist(),'old_mm':float(a[i,0]*1000) if np.isfinite(a[i,0]) else None,'new_mm':float(b[i,0]*1000),'xyz_mm':(new_pts[i]*1000).round(2).tolist()} for i in bad[:5]]
 return report

def run(label,clip,full=False):
 start=time.monotonic();scene=copy.deepcopy(template);scene['character']['morphs']=ps[label];scene['animation']['clip']=clip
 with patch.object(character,'get_asset',lambda:A),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
  e=character.evaluate_character(scene,.36)
 row={'shape':label,'clip':clip,'t':.36}
 for name,fn in [('body',_assert_outside_body),('layers',_assert_layers)]:
  try:fn(e);row['legacy_'+name]='PASS'
  except AssertionError as exc:row['legacy_'+name]='FAIL '+str(exc)
 top=next(l for l in e['layers'] if l['name']=='top');bottom=next(l for l in e['layers'] if l['name']=='bottom')
 P=top['posed'];T=top['indices'].reshape(-1,3)
 assert hashlib.sha256(top['sources'].tobytes()+top['indices'].tobytes()).hexdigest()=='ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b'
 pattern=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);Q,U,p=edge.folded_edge_surface(P,pattern);nt=pattern['outer_face_count'];nr=pattern['return_face_count'];V=U[:nt]
 def ref(i):return i if i<nt else int(pattern['return_to_outer'][i-nt]) if i<nt+nr else -1
 outside=np.flatnonzero(pattern['depth'][:len(P)]==0)
 assert np.array_equal(Q[outside],P[outside])
 assert np.array_equal(Q[pattern['outer_points']:],p[pattern['inside_points']])
 row['source_stable']=True;row['geometry']=geometry(p,Q,pattern);row['render_topology_sha256']=hashlib.sha256(U.tobytes()).hexdigest()
 print('STAGE_GEOMETRY',json.dumps(row,allow_nan=False),flush=True)
 if row['geometry']['flips'] or row['geometry']['new_degenerate']:return False
 active=(pattern['depth'][V]>0).any(1);aidx=np.flatnonzero(active);extra=np.arange(len(U))>=nt
 # AABB prefilter on the changed patch only: shared full skin/other cloth.
 for target,B,BT in [('body',e['body'],skin),('bottom',bottom['posed'],bottom['indices'].reshape(-1,3))]:
  old_raw=cross_mesh(p,V[aidx],B,BT);old={(int(aidx[x]),y) for x,y in old_raw}
  changed=np.flatnonzero(np.concatenate([active,np.ones(len(U)-nt,bool)]));new_raw=cross_mesh(Q,U[changed],B,BT)
  new={(int(changed[x]),y) for x,y in new_raw}
  intro=[(x,y) for x,y in new if ref(x)<0 or (ref(x),y) not in old]
  row[target+'_pairs']={'old':len(old),'new':len(new),'introduced':len(intro),'wall_crossings':sum(ref(x)<0 for x,y in new),'examples':sorted(intro)[:5]}
  print('STAGE_PAIRS',json.dumps({'shape':label,'clip':clip,'target':target,'result':row[target+'_pairs']},allow_nan=False),flush=True)
  if intro:return False
 # Refined unchanged surface baseline (same triangle topology) vs moved outer.
 all0=np.ones(nt,bool);base_self=set(fit.strict_crossing_pairs(p,V,active,all0));new_self=set(fit.strict_crossing_pairs(Q[:pattern['outer_points']],V,active,all0))
 pairs_extra=set(fit.strict_crossing_pairs(Q,U,extra,np.ones(len(U),bool)))
 base_inside=set(fit.strict_crossing_pairs(p,V,np.isin(np.arange(nt),pattern['return_to_outer']),all0))|base_self
 added=[(a,b) for a,b in pairs_extra if min(ref(a),ref(b))<0 or tuple(sorted((ref(a),ref(b)))) not in base_inside]
 row['self']={'base_outer':len(base_self),'new_outer':len(new_self),'introduced_outer':len(new_self-base_self),'extra_pairs':len(pairs_extra),'introduced_extra':len(added)}
 print('STAGE_SELF',json.dumps({'shape':label,'clip':clip,'result':row['self']},allow_nan=False),flush=True)
 if new_self-base_self or added:return False
 row['clearance']=(measure_full if full else measure_threshold)(e,p,Q,pattern,active)
 norm=_collision_normals(e)
 row['front_old']=_front_poke_pixels(P,T.reshape(-1),e['body'],A['parts']['skin'],e['body'],norm)
 row['front_new']=_front_poke_pixels(Q,U.reshape(-1),e['body'],A['parts']['skin'],e['body'],norm)
 row['seconds']=time.monotonic()-start
 print('RESULT',json.dumps(row,allow_nan=False),flush=True)
 return (row['clearance']['new_deficit']==row['clearance']['new_inside']==row['clearance']['new_missing']==0 and row['front_new']<=row['front_old'] and row['legacy_body']==row['legacy_layers']=='PASS')

def witnesses(e,points):
 body=e['body'];nrm=_collision_normals(e);geo=recompute_normals(body,A['indices']);surf=collide.body_surface(body,nrm,A['masks']['skin'])
 gs=np.flatnonzero(A['masks']['skin']);fg=g.SkinFaceGrid(body,A['parts']['skin'],geo)
 out=[]
 for q in points:
  hit=surf.nearest(q,collide.SEARCH_RADIUS);v=None if hit is None else fg.nearest(q,int(gs[hit[0]]),hit[1])
  out.append((np.nan,np.nan) if v is None else (v.distance,np.nan if v.signed is None else v.signed))
 return np.asarray(out)

def measure_full(e,p,Q,pattern,active):
 U=pattern['indices'];nt=pattern['outer_face_count'];no=pattern['outer_points'];nr=pattern['return_face_count']
 # All active outer faces and the newly connected opening walls. The return
 # positions are exactly the old refined surface, separately checked for
 # strict intersections, not counted twice in paired distances.
 changed=np.concatenate([U[:nt][active],U[nt+nr:]])
 edge_ids=np.unique(np.sort(np.concatenate([changed[:,[0,1]],changed[:,[1,2]],changed[:,[2,0]]]),axis=1),axis=0)
 vertex_ids=np.unique(changed)
 old=np.concatenate([p,p[pattern['inside_points']]])
 old_pts=np.concatenate([old[vertex_ids],old[edge_ids].mean(1),old[changed].mean(1)])
 new_pts=np.concatenate([Q[vertex_ids],Q[edge_ids].mean(1),Q[changed].mean(1)])
 z=witnesses(e,np.concatenate([old_pts,new_pts]));a,b=np.split(z,2)
 deficient0=a[:,0]<collide.BODY_CLEARANCE-1e-5;deficient1=b[:,0]<collide.BODY_CLEARANCE-1e-5
 inside0=a[:,1]<-1e-5;inside1=b[:,1]<-1e-5
 report={'samples':len(a),'distance_deficit_old':int(deficient0.sum()),'distance_deficit_new':int(deficient1.sum()),
         'new_deficit':int((deficient1&~deficient0).sum()),'inside_old':int(inside0.sum()),'inside_new':int(inside1.sum()),
         'new_inside':int((inside1&~inside0).sum()),'old_min_mm':float(np.nanmin(a[:,0])*1000),'new_min_mm':float(np.nanmin(b[:,0])*1000),
         'missing_old':int(np.isnan(a[:,0]).sum()),'missing_new':int(np.isnan(b[:,0]).sum()),
         'new_missing':int((~np.isnan(a[:,0])&np.isnan(b[:,0])).sum()),
         'ambiguous_old':int(np.isnan(a[:,1]).sum()),'ambiguous_new':int(np.isnan(b[:,1]).sum())}
 bad=np.flatnonzero(deficient1&~deficient0);report['new_deficit_examples']=[{'sample':int(i),'old_mm':float(a[i,0]*1000) if np.isfinite(a[i,0]) else None,'new_mm':float(b[i,0]*1000),'xyz_mm':(new_pts[i]*1000).round(2).tolist()} for i in bad[:5]]
 return report


def explain_neutral_failure():
 scene=copy.deepcopy(template);scene['character']['morphs']=ps['neutral'];scene['animation']['clip']='walk'
 with patch.object(character,'get_asset',lambda:A),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
  e=character.evaluate_character(scene,.36)
 top=next(l for l in e['layers'] if l['name']=='top');P=top['posed'];T=top['indices'].reshape(-1,3);sources=top['sources']
 pattern=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);Q,U,p=edge.folded_edge_surface(P,pattern);nt=pattern['outer_face_count'];nr=pattern['return_face_count'];no=pattern['outer_points'];V=U[:nt];active=(pattern['depth'][V]>0).any(1)
 base_self=set(fit.strict_crossing_pairs(p,V,active,np.ones(nt,bool)));new_self=set(fit.strict_crossing_pairs(Q[:no],V,active,np.ones(nt,bool)))
 base_return=set(fit.strict_crossing_pairs(p,V,np.isin(np.arange(nt),pattern['return_to_outer']),np.ones(nt,bool)))|base_self
 extra=set(fit.strict_crossing_pairs(Q,U,np.arange(len(U))>=nt,np.ones(len(U),bool)))
 def ref(i):return i if i<nt else int(pattern['return_to_outer'][i-nt]) if i<nt+nr else -1
 def parent(i):return int(pattern['face_sources'][i])
 orig_active=np.zeros(len(T),bool);orig_active[pattern['face_sources'][:nt][active]]=True
 old_phys=set(fit.strict_crossing_pairs(P,T,orig_active,np.ones(len(T),bool)))
 map_parent=lambda pair:tuple(sorted(map(parent,pair)))
 base_parents={map_parent(x) for x in base_return};new_parents={map_parent(x) for x in new_self}
 new_outer=new_self-base_self
 extra_intro=[(a,b) for a,b in extra if min(ref(a),ref(b))<0 or tuple(sorted((ref(a),ref(b)))) not in base_return]
 _,edges,loops=edge._edges_and_loops(T,len(P));neutral=A['positions'][sources]
 labels=['collar','left_cuff','right_cuff','waist']
 fields=np.stack([edge._distances(neutral,edges,pattern['loops']['other' if l=='waist' else l],np.inf) for l in labels],axis=1)
 def vertex_family(ids):
  return labels[int(np.argmin(fields[ids].mean(axis=0)))]
 def family(i):
  if i<nt+nr:return vertex_family(T[parent(i)])
  wall=i-nt-nr;k=0
  for label,loop in pattern['loops'].items():
   if label=='other':continue
   if wall<k+2*len(loop):return label+'_wall'
   k+=2*len(loop)
  return '?'
 def describe(pairs):
  from collections import Counter
  return dict(Counter('/'.join(sorted([family(a),family(b)])) for a,b in pairs))
 def examples(pairs):
  result=[]
  for a,b in sorted(pairs)[:8]:
   row={'display':[a,b],'region':[family(a),family(b)],'source_faces':[parent(a),parent(b)],'source_scene_mm':[np.round(Q[U[a]].mean(0)*1000,2).tolist(),np.round(Q[U[b]].mean(0)*1000,2).tolist()]}
   row['source_vertices']=[sources[T[parent(i)]].tolist() if parent(i)>=0 else [] for i in (a,b)]
   result.append(row)
  return result
 print('EDGE_FAILURE_DIAG',json.dumps({'old_refined':len(base_self),'old_return_refined':len(base_return),'old_local_physical_pairs':len(old_phys),'old_refined_parent_pairs':len(base_parents),'new_refined_outer_pairs':len(new_self),'new_outer_parents':len(new_parents),'new_outer_parent_pairs_not_old_refined':len(new_parents-base_parents),'new_outer_parent_pairs_not_old_physical':len(new_parents-old_phys),'new_outer_refined_regions':describe(new_outer),'new_extra_regions':describe(extra_intro),'base_regions':describe(base_self),'outer_examples':examples(new_outer),'extra_examples':examples(extra_intro)},allow_nan=False),flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--shape',choices=tuple(ps),action='append')
 parser.add_argument('--clip',default='walk')
 parser.add_argument('--full',action='store_true',help='Slow full closest-face witness at every paired point')
 parser.add_argument('--explain-neutral-failure',action='store_true')
 args=parser.parse_args()
 if args.explain_neutral_failure:
  explain_neutral_failure()
 else:
  selected=args.shape or ['neutral','default','athletic','tall_feminine','weight_only_heavy','belly_only_low_weight']
  for label in selected:
   if not run(label,args.clip,args.full):
    print('STOP_FIRST_FAILURE',label,args.clip,flush=True);raise SystemExit(2)
