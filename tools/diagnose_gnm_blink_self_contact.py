"""Measure and constrain sampled GNM eyelid self-crossings in a fixed pose.

No renderer/asset changes. These are diagnostics, not general collision-free
animation or production runtime. Passes require actual source skin topology.
"""
import math
import pathlib
import runpy
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
baseline_only = "--baseline-only" in sys.argv
sparse_only = "--sparse-only" in sys.argv
verify_index = "--verify-index" in sys.argv
use_index = "--index" in sys.argv or verify_index
sys.argv = [arg for arg in sys.argv if arg not in ("--baseline-only", "--sparse-only", "--index", "--verify-index")]
if "--no-visibility" not in sys.argv:
    sys.argv.append("--no-visibility")
cache = runpy.run_path(str(ROOT / "tools" / "diagnose_gnm_blink_cache.py"), run_name="__main__")
source = cache["diagnostic"]
np = cache["np"]
time = cache["time"]
base = cache["base"]
preview_base = cache["preview_base"]
movable = cache["movable"]
active_ids = cache["active_ids"]
args = cache["args"]
a = source["a"]
p = source["p"]
s = source["s"]
orbital = source["orbital"]
outside = source["outside"]
ring_paths = source["ring_paths"]
constrain_contacts = cache["constrain_contacts"]
project_edges = cache["project_edges"]
project_areas = cache["project_areas"]
fullmetrics = cache["fullmetrics"]
contact_errors = cache["contact_errors"]
exposed_cornea = cache["exposed_cornea"]
cache_dirty_solve = cache["cache_dirty_solve"]
setup_keys = cache["setup_keys"]
pchip_slopes = cache["pchip_slopes"]
CELL_M = .004
MAX_CELLS = 4096
def _cells(lower, upper):
    # Python ints avoid int64 overflow from unusually translated input.
    lo = tuple(math.floor(float(x) / CELL_M) for x in lower)
    hi = tuple(math.floor(float(x) / CELL_M) for x in upper)
    if math.prod(b-a+1 for a, b in zip(lo, hi)) > MAX_CELLS:
        return None
    return ((x, y, z) for x in range(lo[0], hi[0]+1)
            for y in range(lo[1], hi[1]+1) for z in range(lo[2], hi[2]+1))


tri=a['parts']['skin'].reshape(-1,3).astype(np.int64)
active=movable[tri].any(1);all_faces=np.ones(len(tri),bool)
# Exact same closed AABB + nonadjacent + strict segment tests, processed in batches.
# Only local cells, explicit oversized fallback.
def candidate_pairs(lower,upper,limited=False):
 ids=np.flatnonzero(active)
 rlo=lower[ids].min(0);rhi=upper[ids].max(0)
 second=np.flatnonzero(((lower<=rhi)&(upper>=rlo)).all(1))
 buckets=defaultdict(list);large=[]
 for face in second:
  cells=_cells(lower[face],upper[face])
  if cells is None:large.append(int(face))
  else:
   for cell in cells:buckets[cell].append(int(face))
 chunks=[];n=0
 for faces in buckets.values():
  faces=np.array(faces,np.int64);lhs=faces[active[faces]]
  if not len(lhs):continue
  # Bound allocations. Refuse indexing huge envelope cells and use the
  # original complete search; never silently truncate.
  if limited and len(lhs)*len(faces)>2_000_000:return None
  fi=np.repeat(lhs,len(faces));fj=np.tile(faces,len(lhs))
  valid=(fi!=fj)&((lower[fi]<=upper[fj])&(upper[fi]>=lower[fj])).all(1)
  fi,fj=fi[valid],fj[valid]
  if len(fi):chunks.append(np.minimum(fi,fj)*len(tri)+np.maximum(fi,fj));n+=len(fi)
  if limited and n>8_000_000:return None
 for face in large:
  candidates=second if active[face] else ids
  candidates=candidates[(candidates!=face)&((lower[candidates]<=upper[face])&(upper[candidates]>=lower[face])).all(1)]
  if len(candidates):chunks.append(np.minimum(candidates,face)*len(tri)+np.maximum(candidates,face));n+=len(candidates)
  if limited and n>8_000_000:return None
 if not chunks:return np.empty(0,dtype=np.int64),np.empty(0,dtype=np.int64)
 pairs=np.unique(np.concatenate(chunks));fi,fj=pairs//len(tri),pairs%len(tri)
 keep=~(tri[fi,:,None]==tri[fj,None,:]).any((1,2))
 return fi[keep],fj[keep]

