"""Opt-in collar-only actual GNM geometry/contact diagnostic.

No render integration, external downloads, scene or asset writes. See
 docs/sport-folded-collar-candidate.md. Requires official joint-aware pack.
"""
import argparse
import sys,json,time,copy,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'blender'),str(root/'tests'),str(root/'tools')]
from lib import sport_folded_collar as edge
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
 assert np.all(fg.used[support])
 old_box=aabb_near(old);new_box=aabb_near(new)
 box=old_box|new_box
 # SkinFaceGrid enumerates every triangle whose AABB can intersect q±r
 # and returns None when its exact closest distance exceeds r+1e-7.
 # With finite geometry and a valid skin seed, a None from this bounded
 # call is a certified distance lower bound, not a missing data result.
 def radius_query(points,mask):
  out=np.full((len(points),2),np.nan)
  for k in np.flatnonzero(mask):
   witness=fg.nearest(points[k],int(support[k,0]),radius)
   if witness is not None:out[k]=witness.distance,np.nan if witness.signed is None else witness.signed
  return out
 a=radius_query(old,old_box);b=radius_query(new,new_box)
 hit=np.isfinite(a[:,0])|np.isfinite(b[:,0])
 # For a pair potentially at the threshold, obtain both exact closest
 # distances with a rigorous actual source vertex upper bound. This also
 # preserves signed-witness classification on the other endpoint.
 def exact(points,values):
  source=support[hit];q=points[hit]
  distance=np.linalg.norm(body[source].astype(np.float64)-q[:,None],axis=2);k=np.argmin(distance,axis=1)
  bound=distance[np.arange(len(q)),k];seed=source[np.arange(len(q)),k]
  for j,x,i,r in zip(np.flatnonzero(hit),q,seed,bound):
   v=fg.nearest(x,int(i),float(r))
   if v is not None:values[j]=v.distance,np.nan if v.signed is None else v.signed
   else:values[j]=np.nan
  return values
 # The old-to-new path is shorter than 8 mm. Pairs with both endpoints
 # certified >8 mm cannot newly enter skin, though absolute sign at those
 # endpoints is unclassified. New pair crossings are audited separately.
 return exact(old,a),exact(new,b),hit,delta,box

