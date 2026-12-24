"""Local-only, true-material developable-panel diagnostic; never writes arrays or images.

Run from the exact bd97 source root with the independently generated cache as argv[1].
The folded cone is a geometric probe, not a posed production garment.
No material, collision, renderer, workflow, or runtime state is changed on disk.
"""
import sys,json,numpy as np,hashlib,time
from pathlib import Path
sys.path[:0]=['blender','tests']
from lib import collide,character,plant
from test_cloth_collision import _scene
if len(sys.argv) != 2:
 raise SystemExit('usage: diagnose_toga_developable_panel.py LOCAL_CACHE.npz (cache stays local)')
with np.load(sys.argv[1],allow_pickle=False) as c:
 m=json.loads(str(c['meta_json'])); assert m['head']=='bd97aae1537e3a8d0f2148bd6bfaa051378fae8f' and m['force_reference']=='aa1218325eb1c05238a179a6815c26964f8a5255'
 assert m['official_weights_sha256']=='262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'
 assert m['reference_wind_blob']=='18510165b71a48e1cd64ebedc37af91da3ad93ce'
 source_blobs={'blender/lib/character.py':'35ef6fa71758f012360b2e99cb320f9c0192d237','blender/lib/collide.py':'a1c9151a96b971aeec696e9f2db0e5c4d2a3dc0c','blender/lib/motion.py':'486238afd07a3807cb420040c82500217c7a44b7','blender/lib/wind.py':'a0dd1bb58aba1d1cca036325036728ef10b9565d','presets/studio_turntable.json':'8f8ef3c0483d0df728f47b41c922a9dba106edbb','tests/test_cloth_collision.py':'d5bb402c07198680c2b88a7916978883f4f24cf2'}
 assert m['local_git_blobs']==source_blobs
 for name,sha in source_blobs.items():
  source=Path(name).read_bytes()
  assert hashlib.sha1(('blob %d'%len(source)).encode()+bytes(1)+source).hexdigest()==sha
 assert set(m['arrays'])=={'inner','inner_indices','outer','outer_indices','skin_normals','skin_points','spine','wind_force'}
 D={k:c[k] for k in m['arrays']}
 for k,v in D.items():
  assert list(v.shape)==m['arrays'][k]['shape']
  assert str(v.dtype)==m['arrays'][k]['dtype']
  assert hashlib.sha256(v.tobytes()).hexdigest()==m['arrays'][k]['sha256']
scene=_scene('roman_toga','kneel',{'strength':.8,'direction_deg':40,'gust':.35,'turbulence':.25})
seen={}
def observe(body,normals,skin,layers,joints,names):
 mask=np.asarray(skin,dtype=bool)
 np.testing.assert_array_equal(body[mask],D['skin_points'])
 np.testing.assert_array_equal(normals[mask],D['skin_normals'])
 np.testing.assert_array_equal(collide.spine_polyline(joints,names),D['spine'])
 l=next(x for x in layers if x['name']=='toga')
 seen['rest']=l['positions'].copy();seen['pre']=l['posed'].copy()
 np.testing.assert_array_equal(l['indices'],D['outer_indices'])
 # Diagnostic cutoff only: no solver call, no gate credit or rendering.
 return layers
character.resolve_garment_collisions=observe
character.wind_vector=lambda *args:D['wind_force'].copy()
character._WIND_STATE={};plant._STATE={}
t=time.perf_counter();r=character.evaluate_character(scene,.36)
assert np.array_equal(r['wind_force'],D['wind_force'])
print("exact cached body/normals/spine/topology reproduced pre-solver",round(time.perf_counter()-t,3),flush=True)

asset=r["asset"];names=asset["manifest"]["jointNames"];skin=np.asarray(asset["masks"]["skin"],bool)
body=D["skin_points"].astype(float);normals=D["skin_normals"].astype(float);normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
j=lambda name:r["joints"][names.index(name)].astype(float)
left_arm=j("left_arm");hips=j("hips");upper=(j("left_arm")+j("right_arm"))*.5;lower=(j("left_knee")+j("right_knee"))*.5
d=lower-upper;d/=np.linalg.norm(d);assert d[1]<0
e1=np.array([1.,0.,0.]);e1-=np.dot(e1,d)*d;e1/=np.linalg.norm(e1)
e2=np.cross(d,e1);assert e2[2]>0
def polar(pts):
 delta=pts-upper;ax=delta@d;a=delta@e1;b=delta@e2
 return ax,np.hypot(a,b),np.arctan2(b,a)