def full_pairs(g,threshold=1e-12):
 pos=g[tri].astype(np.float64)-g[0]
 fi,fj=candidate_pairs(pos.min(1),pos.max(1))
 return exact_hits(g,fi,fj,threshold)
def make_envelope(poses,pad=.00025):
 lo=np.min(poses,axis=0)-pad;hi=np.max(poses,axis=0)+pad
 lower=lo[tri].min(1);upper=hi[tri].max(1)
 # Translate once to fixed source origin so cell coordinates remain local.
 hits=candidate_pairs(lower-base[0],upper-base[0],limited=True)
 return lo,hi,hits
def exact_hits(g,fi,fj,threshold=1e-12):
 pos=g[tri].astype(np.float64)-g[0];lower,upper=pos.min(1),pos.max(1)
 keep=((lower[fi]<=upper[fj])&(upper[fi]>=lower[fj])).all(1);fi,fj=fi[keep],fj[keep]
 def segment(start,end,t):
  e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0];d=end-start;cross=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,cross)
  ok=np.abs(det)>threshold;inv=np.divide(1.,det,out=np.zeros_like(det),where=ok)
  off=start-t[:,0];u=np.einsum('ij,ij->i',off,cross)*inv;q=np.cross(off,e1);v=np.einsum('ij,ij->i',q,d)*inv;u_t=np.einsum('ij,ij->i',e2,q)*inv
  eps=1.e-6;return ok&(u>eps)&(v>eps)&(u+v<1-eps)&(u_t>eps)&(u_t<1-eps)
 found=np.zeros(len(fi),bool);p,q=pos[fi],pos[fj]
 for x,y in ((0,1),(1,2),(2,0)):
  found|=segment(p[:,x],p[:,y],q);found|=segment(q[:,x],q[:,y],p)
 return list(zip(fi[found].tolist(),fj[found].tolist()))

index=None
index_stats={"inside":0,"fallback":0,"seconds":[]}

def indexed_hits(g,index,threshold=1e-12):
 lo,hi,hits=index
 if hits is None or np.any(g<lo) or np.any(g>hi):return full_pairs(g,threshold),False
 return exact_hits(g,hits[0],hits[1],threshold),True

def fast_pairs(g,det_threshold=1e-12):
 if index is None:return full_pairs(g,det_threshold)
 st=time.perf_counter();result,inside=indexed_hits(g,index,det_threshold)
 index_stats["inside" if inside else "fallback"]+=1
 index_stats["seconds"].append(time.perf_counter()-st)
 return result
values,slopes,step=setup_keys([0.,.25,.5,.75,1.])

def path_distance(points,path):
 v=p[path].astype(np.float64);edges=v[1:]-v[:-1];q=points[:,None,:]-v[None,:-1,:]
 u=np.clip(np.sum(q*edges,axis=-1)/np.sum(edges*edges,axis=1),0,1)
 d=np.linalg.norm(q-u[:,:,None]*edges,axis=-1)
 return d.min(axis=1)
labels=np.full(len(tri),-1,np.int8)
xyz=p[tri].mean(1)
for side in (1,-1):
 choose=(xyz[:,0]*side>0)&active
 up,low=ring_paths(side)
 du=path_distance(xyz[choose],up);dl=path_distance(xyz[choose],low)
 labels[choose]=np.where(abs(du-dl)<.0001,2,np.where(du<dl,0,1))

