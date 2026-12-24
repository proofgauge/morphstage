"""Experimental posed-eye shell constraints; does not edit assets or render."""
import argparse
import hashlib
import pathlib
import sys
import time
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("tools", "blender", "tests")]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--weights", type=pathlib.Path, required=True)
parser.add_argument("--decoder", type=pathlib.Path, required=True)
parser.add_argument("--asset-dir", type=pathlib.Path, required=True)
parser.add_argument("--candidate", type=int, default=138, help="Symmetric official semantic sample index, 96..191")
parser.add_argument("--scale", type=float, default=1.0, help="Explicit diagnostic amplitude; rejects a coefficient outside ±3")
parser.add_argument("--actor", choices=("athletic", "neutral", "tall", "highmuscle", "heavy", "aged", "face65"), default="athletic")
parser.add_argument("--phase", type=float, nargs="+", default=[0., .25, .5, .75, 1.])
parser.add_argument("--matched-eye-bind", action="store_true", help="Legacy fixture eye-only official bind audit; not production")
parser.add_argument("--gaze-yaw", type=float, default=None, help="Fixed diagnostic eye yaw in degrees; recompute actor/pose")
parser.add_argument("--gaze-flex", type=float, default=None, help="Fixed diagnostic eye flex in degrees; recompute actor/pose")
parser.add_argument("--dense-rays", action="store_true", help="Use unaccelerated diagnostic reference")
parser.add_argument("--verify-rays", action="store_true", help="Compare indexed rays with dense reference (adds CPU cost)")
args = parser.parse_args()
if any(v is not None and (not np.isfinite(v) or abs(v) > 8) for v in (args.gaze_yaw, args.gaze_flex)):
    raise SystemExit("Fixed diagnostic eye angles must be finite and within ±8 degrees")
if not 96 <= args.candidate < 192 or not np.isfinite(args.scale) or args.scale <= 0.0:
    raise SystemExit("Use a symmetric semantic prior and positive finite amplitude")
if not all(np.isfinite(w) and 0.0 <= w <= 1.0 for w in args.phase):
    raise SystemExit("Blink phase must be in [0,1]")
if hashlib.sha256(args.decoder.read_bytes()).hexdigest() != "c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a":
    raise SystemExit("Use the verified local semantic decoder bundled with official GNM 69a73d4")
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.motion import evaluate_animation, solve_pose
from lib.scene import load_scene
from lib.lbs import linear_blend_skin
from test_face_relief import projected_aperture
from gnm.shape import semantic_sampler
P = ROOT
m = _load_gnm(args.weights)
a = load_gnm_asset(args.asset_dir)
p, B = a["positions"], m.expression_basis
assert list(m.expression_names[:3])==['left_eye_region_000','left_eye_region_001','left_eye_region_002']
assert list(m.expression_names[100:103])==['right_eye_region_000','right_eye_region_001','right_eye_region_002']
s=np.asarray(m.vertex_group_mask('eye_sockets'),bool); f=a['parts']['skin'].reshape(-1,3); fs=f[s[f].all(1)]
edges=np.sort(np.concatenate([fs[:,[0,1]],fs[:,[1,2]],fs[:,[2,0]]]),axis=1);u,co=np.unique(edges,axis=0,return_counts=True);b=u[co==1]
adj={}
for i,j in b:adj.setdefault(int(i),[]).append(int(j));adj.setdefault(int(j),[]).append(int(i))
def ring_paths(side):
 ids=np.array([i for i in adj if p[i,0]*side>0]); x=p[ids,0]*side
 start,end=int(ids[x.argmin()]),int(ids[x.argmax()]); paths=[]
 for next in adj[start]:
  path=[start,next]
  while path[-1]!=end:
   neigh=adj[path[-1]]; path.append(neigh[0] if neigh[1]==path[-2] else neigh[1])
  paths.append(np.array(path))
 paths=sorted(paths,key=lambda q:p[q,1].mean())
 return paths[1],paths[0]
def interp_path(ids,side):
 xx=p[ids,0]*side; order=np.argsort(xx); ids=ids[order]; xx=xx[order]
 targets=xx[0]+(xx[-1]-xx[0])*np.linspace(.15,.85,7)
 hi=np.minimum(np.searchsorted(xx,targets),len(ids)-1);lo=hi-1
 w=(targets-xx[lo])/(xx[hi]-xx[lo])
 return ids[lo],ids[hi],w
