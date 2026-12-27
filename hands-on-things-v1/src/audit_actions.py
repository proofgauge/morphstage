"""Sample every motion key. Distances in SI internally and mm in the report."""
import csv
from props import *
SCALES=[(1.54,.703,.390),(1.708,.766,.441),(1.886,.841,.493)]
TIP=list(range(15,32,4))+list(range(39,56,4))
def norm(p):return np.linalg.norm(p,axis=-1)
def verify_base():
    # Compare the batched solver with its source at a range of feasible reaches.
    rng=np.random.default_rng(534)
    for j in [9,33,56,60]:
        n=25
        p=np.tile(B,(n,1,1));r=np.tile(I,(n,64,1,1))
        u=p.copy();w=r.copy();pole=unit(rng.normal(size=3))
        goal=p[:,j]+unitv(rng.normal(size=(n,3)))*np.linspace(.12,.86,n)[:,None]
        ik(p,r,j,goal,pole,I)
        for i in range(n):
            solve(SimpleNamespace(b=B),u[i],w[i],j,goal[i],pole,I)
        np.testing.assert_allclose(p,u,atol=1e-9)
        np.testing.assert_allclose(r,w,atol=1e-9)
@lru_cache(None)
def mesh():
    g=Shapes(Motion(Action('read')))
    return {j:g.merged(j)[0] for j in list(range(11,32))+list(range(35,56))}
def contact(actor,grasp):
    s,name,k,c,r,mask=grasp
    h=palm(s)[0]
    if actor.counter:c=apply(ry(pi),c)+Z*.959;r=ry(pi)@r
    inv=T(r[mask])
    p=apply(inv[:,None],actor.p[mask,h:h+21]-c[mask,None])
    q=inv[:,None]@actor.r[mask,h:h+21]
    # Rigid in handle coordinates? Bound the change for *every* vertex of every
    # frame with the induced rotation difference bounded by the Frobenius norm.
    radius=np.array([norm(mesh()[h+i]).max() for i in range(21)])
    spread=(norm(p-p[:1])+np.linalg.norm(q-q[:1],axis=(-1,-2))*radius).max(1)
    if not np.all(spread<1e-8):raise ValueError(('grip drift',name,spread.max()))
    v=[mesh()[h+i]@q[0,i].T+p[0,i] for i in range(21)]
    dist=np.array([fd(points,k,s).min() for points in v])
    pads=dist[1:].reshape(5,4).min(1)
    # Continuous lower bound along finger shafts, using a 1-Lipschitz SDF.
    shafts=p[0,1:].reshape(5,4,3)
    dp=np.diff(shafts,axis=1)
    samples=shafts[:,:3,None]+np.linspace(0,1,129)[None,None,:,None]*dp[:,:,None]
    lower=fd(samples,k,s).min(-1)-norm(dp)/256-np.array(RADIUS)[:,None]
    unit_mm=1000*actor.m.scale
    gap=(np.max(pads)+spread)*unit_mm
    depth=np.maximum(0.,spread-min(dist.min(),lower.min()))*unit_mm
    if gap.max()>3 or depth.max()>3:raise ValueError((name,k,pads,gap.max(),depth.max()))
    return gap,depth,pads*unit_mm,spread*unit_mm

def inspect(a,detail=None):
    m=a.m
    scale=m.scale*1000
    step=slip=bone=tips=worst=penetration=drift=0.
    held=slides=jumps=support=0
    for b in [a]+([a.partner] if a.partner else []):
        p=b.p
        if not np.isfinite(p).all():raise ValueError('positions')
        lengths=norm(p[:,1:]-p[:,parent[1:]])
        bone=max(bone,abs(lengths-norm(B[1:]-B[parent[1:]])).max()*scale)
        change=norm(np.diff(p,axis=0))*scale
        step=max(step,change.max())
        tips=max(tips,change[:,TIP].max())
        jumps+=np.count_nonzero(change[:,8:56].max(1)>40)
        for h,mask in b.support.items():
            on=mask[1:] & mask[:-1]
            d=change[:,h:h+2][on].max(1)
            support+=len(d);slip=max(slip,d.max(initial=0.))
            slides+=np.count_nonzero(d>1e-5)
        for g in b.grasps:
            s,name,kind,_,_,mask=g
            gap,depth,pads,spread=contact(b,g)
            held+=len(gap)
            worst=max(worst,gap.max());penetration=max(penetration,depth.max())
            drift=max(drift,spread.max())
            if detail:
                for j,i in enumerate(np.flatnonzero(mask)):
                    detail.writerow([m.key,m.mood,m.actor.height,i,1+int(b.counter),s,name,kind,
                                     *np.round(pads,5),round(gap[j],6),round(depth[j],6)])
    lean=np.arctan2(a.r[:,3,2,1],a.r[:,3,1,1]).mean()
    if slides or jumps or bone>1e-5 or step>40:raise ValueError((m.key,m.mood,bone,slip,tips,step,jumps))
    return [m.key,m.actor.height,m.place.desk,m.place.seat,m.mood,m.n,m.sec[-1],lean,held,worst,
            penetration,drift,support,slip,slides,tips,step,jumps,bone]
def run(out):
    verify_base();out.mkdir(exist_ok=True,parents=True)
    with (out/'contact.csv').open('w',newline='') as f,(out/'validation.csv').open('w',newline='') as a:
        detail=csv.writer(f,lineterminator='\n')
        detail.writerow('action mood height frame actor side prop grip thumb_mm index_mm middle_mm ring_mm little_mm worst_gap_mm penetration_mm'.split())
        tab=csv.writer(a,lineterminator='\n')
        tab.writerow(('action height_m desk_m seat_m mood frames seconds mean_tilt_rad held_hand_frames gap_mm '
              'penetration_mm grip_drift_mm supported_foot_intervals slip_mm slides fingertip_step_mm joint_step_mm '
              'arm_jumps length_error_mm').split())
        for key in INDEX:
            for h,d,s in SCALES:
                batch=[]
                for mood in MOODS:
                    m=Action(key,Person(h),place=Place(d,s),mood=mood)
                    row=inspect(Motion(m),detail)
                    batch.append(row);tab.writerow(row)
                for j in (6,7):
                    if len(set(round(r[j],5) for r in batch))!=4:raise ValueError('mood '+key)
            print(key,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'tables')