def measure_radius(e,p,Q,pattern,active):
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
 a,b,near,delta,box=paired_witnesses(e,old_pts,new_pts,support)
 deficient0=a[:,0]<collide.BODY_CLEARANCE-1e-5;deficient1=b[:,0]<collide.BODY_CLEARANCE-1e-5
 inside0=a[:,1]<-1e-5;inside1=b[:,1]<-1e-5
 report={'samples':len(a),'exact_near_pairs':int(near.sum()),'certified_aabb_far_pairs':int((~box).sum()),'certified_radius_far_pairs':int((box&~near).sum()),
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

def run(label,clip,exact_near=False):
 start=time.monotonic();scene=copy.deepcopy(template);scene['character']['morphs']=ps[label];scene['animation']['clip']=clip
 with patch.object(character,'get_asset',lambda:A),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
  e=character.evaluate_character(scene,.36)
 row={'shape':label,'clip':clip,'t':.36}
 for name,fn in [('body',_assert_outside_body),('layers',_assert_layers)]:
  try:fn(e);row['legacy_'+name]='PASS'
  except AssertionError as exc:row['legacy_'+name]='FAIL '+str(exc)
 top=next(l for l in e['layers'] if l['name']=='top');bottom=next(l for l in e['layers'] if l['name']=='bottom')
 P=top['posed'];T=top['indices'].reshape(-1,3)
 P0=P.copy();T0=T.copy();B0=bottom['posed'].copy();bottom_idx=bottom['indices'].copy()
 assert hashlib.sha256(bottom['sources'].tobytes()+bottom['indices'].tobytes()).hexdigest()=='902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a'
 assert hashlib.sha256(top['sources'].tobytes()+top['indices'].tobytes()).hexdigest()=='ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b'
 pattern=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);Q,U,p=edge.folded_edge_surface(P,pattern);nt=pattern['outer_face_count'];nr=pattern['return_face_count'];V=U[:nt]
 def ref(i):return i if i<nt else int(pattern['return_to_outer'][i-nt]) if i<nt+nr else -1
 outside=np.flatnonzero(pattern['depth'][:len(P)]==0)
 assert np.array_equal(Q[outside],P[outside])
 assert np.array_equal(Q[pattern['outer_points']:],p[pattern['inside_points']])
 unaffected_face=(pattern['scalar'][:len(P)][T]>=1.).all(1)
 face_ids=pattern['face_sources'][:nt];unchanged_display=unaffected_face[face_ids]
 assert np.array_equal(face_ids[unchanged_display],np.flatnonzero(unaffected_face))
 assert np.array_equal(V[unchanged_display],T[unaffected_face])
 for family,loop in pattern['loops'].items():
  if family!='collar':assert np.array_equal(Q[loop],P[loop])
 assert np.array_equal(P,P0) and np.array_equal(T,T0) and np.array_equal(bottom['posed'],B0) and np.array_equal(bottom['indices'],bottom_idx)
 row['untouched_original_faces']=int(unaffected_face.sum());row['untouched_original_rows']=len(outside)
 row['original_faces']=len(T);row['display_faces']=len(U);row['outside_loops']={k:len(v) for k,v in pattern['loops'].items()}
 row['display_boundary_loops']=[len(x) for x in edge._edges_and_loops(U,len(Q))[2]]
 row['unchanged_other_openings']=True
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
 row['clearance']=(measure_exact_near if exact_near else measure_radius)(e,p,Q,pattern,active)
 norm=_collision_normals(e)
 row['front_old']=_front_poke_pixels(P,T.reshape(-1),e['body'],A['parts']['skin'],e['body'],norm)
 row['front_new']=_front_poke_pixels(Q,U.reshape(-1),e['body'],A['parts']['skin'],e['body'],norm)
 row['seconds']=time.monotonic()-start
 print('RESULT',json.dumps(row,allow_nan=False),flush=True)
 return (row['clearance']['new_deficit']==row['clearance']['new_inside']==row['clearance']['new_missing']==0 and row['front_new']<=row['front_old'] and row['legacy_body']==row['legacy_layers']=='PASS')

def paired_witnesses_exact_near(e, old, new, support):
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

def measure_exact_near(e,p,Q,pattern,active):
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
 a,b,near,delta=paired_witnesses_exact_near(e,old_pts,new_pts,support)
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

if __name__=='__main__':
 # Known triangle interior distances: the exact bounded query is not
 # an approximate nearest search or an enlarged/relaxed clearance threshold.
 p0=np.array([[0.,0.,0.],[.05,0.,0.],[0.,.05,0.]]);n0=np.tile([0.,0.,1.],(3,1));tiny=g.SkinFaceGrid(p0,np.array([0,1,2]),n0)
 assert abs(tiny.nearest(np.array([.01,.01,.006]),0,.008+1e-7).distance-.006)<1e-12
 assert tiny.nearest(np.array([.01,.01,.012]),0,.008+1e-7) is None
 assert abs(tiny.nearest(np.array([.01,.01,.008]),0,.008+1e-7).distance-.008)<1e-12
 print("RADIUS_ORACLE_PASS",flush=True)
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--shape',choices=tuple(ps),action='append')
 parser.add_argument('--clip',default='walk')
 parser.add_argument('--exact-near',action='store_true',help='Slower exact global closest face for every AABB-near paired point')
 args=parser.parse_args()
 selected=args.shape or ['neutral','default','athletic','tall_feminine','weight_only_heavy','belly_only_low_weight']
 for label in selected:
  if not run(label,args.clip,args.exact_near):
   print('STOP_FIRST_FAILURE',label,args.clip,flush=True);raise SystemExit(2)