pairs=[]
for side in (1,-1):
 up,low=ring_paths(side); print('ring',side,len(up),len(low), 'canthi',up[0],up[-1],flush=True)
 pairs.append((interp_path(up,side),interp_path(low,side)))
def points(g,interp):
 lo,hi,w=interp
 return g[...,lo,:]*(1-w[:,None])+g[...,hi,:]*w[:,None]
scene=load_scene(P/'presets/athletic_walk.json');ch=scene['character']
states = {"athletic": {}, "neutral": {}, "tall": {"height": 1., "limb_length": 1.},
          "highmuscle": {"muscle": 1.}, "heavy": {"weight": .8, "belly": .65},
          "aged": {"age": .7}, "face65": {"face_depth": .65, "brow_depth": .65, "nose_projection": .65}}
ch["morphs"] = {} if args.actor == "neutral" else {**ch["morphs"], **states[args.actor]}
# Optional diagnostic-only ocular joint reconstruction. The official identity
# endpoint coefficients and the existing geometric slouch endpoint use the
# same signed/one-sided morph weights as this legacy fixture's skin mesh.
from export_gnm import morph_identity
from lib.gnm_io import BIPOLAR
old_bind=a["joint_bind"].copy()
if args.matched_eye_bind:
 if a.get("joint_morphs"):
  raise SystemExit("This eye-only audit is for a legacy fixed-bind pack; do not double apply joint morphs")
 j0=m.joint_positions_bind_pose(np.zeros(m.identity_dim,np.float32))
 if list(map(str,m.joint_names))!=a["manifest"]["jointNames"] or not np.array_equal(j0,old_bind):
  raise SystemExit("Official neutral joint identity does not match this fixture pack")
 matched=np.asarray(j0,np.float32).copy()
 for k in a["morphs"]:
  x=float(ch["morphs"].get(k,.5 if k in BIPOLAR else 0.));w=(x-.5)*2 if k in BIPOLAR else x
  if w:
   identity,_=morph_identity(m,k,1.)
   matched+=(m.joint_positions_bind_pose(identity)-j0)*np.float32(w)
 # Identical neutral endpoint transform to the exporter posture_slouch
 # vertex endpoint, then linear endpoint coefficient, not angle*t.
 slouch=j0.copy();sel=slouch[:,1]>1.05;y=slouch[sel,1]-1.05;z=slouch[sel,2];co,si=np.cos(.28),np.sin(.28);slouch[sel,1]=1.05+y*co-z*si;slouch[sel,2]=y*si+z*co;slouch-=j0
 matched+=slouch*np.float32(ch["morphs"].get("posture_slouch",0.))
 eye_ids=[a["manifest"]["jointNames"].index(name) for name in ("left_eye","right_eye")]
 for ix in eye_ids:
  if np.any(a["joint_parent"]==ix):raise RuntimeError("Eye joint is not a leaf")
  influence=np.sum(np.where(a["skin_index"]==ix,a["skin_weight"],0.),axis=1)>0
  if np.any(influence&~(a["masks"]["eye"]|a["masks"]["cornea"])):
   raise RuntimeError("Eye joint affects nonocular geometry")
 a={**a,"joint_bind":old_bind.copy()}
 a["joint_bind"][eye_ids]=matched[eye_ids]

anim={**scene['animation'],'clip':'idle','posture':ch.get('posture'),'gait':ch.get('gait'),'pose':ch.get('pose')}
pose=evaluate_animation(anim,0.)
for name in ("left_eye", "right_eye"):
 if args.gaze_yaw is not None:pose.joint(name).yaw=args.gaze_yaw
 if args.gaze_flex is not None:pose.joint(name).flex=args.gaze_flex
j,r,local,corr=solve_pose(a,pose)
if args.gaze_yaw is not None or args.gaze_flex is not None:
 print("FIXED_GAZE",args.gaze_yaw,args.gaze_flex, [(name,local[a["manifest"]["jointNames"].index(name)].tolist()) for name in ("left_eye","right_eye")],flush=True)