sw=(np.isin(asset["skin_index"],[names.index(n) for n in ["left_shoulder","left_arm"]])*asset["skin_weight"]).sum(axis=1)[skin]
near=(sw>=.5)&(np.linalg.norm(body-left_arm,axis=1)<.14)&(body[:,0]>left_arm[0]-.04)&(normals[:,1]>=.25)
near&=body[:,1]>=body[near,1].max()-.04
anchors=body+collide.BODY_CLEARANCE*normals
vl,rl,tl=polar(anchors)
idx=int(np.argmax(np.where(near,rl,-np.inf)));pin=anchors[idx];v0=vl[idx];r0=rl[idx];theta0=tl[idx]
rows,cols=24,32;sweep=1.12*np.pi;step=sweep/cols;start=theta0-2*step
def along(angle):return (angle-start)%(2*np.pi)
def top_v(offset):return v0+.30*(left_arm[1]-hips[1])*np.abs(offset/step-2)/(cols-2)
core_names={"hips","spine_1","spine_2","spine_3","left_shoulder","right_shoulder","left_arm","right_arm","left_leg","left_knee","left_foot","left_toe_base","right_leg","right_knee","right_foot","right_toe_base"}
core=(np.isin(asset["skin_index"],[names.index(n) for n in core_names])*asset["skin_weight"]).sum(axis=1)[skin]>=.5
inner=collide._inner_samples(D["inner"],D["inner_indices"]).astype(float)
pts=np.concatenate([body[core],inner]);margin=np.r_[np.full(core.sum(),collide.BODY_CLEARANCE),np.full(len(inner),collide.LAYER_CLEARANCE)]
vv,rho,theta=polar(pts);ang=along(theta);drop=vv-v0
eligible=(ang<=sweep)&(vv>=top_v(ang))&(drop>=.02)
a=(rho[eligible]+margin[eligible]+.006-r0)/drop[eligible];k=max(.05,float(a.max()))
hem_y=float(D["outer"][-15:,1].min())
theta=np.linspace(start,start+sweep,cols+1);direction=np.cos(theta)[:,None]*e1+np.sin(theta)[:,None]*e2
denom=d[1]+k*direction[:,1]
hem_v=(hem_y-upper[1]-(r0-k*v0)*direction[:,1])/denom
print(json.dumps({"axis_tilt_from_down_deg":float(np.degrees(np.arccos(-d[1]))),"anchor_y":float(pin[1]),"anchor_r":float(r0),"anchor_normal_y":float(normals[idx,1]),"anchor_dist_arm_mm":float(np.linalg.norm(body[idx]-left_arm)*1000),"anchor_dist_inner_mm":float(np.linalg.norm(inner-pin,axis=1).min()*1000),"k":k,"k_p95":float(np.quantile(a,.95)),"k_support_count":int(eligible.sum()),"rhem_min":float((r0+k*(hem_v-v0)).min()),"rhem_max":float((r0+k*(hem_v-v0)).max()),"hem_v_min_max":[float(hem_v.min()),float(hem_v.max())]}),flush=True)

# Diagnose why a global cone flares too much. This cannot be fixed by relaxing contact.
full_ids=np.flatnonzero(eligible);crit=int(full_ids[int(np.argmax(a))])
low=eligible&(drop>=.25)
print("slope localization",json.dumps({"critical_source":"body" if crit<int(core.sum()) else "inner","critical_axial_drop_mm":float(drop[crit]*1000),"critical_radial_excess_mm":float((rho[crit]+margin[crit]+.006-r0)*1000),"critical_angle_from_anchor_deg":float(np.degrees(ang[crit]-2*step)),"slope_required_below_250mm":float(((rho[low]+margin[low]+.006-r0)/drop[low]).max())}),flush=True)
# Alternative whole-height ruled cross-section check: actual supported shoulder
# sample must reach that global projected envelope. Reject if it cannot do so;
# this is a conditional envelope bound, not a claim about all folded cloth.
shoulder=(sw>=.5)&(np.linalg.norm(body-left_arm,axis=1)<.16)&(body[:,0]>left_arm[0]-.05)&(normals[:,1]>=.25)
cids=np.flatnonzero(shoulder)
coords=np.column_stack([(pts-upper)@e1,(pts-upper)@e2])
ap=np.column_stack([(anchors[cids]-upper)@e1,(anchors[cids]-upper)@e2])
dd=ap/np.linalg.norm(ap,axis=1,keepdims=True)
gaps=[]
for i,vec in zip(cids,dd,strict=True):
 req=np.max(coords@vec+margin+.006)
 act=(anchors[i]-upper)@(vec[0]*e1+vec[1]*e2)
 gaps.append(req-act)
