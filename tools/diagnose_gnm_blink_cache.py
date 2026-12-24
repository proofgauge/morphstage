"""Reproduce dense cached blink shape and contact experiments in one fixed pose."""
import pathlib
import runpy
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
compare_keys = "--compare-keys" in sys.argv
no_visibility = "--no-visibility" in sys.argv
sys.argv = [arg for arg in sys.argv if arg not in ("--compare-keys", "--no-visibility")]
diagnostic = runpy.run_path(str(ROOT / "tools" / "diagnose_gnm_blink_shell.py"), run_name="__main__")
np = diagnostic["np"]
time = diagnostic["time"]
movable = diagnostic["movable"]
preview_base = diagnostic["preview_base"]
preview_deltas = diagnostic["preview_deltas"]
base = diagnostic["base"]
contacts = diagnostic["contacts"]
normrows = diagnostic["normrows"]
constrain_contacts = diagnostic["constrain_contacts"]
project_edges = diagnostic["project_edges"]
project_areas = diagnostic["project_areas"]
fullmetrics = diagnostic["fullmetrics"]
exposed_cornea = diagnostic["exposed_cornea"]
RAY_INDEX_STATS = diagnostic["RAY_INDEX_STATS"]
args = diagnostic["args"]
expected = {0., .25, .5, .75, 1.}
if not expected.issubset(set(preview_deltas)):
    raise SystemExit("Cache diagnostics require --phase 0 .25 .5 .75 1")
active_ids=np.flatnonzero(movable)
def pchip_slopes(v,step):
 sec=np.diff(v,axis=0)/step
 slopes=np.zeros_like(v,dtype=np.float64)
 if len(v)==2:slopes[0]=sec[0];slopes[1]=sec[0];return slopes
 for i in range(1,len(v)-1):
  u,d=sec[i-1],sec[i];same=u*d>0;slopes[i]=np.divide(2*u*d,u+d,out=np.zeros_like(u),where=same)
 for k,d0,d1 in ((0,sec[0],sec[1]),(-1,sec[-1],sec[-2])):
  v0=(3*d0-d1)*.5;v0=np.where(v0*d0<=0,0,v0);v0=np.sign(v0)*np.minimum(np.abs(v0),3*np.abs(d0));slopes[k]=v0
 return slopes
def setup_keys(keys):
 values=np.array([preview_deltas[float(w)][active_ids] for w in keys],np.float64)
 step=float(keys[1]-keys[0]);return values,pchip_slopes(values,step),step
def cached_pose(values,slopes,step,phase,method):
 pos=float(phase)/step;i=min(len(values)-2,max(0,int(pos)));u=pos-i
 if method=='linear':delta=values[i]*(1-u)+values[i+1]*u
 else:
  h00=2*u**3-3*u**2+1;h10=u**3-2*u**2+u;h01=-2*u**3+3*u**2;h11=u**3-u**2
  delta=h00*values[i]+h10*step*slopes[i]+h01*values[i+1]+h11*step*slopes[i+1]
 g=preview_base.astype(np.float64).copy();g[active_ids]+=delta;return g
def contact_errors(g):
 worst=0.;count=0
 for ctr,shell,ids,floor in contacts:
  dir,rad=normrows(g[ids]-ctr);deficit=np.maximum(shell(dir)+floor-rad,0)
  worst=max(worst,float(deficit.max(initial=0.)));count+=int((deficit>1e-7).sum())
 return worst,count
def cache_solve(values,slopes,step,phase,method):
 g=cached_pose(values,slopes,step,phase,method);initial=g.copy();passes=0
 if phase>0:
  for i in range(8):
   mc,_=constrain_contacts(g,continuous=True);me=project_edges(g,continuous=True);ma=project_areas(g,continuous=True);passes=i+1
   if mc+me+ma==0:break
  constrain_contacts(g,continuous=True)
 return g,passes,float(np.max(np.linalg.norm(g-initial,axis=1)))
def check_cache(keys,method):
 values,slopes,step=setup_keys(keys);positions=[];times=[];iters=[];maxadjust=0.;bad=[];worst=[1.,1.,1.,1.,0,0,0,0,0.,0,0.]
 for phase in np.linspace(0,1,61):
  st=time.perf_counter();g,passes,adj=cache_solve(values,slopes,step,float(phase),method);times.append(time.perf_counter()-st);iters.append(passes);maxadjust=max(maxadjust,adj)
  positions.append(g[active_ids].copy());mt=fullmetrics(base,g);ce,nc=contact_errors(g);outside=float(np.max(np.abs(g[~movable]-base[~movable])))
  worst=[min(worst[0],mt[0]),max(worst[1],mt[1]),min(worst[2],mt[2]),max(worst[3],mt[3]),max(worst[4],mt[4]),max(worst[5],mt[5]),max(worst[6],mt[6]),max(worst[7],mt[7]),max(worst[8],ce),max(worst[9],nc),max(worst[10],outside)]
  if sum(mt[4:]) or ce>1e-7 or outside!=0.:bad.append(float(phase))
 pp=np.array(positions);maxstep=float(np.max(np.linalg.norm(np.diff(pp,axis=0),axis=-1)))*1000;acc=float(np.max(np.linalg.norm(np.diff(pp,n=2,axis=0),axis=-1)))*1000
 print('CACHE_SOLVE',keys,method,'worst',worst,'bad',len(bad), 'max correction mm',maxadjust*1000,'step mm',maxstep,'second diff mm',acc,'passes max',max(iters),'median/p95 CPU',np.quantile(times,[.5,.95]).tolist(),'cache bytes float32',4*values.size,flush=True)
 if not bad and not no_visibility:
  counts=[]
  for phase in np.linspace(0,1,9):
   g,_,_=cache_solve(values,slopes,step,float(phase),method)
   counts.append([float(phase),[(angle,[x['area'] for x in exposed_cornea(g,base,angle)]) for angle in (-15.,0.,15.)]])
  print('CACHE_SOLVE_VIS',keys,method,counts,flush=True)

