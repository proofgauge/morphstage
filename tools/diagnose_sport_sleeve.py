"""Actual sport sleeve and hem pipeline diagnostic, including rejected axillary relief experiment.

Read-only with the prepared official pack. No runtime edits and no rendering.
"""
import argparse,sys,json,time,copy,hashlib,contextlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'blender'),str(root/'tests'),str(root/'tools')]
import skin_crossing_diagnostic as fit
import sleeve_pattern_diagnostic as edge
import experimental_sport_axilla_fit as axilla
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

def eval_stages(scene):
 capture={};stages=[];orig_solve=character.solve_pose;orig_lbs=character.linear_blend_skin;orig_skin=character.skin_layer;orig_resolve=character.resolve_garment_collisions
 def solve(*a,**k):
  result=orig_solve(*a,**k);capture['raw_joints']=result[0].copy();capture['rots']=result[1].copy();return result
 def lbs(*a,**k):
  result=orig_lbs(*a,**k)
  if len(result)==len(A['positions']) and 'raw_body' not in capture:capture['raw_body']=result.copy()
  return result
 def skin_layer(layer,*a,**k):
  result=orig_skin(layer,*a,**k)
  if layer['name']=='top':capture['skinned']=result.copy()
  return result
 def resolve(body,normals,skin,layers,joints,joint_names):
  capture['precollision_body']=body.copy();capture['precollision_normals']=normals.copy();capture['world_joints']=joints.copy()
  capture['precollision']=next(l['posed'].copy() for l in layers if l['name']=='top')
  return orig_resolve(body,normals,skin,layers,joints,joint_names)
 def wraps(name,original):
  def run(*args,**kwargs):
   before=np.asarray(args[0]);top=len(before)==4121
   p=before.copy() if top else None
   result=original(*args,**kwargs)
   if top:
    stages.append((name+':'+str(1+sum(label.startswith(name+':') for label,*_ in stages)),p,np.asarray(result).copy()))
   return result
  return run
 with contextlib.ExitStack() as ctx:
  for owner,key,func in [(character,'get_asset',lambda:A),(character,'_WIND_STATE',{}),(plant,'_STATE',{}),(character,'solve_pose',solve),(character,'linear_blend_skin',lbs),(character,'skin_layer',skin_layer),(character,'resolve_garment_collisions',resolve)]:
   ctx.enter_context(patch.object(owner,key,func))
  for name in ['project_against_sources','project_outside','enforce_outer_shell']:
   ctx.enter_context(patch.object(collide,name,wraps(name,getattr(collide,name))))
  e=character.evaluate_character(scene,.36)
 return e,capture,stages

def polygon_crossings(poly):
 # Strict non-adjacent segment crossing in the actual arm-axis transverse plane.
 n=len(poly);pairs=0
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 for i in range(n):
  a=poly[i];b=poly[(i+1)%n]
  for j in range(i+2,n):
   if i==0 and j==n-1:continue
   c=poly[j];d=poly[(j+1)%n]
   if cross(b-a,c-a)*cross(b-a,d-a)<-1e-16 and cross(d-c,a-c)*cross(d-c,b-c)<-1e-16:pairs+=1
 return pairs

def ring_metrics(p,loop,shoulder,elbow):
 v=p[loop].astype(np.float64);axis=np.asarray(elbow-shoulder,np.float64);L=np.linalg.norm(axis);axis/=L
 # Orthonormal plane independent of world camera. Transverse principal span.
 ref=np.array([0.,0.,1.]) if abs(axis[2])<.9 else np.array([0.,1.,0.]);u=np.cross(axis,ref);u/=np.linalg.norm(u);w=np.cross(axis,u)
 rel=v-shoulder;ax=rel@axis;xy=np.stack([rel@u,rel@w],1)
 cen=xy.mean(0);centered=xy-cen;_,_,vt=np.linalg.svd(centered,full_matrices=False);principal=centered@vt.T
 perimeter=np.linalg.norm(np.roll(v,-1,axis=0)-v,axis=1).sum()
 return {'perimeter_mm':float(perimeter*1000),'axial_center_mm':float(ax.mean()*1000),'axial_span_mm':float(np.ptp(ax)*1000),'axial_frac':float(ax.mean()/L),
 'principal_width_mm':(np.ptp(principal,axis=0)*1000).round(3).tolist(),'center_off_axis_mm':float(np.linalg.norm(cen)*1000),
 'radial_min_mm':float(np.linalg.norm(xy,axis=1).min()*1000),'radial_max_mm':float(np.linalg.norm(xy,axis=1).max()*1000),
 'projected_crossings':polygon_crossings(xy)}