# Audit the exact uncorrected cache from c26... first. The reference predicate
# is the same strict segment/interior test as 415e164 shape_fit.py; both
# implementations gave exactly equal pair lists at each tested phase.
def report_baseline():
 for phase in np.linspace(0,1,9):
  g,_,_=cache_dirty_solve(values,slopes,step,float(phase),'pchip')
  pairs=fast_pairs(g);sensitive=fast_pairs(g,1e-15)
  print("BASELINE_SELF",args.actor,float(phase),"pairs",len(pairs),"sensitivity",len(sensitive),"examples",pairs[:8],flush=True)
  if pairs:
   ix=np.asarray(pairs,np.int64);touch=s[tri[ix]].any((1,2))
   groups=np.sort(labels[ix],axis=1)
   grouped={str(key):int(np.sum(np.all(groups==np.array(key),axis=1))) for key in set(map(tuple,groups.tolist()))}
   print("BASELINE_CLASS","socket_pairs",int(touch.sum()),"neither_socket",int((~touch).sum()),"nonorbital",int((~orbital[tri[ix]].all((1,2))).sum()),"nearest_socket_paths_upper0_lower1_ambiguous2",grouped,flush=True)
if baseline_only:
 report_baseline()
 raise SystemExit(0)

# Establish a contact plane from the nearest earlier non-crossing geometry.
# Persistent pair constraints prevent iterative axis flips. Only true source
# movable vertices participate; retain radial/shape gates.
def axis_for_pair(ref,idx):
 ia,ib=tri[idx[0]],tri[idx[1]]
 aa,bb=ref[ia],ref[ib];ea=np.roll(aa,-1,axis=0)-aa;eb=np.roll(bb,-1,axis=0)-bb
 normals=np.concatenate([np.cross(ea[0],ea[1])[None,:],np.cross(eb[0],eb[1])[None,:],np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)],axis=0)
 lens=np.linalg.norm(normals,axis=1);axes=normals/np.maximum(lens[:,None],1e-20)
 proja=aa@axes.T;projb=bb@axes.T
 g1=proja.min(0)-projb.max(0);g2=projb.min(0)-proja.max(0)
 signs=np.where(g1>=g2,1.,-1.);gap=np.maximum(g1,g2)
 valid=(lens>1e-15)&(gap>=-1e-9)
 if not np.any(valid):return None
 k=np.argmin(np.where(valid,gap,np.inf));return axes[k]*signs[k]
def project_persistent(g,planes):
 maxdef=0.
 for idx,axis in planes.items():
  ia,ib=tri[idx[0]],tri[idx[1]]
  aa=g[ia]@axis;bb=g[ib]@axis
  # Pair plane located midway between currently deepest opposing support points;
  # each vertex moves only if violating the plane. Contact plane does not
  # require all triangle vertices to shift in parallel.
  low,high=aa.min(),bb.max();width=high-low+.000005
  if width<=0:continue
  maxdef=max(maxdef,float(width))
  can_a=movable[ia].all();can_b=movable[ib].all()
  if not can_a and not can_b:return float('inf')
  mid=(low+high)*.5
  if not can_a:mid=low-.0000025
  if not can_b:mid=high+.0000025
  if can_a:g[ia]+=np.maximum(mid+.0000025-aa,0)[:,None]*axis
  if can_b:g[ib]-=np.maximum(bb-mid+.0000025,0)[:,None]*axis
 return maxdef

def solve_with_prior(g,prior,limit=28):
 g=g.copy();planes={};passes=0
 for passes in range(limit+1):
  pairs=fast_pairs(g);metrics=fullmetrics(base,g);contact=contact_errors(g)
  if not pairs and not any(metrics[4:]) and contact[1]==0 and contact[0]<=1e-7:break
  if passes==limit:break
  for idx in pairs:
   if idx not in planes:
    axis=axis_for_pair(prior,idx)
    if axis is None:axis=axis_for_pair(base,idx)
    if axis is not None:planes[idx]=axis
  for k in range(4):
   project_persistent(g,planes);constrain_contacts(g,continuous=True);project_edges(g,continuous=True);project_areas(g,continuous=True)
  constrain_contacts(g,continuous=True)
 return g,passes,pairs,metrics,contact
