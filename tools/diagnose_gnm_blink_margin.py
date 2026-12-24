"""Fixed-pose actual GNM upper-lid margin and sampled closure diagnostic.

This recomputes the official actor/pose and exact contact index, not a
production animation or reusable pose-independent corrective. No asset
or renderer writes. Use local verified official GNM files only.
"""
import pathlib
import runpy
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
peak_only="--peak-only" in sys.argv
sys.argv=[arg for arg in sys.argv if arg!="--peak-only"]
# The underlying script validates all continuation keys; this script
# performs its own dense test, including the new margin correction.
if "--sparse-only" not in sys.argv:sys.argv.append("--sparse-only")
if "--index" not in sys.argv:sys.argv.append("--index")
ns=runpy.run_path(str(ROOT/"tools"/"diagnose_gnm_blink_self_contact.py"),run_name="__main__")

import numpy as np
source=ns["source"];base=ns["base"];g=ns["solved"][-1].copy()
tri=ns["tri"];a=source["a"];p=source["p"];orbital=source["orbital"];outside=source["outside"];labels=ns["labels"];cf=source["cf"];movable=ns["movable"];_perspective=source["_perspective"];_depth_region=source["_depth_region"]
def camera(angle,factor):
 head=base[a["masks"]["head"]];mid=(head.min(0)+head.max(0))/2
 dist=max(.65,float(np.ptp(head[:,1]))*3.8);yaw=np.deg2rad(angle)
 origin=mid+np.array([np.sin(yaw)*dist,.035,np.cos(yaw)*dist]);view=mid-origin;view/=np.linalg.norm(view)
 right=np.cross(view,[0.,1.,0.]);right/=np.linalg.norm(right);up=np.cross(right,view)
 return origin,view,right,up,768*58/24*factor,384*factor

# Cache only invariant geometry; the actual movable-source triangles are
# rerasterized each phase. Min of disjoint depth subsets is exact.
static_views={}
dynamic_face=movable[tri].any(1)
def residuals(g,factor=4,angles=(-15.,0.,15.),full=False):
 out=[]
 invariant=not np.any(g[~movable]!=base[~movable])
 for angle in angles:
  xy,z=_perspective(g,a["masks"]["head"],angle,base);xy=xy*factor
  outline=xy[a["masks"]["cornea"]];low=np.floor(outline.min(0)-4).astype(int);high=np.ceil(outline.max(0)+4).astype(int)
  w,h=high-low+1;key=(factor,angle)
  use_cache=invariant and not full
  if use_cache:
   if key not in static_views:
    static=_depth_region(xy,z,tri[~dynamic_face],low,int(w),int(h))
    cd={side:_depth_region(xy,z,cf[(p[cf,0]*side>0).all(1)],low,int(w),int(h)) for side in (1,-1)}
    static_views[key]=(low.copy(),high.copy(),static,cd)
   ll,hh,static,cd=static_views[key]
   if np.any(ll!=low) or np.any(hh!=high):raise RuntimeError("Unexpected ocular projection extent change")
   skinz=np.minimum(static,_depth_region(xy,z,tri[dynamic_face],low,int(w),int(h)))
  else:skinz=_depth_region(xy,z,tri,low,int(w),int(h))
  for side in (1,-1):
   faces=cf[(p[cf,0]*side>0).all(1)]
   d=cd[side] if use_cache else _depth_region(xy,z,faces,low,int(w),int(h))
   yy,xx=np.where(d<skinz)
   for y,x in zip(yy,xx):
    pt=np.array([x+low[0]+.5,y+low[1]+.5]);depth=float(d[y,x])
    out.append((angle,side,pt,depth,xy,z,factor))
 return out
def all_residuals(g):
 return [item for factor in (1,2,4) for item in residuals(g,factor)]
def count_all(items):
 return np.array([sum(x[6]==factor and x[0]==angle and x[1]==side for x in items) for factor in (1,2,4) for angle in (-15.,0.,15.) for side in (1,-1)],int)