def cache_dirty_solve(values,slopes,step,phase,method):
 g=cached_pose(values,slopes,step,phase,method);initial=g.copy();passes=0
 if phase>0:
  dirty=None
  for i in range(8):
   mc,_=constrain_contacts(g,continuous=True,dirty=dirty)
   me,di=project_edges(g,continuous=True,return_ids=True);ma,dj=project_areas(g,continuous=True,return_ids=True)
   passes=i+1;dirty=np.zeros(len(g),dtype=bool);dirty[di]=True;dirty[dj]=True
   if not np.any(dirty):break
  constrain_contacts(g,continuous=True,dirty=dirty)
 return g,passes,float(np.max(np.linalg.norm(g-initial,axis=1)))
if compare_keys:
 for test_keys in ([0.,.5,1.], [0.,.25,.5,.75,1.]):
  for test_method in ("linear", "pchip"):check_cache(test_keys,test_method)
keys=[0.,.25,.5,.75,1.];values,slopes,step=setup_keys(keys);method='pchip'
tf=[];td=[];rf=0;rd=0;dif=0.;bad=[];maxpush=0.;itmax=0;worst=[1.,1.,1.,1.,0,0,0,0,0.,0,0.]
for phase in np.linspace(0,1,61):
 # Compare full and dirty solver on identical frame, same CPU environment.
 before=RAY_INDEX_STATS['rays'];st=time.perf_counter();full,_,_=cache_solve(values,slopes,step,float(phase),method);tf.append(time.perf_counter()-st);rf+=RAY_INDEX_STATS['rays']-before
 before=RAY_INDEX_STATS['rays'];st=time.perf_counter();g,passes,adj=cache_dirty_solve(values,slopes,step,float(phase),method);td.append(time.perf_counter()-st);rd+=RAY_INDEX_STATS['rays']-before
 dif=max(dif,float(np.max(np.abs(full-g))));maxpush=max(maxpush,adj);itmax=max(itmax,passes);mt=fullmetrics(base,g);ce,nc=contact_errors(g);outside=float(np.max(np.abs(g[~movable]-base[~movable])))
 worst=[min(worst[0],mt[0]),max(worst[1],mt[1]),min(worst[2],mt[2]),max(worst[3],mt[3]),max(worst[4],mt[4]),max(worst[5],mt[5]),max(worst[6],mt[6]),max(worst[7],mt[7]),max(worst[8],ce),max(worst[9],nc),max(worst[10],outside)]
 if sum(mt[4:]) or ce>1e-7 or outside!=0.:bad.append(float(phase))
print('DIRTY_COMPARE','actor',args.actor,'full rays',rf,'dirty rays',rd,'max coord diff m',dif,'max local correction mm',maxpush*1000,'max iterations',itmax,'worst',worst,'bad frames',len(bad),'full median/p95 sec',np.quantile(tf,[.5,.95]).tolist(),'dirty median/p95 sec',np.quantile(td,[.5,.95]).tolist(),flush=True)
if not bad and not no_visibility:
 counts=[]
 for phase in np.linspace(0,1,9):
  g,_,_=cache_dirty_solve(values,slopes,step,float(phase),method)
  counts.append([float(phase),[(angle,[x['area'] for x in exposed_cornea(g,base,angle)]) for angle in (-15.,0.,15.)]])
 print('DIRTY_VIS',counts,flush=True)

cache_sample_gate = not bad and dif <= 1e-7

def cache_preview_delta(phase: float):
    """Verified frame within the fixed diagnostic actor/pose, not a runtime API."""
    if not cache_sample_gate or not np.isfinite(phase) or not 0.0 <= phase <= 1.0:
        raise RuntimeError("No accepted diagnostic phase path for this actor")
    g, _, _ = cache_dirty_solve(values, slopes, step, float(phase), method)
    metrics = fullmetrics(base, g)
    error, _ = contact_errors(g)
    if sum(metrics[4:]) or error > 1e-7 or np.any(g[~movable] != base[~movable]):
        raise RuntimeError("Requested phase failed shape/contact gate")
    return (g - preview_base).astype(np.float32)