def metric(p,base,tri,mask,loop,axis_joints,lbl):
 sub=tri[mask];e=np.unique(np.sort(np.concatenate([sub[:,[0,1]],sub[:,[1,2]],sub[:,[2,0]]]),axis=1),axis=0)
 old=np.linalg.norm(base[e[:,1]]-base[e[:,0]],axis=1);new=np.linalg.norm(p[e[:,1]]-p[e[:,0]],axis=1)
 r=new/np.maximum(old,1e-10)
 d={'p05_edge_ratio':float(np.quantile(r,.05)),'p95_edge_ratio':float(np.quantile(r,.95)),'max_abs_edge_mm':float(np.abs(new-old).max()*1000),'max_edge_ratio':float(r.max())}
 if lbl.startswith('left') or lbl.startswith('right'):
  side=lbl.split('_')[0];d.update(ring_metrics(p,loop,axis_joints[names.index(side+'_arm')],axis_joints[names.index(side+'_elbow')]))
 else:
  q=p[loop];hip=axis_joints[names.index('hips')];d.update({'perimeter_mm':float(np.linalg.norm(np.roll(q,-1,axis=0)-q,axis=1).sum()*1000),'hem_mean_y_from_hip_mm':float((q[:,1].mean()-hip[1])*1000),'hem_y_span_mm':float(np.ptp(q[:,1])*1000)})
 return d
def body_pairs(p,t,b,bt):
 pts=np.concatenate([p,b]);tri=np.concatenate([t,bt+len(p)]);m=np.arange(len(tri))<len(t)
 return set((x,y-len(t)) for x,y in fit.strict_crossing_pairs(pts,tri,m,~m))