def nearest_skin_edge(g,item,label):
 angle,side,point,depth,xy,z,factor=item
 ids=np.flatnonzero((labels==label)&(p[tri,0].mean(1)*side>0)&outside[tri].all(1)&orbital[tri].any(1)&movable[tri].any(1))
 q=xy[tri[ids]];zr=z[tri[ids]]
 start=q;end=np.roll(q,-1,axis=1);ed=end-start
 u=np.clip(np.sum((point-start)*ed,axis=2)/np.maximum(np.sum(ed*ed,axis=2),1e-20),0,1)
 proj=start+ed*u[:,:,None];depth_edge=1/((1-u)/zr+u/np.roll(zr,-1,axis=1))
 dd=np.linalg.norm(proj-point,axis=2);dd[depth_edge>=depth]=np.inf
 rs,cs=np.unravel_index(dd.argmin(),dd.shape);face=int(ids[rs])
 eids=tri[face,[cs,(cs+1)%3]]
 origin,view,right,up,focal,center=camera(angle,factor)
 d2=point-proj[rs,cs];world=(right*d2[0]-up*d2[1])*(depth_edge[rs,cs]/focal)
 return dict(face=face,eids=eids.tolist(),distance_px=float(dd[rs,cs]),delta_mm=(world*1000).tolist(),edge_depth_delta_mm=float((depth-depth_edge[rs,cs])*1000),source_center_mm=(p[eids].mean(0)*1000).tolist(),label=int(label),world=world.tolist())

import heapq
initial=g.copy()
contact_ids=np.unique(np.concatenate([c[2] for c in source["contacts"]]))
contact_mask=np.zeros(len(g),bool);contact_mask[contact_ids]=True
upper_mask=np.zeros(len(g),bool)
for side in (1,-1):
 ids=np.flatnonzero(movable&outside&orbital&(p[:,0]*side>0))
 up,low=source["ring_paths"](side)
 du=ns["path_distance"](p[ids],up);dl=ns["path_distance"](p[ids],low)
 upper_mask[ids]=du<=dl+.0001
support=upper_mask&contact_mask
adj={}
for i,j in source["ee"]:
 i,j=int(i),int(j)
 if support[i] and support[j]:
  d=float(np.linalg.norm(base[i]-base[j]));adj.setdefault(i,[]).append((j,d));adj.setdefault(j,[]).append((i,d))
def distances(seeds,radius):
 pri={int(x):0. for x in seeds if support[x]};queue=[(0.,x) for x in pri];heapq.heapify(queue)
 while queue:
  d,i=heapq.heappop(queue)
  if d!=pri[i]:continue
  for j,w in adj.get(i,[]):
   v=d+w
   if v<radius and v<pri.get(j,np.inf):
    pri[j]=v;heapq.heappush(queue,(v,j))
 return pri
def patch_from_residuals(current,items,radius=.0025):
 seeds={};skipped=0
 for item in items:
  chosen=nearest_skin_edge(current,item,0)
  eids=tuple(sorted(chosen["eids"]));d=np.array(chosen["world"])
  if not np.all(support[list(eids)]) or not np.isfinite(chosen["distance_px"]) or d[1]>0 or np.linalg.norm(d)>.00025:
   skipped+=1;continue
  ln=np.linalg.norm(d)
  if ln>1e-12:
   # Extend beyond that sampled ray by 20 micrometres, not an
   # arbitrary global eyelid translation. Still evaluated at all views.
   d=d/ln*(ln+.00002)
  else:d=np.array([0.,-.00002,0.])
  if eids not in seeds or np.linalg.norm(d)>np.linalg.norm(seeds[eids]):seeds[eids]=d
 vector=np.zeros_like(current);magnitude=np.zeros(len(current))
 for eids,d in seeds.items():
  for i,dist in distances(eids,radius).items():
   t=dist/radius;w=(1-t)**2*(1+2*t)
   vector[i]+=w*d;magnitude[i]=max(magnitude[i],w*np.linalg.norm(d))
 norm=np.linalg.norm(vector,axis=1);sel=norm>0;vector[sel]*=(magnitude[sel]/norm[sel])[:,None]
 # Arc tangency on the actual cornea; keep sphere radius, no cornea motion.
 for ctr,shell,ids,floor in source["contacts"]:
  chosen=ids[sel[ids]]
  v=current[chosen]-ctr;n=v/np.linalg.norm(v,axis=1)[:,None]
  tangent=vector[chosen]-np.sum(vector[chosen]*n,axis=1)[:,None]*n
  old=np.linalg.norm(vector[chosen],axis=1);new=np.linalg.norm(tangent,axis=1)
  vector[chosen]=tangent*np.divide(old,new,out=np.zeros_like(old),where=new>1e-12)[:,None]
 return vector,skipped,seeds