assert corr['blink']==0
rest=apply_morphs(a,ch['morphs'],corr)
def body(g):return linear_blend_skin(g,a['joint_bind'],a['skin_index'],a['skin_weight'],j,r)
base=body(rest)
prior=semantic_sampler.ExpressionSampler.from_custom_file(args.decoder)
N=96
L=prior.sample_expression(semantic_sampler.Expression.WINK_LEFT,N,rng=np.random.default_rng(63019))[:,:100]
R=prior.sample_expression(semantic_sampler.Expression.WINK_RIGHT,N,rng=np.random.default_rng(63019))[:,100:200]
print('sample bounds',L.min(),L.max(),R.min(),R.max(),flush=True)
E=np.concatenate([np.concatenate([L,R],axis=1),np.tile((L+R)*.5,(1,2)),np.tile(np.median(np.concatenate([L,R]),axis=0),2)[None]],axis=0)
valid=np.max(np.abs(E),axis=1)<=3.0
# Rank candidates in original rest space, using actual ring coordinates.
ringids=np.array(sorted(adj)); loc={int(x):i for i,x in enumerate(ringids)}
D=E@B[:200,ringids,:].reshape(200,-1); g=rest[ringids]+D.reshape(len(E),len(ringids),3)
score=np.zeros(len(E)); gaps=[]
for pair in pairs:
 pairlocal=[]
 for lo,hi,w in pair:pairlocal.append((np.array([loc[i] for i in lo]),np.array([loc[i] for i in hi]),w))
 U,V=(points(g,it) for it in pairlocal); U0,V0=(points(rest,it) for it in pair)
 gap=(U-V)[:,:,1]; gap0=(U0-V0)[:,1]
 down=U0[None,:,1]-U[:,:,1]; rise=V[:,:,1]-V0[None,:,1]
 # Prefer nearly closed without overcrossing, upper descent over lower rise.
 score+=np.mean(np.abs(gap),axis=1)+np.mean(np.maximum(rise-.35*gap0,0),axis=1)*.4
 gaps.append((gap,down,rise,gap0))
print('baseline margin gap mm', [np.round(q[3]*1000,3).tolist() for q in gaps],flush=True)
score[~valid]=np.inf
order=np.argsort(score)[:12]
print('rank',[(int(i),round(float(score[i])*1000,3),round(float(np.max(np.abs(E[i]))),3)) for i in order],flush=True)
# full affected edge and face strain.
affected=np.any(B[:200]!=0,axis=(0,2)); assert not np.any(affected & ~a['masks']['head'])
skin=a['masks']['skin']; assert not np.any(affected & ~skin)
ff=f[affected[f].any(axis=1)]; ee=np.unique(np.sort(np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1),axis=0)
def length(g):return np.linalg.norm(g[ee[:,0]]-g[ee[:,1]],axis=1)
def area(g):return np.linalg.norm(np.cross(g[ff[:,1]]-g[ff[:,0]],g[ff[:,2]]-g[ff[:,0]]),axis=1)
l0=length(rest);a0=area(rest); assert l0.min()>0 and a0.min()>0
print('baseline aperture',projected_aperture(a,base,15.,reference=base),flush=True)

# Source exterior cornea radial ray test on true 40-vertex socket boundaries.
cf=a['parts']['cornea'].reshape(-1,3)
def radial_clearance(g,side):
 ring=np.array([i for i in ringids if p[i,0]*side>0],dtype=np.int64)
 fs=cf[(p[cf,0]*side>0).all(axis=1)]
 ids=np.unique(fs);v=g[ids].astype(np.float64);vbar=v.mean(axis=0);q=v-vbar
 ctr=vbar+np.linalg.lstsq(2*q,np.sum(q*q,axis=1)-np.mean(np.sum(q*q,axis=1)),rcond=None)[0]
 v0=g[fs[:,0]].astype(np.float64);e1=g[fs[:,1]]-v0;e2=g[fs[:,2]]-v0
 rays=g[ring].astype(np.float64)-ctr;length=np.linalg.norm(rays,axis=1);direction=rays/length[:,None]
 hx=np.cross(direction[:,None,:],e2[None,:,:]);det=np.einsum('fj,nfj->nf',e1,hx)
 inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
 tv=ctr-v0;u=np.einsum('fj,nfj->nf',tv,hx)*inv;qv=np.cross(tv,e1)
 vv=np.einsum('nj,fj->nf',direction,qv)*inv;tt=(np.sum(e2*qv,axis=1)[None,:])*inv
 ok=(np.abs(det)>1e-12)&(u>=-1e-8)&(vv>=-1e-8)&(u+vv<=1+1e-8)&(tt>0)
 t=np.min(np.where(ok,tt,np.inf),axis=1)
 assert np.all(np.isfinite(t)),(side,np.sum(~np.isfinite(t)))
 return length-t,ctr,ring