def evaluate(label,clip):
 scene=copy.deepcopy(template);scene['character']['morphs']=ps[label];scene['animation']['clip']=clip
 e,cap,updates=eval_stages(scene);top=next(l for l in e['layers'] if l['name']=='top');bottom=next(l for l in e['layers'] if l['name']=='bottom')
 T=top['indices'].reshape(-1,3);source=top['sources'];rest=top['positions'].copy();physical=top['posed'].copy();neutral=A['positions'][source]
 assert hashlib.sha256(source.tobytes()+top['indices'].tobytes()).hexdigest()=='ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b'
 pat=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);loops=pat['loops'];_,edges,_=edge._edges_and_loops(T,len(source))
 masks={}
 for name,width in [('left_cuff',.016),('right_cuff',.016),('other',.022)]:
  dist=edge._distances(neutral.astype(np.float64),edges,loops[name],np.inf);masks[name]=(dist[T]<width).any(1)
 allmask=np.ones(len(T),bool);union=np.logical_or.reduce(list(masks.values()))
 stages=[('rest_source_skin',e['rest'][source],e['bind_joints'],e['rest']),
         ('rest_offset_shell',rest,e['bind_joints'],e['rest']),
         ('LBS_shell',cap['skinned'],cap['raw_joints'],cap['raw_body']),
         ('pre_collision',cap['precollision'],cap['world_joints'],cap['precollision_body'])]
 for n,b,p in updates:stages.append((n,p,cap['world_joints'],cap['precollision_body']))
 stages.append(('final',physical,e['joints'],e['body']))
 prior=None;last_pairs=set();saves={}
 print('CASE',label,clip,'mask_counts',{k:int(v.sum()) for k,v in masks.items()},flush=True)
 for n,p,joints,body in stages:
  if prior is not None and np.array_equal(p,prior):
   print('DUPLICATE_STAGE',n,flush=True);saves[n]=(p,last_pairs);continue
  t=time.monotonic();pairs=set(fit.strict_crossing_pairs(p,T,union,allmask))
  after=pairs-last_pairs
  c={name:sum(mask[x] or mask[y] for x,y in pairs) for name,mask in masks.items()}
  new={name:sum(mask[x] or mask[y] for x,y in after) for name,mask in masks.items()}
  moves=np.linalg.norm(p-prior,axis=1) if prior is not None else np.zeros(len(p))
  result={'case':label,'clip':clip,'stage':n,'pairs':len(pairs),'regions':c,'new_pair_from_prev':len(after),'new_regions':new,
    'moved_rows':int((moves>1e-6).sum()),'max_movement_mm':float(moves.max()*1000),
    'metrics':{k:metric(p,rest,T,m,loops[k],joints,k) for k,m in masks.items()},
    'introduced_examples':[[*[int(i) for i in ab],source[T[ab[0]]].tolist(),source[T[ab[1]]].tolist()] for ab in sorted(after)[:4]]}
  # Exact body triangle contacts at physical inputs/final only. Source
  # skin stage is coincident with its own body and intentionally excluded.
  if n in ('rest_offset_shell','LBS_shell','pre_collision','final'):
   tsel=np.flatnonzero(union);body_cross=body_pairs(p,T[tsel],body,skin)
   result['body_crossing_pairs']=len(body_cross)
   result['body_regions']={name:sum(mask[tsel[x]] for x,y in body_cross) for name,mask in masks.items()}
  result['seconds']=time.monotonic()-t
  print('STAGE',json.dumps(result,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else str(v)),flush=True)
  saves[n]=(p,pairs);prior=p;last_pairs=pairs
 try:_assert_outside_body(e);_assert_layers(e);legacy='PASS'
 except AssertionError as exc:legacy='FAIL '+str(exc)
 print('END_CASE',label,clip,legacy,flush=True)