keys=np.linspace(0,1,17);solved=[];rawkeys=[];corr=[];prev=base.astype(np.float64);prevraw=prev.copy()
for phase in keys:
 raw,_,_=cache_dirty_solve(values,slopes,step,float(phase),'pchip')
 g,passes,pairs,metrics,contact=solve_with_prior(raw+prev-prevraw,prev)
 print('DENSE_KEY',args.actor,float(phase),len(pairs),sum(metrics[4:]),contact,'max corr mm',np.max(np.linalg.norm(g-raw,axis=1))*1000,'passes',passes,flush=True)
 if pairs or any(metrics[4:]) or contact[1] or contact[0]>1e-7:raise RuntimeError("Invalid key, do not continue")
 solved.append(g);rawkeys.append(raw);corr.append((g-raw)[active_ids]);prev=g;prevraw=raw

if use_index:
 st=time.perf_counter();index=make_envelope(np.array(solved+rawkeys))
 print("INDEX_BUILD","candidate_pairs",None if index[2] is None else len(index[2][0]),"seconds",time.perf_counter()-st,"bytes",index[0].nbytes+index[1].nbytes+(0 if index[2] is None else sum(x.nbytes for x in index[2])),flush=True)
 if verify_index:
  for phase in np.linspace(0,1,9):
   raw,_,_=cache_dirty_solve(values,slopes,step,float(phase),'pchip')
   original=full_pairs(raw);accelerated,inside=indexed_hits(raw,index)
   if original!=accelerated:raise RuntimeError("Index pair mismatch")
   print("INDEX_RAW_EQUAL",args.actor,float(phase),len(original),inside,flush=True)
  outside=rawkeys[-1]+np.array([.1,0.,0.])
  original=full_pairs(outside);accelerated,inside=indexed_hits(outside,index)
  if original!=accelerated or inside:raise RuntimeError("Expected complete fallback")
  print("INDEX_FALLBACK_EQUAL",len(original),flush=True)
corr=np.asarray(corr);sl=pchip_slopes(corr,1/16)
def corr_interp(phase):
 t=float(phase)*16;idx=min(15,int(t));u=t-idx
 return (2*u**3-3*u**2+1)*corr[idx]+(u**3-2*u**2+u)*sl[idx]/16+(-2*u**3+3*u**2)*corr[idx+1]+(u**3-u**2)*sl[idx+1]/16
direct_bad=0;max_direct_pairs=0;bad=[];poses=[];rawposes=[];takes=[];paired_full_times=[];paired_index_times=[];rounded_bad=[];rounded_sensitive=[];rounded_max_radial=0.;maxextra=0;maxpasses=0;vis=[]
for phase in (keys if sparse_only else np.linspace(0,1,61)):
 raw,_,_=cache_dirty_solve(values,slopes,step,float(phase),'pchip');g=raw.copy();g[active_ids]+=corr_interp(phase)
 st=time.perf_counter();initial=fast_pairs(g);max_direct_pairs=max(max_direct_pairs,len(initial))
 if initial or any(fullmetrics(base,g)[4:]) or contact_errors(g)[1]:direct_bad+=1
 idx=min(16,int(np.floor(float(phase)*16+1e-12)))
 final,passes,pairs,metrics,contact=solve_with_prior(g,solved[idx]);takes.append(time.perf_counter()-st);maxpasses=max(maxpasses,passes)
 
 if verify_index:
  st=time.perf_counter();accelerated,inside=indexed_hits(final,index);paired_index_times.append(time.perf_counter()-st)
  st=time.perf_counter();original=full_pairs(final);paired_full_times.append(time.perf_counter()-st)
  if original!=accelerated or original!=pairs:raise RuntimeError("Final sample pair mismatch")
  rounded=final.astype(np.float32).astype(np.float64)
  rs=fast_pairs(rounded,1e-15);ct=contact_errors(rounded);rm=fullmetrics(base,rounded)
  rounded_max_radial=max(rounded_max_radial,ct[0])
  if rs:rounded_sensitive.append((float(phase),len(rs)))
  if rs or any(rm[4:]) or ct[1] or ct[0]>1e-7 or np.any(rounded[~movable]!=base[~movable]):rounded_bad.append(float(phase))
 extra=np.max(np.linalg.norm(final-g,axis=1))*1000;maxextra=max(maxextra,float(extra))
 if pairs or any(metrics[4:]) or contact[1] or contact[0]>1e-7 or np.any(final[~movable]!=base[~movable]):
  bad.append(float(phase));print('DENSE_BAD',args.actor,float(phase),len(pairs),sum(metrics[4:]),contact,'extra mm',extra,flush=True)
 poses.append(final[active_ids]);rawposes.append(raw[active_ids])
 if phase>=.9999:
  vis=[(angle,[x['area'] for x in exposed_cornea(final,base,angle)]) for angle in (-15.,0.,15.)]
