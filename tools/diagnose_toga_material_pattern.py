"""Local-only, pose-envelope and fixed-pattern diagnostic; never writes arrays or images.

Run from the exact bd97 source root with the independently generated cache as argv[1].
The support envelopes are geometric probes, not posed production garments.
No material, collision, renderer, workflow, or runtime state is changed on disk.
"""
import sys,json,numpy as np,hashlib,time
from pathlib import Path
sys.path[:0]=['blender','tests']
from lib import collide,character,plant
from test_cloth_collision import _scene
if len(sys.argv) != 2:
 raise SystemExit('usage: diagnose_toga_material_pattern.py LOCAL_CACHE.npz (cache stays local)')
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

orig=seen.copy()
def envelope(ev,pre,inner):
 asset=ev["asset"];names=asset["manifest"]["jointNames"]
 group={"hips","spine_1","spine_2","spine_3","left_shoulder","right_shoulder","left_leg","left_knee","left_foot","left_toe_base","right_leg","right_knee","right_foot","right_toe_base"}
 core=(np.isin(asset["skin_index"],[names.index(n) for n in group])*asset["skin_weight"]).sum(axis=1)>=.5
 body=ev["body"][np.asarray(asset["masks"]["skin"],bool)&core].astype(float)
 Q=pre.reshape(17,15,3).astype(float);ys=np.median(Q[:,:,1],axis=1)
 # One open front half-wrap, sampled around the honest convex support envelope.
 # A second 6mm margin is a fixed mesh-chord approximation allowance, not a tolerance change.
 angles=np.linspace(0,np.pi,65);ns=np.column_stack([np.cos(angles),np.sin(angles)])
 target=[];central_z=[];arcs=[]
 # First audit the original 33-line support span against the true material row widths.
 material=orig['rest'].reshape(17,15,3).astype(float)
 widths=np.linalg.norm(np.diff(material,axis=1),axis=2).sum(axis=1)
 audit=[]
 for i,y in enumerate(ys):
  local=np.max(np.abs(np.diff(ys)[max(0,i-1):min(i+1,16)]))
  half=max(.03,.65*local)
  bb=body[np.abs(body[:,1]-y)<=half][:,[0,2]]
  ii=inner[np.abs(inner[:,1]-y)<=half][:,[0,2]]
  h=np.maximum(np.max(bb@ns.T,axis=0)+collide.BODY_CLEARANCE if len(bb) else -np.inf,np.max(ii@ns.T,axis=0)+collide.LAYER_CLEARANCE if len(ii) else -np.inf)+.006
  if np.isfinite(h).all():
   # 65 equally spaced lines subsample exactly the 33-line reference grid. Remove the
   # extra target-only chord allowance; these lengths use solely existing clearances.
   n33=ns[::2];h33=h[::2]-.006
   t33=np.linalg.solve(np.stack([n33[:-1],n33[1:]],axis=1),np.stack([h33[:-1],h33[1:]],axis=1)[...,None]).reshape(-1,2)
   audit.append((i,float(h33[0]+h33[-1]),float(np.linalg.norm(np.diff(t33,axis=0),axis=1).sum())))
  # Low, unsupported hem retains previous independently observed supporting band, not a collapse onto one foot.
  if not np.isfinite(h).all() or (i>12 and h[0]+h[-1]<.4):
   assert target
   target.append(np.column_stack([target[-1][:,0],np.repeat(y,15),target[-1][:,2]]))
   central_z.append(central_z[-1]);arcs.append(arcs[-1]);continue
  tang=np.linalg.solve(np.stack([ns[:-1],ns[1:]],axis=1),np.stack([h[:-1],h[1:]],axis=1)[...,None]).reshape(-1,2)
  L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(tang,axis=0),axis=1))]
  u=np.linspace(0,L[-1],15);xz=np.column_stack([np.interp(u,L,tang[:,0]),np.interp(u,L,tang[:,1])])
  target.append(np.column_stack([xz[:,0],np.repeat(y,15),xz[:,1]]));arcs.append(float(L[-1]))
  central_z.append(float(np.min(h[1:-1]/ns[1:-1,1])))
 # A fixed centreline x=0, rather than switching discontinuously between maximum-Z vertices.
 central=np.column_stack([np.zeros(17),ys,central_z])
 arm=ev["joints"][names.index("left_arm")].astype(float);arm[1]+=.04
 center_len=float(np.linalg.norm(np.diff(central,axis=0),axis=1).sum()+np.linalg.norm(central[0]-arm))
 print('reference envelope',json.dumps({'rows_supported':len(audit),'front_max':max(a[2] for a in audit),'Xspan_max':max(a[1] for a in audit),'front_over_1_08':int(sum(a[2]>1.08*widths[a[0]] for a in audit)),'Xspan_over_1_08':int(sum(a[1]>1.08*widths[a[0]] for a in audit)),'material_width_min':float(widths.min()),'material_width_max':float(widths.max())}),flush=True)
 return np.asarray(target,dtype=np.float32),np.array(arcs),center_len
kneel,ka,kc=envelope(r,orig["pre"],D["inner"])
scene_idle=_scene("roman_toga","idle",{"strength":0,"direction_deg":40,"gust":0,"turbulence":0})
def observe_idle(body,normals,skin,layers,joints,names):
 for l in layers:
  if l["name"] in ("tunica","toga"): seen[l["name"]]=l
 return layers
