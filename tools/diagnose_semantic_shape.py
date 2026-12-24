"""Rejected engineering experiment; never imported by the renderer.

Run only with the exact, official joint-morph pack and local official weights.
No slider, scene, asset pack or runtime file is changed. See
 docs/semantic-shape-validity-diagnostic.md for scope and NO-GO evidence.
"""

import argparse, sys, json, time
from pathlib import Path
from collections import defaultdict
import numpy as np
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'blender'),str(root/'tools'),str(root/'tests')]
import export_gnm as ex
from lib.gnm_io import load_gnm_asset,apply_joint_morphs,apply_morphs,morph_weight
from lib.lbs import linear_blend_skin
from lib.motion import solve_pose
from lib.scene import load_scene
from test_morph_joint_bind import profiles,pose_for,CUFF,segment_hits,strict_crossings
A=load_gnm_asset();assert A['manifest']['sourceWeightsSha256']==ex.BODY_V4_SHA256;assert list(A['joint_morphs'])==A['manifest']['morphs']
parser=argparse.ArgumentParser(description='Rejected shape correction: offline diagnostic only, no runtime changes.')
parser.add_argument('--weights',type=Path,required=True,help='Official, locally prepared and hash-verified GNM Body 4.0 weights')
parser.add_argument('--mode',choices=('profiles','fraction','cycle'),default='profiles')
args=parser.parse_args()
model=ex._load_gnm(args.weights)
P=A['positions'];J=A['joint_bind'];si=A['skin_index'];sw=A['skin_weight'];names=A['manifest']['jointNames'];T=A['parts']['skin'].reshape(-1,3)
# Exact existing authored belly endpoint and a regional-only variant, changing
# only the exporter coefficient shared by weight and belly: body_000.
identity,expr=ex.morph_identity(model,'belly',1.)
index=ex._identity_index(model);regional=identity.copy();regional[index['body_000']]=0.
state={n:0. for n in ex.MORPH_NAMES};state.update({n:.5 for n in ex.TORSO_BIPOLAR});state['belly']=1.
joint_map={n:J[i] for i,n in enumerate(names)}
full=ex.apply_proportion_warp(ex._eval(model,identity=identity,expression=expr),state,joint_map)
region=ex.apply_proportion_warp(ex._eval(model,identity=regional,expression=expr),state,joint_map)
overlap=(full-region).astype(np.float32)
assert np.array_equal((full-P).astype(np.float32),A['morphs']['belly'])
joint_full=np.asarray(model.joint_positions_bind_pose(identity),np.float32)
joint_region=np.asarray(model.joint_positions_bind_pose(regional),np.float32)
joint_overlap=(joint_full-joint_region).astype(np.float32)
assert np.array_equal((joint_full-J).astype(np.float32),A['joint_morphs']['belly'])
def weight_of(group):
 return np.sum(np.where(np.isin(si,[names.index(n) for n in group]),sw,0),axis=1).astype(np.float64)
def smooth(x):
 u=np.clip(x,0,1);return u*u*(3-2*u)
torso=weight_of({'hips','spine_1','spine_2','spine_3','left_shoulder','right_shoulder'})
# Preserve abdominal/hip/body-mass geometry. The redundant whole-body belly
# contribution is not a separate upper arm/chest mass control.
upper_limb=weight_of({n for n in names if n.startswith(('left_hand','right_hand')) or n in {'left_shoulder','right_shoulder','left_arm','right_arm','left_elbow','right_elbow'}})
sp2=J[names.index('spine_2'),1];sp3=J[names.index('spine_3'),1]
regional_mask=np.maximum(smooth(upper_limb),smooth((P[:,1]-sp2)/(sp3-sp2))*smooth(torso))*A['masks']['skin']
regional_mask=regional_mask.astype(np.float32)
print('DECOMPOSITION',json.dumps({'belly_identity':[(str(model.identity_names[i]),float(v)) for i,v in enumerate(identity) if v],'regional_identity':[(str(model.identity_names[i]),float(v)) for i,v in enumerate(regional) if v],'joint_overlap_nonzero':int(np.count_nonzero(np.linalg.norm(joint_overlap,axis=1)>1e-8)),'joint_overlap_max_mm':float(np.linalg.norm(joint_overlap,axis=1).max()*1000),'spine2_y':float(sp2),'spine3_y':float(sp3),'regional_mask_nonzero':int((regional_mask>0).sum())}),flush=True)