def pair_cause():
 scene=copy.deepcopy(template);scene['character']['morphs']=ps['neutral'];scene['animation']['clip']='walk'
 e,cap,updates=eval_stages(scene);top=next(l for l in e['layers'] if l['name']=='top')
 T=top['indices'].reshape(-1,3);S=top['sources'];P=top['positions'];B=e['rest'][S];J=e['bind_joints'];N=A['normals'][S]
 pattern=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);_,edges,_=edge._edges_and_loops(T,len(S));neutral=A['positions'][S]
 dists={k:edge._distances(neutral.astype(np.float64),edges,pattern['loops'][k],np.inf) for k in ['left_cuff','right_cuff']}
 mask=(np.minimum(dists['left_cuff'],dists['right_cuff'])[T]<.016).any(1);pairs=fit.strict_crossing_pairs(P,T,mask,np.ones(len(T),bool))
 def weight(group):
  return np.sum(np.where(np.isin(A['skin_index'][S],[names.index(n) for n in group]),A['skin_weight'][S],0),axis=1)
 def label_face(i):
  t=T[i];w={side:float(weight([side+'_arm',side+'_elbow'])[t].mean()) for side in ('left','right')};w['core']=float(weight(['hips','spine_1','spine_2','spine_3'])[t].mean());w['sh']=float(weight(['left_shoulder','right_shoulder'])[t].mean())
  k=max(w,key=w.get);return k,w
 from collections import Counter
 roles=Counter();rows=[]
 def closest_witness(p,q):
  c1,_=collide._closest_points(p,*q);c2,_=collide._closest_points(q,*p);d1=np.linalg.norm(p-c1,axis=1);d2=np.linalg.norm(q-c2,axis=1)
  i,j=int(d1.argmin()),int(d2.argmin())
  return (p[i],c1[i],float(d1[i])) if d1[i]<=d2[j] else (c2[j],q[j],float(d2[j]))
 def nrm(a):
  n=np.cross(a[1]-a[0],a[2]-a[0]);return n/max(float(np.linalg.norm(n)),1e-10)
 for a,b in pairs:
  l1,w1=label_face(a);l2,w2=label_face(b);roles['/'.join(sorted([l1,l2]))]+=1
  p,q=B[T[a]],B[T[b]];pa,pb,d=closest_witness(p,q);direc=(pb-pa)/max(d,1e-10);n1,n2=nrm(p),nrm(q)
  rows.append({'faces':[a,b],'source_ids':[S[T[a]].tolist(),S[T[b]].tolist()],'roles':[l1,l2],'weights':[w1,w2],
               'source_gap_upper_mm':d*1000,'facing_cos':[float(n1@direc),float(n2@(-direc))],
               'source_face_offset_mm':[np.linalg.norm(P[T[a]]-p,axis=1).round(6).tolist(),np.linalg.norm(P[T[b]]-q,axis=1).round(6).tolist()]})
 gaps=np.array([x['source_gap_upper_mm'] for x in rows]);facing=np.array([min(x['facing_cos'])>.5 for x in rows])
 print('PAIR_CAUSE',json.dumps({'pairs':len(rows),'roles':dict(roles),'source_gap_upper_quantile_mm':np.quantile(gaps,[0,.25,.5,.75,1]).tolist(),'gap_lt_16':int((gaps<16).sum()),'facing_gt_half':int(facing.sum()),'facing_and_gap_lt_16':int((facing&(gaps<16)).sum()),'examples':sorted(rows,key=lambda x:x['source_gap_upper_mm'])[:5]},allow_nan=False),flush=True)