character.resolve_garment_collisions=observe_idle;character.wind_vector=lambda *args:np.zeros(3,dtype=np.float32)
character._WIND_STATE={};plant._STATE={}
ra=character.evaluate_character(scene_idle,.36)
np.testing.assert_array_equal(orig["rest"],seen["toga"]["positions"])
idle,ia,ic=envelope(ra,seen["toga"]["posed"],seen["tunica"]["posed"])
# Hard scalar lower-bound issue: whether the padded sheet can span every observed row.
# The fixed flat rest dimensions are computed once over BOTH poses and not re-shaped per frame.
# Use 5% slack beyond observed row arc; actual bunched folds need further retained material.
W=np.maximum(ka,ia)*1.05
L=max(kc,ic,float(np.linalg.norm(np.diff(kneel,axis=0),axis=2).sum(axis=0).max()),float(np.linalg.norm(np.diff(idle,axis=0),axis=2).sum(axis=0).max()))*1.05
# Diagnostic flat pattern has one fixed width schedule and fixed longitudinal spacing.
# This is a paper pattern experiment, not an adopted material rest.
P=np.zeros((17,15,3),dtype=np.float64)
for i in range(17):
 P[i,:,0]=np.linspace(-W[i]/2,W[i]/2,15)
 P[i,:,1]=L*(1-i/16)
f=D["outer_indices"].reshape(-1,3);E=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
rest=P.reshape(-1,3);rl=np.linalg.norm(rest[E[:,0]]-rest[E[:,1]],axis=1)
def strains(p):
 q=p.reshape(-1,3);v=np.linalg.norm(q[E[:,0]]-q[E[:,1]],axis=1)/rl
 return {"min":float(v.min()),"p95":float(np.quantile(v,.95)),"max":float(v.max()),"over1_08":int((v>1.08).sum()),"under.92":int((v<.92).sum())}
print("fixed pattern mm",json.dumps({"W_rows":np.round(W*1000,1).tolist(),"L":float(L*1000),"area_m2":float(np.trapezoid(W,dx=L/16)),"kneel_center_with_support":kc,"idle_center_with_support":ic,"k_col_max":float(np.linalg.norm(np.diff(kneel,axis=0),axis=2).sum(axis=0).max()),"i_col_max":float(np.linalg.norm(np.diff(idle,axis=0),axis=2).sum(axis=0).max()),"k_strain":strains(kneel),"i_strain":strains(idle)}),flush=True)
# In-memory projection mask using exactly the existing diagnostic camera/ray barycentric sample grid.
# No quality asserts discarded: below we report all views explicitly, including small empty projections.
def silhouette(v,yaw):
 w,h=176,200;rad=np.deg2rad(yaw);c,s=np.cos(rad),np.sin(rad);view=np.array([[c,0,-s],[0,1,0],[s,0,c]])
 q=np.asarray(v,dtype=float)@view.T;scale=(h-16)/2.
 q[:,0]=w/2+q[:,0]*scale;q[:,1]=h-8-q[:,1]*scale
 mask=np.zeros((h,w),bool)
 for a,b,c in q[f]:
  lx,rx=max(0,int(np.floor(min(a[0],b[0],c[0])))),min(w-1,int(np.ceil(max(a[0],b[0],c[0]))))
  ty,by=max(0,int(np.floor(min(a[1],b[1],c[1])))),min(h-1,int(np.ceil(max(a[1],b[1],c[1]))))
  if lx>rx or ty>by:continue
  d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(d)<1e-9:continue
  yy,xx=np.ogrid[ty:by+1,lx:rx+1]
  u=((b[1]-c[1])*(xx+.5-c[0])+(c[0]-b[0])*(yy+.5-c[1]))/d
  vv=((c[1]-a[1])*(xx+.5-c[0])+(a[0]-c[0])*(yy+.5-c[1]))/d
  mask[ty:by+1,lx:rx+1]|=(u>=-1e-6)&(vv>=-1e-6)&((1-u-vv)>=-1e-6)
 return mask
for yaw in [0,90,-35]:
 old=silhouette(D["outer"],yaw);new=silhouette(kneel.reshape(-1,3),yaw)
 print("mask",yaw,"old",int(old.sum()),"new",int(new.sum()),"retained",float((old&new).sum()/old.sum()),flush=True)
# Unchanged old sampled contact gate over all original source samples, not local cropped pair.
surface=collide.SurfaceHash(D["skin_points"],D["skin_normals"])
samples=collide._inner_samples(D["inner"],D["inner_indices"])
old_i,old_s,_=collide._covering_contacts(samples,D["outer"],D["outer_indices"],D["spine"],surface=surface)
print("cached old contacts",int((old_i>=0).sum()),"pokes",int(((old_i>=0)&(old_s>.0005)).sum()),flush=True)
p=kneel.reshape(-1,3)
new_i,new_s,_=collide._covering_contacts(samples,p,D["outer_indices"],D["spine"],surface=surface)
both=(old_i>=0)&(new_i>=0)
print("target pair",json.dumps({"covered":int((new_i>=0).sum()),"pokes":int(((new_i>=0)&(new_s>.0005)).sum()),"old_covered_retained":float(both.sum()/(old_i>=0).sum()),"cover_ratio":float((new_i>=0).sum()/(old_i>=0).sum()),"vertex_body":collide.penetration_stats(p,surface,.001),"mid_body":collide.penetration_stats((p[E[:,0]]+p[E[:,1]])/2,surface,0),"center_body":collide.penetration_stats(p[f].mean(1),surface,0),"hem_min_y":float(kneel[-1,:,1].min()),"old_hem_min_y":float(D["outer"][-15:,1].min())}),flush=True)