# Both exact crossing directions, local spatial AABB buckets. An overlap
# shares at least one occupied cell, then exact AABB and strict segment test.
def pair_counts(body,first,second,cuff=None,cell=.04):
 pos=np.asarray(body[T],dtype=np.float64);lo=pos.min(1);hi=pos.max(1)
 bidx=np.flatnonzero(second);buckets=defaultdict(list)
 start=np.floor(lo[bidx]/cell).astype(np.int64);end=np.floor(hi[bidx]/cell).astype(np.int64)
 for i,a,b in zip(bidx,start,end):
  for x in range(a[0],b[0]+1):
   for y in range(a[1],b[1]+1):
    for z in range(a[2],b[2]+1):buckets[x,y,z].append(int(i))
 total=0;count_cuff=0
 for i in np.flatnonzero(first):
  a=np.floor(lo[i]/cell).astype(np.int64);b=np.floor(hi[i]/cell).astype(np.int64);candidate=set()
  for x in range(a[0],b[0]+1):
   for y in range(a[1],b[1]+1):
    for z in range(a[2],b[2]+1):candidate.update(buckets.get((x,y,z),()))
  if not candidate:continue
  cand=np.fromiter(sorted(candidate),dtype=np.int64)
  cand=cand[(lo[cand]<=hi[i]).all(1)&(hi[cand]>=lo[i]).all(1)]
  if not len(cand):continue
  cand=cand[~np.isin(T[cand],T[i]).any(1)]
  if not len(cand):continue
  p=pos[i];q=pos[cand];cross=np.zeros(len(cand),bool)
  for a,b in ((0,1),(1,2),(2,0)):cross|=segment_hits(p[a],p[b],q)
  for n in np.flatnonzero(~cross):
   for a,b in ((0,1),(1,2),(2,0)):
    if segment_hits(q[n,a],q[n,b],p[None])[0]:cross[n]=True;break
  k=int(cross.sum());total+=k
  if cuff is not None and cuff[i]:count_cuff+=k
 return (total,count_cuff)

scopes={}
for side in ('left','right'):
 sgn=1 if side=='left' else -1
 arm=weight_of({side+'_arm',side+'_elbow'});shoulder=weight_of({side+'_shoulder'})
 cuff=np.isin(T,np.array(CUFF[side])).any(1);side_mask=P[T].mean(1)[:,0]*sgn>=0
 armfaces=(arm[T].mean(1)>=.5)&side_mask
 torsofaces=(weight_of({'hips','spine_1','spine_2','spine_3'})[T].mean(1)>=.5)&(arm[T].mean(1)<.15)&side_mask
 shoulderfaces=(weight_of({side+'_arm'})[T].mean(1)<.99)&(shoulder[T].mean(1)>.25)&(weight_of({side+'_arm'})[T].mean(1)>.15)
 scopes[side]=(armfaces,cuff,torsofaces,shoulderfaces)

def contacts(body):
 out={}
 for side,(arm,cuff,torsofaces,shoulderfaces) in scopes.items():
  n,c=pair_counts(body,arm|cuff,torsofaces,cuff)
  sh,_=pair_counts(body,cuff,shoulderfaces)
  out[side]={'arm_torso':n,'cuff_torso':c,'cuff_shoulder':sh}
 return out

def shape_metrics(body,bind):
 dims={}
 for key,y,half,group in [('hip',float(J[names.index('hips'),1]),.055,{'hips','spine_1','left_leg','right_leg'}),
                            ('abdomen',float(J[names.index('spine_1'),1]),.055,{'hips','spine_1','spine_2'}),
                            ('chest',float(J[names.index('spine_3'),1]),.06,{'spine_2','spine_3','left_shoulder','right_shoulder'})]:
  mask=(weight_of(group)>=.5)&(abs(P[:,1]-y)<=half)&A['masks']['skin'];v=body[mask]
  dims[key]=[float((v[:,0].max()-v[:,0].min())*1000),float((v[:,2].max()-v[:,2].min())*1000),int(mask.sum())]
 for side in ('left','right'):
  a=bind[names.index(side+'_arm')];b=bind[names.index(side+'_elbow')];axis=(b-a)/np.linalg.norm(b-a)
  rel=body[np.array(CUFF[side])]-a;rad=rel-(rel@axis)[:,None]*axis
  dims[side+'_cuff_radius_mean_mm']=float(np.mean(np.linalg.norm(rad,axis=1))*1000)
 dims['body_extent_mm']=(np.ptp(body,axis=0)*1000).round(3).tolist()
 return dims