def rejected_axilla():
 scene=copy.deepcopy(template);scene['character']['morphs']=ps['neutral'];scene['animation']['clip']='walk'
 e,cap,updates=eval_stages(scene);top=next(l for l in e['layers'] if l['name']=='top');T=top['indices'].reshape(-1,3);S=top['sources'];P=top['positions']
 new,report=axilla.fit_sport_axilla(A,e['rest'],top);active=np.linalg.norm(new-P,axis=1)>1e-7;faces=active[T].any(1);allfaces=np.ones(len(T),bool)
 pat=edge.build_edge_pattern(A,top,e['wardrobe']['sleeve_length']);_,edges,_=edge._edges_and_loops(T,len(S));neutral=A['positions'][S].astype(np.float64)
 masks={k:(edge._distances(neutral,edges,pat['loops'][k],np.inf)[T] < (.022 if k=='other' else .016)).any(1) for k in ['left_cuff','right_cuff','other']}
 collar_dist=edge._distances(neutral,edges,pat['loops']['collar'],np.inf);hem_dist=edge._distances(neutral,edges,pat['loops']['other'],np.inf)
 assert np.array_equal(new[collar_dist<.041],P[collar_dist<.041])
 assert np.array_equal(new[hem_dist<.022],P[hem_dist<.022])
 union=faces|masks['left_cuff']|masks['right_cuff']
 prior=set(fit.strict_crossing_pairs(P,T,union,allfaces));after=set(fit.strict_crossing_pairs(new,T,union,allfaces))
 prior_body=body_pairs(P,T[union],e['rest'],skin);new_body=body_pairs(new,T[union],e['rest'],skin)
 def cuff(p):
  return {k:metric(p,P,T,m,pat['loops'][k],e['bind_joints'],k) for k,m in masks.items()}
 n0=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);n1=np.cross(new[T[:,1]]-new[T[:,0]],new[T[:,2]]-new[T[:,0]])
 len0=np.linalg.norm(n0,axis=1);len1=np.linalg.norm(n1,axis=1)
 r={'report':report,'affected_faces':int(faces.sum()),'rest_self_old':len(prior),'rest_self_new':len(after),'rest_self_introduced':len(after-prior),
    'rest_body_old':len(prior_body),'rest_body_new':len(new_body),'rest_body_introduced':len(new_body-prior_body),
    'rest_reversed_faces':int((np.einsum('ij,ij->i',n0,n1)[faces]<0).sum()),'rest_min_area_ratio':float((len1[faces]/np.maximum(len0[faces],1e-10)).min()),
    'baseline_metrics':cuff(P),'candidate_metrics':cuff(new)}
 print('REST_AXILLA',json.dumps(r,allow_nan=False),flush=True)
 if after-prior or new_body-prior_body or r['rest_reversed_faces'] or report['floor_conflicts'] or len(after)>=len(prior):raise SystemExit(2)
 # Actual runtime test uses the unmodified collision pipeline, only rest top.
 old_build=character.build_wardrobe
 def build(asset,positions,wardrobe,**kw):
  layers=old_build(asset,positions,wardrobe,**kw)
  if wardrobe['preset']=='sport_set':
   for layer in layers:
    if layer['name']=='top':
     fitted,diag=axilla.fit_sport_axilla(asset,positions,layer);layer['positions']=fitted
  return layers
 with patch.object(character,'build_wardrobe',build):
  en,capn,stn=eval_stages(scene)
 tn=next(l for l in en['layers'] if l['name']=='top');bo=next(l for l in e['layers'] if l['name']=='bottom');bn=next(l for l in en['layers'] if l['name']=='bottom')
 assert np.array_equal(e['body'],en['body']) and np.array_equal(top['indices'],tn['indices']) and np.array_equal(S,tn['sources'])
 assert np.array_equal(bo['positions'],bn['positions']) and np.array_equal(bo['posed'],bn['posed'])
 assert np.array_equal(tn['positions'],new)
 p0=top['posed'];p1=tn['posed'];u=faces|masks['left_cuff']|masks['right_cuff'];orig=set(fit.strict_crossing_pairs(p0,T,u,allfaces));cand=set(fit.strict_crossing_pairs(p1,T,u,allfaces));b0=body_pairs(p0,T[u],e['body'],skin);b1=body_pairs(p1,T[u],en['body'],skin)
 for k in ('left_cuff','right_cuff'):
  print('CUFF_ACTUAL',k,json.dumps({'old':metric(p0,P,T,masks[k],pat['loops'][k],e['joints'],k),'new':metric(p1,new,T,masks[k],pat['loops'][k],en['joints'],k)},allow_nan=False),flush=True)
 checks={}
 for k,fn in [('body',_assert_outside_body),('layers',_assert_layers)]:
  try:fn(en);checks[k]='PASS'
  except AssertionError as exc:checks[k]='FAIL '+str(exc)
 norm0=_collision_normals(e);norm1=_collision_normals(en)
 checks['front_old']=_front_poke_pixels(p0,T.reshape(-1),e['body'],A['parts']['skin'],e['body'],norm0)
 checks['front_new']=_front_poke_pixels(p1,T.reshape(-1),en['body'],A['parts']['skin'],en['body'],norm1)
 print('FINAL_AXILLA',json.dumps({'old_self':len(orig),'new_self':len(cand),'new_self_pairs':len(cand-orig),'old_body':len(b0),'new_body':len(b1),'new_body_pairs':len(b1-b0),'legacy':checks,'collar_rest_exact':True,'hem_rest_exact':True,'bottom_exact':True},allow_nan=False),flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--mode',choices=('stages','pair-cause','axilla-no-go'),default='stages')
 args=parser.parse_args()
 if args.mode=='pair-cause':pair_cause()
 elif args.mode=='axilla-no-go':rejected_axilla()
 else:
  for label,clip in [('neutral','walk'),('athletic','pray_orans'),('tall_feminine','pray_orans')]:
   evaluate(label,clip)