def report(g,ref):
 for side in (1,-1):
  v,ctr,ids=radial_clearance(g,side);old,_,_=radial_clearance(ref,side);diff=v-old
  print('side',side,'clearance mm min/max',float(v.min()*1000),float(v.max()*1000),'new deeply inside count',int(np.sum((v<-.0002)&(diff<-.0002))),'delta worse mm',float(diff.min()*1000),'inside',int((v<0).sum()),'max penetration idx',int(ids[np.argmin(v)]),flush=True)

from test_face_relief import _perspective,_depth_region
outside=np.asarray(m.vertex_group_mask('skin_exterior'),bool);orbital=np.asarray(m.vertex_group_mask('left_orbital_region'),bool)|np.asarray(m.vertex_group_mask('right_orbital_region'),bool)
print('eye sockets/ext overlap',int((outside&s).sum()),'orbital surface',int((outside&orbital).sum()),flush=True)
def front_surface_contact(g,ref,side):
 # Fit center to actual shell, inspect real outer skin in the source orbital
 # group and in the neutral shell's XY/Z support. Exclude inner eye socket
 # source IDs; include only actual outer facing vertices +Z to center.
 fs=cf[(p[cf,0]*side>0).all(axis=1)]; ids=np.unique(fs);v=ref[ids].astype(np.float64);bar=v.mean(0);q=v-bar;ctr=bar+np.linalg.lstsq(2*q,np.sum(q*q,axis=1)-np.mean(np.sum(q*q,axis=1)),rcond=None)[0]
 extent=v.max(0)-v.min(0);mid=(v.max(0)+v.min(0))*.5
 # Original source mesh includes deeply recessed eye socket tissue. Use
 # fixed neutral outer skin IDs near the front-facing ocular envelope.
 chosen=np.flatnonzero(outside&orbital&~s&(p[:,0]*side>0)&(abs(ref[:,0]-mid[0])<extent[0]*.6)&(abs(ref[:,1]-mid[1])<extent[1]*.60)&(ref[:,2]>ctr[2]))
 def ray(body0):
  v0=body0[fs[:,0]].astype(np.float64);e1=body0[fs[:,1]]-v0;e2=body0[fs[:,2]]-v0
  rays=body0[chosen].astype(np.float64)-ctr;length=np.linalg.norm(rays,axis=1);direction=rays/length[:,None]
  hx=np.cross(direction[:,None,:],e2[None,:,:]);det=np.einsum('fj,nfj->nf',e1,hx);inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
  tv=ctr-v0;u=np.einsum('fj,nfj->nf',tv,hx)*inv;qv=np.cross(tv,e1);vv=np.einsum('nj,fj->nf',direction,qv)*inv;tt=(np.sum(e2*qv,axis=1)[None,:])*inv
  ok=(np.abs(det)>1e-12)&(u>=-1e-8)&(vv>=-1e-8)&(u+vv<=1+1e-8)&(tt>0)
  t=np.min(np.where(ok,tt,np.inf),axis=1);assert np.isfinite(t).all()
  return length-t
 a0=ray(ref);a1=ray(g);diff=a1-a0
 return dict(points=len(chosen), min_old_mm=float(a0.min()*1000),min_new_mm=float(a1.min()*1000),max_new_overlap_mm=float(diff.min()*1000),old_inside=int((a0<0).sum()),new_inside=int((a1<0).sum()),worsen=int(((a1<-.0002)&(diff<-.0002)).sum()))