def group_counts(items):
 return np.array([sum(x[0]==angle and x[1]==side for x in items) for angle in (-15.,0.,15.) for side in (1,-1)],int)
def normal_flips(cur,ref):
 f=tri[movable[tri].any(1)]
 na=np.cross(cur[f[:,1]]-cur[f[:,0]],cur[f[:,2]]-cur[f[:,0]])
 nb=np.cross(ref[f[:,1]]-ref[f[:,0]],ref[f[:,2]]-ref[f[:,0]])
 dot=np.sum(na*nb,axis=1)/(np.linalg.norm(na,axis=1)*np.linalg.norm(nb,axis=1))
 return int((dot<0).sum()),float(dot.min())
print('CLOSURE_PATCH_SUPPORT',ns["args"].actor,int(support.sum()),flush=True)
for iteration in range(5):
 items=all_residuals(g);cnt=count_all(items)
 print('CLOSURE_ITER',ns["args"].actor,iteration,'counts',cnt.tolist(),'max correction mm',np.max(np.linalg.norm(g-initial,axis=1))*1000,flush=True)
 if not items:break
 if len(items)>128:
  print('CLOSURE_SCOPE_HOLD',len(items),'residual samples exceed local micro-margin scope; recompute underlying gaze/pose',flush=True)
  break
 patch,skip,seeds=patch_from_residuals(g,items)
 print('CLOSURE_SEEDS',iteration,'skip',skip,'seed edges',len(seeds),'max requested mm',np.max(np.linalg.norm(patch,axis=1))*1000,'affected',int(np.any(patch!=0,axis=1).sum()),flush=True)
 accepted=False
 for gain in (1.,.5,1.5):
  candidate=g+gain*patch
  final,passes,pairs,metrics,ct=ns["solve_with_prior"](candidate,g)
  # Separate exact sensitive check, actual float32 geometry and local normal change.
  rr=ns["check_render_coordinates"](final.astype(np.float32));flips,mindot=normal_flips(final,g)
  if pairs or any(metrics[4:]) or ct[1] or ct[0]>1e-7 or np.any(final[~movable]!=base[~movable]) or rr["strict_pairs"] or rr["sensitivity_pairs"] or any(rr["shape"][4:]) or rr["contact"][1] or rr["contact"][0]>1e-7 or rr["outside_eye_max_m"]!=0 or flips:
   print('CLOSURE_REJECT',iteration,gain,'shape',metrics,'cross',len(pairs),'rounded',len(rr["sensitivity_pairs"]),'flips',flips,'contact',ct,flush=True);continue
  after=all_residuals(final);nc=count_all(after)
  print('CLOSURE_TEST',iteration,gain,'counts',nc.tolist(),'min normal dot',mindot,'passes',passes,'max movement mm',np.max(np.linalg.norm(final-initial,axis=1))*1000,flush=True)
  if np.all(nc<=cnt) and nc.sum()<cnt.sum():
   g=final;accepted=True;break
 if not accepted:break
