"""Synthetic inverse-axis and source timing sanity, not anatomic acceptance."""
from diagnose_world_gaze_fixture import *
# source math verification only
t=np.linspace(0,END,3001);a=np.array([saccade_progress(float(x)) for x in t]);assert a[0]==0 and a[-1]==1 and np.all(np.diff(a)>=-1e-12)
assert head_yaw(0)==0 and head_yaw(END)==HEAD_YAW
# Local anchor exact known axes from synthetic rigid frames; no human measurement.
p0=np.array([.03,1.73,.12]);axis0=unit([.002,-.017,1]);offset0=np.array([0.,0.,.00028]);rot=ry(.034)
for y in (-7.5,0,7.5):
 for f in (-1.2,0,1.2):
  r=ry(math.radians(y))@rx(math.radians(f));c=p0+rot@r@offset0;tar=c+4.*(rot@r@axis0)
  yy,ff=solve_eye(axis0,offset0,p0,rot,tar);assert abs(yy-y)<1e-7 and abs(ff-f)<1e-7
print("synthetic inverse axis test 9 exact, monotonic profile 3001")
for fps in (24,30,60):
 mx=0;counts=[]
 for phase in np.linspace(0,1/fps,100,endpoint=False):
  t=np.arange(0,END+1/fps,1/fps)+phase
  p=np.array([saccade_progress(float(x)) for x in t])
  mx=max(mx,float(np.max(np.diff(p))*AMPLITUDE))
  counts.append(int(np.sum((p>0)&(p<1))))
 print("target trajectory sampling",fps,"max step deg",mx,"intermediate samples min/max",min(counts),max(counts))