def exposed_cornea(g,ref,angle):
 xy,z=_perspective(g,a['masks']['head'],angle,ref);outline=xy[a['masks']['cornea']]
 low=np.floor(outline.min(0)-4).astype(int);hi=np.ceil(outline.max(0)+4).astype(int);w,h=hi-low+1
 skin_z=_depth_region(xy,z,a['parts']['skin'].reshape(-1,3),low,int(w),int(h));counts=[]
 for side in (1,-1):
  fs=cf[(p[cf,0]*side>0).all(axis=1)]
  d=_depth_region(xy,z,fs,low,int(w),int(h));visible=d<skin_z; yy,xx=np.where(visible)
  counts.append(dict(area=int(visible.sum()),fraction=float(visible.sum()/np.isfinite(d).sum()), y_range=[] if len(yy)==0 else [int(yy.min()+low[1]),int(yy.max()+low[1])],x_range=[] if len(xx)==0 else [int(xx.min()+low[0]),int(xx.max()+low[0])]))
 return counts

from lib.cornea_ray import CorneaRayIndex

RAY_INDEX_STATS = {"calls": 0, "rays": 0, "candidate_pairs": 0,
                   "fallback_rays": 0, "max_dense_error": 0.0}
def cornea_center_shell(g,side):
 fs=cf[(p[cf,0]*side>0).all(axis=1)]
 v=g[np.unique(fs)].astype(np.float64);bar=v.mean(0);q=v-bar
 ctr=bar+np.linalg.lstsq(2*q,np.sum(q*q,axis=1)-np.mean(np.sum(q*q,axis=1)),rcond=None)[0]
 index=CorneaRayIndex(ctr,g[fs])
 def shell(direction):
  out=index.radii(direction,dense=args.dense_rays)
  RAY_INDEX_STATS["calls"]+=1
  RAY_INDEX_STATS["rays"]+=len(direction)
  RAY_INDEX_STATS["candidate_pairs"]+=index.last_candidate_pairs
  RAY_INDEX_STATS["fallback_rays"]+=index.last_fallback_rays
  if args.verify_rays:
   dense=index.radii(direction,dense=True)
   error=float(np.max(np.abs(out-dense))) if len(out) else 0.0
   assert error < 1e-9, error
   RAY_INDEX_STATS["max_dense_error"]=max(RAY_INDEX_STATS["max_dense_error"],error)
  assert np.all(np.isfinite(out))
  return out
 return ctr,shell
def sm(x):
 v=np.clip(x,0,1);return v*v*(3-2*v)
def normrows(v):
 r=np.linalg.norm(v,axis=1);return v/np.maximum(r[:,None],1e-12),r
Bs=B[:100]+B[100:200];prior=E[args.candidate,:100].astype(np.float64)*args.scale
if np.max(np.abs(prior)) > 3.0:
    raise SystemExit("Selected source expression would exceed the official typical ±3 coefficient bound")
delta=(prior@Bs.reshape(100,-1)).reshape(-1,3).astype(np.float32)
affected_ids=np.flatnonzero(affected)
def arc_target(ref,delta,w):
 target=ref+delta*w; blend=np.zeros(len(ref),np.float64)
 for side in (1,-1):
  ctr,shell=cornea_center_shell(ref,side)
  # select actual official eye-expression skin vertices close to the front
  # globe envelope; evaluate the exact source mesh radii along their rays.
  ids=affected_ids[p[affected_ids,0]*side>0]
  d0,r0=normrows(ref[ids].astype(np.float64)-ctr);d1,r1=normrows((ref[ids]+delta[ids]).astype(np.float64)-ctr)
  c0=r0-shell(d0);c1=r1-shell(d1)
  weight=sm((.006-np.abs(c0))/.004)*sm((d0[:,2]-.05)/.3)
  # Endpoint allows motion toward surface but no additional penetration
  # of the original source shell (which contains intentional embedding).
  endclear=np.maximum(c1,np.minimum(c0,0.))
  angle=np.arccos(np.clip(np.sum(d0*d1,1),-1,1));sine=np.sin(angle);sep=np.abs(sine)>1e-7
  dt=(1-w)*d0+w*d1
  dt[sep]=(np.sin((1-w)*angle[sep])/sine[sep])[:,None]*d0[sep]+(np.sin(w*angle[sep])/sine[sep])[:,None]*d1[sep]
  dt,_=normrows(dt);radius=shell(dt)+(1-w)*c0+w*endclear
  curved=ctr+dt*radius[:,None]
  target[ids]=target[ids]+weight[:,None]*(curved-target[ids])
  blend[ids]=weight
 return target,blend