for factor in (1,2,4):
 # Independent complete-depth comparison of cache on exact sample rays.
 fast=residuals(g,factor);slow=residuals(g,factor,full=True)
 assert [(x[0],x[1],tuple(x[2])) for x in fast]==[(x[0],x[1],tuple(x[2])) for x in slow]
 print('CLOSURE_FINAL_VIS',ns["args"].actor,factor,group_counts(residuals(g,factor)).tolist(),flush=True)
r=ns["check_render_coordinates"](g.astype(np.float32))
print('CLOSURE_FINAL_GEOMETRY',ns["args"].actor,'max correction mm',np.max(np.linalg.norm(g-initial,axis=1))*1000,'moved vertices',int(np.any(g!=initial,axis=1).sum()),'strict/sensitivity',len(r["strict_pairs"]),len(r["sensitivity_pairs"]),'metric',r["shape"],'radial',r["contact"],'outside',r["outside_eye_max_m"],'normals',normal_flips(g,initial),flush=True)

preview_base=base
margin_final=g.copy()
margin_peak_gate=(not all_residuals(g) and not r['strict_pairs'] and not r['sensitivity_pairs']
                  and not any(r['shape'][4:]) and not r['contact'][1]
                  and r['contact'][0]<=1e-7 and r['outside_eye_max_m']==0
                  and not normal_flips(g,initial)[0])