profiles0=profiles(A);short=profiles0['short_heavy'];profiles0['athletic']=load_scene(root/'presets'/'athletic_walk.json')['character']['morphs']
profiles0['weight_only_heavy']={**short,'belly':0.}
profiles0['belly_only_low_weight']={**short,'weight':.15}
order=('neutral','default','athletic','tall_feminine','broad_muscular','short_heavy','weight_only_heavy','belly_only_low_weight')
# Cross-check the accelerated exact oracle against previously used strict witness.
for side,(_,cuff,torsofaces,_) in scopes.items():
 body=apply_morphs(A,short)
 brute=strict_crossings(body,T,cuff,torsofaces);fast,_=pair_counts(body,cuff,torsofaces)
 assert brute==fast==(25 if side=='left' else 30),(side,brute,fast)

def evaluate_shape(label,m,mode,fraction,clips=('rest','walk','pray_orans')):
 strength=float(m['weight'])*float(m['belly'])*float(fraction)
 original_bind=apply_joint_morphs(A,m)
 delta=np.zeros_like(overlap)
 if mode=='global':delta=np.float32(strength)*overlap; bind=original_bind-np.float32(strength)*joint_overlap
 elif mode=='regional':delta=np.float32(strength)*overlap*regional_mask[:,None];bind=original_bind.copy()
 else:bind=original_bind.copy()
 original=apply_morphs(A,m);rest=original-delta
 counts={}
 for clip in clips:
  if clip=='rest':body=rest
  else:
   pose=pose_for(clip,.36);j,r,_,corr=solve_pose(A,pose,bind);body=linear_blend_skin(apply_morphs(A,m,corr)-delta,bind,si,sw,j,r)
  counts[clip]=contacts(body)
 return {'profile':label,'mode':mode,'fraction':fraction,'strength':strength,'contacts':counts,'metrics':shape_metrics(rest,bind),
 'max_delta_mm':float(np.linalg.norm(delta,axis=1).max()*1000),'rms_delta_mm':float(np.sqrt(np.mean(np.sum(delta*delta,axis=1)))*1000),'affected_gt5mm':int((np.linalg.norm(delta,axis=1)>.005).sum()),
 'joint_delta_max_mm':float(np.linalg.norm(bind-original_bind,axis=1).max()*1000)}


if args.mode=='profiles':
 for label in order:
  m=profiles0[label];start=time.monotonic()
  base=evaluate_shape(label,m,'unchanged',0.)
  print('BASELINE_VALIDITY',json.dumps(base,allow_nan=False),flush=True)
  # For invalid shapes only, assess maximum semantically defined duplicate-mass relief.
  invalid=any(v['arm_torso'] or v['cuff_shoulder'] for phase in base['contacts'].values() for v in phase.values())
  if invalid:
   for mode in ('global','regional'):
    row=evaluate_shape(label,m,mode,1.)
    row['seconds_total']=time.monotonic()-start
    print('SEMANTIC_MAX',json.dumps(row,allow_nan=False),flush=True)
  else:print('UNCHANGED_VALID',label,flush=True)
elif args.mode=='fraction':
 m=profiles0['short_heavy'];chosen=None
 for fraction in (.25,.5,.75,.875,1.):
  row=evaluate_shape('short_heavy',m,'regional',fraction)
  valid=all(v['arm_torso']==0 and v['cuff_shoulder']==0 for r in row['contacts'].values() for v in r.values())
  row['zero_tested_pairs']=valid
  print('SEMANTIC_FRACTION',json.dumps(row,allow_nan=False),flush=True)
  if valid:
   chosen=fraction;break
 print('MIN_TESTED_FRACTION',chosen,flush=True)