def motion_metric(pp):
 pp=np.asarray(pp);return np.max(np.linalg.norm(np.diff(pp,axis=0),axis=2))*1000,np.max(np.linalg.norm(np.diff(pp,n=2,axis=0),axis=2))*1000
print('DENSE_SUMMARY',args.actor,'direct_bad',direct_bad,'max_direct_pairs',max_direct_pairs,'bad final',bad,'max extra mm',maxextra,'raw motion mm',motion_metric(rawposes),'solved motion mm',motion_metric(poses),'max passes',maxpasses,'median/p95 s',np.quantile(takes,[.5,.95]).tolist(),'peak_visibility',vis,flush=True)

if verify_index:
 print("INDEX_RESULT",args.actor,"inside",index_stats["inside"],"fallback",index_stats["fallback"],"paired full median/p95 s",np.quantile(paired_full_times,[.5,.95]).tolist(),"paired index median/p95 s",np.quantile(paired_index_times,[.5,.95]).tolist(),"rounded_bad",rounded_bad,"rounded_sensitive",rounded_sensitive,"rounded_max_radial_m",rounded_max_radial,flush=True)
self_contact_sample_gate = not bad and not sparse_only and not rounded_bad
self_contact_closed_visibility = vis
self_contact_peak_closed = bool(vis) and all(not any(counts) for _, counts in vis)

def self_contact_preview_delta(phase: float):
    """A fixture-specific posed delta, only after sampled geometry gates pass.

    Returns float64 delta deliberately: evaluate in the same posed geometry
    before any renderer float32 rounding. Not safe to reuse for other actors,
    poses, gaze, skin bases or arbitrary transforms. Strict-pair tests do not
    cover tangential/coplanar contact or continuous time.
    """
    if not self_contact_sample_gate or not self_contact_peak_closed or not np.isfinite(phase) or not 0.0 <= phase <= 1.0:
        raise RuntimeError("No verified dense diagnostic path for this actor")
    raw, _, _ = cache_dirty_solve(values, slopes, step, float(phase), "pchip")
    candidate = raw.copy()
    candidate[active_ids] += corr_interp(phase)
    idx = min(16, int(np.floor(float(phase) * 16 + 1e-12)))
    final, _, pairs, metrics, contact = solve_with_prior(candidate, solved[idx])
    if pairs or any(metrics[4:]) or contact[1] or contact[0] > 1e-7 or np.any(final[~movable] != base[~movable]):
        raise RuntimeError("Requested blink phase failed actual geometry gate")
    return final - preview_base

def check_render_coordinates(posed):
    """Check actual rounded coordinates in the same posed fixture and units."""
    posed = np.asarray(posed, dtype=np.float64)
    if posed.shape != base.shape or not np.all(np.isfinite(posed)):
        raise ValueError("Expected finite coordinates of the exact same official skin")
    return {
        "strict_pairs": fast_pairs(posed),
        "sensitivity_pairs": fast_pairs(posed, 1e-15),
        "shape": fullmetrics(base, posed),
        "contact": contact_errors(posed),
        "outside_eye_max_m": float(np.max(np.abs(posed[~movable] - base[~movable]))),
    }