margin_dense_gate=False
if margin_peak_gate and not peak_only:

 # The final local margin correction is actor/pose-specific. Smoothly ramp it
 # only in the latter part of the already verified closure path, then recheck.
 # This is a sampled geometry experiment, not a full dynamic simulation.
 peak_delta=g-initial
 def ramp(phase):
  v=np.clip((float(phase)-.75)/.25,0.,1.)
  return v*v*(3-2*v)
 def old_pose(phase):
  raw,_,_=ns["cache_dirty_solve"](ns["values"],ns["slopes"],ns["step"],float(phase),"pchip")
  candidate=raw.copy();candidate[ns["active_ids"]]+=ns["corr_interp"](phase)
  idx=min(16,int(np.floor(float(phase)*16+1e-12)))
  old,_,pairs,metrics,ct=ns["solve_with_prior"](candidate,ns["solved"][idx])
  if pairs or any(metrics[4:]) or ct[1] or ct[0]>1e-7:raise RuntimeError("Earlier path is not accepted at requested phase")
  return old

 # Preserve the original 1e-7m radial tolerance after numeric output rounding.
 # Contact-only correction is based on the actual rounded residual plus two
 # local float32 ULP norms, not a relaxed physical gate.
 rounding_fixes=[]
 def rounded_guard(g,prior):
  initial=g.copy()
  for iteration in range(4):
   rounded=g.astype(np.float32).astype(np.float64);adjust=np.zeros_like(g);count=0
   for ctr,shell,ids,floor in source["contacts"]:
    q=rounded[ids]-ctr;radius=np.linalg.norm(q,axis=1);normal=q/radius[:,None]
    deficit=shell(normal)+floor-radius;bad=deficit>1e-7
    if not np.any(bad):continue
    ulp=np.linalg.norm(np.abs(np.spacing(rounded[ids[bad]].astype(np.float32))).astype(np.float64),axis=1)
    adjust[ids[bad]]+=normal[bad]*(deficit[bad]+2*ulp)[:,None];count+=int(bad.sum())
   if not count:break
   corrected,_,pairs,metrics,ct=ns["solve_with_prior"](g+adjust,prior)
   if pairs or any(metrics[4:]) or ct[1] or ct[0]>1e-7:raise RuntimeError("Rounded contact repair failed strict geometry")
   g=corrected
  if np.any(g!=initial):
   rounding_fixes.append((float(np.max(np.linalg.norm(g-initial,axis=1))),int(np.any(g!=initial,axis=1).sum())))
  return g

 def margin_pose(phase):
  old=old_pose(phase)
  # At peak the solved local geometry is already accepted; otherwise use the
  # earlier valid geometry as the persistent local contact reference.
  candidate=old+peak_delta*ramp(phase)
  new,passes,pairs,metrics,ct=ns["solve_with_prior"](candidate,old)
  if pairs or any(metrics[4:]) or ct[1] or ct[0]>1e-7 or np.any(new[~movable]!=base[~movable]) or normal_flips(new,old)[0]:
   raise RuntimeError("Margin path failed strict geometry")
  new=rounded_guard(new,old)
  if normal_flips(new,old)[0]:raise RuntimeError('Rounded repair flips a face')
  return old,new,passes
 new_positions=[];old_positions=[];bad=[];maxpasses=0;maxrad=0.;peak_round=None
 for phase in np.linspace(0,1,61):
  try:
   old,new,passes=margin_pose(phase)
  except RuntimeError:
   bad.append(float(phase));continue
  r=ns["check_render_coordinates"](new.astype(np.float32))
  maxrad=max(maxrad,r["contact"][0])
  if r["strict_pairs"] or r["sensitivity_pairs"] or any(r["shape"][4:]) or r["contact"][1] or r["contact"][0]>1e-7 or r["outside_eye_max_m"]!=0:
   bad.append(float(phase));continue
  old_positions.append(old[ns["active_ids"]]);new_positions.append(new[ns["active_ids"]]);maxpasses=max(maxpasses,passes)
  if phase==1.:
   peak_round=new.astype(np.float32).astype(np.float64)
 def motion(pp):
  pp=np.asarray(pp);return [float(np.max(np.linalg.norm(np.diff(pp,n=k,axis=0),axis=2))*1000) for k in (1,2)]
 print("ROUND_FIXES","calls",len(rounding_fixes),"max m",max((x[0] for x in rounding_fixes),default=0.),"max verts",max((x[1] for x in rounding_fixes),default=0),flush=True)
 print("MARGIN_DENSE",ns["args"].actor,"bad",bad,"rounded max radial",maxrad,"max extra passes",maxpasses,"motion old",motion(old_positions),"motion new",motion(new_positions),flush=True)
 if not bad and peak_round is not None:
  for factor in (1,2,4):
   print("MARGIN_ROUNDED_PEAK",ns["args"].actor,factor,group_counts(residuals(peak_round,factor)).tolist(),flush=True)
  # Multi-view monotonic coarse visibility across normalized phase; retain
  # actual counts (do not hide a reopening irregularity).
  vis=[]
  for phase in np.linspace(0,1,9):
   _,new,_=margin_pose(phase);vis.append(group_counts(residuals(new,2)).tolist())
  print("MARGIN_VIS_SERIES",ns["args"].actor,vis,flush=True)

 margin_dense_gate=not bad and peak_round is not None and not all_residuals(peak_round)
 if margin_dense_gate:
  margin_dense_gate=bool(np.all(np.diff(np.array(vis),axis=0)<=0))
 print("MARGIN_EXPORT_GATE",ns["args"].actor,margin_peak_gate,margin_dense_gate,flush=True)
else:
 print("MARGIN_EXPORT_GATE",ns["args"].actor,margin_peak_gate,False,flush=True)

def margin_preview_delta(phase):
    """A diagnostic posed delta; refuses any unverified sample/actor pose."""
    if not margin_dense_gate or not np.isfinite(phase) or not 0.0<=phase<=1.0:
        raise RuntimeError("No accepted sampled margin path")
    _,new,_=margin_pose(float(phase))
    check=ns["check_render_coordinates"](new.astype(np.float32))
    if (check["strict_pairs"] or check["sensitivity_pairs"] or any(check["shape"][4:])
            or check["contact"][1] or check["contact"][0]>1e-7 or check["outside_eye_max_m"]!=0):
        raise RuntimeError("Requested phase failed rounded margin diagnostics")
    return new - preview_base

margin_check_render_coordinates=ns["check_render_coordinates"]