def fullmetrics(ref,g):
 rat=length(g)/length(ref);ar=area(g)/area(ref)
 return (float(rat.min()),float(rat.max()),float(ar.min()),float(ar.max()),int((rat<.25).sum()),int((rat>2).sum()),int((ar<.15).sum()),int((ar>3).sum()))

# Diagnostic position-based local constraints in the actual evaluated pose.
# Binding/production shared runtime and geometry collision remain separate.
movable=affected & a['masks']['skin']
base_l=length(base);base_area=area(base)
contacts=[]
for side in (1,-1):
 ctr,shell=cornea_center_shell(base,side)
 fs=cf[(p[cf,0]*side>0).all(axis=1)];v=base[np.unique(fs)];ext=v.max(0)-v.min(0);mid=(v.max(0)+v.min(0))*.5
 ext_ids=np.flatnonzero(outside&orbital&~s&(p[:,0]*side>0)&(abs(base[:,0]-mid[0])<ext[0]*.6)&(abs(base[:,1]-mid[1])<ext[1]*.60)&(base[:,2]>ctr[2]))
 ids=np.unique(np.concatenate([ext_ids,np.array([i for i in ringids if p[i,0]*side>0])]))
 ids=ids[movable[ids]]
 directions,radial_lengths=normrows(base[ids].astype(np.float64)-ctr);old=radial_lengths-shell(directions)
 contacts.append((ctr,shell,ids,np.minimum(old,0.)))
def constrain_contacts(g,continuous=False,dirty=None,return_ids=False):
 moved=0;maxcorr=0.;moved_ids=[]
 for ctr,shell,ids,floor in contacts:
  if dirty is not None:
   select=dirty[ids];ids=ids[select];floor=floor[select]
  if not len(ids):continue
  # The source ocular shell itself is invariant during this diagnostic.
  v=g[ids].astype(np.float64)-ctr;n,r=normrows(v);surf=shell(n);rr=surf+floor
  bad=r<rr
  if np.any(bad):
   deficit=rr[bad]-r[bad];push=deficit+(np.minimum(.000005,.1*deficit) if continuous else .000005);g[ids[bad]]+=n[bad]*push[:,None];moved+=int(bad.sum());maxcorr=max(maxcorr,float(push.max()));moved_ids.append(ids[bad])
 if return_ids:return moved,maxcorr,np.concatenate(moved_ids) if moved_ids else np.empty(0,dtype=int)
 return moved,maxcorr
def project_edges(g,continuous=False,return_ids=False):
 q=g[ee[:,1]]-g[ee[:,0]];r=np.linalg.norm(q,axis=1);ratio=r/base_l
 low=.30 if continuous else .295; high=1.85
 bad=np.flatnonzero((ratio<low)|(ratio>high))
 if not len(bad):return (0,np.empty(0,dtype=int)) if return_ids else 0
 idx=ee[bad];can=movable[idx].astype(np.float64);den=can.sum(1);good=den>0;idx=idx[good];bad=bad[good];can=can[good];den=den[good]
 q=q[bad];r=r[bad];unit=q/np.maximum(r[:,None],1e-12)
 want=np.clip(ratio[bad],low if continuous else .32,high if continuous else 1.83)*base_l[bad];change=(want-r)[:,None]*unit
 d=np.zeros_like(g);n=np.zeros((len(g),1))
 np.add.at(d,idx[:,0],-change*(can[:,0]/den)[:,None]);np.add.at(d,idx[:,1],change*(can[:,1]/den)[:,None])
 np.add.at(n,idx[:,0],can[:,0:1]);np.add.at(n,idx[:,1],can[:,1:2])
 g+=.95*d/np.maximum(n,1)
 return (len(bad),np.flatnonzero(n[:,0]>0)) if return_ids else len(bad)
