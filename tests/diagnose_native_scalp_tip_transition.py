"""Targeted existing guide-path diagnostic for observed moving scalp tips.
No new geometry solver or full-density child reconstruction.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_tip_transition.py -- FORMAL_PACK
"""
from pathlib import Path
from dataclasses import replace
import inspect,hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import prepare_scalp_binding,_random,POINTS_PER_STRAND
from lib.native_position_refresh_research import make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object
import native_dense_curve_io as pr
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Pass authorized official local pack")
pack=Path(args[0]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);character._ASSET=a
s=load_scene(ROOT/"presets"/"athletic_walk.json");assert s["animation"]["clip"]=="walk_cycle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=.5,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",
 facial_groom_detail="native_strands",beard="full")
for reg,(length,color) in {"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}.items():
 s["character"]["facial_"+reg]=dict(length_m=length,color=color,density=1.,present=True)
s=validate_scene_dict(s)
expected_body=("f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0",
 "cd9b6d7c8046e93b470060b9f56cdd325f6a0d4c510563cfea7dee4947a45210",
 "52f89a9bcd3a0cd8612397ba69fe8c9d89e43da59f6394931225eaa390f9c022",
 "2058ea42e640a58e4a8c93a085daddda9fe28aa65ef8857e312d4ab099c0b3eb")
full=prepare_scalp_binding(a,.5);target_ids=np.array([7538,39213],np.int32)
rows=np.asarray([int(np.flatnonzero(full.strand_ids==k)[0]) for k in target_ids])
b=replace(full,strand_ids=full.strand_ids[rows],root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
guides_idx=b.faces[b.root_faces];selected=np.unique(guides_idx)
print("LOCKED_TIPS",json.dumps(dict(ids=target_ids.tolist(),original_pool_rows=rows.tolist(),source_faces=b.root_faces.tolist(),guide_ids=b.cap[guides_idx].tolist(),full_pool_count=len(full.strand_ids),child_count=len(b.strand_ids))),flush=True)
def bits(a,b):return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def digest(x):return hashlib.sha256(np.ascontiguousarray(x,dtype="<f4").tobytes()).hexdigest()
trace={};corrections={}
def observe(j,pos,hit,wrap,prevent,clearance,adjust,field):
 for gi in selected:
  p=pos[gi]
  cand=field._candidates(tuple(np.floor(p/hc.CELL).astype(np.int64)))
  delta=p-field.positions[cand];d2=np.einsum("ki,ki->k",delta,delta);order=np.argsort(d2,kind="stable")
  first=cand[order[0]];second=cand[order[1]]
  chosen_distance=float(np.sqrt(d2[order[0]]));margin=(np.sqrt(d2[order[1]])-chosen_distance)*1e6
  exact_normal=bool(np.array_equal(hit.normal[gi],field.normals[first])) if hit.near[gi] else True
  actual_near=bool(hit.near[gi])
  verified=bool(exact_normal and actual_near==(chosen_distance<=hc.SEARCH) and (not actual_near or abs(chosen_distance-hit.distance[gi])<=1e-9))
  trace[(int(gi),j)]=dict(guide=int(b.cap[gi]),step=j,near=actual_near,scalp=bool(hit.scalp[gi]),wrap=bool(wrap[gi]),prevent=bool(prevent[gi]),
    nearest=int(field.ids[first]),second=int(field.ids[second]),
    nearest_margin_um=float(margin),nearest_scalp=bool(field.scalp[first]),second_scalp=bool(field.scalp[second]),
    hit_gap_um=float(hit.signed[gi]*1e6) if actual_near else None,clearance_um=float(clearance[gi]*1e6),adjust=float(adjust[gi]),nearest_verified=verified)
def observe_correction(j,iteration,bad):
 for gi in selected:
  if bad[gi]:corrections[(int(gi),j)]=corrections.get((int(gi),j),0)+1
# Read the pinned unchanged source and add observation-only callbacks.
source=inspect.getsource(hc._rest_guides)
line="prevent=hit.near & (hit.signed<np.maximum(clearance,.0025)) & (inward<0.)"
line2="bad=trial_hit.near&(trial_hit.signed<clearance)"
assert source.count(line)==source.count(line2)==1
source=source.replace(line,line+"\n        _observe(j,pos,hit,wrap,prevent,clearance,adjust,field)")
source=source.replace(line2,line2+"\n            _observe_correction(j,_,bad)")
ns=dict(hc.__dict__);ns["_observe"]=observe;ns["_observe_correction"]=observe_correction
exec(compile(source,"<observational source-only rest guide>","exec"),ns);observed=ns["_rest_guides"]
def preprojection(res):
 guides=res.guide_paths;steps=guides.shape[1]-1;tri=b.faces[b.root_faces];bary=b.barycentric;gt=guides[tri]
 curve=np.einsum("ni,nipd->npd",bary,gt,optimize=True)
 spread=np.maximum.reduce([np.linalg.norm(gt[:,i]-gt[:,j],axis=2) for i,j in ((0,1),(1,2),(0,2))])
 divergent=np.max(spread-spread[:,:1],axis=1)>.006
 if np.any(divergent):
  dg=gt[divergent,np.argmax(bary[divergent],axis=1)];offset=curve[divergent,:1]-dg[:,:1]
  fade=np.linspace(1.,.45,steps+1,dtype=np.float32);curve[divergent]=dg+offset*fade[None,:,None]
 u=np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32)
 v=(.84+.16*_random(b.strand_ids,0x9E3779B9)).astype(np.float32)[:,None]*u[None,:]*steps
 i=np.minimum(np.floor(v).astype(np.int32),steps-1);w=v-i;row=np.arange(len(b.strand_ids))[:,None]
 points=curve[row,i]*(1.-w[:,:,None])+curve[row,i+1]*w[:,:,None];points[:,0]=curve[:,0]
 return points.astype(np.float32),divergent
previous=None;velocities=[];obj=None;group=None;frames=[]
try:
 for f in range(4):
  t=f/24.;e=character.evaluate_character(s,t);assert digest(e["body"])==expected_body[f]
  rest=e["rest"];body=e["body"];wind=e["wind_force"]
  # Full cap guides but only two child strands, matching source conditions.
  result=hc.build_scalp_rest_comb(a,rest,body,style=e["hair_style"],length_m=.035,binding=b,wind=wind)
  trace.clear();corrections.clear();field=hc.HeadSurface(a,body,b.cap)
  raw,lengths=observed(a,b,rest,body,e["hair_style"],.035,wind,field)
  assert result.guide_repaired_points==0 and bits(raw,result.guide_paths) and np.array_equal(lengths,result.guide_lengths_m)
  for key,x in trace.items():x["trial_corrections"]=corrections.get(key,0)
  assert all(v["nearest_verified"] for v in trace.values())
  pre,div=preprojection(result);post=result.bundle.positions
  correction=np.linalg.norm(post.astype(float)-pre.astype(float),axis=2)
  if obj is None:obj,group=make_native_refresh_object("Two targeted real scalp tips",result.bundle,e["colors"]["hair"])
  else:update_native_refresh_object(obj,group,result.bundle,e["colors"]["hair"])
  p,r=pr.read_evaluated(obj,len(b.strand_ids));assert bits(p[:,::12],post) and bits(r[:,::12],result.bundle.radii)
  tri=body[b.cap[b.faces[b.root_faces]]].astype(float);canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
  assert np.linalg.norm(p[:,0].astype(float)-canonical,axis=1).max()<=5e-7
  axis=tri[:,1]-tri[:,0];norm=np.cross(axis,tri[:,2]-tri[:,0]);axis/=np.linalg.norm(axis,axis=1,keepdims=True);norm/=np.linalg.norm(norm,axis=1,keepdims=True)
  tan=np.cross(norm,axis);basis=np.stack((axis,tan,norm),axis=1);root=p[:,0].astype(float)
  local=np.einsum("nij,npj->npi",basis,p.astype(float)-root[:,None,:])
  guide_local=np.einsum("nij,nkpj->nkpi",basis,result.guide_paths[guides_idx].astype(float)-root[:,None,None,:])
  arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=2).sum(1)
  row=dict(frame=f,t=t,wind=np.asarray(wind,float).tolist(),raw_observation_bit_equal=True,
   projected_points=result.child_projected_points,child_projection_by_id_mm=(correction*1e3).tolist(),divergent=div.astype(int).tolist(),
   native_arc_mm=(arc*1e3).tolist())
  if previous is not None:
   dv=local-previous["local"];gd=guide_local-previous["guide_local"]
   velocities.append(dv[:,-1].copy())
   row["local_endpoint_delta_mm"]=(dv[:,-1]*1e3).tolist()
   row["local_max_mm"]=(np.linalg.norm(dv,axis=2).max(1)*1e3).tolist()
   row["arc_ratio"]=(arc/previous["arc"]).tolist()
   details=[]
   for ii in range(len(b.strand_ids)):
    for jj,gi in enumerate(guides_idx[ii]):
     de=np.linalg.norm(gd[ii,jj],axis=1)
     jumps=np.flatnonzero(de>1.e-5)
     flips=[]
     for j in range(1,raw.shape[1]):
      asp=trace[(int(gi),j)];bef=previous["trace"][(int(gi),j)]
      changed=[k for k in ("nearest","wrap","prevent","trial_corrections","near","scalp") if asp[k]!=bef[k]]
      if changed:flips.append(dict(step=j,changed=changed,old={k:bef[k] for k in ("nearest","second","nearest_margin_um","near","scalp","wrap","prevent","trial_corrections","hit_gap_um")},
                                    new={k:asp[k] for k in ("nearest","second","nearest_margin_um","near","scalp","wrap","prevent","trial_corrections","hit_gap_um")},
                                    local_guide_step_mm=float(de[j]*1e3)))
     details.append(dict(id=int(b.strand_ids[ii]),guide=int(b.cap[gi]),first_over_10um=int(jumps[0]) if len(jumps) else None,
                          max_guide_local_mm=float(de.max()*1e3),branch_changes=flips))
   row["guide_changes"]=details
  previous=dict(local=local,guide_local=guide_local,arc=arc,trace={k:dict(v) for k,v in trace.items()})
  frames.append(row);print("TARGET_TIP_FRAME",json.dumps(row),flush=True)
 # Matched scalar from the full 60k run (ID7538 dominates trace at t1/t2).
 assert abs(frames[1]["local_max_mm"][0]-.7189998895156912)<1e-8
 assert abs(frames[2]["local_max_mm"][0]-.7190101275867934)<1e-8
 assert abs(frames[3]["local_max_mm"][1]-.5351641908364896)<1e-8
 d1=velocities[0][0];d2=velocities[1][0]
 cosine=float(np.dot(d1,d2)/(np.linalg.norm(d1)*np.linalg.norm(d2)))
 print("TARGET_TIP_REVERSAL",json.dumps(dict(id=7538,first_second_endpoint_direction_cosine=cosine,
      net_two_step_mm=float(np.linalg.norm(d1+d2)*1e3),full_run_scalar_match=True,child_controls_only=2,no_root_change=True)),flush=True)
finally:
 if obj is not None:drop_native_refresh_object(obj,group)