gaps=np.asarray(gaps)
print("ruled global-envelope support gap",json.dumps({"candidate_count":len(cids),"best_gap_mm":float(gaps.min()*1000),"gap_le_0_8mm":int((gaps<=.0008).sum())}),flush=True)
# True developable material metric. Cone v increases down the actual joint axis.
# The pattern is one planar annular-sector patch, unrolled with sin(alpha) theta.
# Its shape is fixed once; a later frame must not refit k, anchor or pattern.
alpha=np.arctan(k);sa=np.sin(alpha);ca=np.cos(alpha);v_apex=v0-r0/k
top=top_v(np.linspace(0,sweep,cols+1))
assert np.all(hem_v>top)
v=top[None,:]+np.linspace(0,1,rows+1)[:,None]*(hem_v-top)[None,:]
radius=k*(v-v_apex)
P=upper+v[:,:,None]*d+radius[:,:,None]*direction[None,:,:]
length=(v-v_apex)/ca
phi=np.linspace(0,sweep*sa,cols+1)
M=np.stack([length*np.cos(phi)[None,:],length*np.sin(phi)[None,:],np.zeros_like(length)],axis=-1)
# One predetermined left trailing fold on the straight generator through the
# real shoulder support. Rotate only the short return edge, not any metric.
# Rigid hinge rotation leaves all shared-generator vertices and adjacent edge lengths invariant.
before=P.copy()
axis_fold=P[-1,2]-P[0,2];axis_fold/=np.linalg.norm(axis_fold)
pivot=P[0,2].copy()
# Fold outward: sign is fixed by the radial dot of the initial tangent at side 0.
vec=P[:,:2]-pivot
deriv=np.cross(axis_fold,vec);outward=direction[0]
sign=1. if np.mean(deriv@outward)>=0. else -1.
ang_fold=sign*np.deg2rad(30.)
P[:,:2]=pivot+np.cos(ang_fold)*vec+np.sin(ang_fold)*np.cross(axis_fold,vec)+(1-np.cos(ang_fold))*(vec@axis_fold)[...,None]*axis_fold
assert np.array_equal(P[:,2:],before[:,2:])
anchor_error=np.linalg.norm(P[0,2]-pin)
assert anchor_error<1e-9
# Material edges use independent fixed flat rest, not the posed target.
F=[]
for i in range(rows):
 for c in range(cols):
  a=i*(cols+1)+c;b=a+1;d0=a+cols+1;e=d0+1
  F.extend([(a,d0,b),(b,d0,e)])