def project_areas(g,continuous=False,return_ids=False):
 u=g[ff[:,1]]-g[ff[:,0]];v=g[ff[:,2]]-g[ff[:,0]];nn=np.cross(u,v);ar=np.linalg.norm(nn,axis=1);ratio=ar/base_area
 bad=np.flatnonzero((ratio<.19)|(ratio>2.8))
 if not len(bad):return (0,np.empty(0,dtype=int)) if return_ids else 0
 idx=ff[bad];can=movable[idx].astype(np.float64);nunit=nn[bad]/np.maximum(ar[bad,None],1e-12)
 gb=np.cross(v[bad],nunit);gc=np.cross(nunit,u[bad]);ga=-gb-gc;grad=np.stack([ga,gb,gc],axis=1)
 denom=np.sum(np.sum(grad*grad,axis=2)*can,axis=1)
 want=np.clip(ratio[bad],.19 if continuous else .22,2.8 if continuous else 2.75)*base_area[bad]
 multiplier=(want-ar[bad])/np.maximum(denom,1e-18)
 moves=grad*multiplier[:,None,None]*can[:,:,None]
 d=np.zeros_like(g);n=np.zeros((len(g),1))
 for k in (0,1,2):
  np.add.at(d,idx[:,k],moves[:,k]);np.add.at(n,idx[:,k],can[:,k:k+1])
 g+=.85*d/np.maximum(n,1)
 return (len(bad),np.flatnonzero(n[:,0]>0)) if return_ids else len(bad)
if args.matched_eye_bind:
 pose0=evaluate_animation(anim,0.);j0p,r0,loc0,corr0=solve_pose(a,pose0)
 base0=linear_blend_skin(apply_morphs(a,ch["morphs"],corr0),a["joint_bind"],a["skin_index"],a["skin_weight"],j0p,r0)
 oldasset={**a,"joint_bind":old_bind};poseold=evaluate_animation(anim,0.)
 for name in ("left_eye","right_eye"):
  if args.gaze_yaw is not None:poseold.joint(name).yaw=args.gaze_yaw
  if args.gaze_flex is not None:poseold.joint(name).flex=args.gaze_flex
 jo,ro,_,corro=solve_pose(oldasset,poseold)
 oldbody=linear_blend_skin(apply_morphs(a,ch["morphs"],corro),old_bind,a["skin_index"],a["skin_weight"],jo,ro)
 nonocular=~(a["masks"]["eye"]|a["masks"]["cornea"])
 difference=float(np.max(np.abs(base[nonocular]-oldbody[nonocular])))
 print("EYE_ONLY_NONOCULAR_MAX",difference,flush=True)
 if difference!=0.:raise RuntimeError("Eye-only bind moved nonocular body")
 for side,name in ((1,"left_eye"),(-1,"right_eye")):
  cen,_=cornea_center_shell(base,side);c0,_=cornea_center_shell(base0,side);ix=a["manifest"]["jointNames"].index(name)
  print("MATCHED_GAZE_CENTER",name,"default center vs joint mm",np.linalg.norm(c0-j0p[ix])*1000,"gaze center vs joint mm",np.linalg.norm(cen-j[ix])*1000,"actual center movement mm",np.linalg.norm(cen-c0)*1000,"joint movement mm",np.linalg.norm(j[ix]-j0p[ix])*1000,flush=True)

preview_base = base.copy()
preview_deltas = {}
for w in args.phase:
 start_time = time.perf_counter()
 if w == 0.0:
  preview_deltas[float(w)] = np.zeros_like(base)
  print("PBD open state unchanged", flush=True)
  continue
 target,_=arc_target(rest,delta,w);g0=body(target);g=g0.astype(np.float64)
 print('PBD phase',w,'pre',fullmetrics(base,g),flush=True)
 for it in range(24):
  mc,_=constrain_contacts(g);me=project_edges(g);ma=project_areas(g)
  if it%6==0 or it==23: print('iter',it,mc,me,ma,fullmetrics(base,g),flush=True)
  if mc+me+ma==0:break
 mc,maximum=constrain_contacts(g)
 print('FINAL PBD phase',w,'metric',fullmetrics(base,g),'max local corrective mm',np.max(np.linalg.norm(g-g0,axis=1))*1000,'contact final count',mc,'non-eye max',np.max(np.abs(g[~movable]-g0[~movable])),flush=True)
 gg=g.astype(np.float32)
 preview_deltas[float(w)] = gg - preview_base
 print("phase solver seconds", w, time.perf_counter()-start_time, flush=True)
 print('PBD projection',projected_aperture(a,gg,15.,reference=base),'cornea 15',exposed_cornea(gg,base,15.),'cornea front',exposed_cornea(gg,base,0.),'cornea -15',exposed_cornea(gg,base,-15.),'outer',front_surface_contact(gg,base,1),front_surface_contact(gg,base,-1),flush=True)

print("RAY_INDEX_STATS",RAY_INDEX_STATS,flush=True)