else:
 m=profiles0['short_heavy'];fraction=.5;strength=np.float32(m['weight']*m['belly']*fraction);delta=strength*overlap*regional_mask[:,None]
 B=apply_joint_morphs(A,m);rest0=apply_morphs(A,m);rest1=rest0-delta
 changed=np.linalg.norm(delta,axis=1)>1e-9
 affected=changed[T].any(1)
 assert np.array_equal(rest0[~changed],rest1[~changed])
 tri=T[affected];edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
 a=rest0[tri];b=rest1[tri]
 n0=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);n1=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
 old_area=np.linalg.norm(n0,axis=1);new_area=np.linalg.norm(n1,axis=1);valid=old_area>1e-10
 old_edge=np.linalg.norm(rest0[edges[:,1]]-rest0[edges[:,0]],axis=1);new_edge=np.linalg.norm(rest1[edges[:,1]]-rest1[edges[:,0]],axis=1);ratio=new_edge/np.maximum(old_edge,1e-10)
 print('REST_SHAPE_GUARD',json.dumps({'changed':int(changed.sum()),'affected_skin_triangles':int(affected.sum()),'max_delta_mm':float(np.linalg.norm(delta,axis=1).max()*1000),'edge_ratio_min':float(ratio.min()),'edge_ratio_max':float(ratio.max()),'edge_ratio_p95':float(np.quantile(ratio,.95)),'face_flips':int((np.einsum('ij,ij->i',n0,n1)[valid]<0).sum()),'min_area_ratio':float((new_area[valid]/old_area[valid]).min()),'base_metrics':shape_metrics(rest0,B),'new_metrics':shape_metrics(rest1,B),'unchanged_rows':int((~changed).sum())},allow_nan=False),flush=True)
 
 def pairs_touching_moved_skin(body,first,cell=.04):
  pos=np.asarray(body[T],np.float64);lo=pos.min(1);hi=pos.max(1);buckets=defaultdict(list)
  start=np.floor(lo/cell).astype(np.int64);end=np.floor(hi/cell).astype(np.int64)
  for j,(a,b) in enumerate(zip(start,end)):
   for x in range(a[0],b[0]+1):
    for y in range(a[1],b[1]+1):
     for z in range(a[2],b[2]+1):buckets[x,y,z].append(j)
  result=set()
  for i in np.flatnonzero(first):
   a,b=start[i],end[i];candidate=set()
   for x in range(a[0],b[0]+1):
    for y in range(a[1],b[1]+1):
     for z in range(a[2],b[2]+1):candidate.update(buckets.get((x,y,z),()))
   if not candidate:continue
   cand=np.fromiter(sorted(candidate),dtype=np.int64)
   cand=cand[(lo[cand]<=hi[i]).all(1)&(hi[cand]>=lo[i]).all(1)&(~first[cand]|(cand>i))]
   if not len(cand):continue
   cand=cand[~np.isin(T[cand],T[i]).any(1)]
   if not len(cand):continue
   p,q=pos[i],pos[cand];cross=np.zeros(len(cand),bool)
   for a,b in ((0,1),(1,2),(2,0)):cross|=segment_hits(p[a],p[b],q)
   for k in np.flatnonzero(~cross):
    for a,b in ((0,1),(1,2),(2,0)):
     if segment_hits(q[k,a],q[k,b],p[None])[0]:cross[k]=True;break
   for q in cand[cross]:result.add(tuple(sorted((int(i),int(q)))))
  return result
 def pose_bodies(clip,t):
  pose=pose_for(clip,t);j,r,local,corr=solve_pose(A,pose,B);old=apply_morphs(A,m,corr)
  return linear_blend_skin(old,B,si,sw,j,r),linear_blend_skin(old-delta,B,si,sw,j,r)
 # All changed skin faces vs every skin face. Unchanged-vs-unchanged intersections
 # cannot be introduced by the corrective. Check strict nonadjacent pair set,
 # not just a reduction in count near the original cuff.
 for label,t in [('rest',None),('walk',.36)]:
  old,new=(rest0,rest1) if t is None else pose_bodies(label,t)
  prior=pairs_touching_moved_skin(old,affected);after=pairs_touching_moved_skin(new,affected)
  added=after-prior;removed=prior-after
  def describe(pair):
   return [T[i].tolist() for i in pair]
  print('ALL_TOUCHED_PAIRS',json.dumps({'phase':label,'old':len(prior),'new':len(after),'added':len(added),'removed':len(removed),'added_examples':[describe(p) for p in sorted(added)[:5]]},allow_nan=False),flush=True)
 # Additional fixed time samples, without altering gait angles or trajectory.
 for clip,period in [('walk',1.08),('run',.70),('idle',0.),('reach',0.),('pray_orans',0.)]:
  times=[period*i/10 for i in range(11)] if period else [.36]
  rows=[]
  for t in times:
   old,new=pose_bodies(clip,t);before=contacts(old);after=contacts(new)
   rows.append({'t':round(t,4),'before':before,'after':after})
  print('CYCLE_VALIDITY',json.dumps({'clip':clip,'frames':rows},allow_nan=False),flush=True)