F=np.asarray(F,dtype=np.int32);E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
p0=M.reshape(-1,3);pu=before.reshape(-1,3);p=P.reshape(-1,3)
el=lambda q:np.linalg.norm(q[E[:,0]]-q[E[:,1]],axis=1)
rest_el=el(p0);ratio=el(p)/rest_el;fold_db=np.abs(el(p)-el(pu)).max()
assert rest_el.min()>0
q=p0[F];area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).sum()/2
print("true material",json.dumps({"vertices":len(p),"triangles":len(F),"edges":len(E),"rest_area_m2":float(area),"rest_hem_arc_m":float(np.linalg.norm(np.diff(M[-1],axis=0),axis=1).sum()),"rest_top_arc_m":float(np.linalg.norm(np.diff(M[0],axis=0),axis=1).sum()),"rest_col_lengths_min_max":np.round(np.quantile(np.linalg.norm(np.diff(M,axis=0),axis=2).sum(axis=0),[0,1]),6).tolist(),"rest_min_edge_mm":float(rest_el.min()*1000),"ratio_min_max_p95":[float(ratio.min()),float(ratio.max()),float(np.quantile(ratio,.95))],"edges_over1_08":int((ratio>1.08).sum()),"edges_under.92":int((ratio<.92).sum()),"anchor_error_mm":float(anchor_error*1000),"fold_edge_error_mm":float(fold_db*1000),"hem_min_y":float(P[-1,:,1].min()),"hem_max_y":float(P[-1,:,1].max()),"fold_deg":float(np.degrees(ang_fold)),"rest_planar":float(np.ptp(M[:,:,2]))}),flush=True)
# Original full pair contact checks. Candidate topology differs, but inner
# samples are exactly the same ordered vertices+centres; no dropped samples.
surface=collide.SurfaceHash(D["skin_points"],D["skin_normals"])
samples=collide._inner_samples(D["inner"],D["inner_indices"])
old_f=D["outer_indices"].reshape(-1,3)
old_i,old_s,_=collide._covering_contacts(samples,D["outer"],D["outer_indices"],D["spine"],surface=surface)
p32=p.astype(np.float32)
ratio32=el(p32.astype(np.float64))/rest_el
print("actual contact dtype edge ratios",json.dumps({"min":float(ratio32.min()),"max":float(ratio32.max()),"under_0_92":int((ratio32<.92).sum()),"over_1_08":int((ratio32>1.08).sum())}),flush=True)
new_i,new_s,_=collide._covering_contacts(samples,p32,F.reshape(-1),D["spine"],surface=surface)
old_keep=old_i>=0
print("true pair",json.dumps({"old_cover_n":int(old_keep.sum()),"old_pokes":int((old_keep&(old_s>.0005)).sum()),"new_cover_n":int((new_i>=0).sum()),"new_pokes":int(((new_i>=0)&(new_s>.0005)).sum()),"retained_old_cover":float((old_keep&(new_i>=0)).sum()/old_keep.sum()),"body_vertex":collide.penetration_stats(p32,surface,.001),"body_edge_mid":collide.penetration_stats((p32[E[:,0]]+p32[E[:,1]])/2,surface,0),"body_center":collide.penetration_stats(p32[F].mean(1),surface,0)}),flush=True)
# Old raster silhouette coverage uses original topology for each side, rather
# than forcing old indices into the new mesh. Fixed camera, no image export.
def silhouette(v,faces,yaw):
 w,h=176,200;rad=np.deg2rad(yaw);c,s=np.cos(rad),np.sin(rad);view=np.array([[c,0,-s],[0,1,0],[s,0,c]])
 q=np.asarray(v,dtype=float)@view.T;scale=(h-16)/2.
 q[:,0]=w/2+q[:,0]*scale;q[:,1]=h-8-q[:,1]*scale
 mask=np.zeros((h,w),bool)
 for a,b,c in q[faces]:
  lx,rx=max(0,int(np.floor(min(a[0],b[0],c[0])))),min(w-1,int(np.ceil(max(a[0],b[0],c[0]))))
  ty,by=max(0,int(np.floor(min(a[1],b[1],c[1])))),min(h-1,int(np.ceil(max(a[1],b[1],c[1]))))
  if lx>rx or ty>by:continue
  d0=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(d0)<1e-9:continue
  yy,xx=np.ogrid[ty:by+1,lx:rx+1]
  u=((b[1]-c[1])*(xx+.5-c[0])+(c[0]-b[0])*(yy+.5-c[1]))/d0
  vv=((c[1]-a[1])*(xx+.5-c[0])+(a[0]-c[0])*(yy+.5-c[1]))/d0
  mask[ty:by+1,lx:rx+1]|=(u>=-1e-6)&(vv>=-1e-6)&((1-u-vv)>=-1e-6)
 return mask
for yaw in [0,90,-35]:
 old=silhouette(D["outer"],old_f,yaw);new=silhouette(p,F,yaw)
 print("mask",yaw,"old",int(old.sum()),"new",int(new.sum()),"retained",float((old&new).sum()/old.sum()),"new_over_old",float(new.sum()/old.sum()),flush=True)
