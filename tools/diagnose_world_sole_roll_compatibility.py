"""Read-only official GNM sole support rolling compatibility diagnostic.

Compare 2-D rigid ground support identity with actual existing 3-D flat,
ankle-only and ankle/toe-counterroll source LBS. No IK solve, avatar motion,
asset output, changed route, new placement, or production integration.
"""
from pathlib import Path
import argparse,bisect,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"));sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.scene import load_scene
from lib.lbs import linear_blend_skin
from lib.walk_ik import _rx,foot_geometry,FLOOR
from lib.world_ik_bridge_preview import prepare_legs
from diagnose_world_ik_bridge import profile_morphs,make_plan,SLIP_TOL,FLOOR_TOL
from diagnose_world_roll_reach import roll_geometry,LeadingStraightPlan,scheduled_roll

SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
PITCH_LO,PITCH_HI=math.radians(-12.),math.radians(20.)
def convex_hull_yz(P):
    # Points are actual source weighted flat foot relative to the ankle.
    # Work in sagittal (z forward,y up). Polygon support is exact for
    # finite planar projection, not a fitted smooth sole.
    pts=sorted({(float(p[2]),float(p[1])) for p in P})
    def c(a,b,d):return (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
    l=[];h=[]
    for x in pts:
        while len(l)>=2 and c(l[-2],l[-1],x)<=0:l.pop()
        l.append(x)
    for x in reversed(pts):
        while len(h)>=2 and c(h[-2],h[-1],x)<=0:h.pop()
        h.append(x)
    return np.array(l[:-1]+h[:-1],float)
class RigidSupport:
    # Morphstage +Z forward,+Y up. Rx pitch positive is toes DOWN.
    # h=min(y*cos(theta)-z*sin(theta)); translation derivative dTz/dtheta=-h.
    def __init__(self,P):
        self.hull=convex_hull_yz(P);cuts=[PITCH_LO,PITCH_HI]
        for a,b in zip(self.hull,np.roll(self.hull,-1,axis=0),strict=True):
            dz,dy=b-a;q=math.atan2(dy,dz)
            for k in range(-2,3):
                v=q+k*math.pi
                if PITCH_LO<v<PITCH_HI:cuts.append(v)
        self.cuts=sorted(set(cuts));self.active=[];self.acc=[0.]
        for a,b in zip(self.cuts[:-1],self.cuts[1:],strict=True):
            p=self.point((a+b)/2);self.active.append(p)
            self.acc.append(self.acc[-1]+self.primitive(p,b)-self.primitive(p,a))
        self.zero=self.integral(0.)
    def point(self,t):return self.hull[int(np.argmin(self.hull[:,1]*math.cos(t)-self.hull[:,0]*math.sin(t)))]
    def height(self,t):
        p=self.point(t);return float(p[1]*math.cos(t)-p[0]*math.sin(t))
    def primitive(self,p,t):return -float(p[1])*math.sin(t)-float(p[0])*math.cos(t)
    def integral(self,t):
        i=min(len(self.active)-1,bisect.bisect_right(self.cuts,t)-1);p=self.active[i]
        return self.acc[i]+self.primitive(p,t)-self.primitive(p,self.cuts[i])
    def roll(self,t):return self.integral(t)-self.zero

def exact_skin_path(asset,g,bind):
    # Same source identity, neutral region and calibrated flat as
    # diagnose_world_roll_reach.roll_geometry. Recheck original offset.
    neutral=asset["positions"][g["ids"]];low=neutral[:,1]<=float(neutral[:,1].min())+.04
    rear,fore=np.quantile(neutral[low,2],(.30,.70))
    regions={"heel":low&(neutral[:,2]<=rear),"mid":low&(neutral[:,2]>rear)&(neutral[:,2]<fore),"toe":low&(neutral[:,2]>=fore)}
    ids={}
    for name,mask in regions.items():
        q=np.flatnonzero(mask);ids[name]=int(q[np.argmin(neutral[q,1])])
    calib=foot_geometry(g["hip"],g["knee"],g["ankle"],g["toe"],g["rest_points"][ids["heel"]],
                         g["rest_points"][ids["mid"]],g["rest_points"][ids["toe"]])
    def skin(theta,toe):
        r,tr=_rx(calib["flat"]+theta),_rx(calib["flat"]+theta+toe)
        joints=bind.astype(np.float32).copy()
        rotations=np.broadcast_to(np.eye(3,dtype=np.float32),(len(bind),3,3)).copy()
        _,_,ai,ti=g["chain"]
        joints[ti]=bind[ai]+r@(bind[ti]-bind[ai]);rotations[ai]=r;rotations[ti]=tr
        return linear_blend_skin(g["rest_points"].astype(np.float32),bind.astype(np.float32),g["skin_index"],g["skin_weight"],joints,rotations).astype(np.float64)
    flat=skin(0.,0.);patch=flat[:,1]<=float(flat[:,1].min())+.016
    base=flat[patch].mean(axis=0);base[1]=flat[:,1].min()
    def oldoff(P,i=None):
        if i is None:i=int(np.argmin(P[:,1]))
        off=(g["ankle"]-P[i])+(flat[i]-base)
        off[1]=FLOOR+g["ankle"][1]-P[i,1]
        return off
    def region(i):return next((k for k,v in regions.items() if v[i]),"other")
    original=roll_geometry(asset,g,bind)
    for a,b in ((PITCH_LO,0.),(0.,0.),(PITCH_HI,-PITCH_HI)):
        Q=skin(a,b);off,r=original(a,b)
        assert np.array_equal(off,oldoff(Q)) and r==region(int(np.argmin(Q[:,1])))
    return skin,flat,patch,base,oldoff,region,calib["flat"]

def local_foot_triangles(asset,g):
    skin=asset["parts"]["skin"].reshape(-1,3)
    mask=np.zeros(len(asset["positions"]),bool);mask[g["ids"]]=True
    ids=skin[mask[skin].all(1)]
    inverse=np.full(len(mask),-1,int);inverse[g["ids"]]=np.arange(len(g["ids"]))
    tri=inverse[ids];assert np.all(tri>=0)
    return tri,np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)

def switch_rate_bound(plan,side,pitch_deg):
    if not plan or not -12.<pitch_deg<20. or abs(pitch_deg)<1e-9:return 0.
    events=sorted((e for e in plan.events if e.side==side),key=lambda e:e.lift_time_s)
    rates=[]
    for i,e in enumerate(events):
        start=events[i-1].land_time_s if i else 0.
        duration=e.lift_time_s-start
        if duration<=0:continue
        if pitch_deg<0:
            if not i:continue # no authored heel ramp on initial contact
            target=1.+pitch_deg/12.;span=duration/6.;amplitude=math.radians(12.)
        else:
            target=pitch_deg/20.;span=.3*duration;amplitude=math.radians(20.)
        lo,hi=0.,1.
        for _ in range(50):
            x=(lo+hi)/2;v=x**3*(10+x*(-15+6*x))
            if v<target:lo=x
            else:hi=x
        x=(lo+hi)/2
        rates.append(amplitude*30*x*x*(1-x)**2/span)
    return max([0.]+rates)

def metrics(asset,g,bind,mode,side,plan=None):
    skin,flat,patch,base,off,region,flat_deg=exact_skin_path(asset,g,bind)
    local=flat-g["ankle"];tri,edges=local_foot_triangles(asset,g)
    referenced=np.unique(tri);L=np.linalg.norm(flat[edges[:,1]]-flat[edges[:,0]],axis=1);valid=L>1e-12
    degenerate_edges=int((~valid).sum());edges=edges[valid];L=L[valid]
    rigid=RigidSupport(local)
    # Prove the coordinate sign on an ACTUAL source rigid proxy; no
    # new motion is used by Morphstage. Vertical support is exact on
    # the finite face triangles sharing the minimum vertex.
    ev=[];switch=[]
    for t in np.linspace(PITCH_LO+1e-4,PITCH_HI-1e-4,161):
        R=local@_rx(float(t)).T;i=int(np.argmin(R[:,1]));eps=1e-6
        def z(q):return float((local[i]@_rx(q).T)[2]+rigid.roll(q))
        ev.append(abs((z(t+eps)-z(t-eps))/(2*eps)))
        assert i in referenced
    for i in range(1,len(rigid.active)):
        a,b=rigid.active[i-1],rigid.active[i]
        if np.array_equal(a,b):continue
        t=rigid.cuts[i]
        zu=lambda p:float(p[1]*math.sin(t)+p[0]*math.cos(t))
        slope=zu(b)-zu(a);rate=switch_rate_bound(plan,side,math.degrees(t))
        switch.append(dict(pitch_deg=math.degrees(t),ankle_height_derivative_jump_m_per_rad=slope,conditional_scheduled_max_height_speed_jump_mps=abs(slope)*rate))
    pure=[];counter=[];pure_patch=[];counter_patch=[];toe_patch=[];edge_strain=[];patch_strain=[];mismatch=[];pure_mismatch=[];regions={k:0 for k in ("heel","mid","toe","other")}
    times=np.linspace(PITCH_LO,PITCH_HI,641);grid=[]
    toe=lambda t:-max(0.,t)
    for t in times:
        pure_skin=skin(t,0.);P=skin(t,toe(t));Q=P-g["ankle"];R=local@_rx(t).T
        i=int(np.argmin(Q[:,1]));assert i in referenced
        e0=np.linalg.norm(pure_skin-g["ankle"]-R,axis=1);e1=np.linalg.norm(Q-R,axis=1)
        pure.append(float(e0.max()));counter.append(float(e1.max()))
        pure_patch.append(float(e0[patch].max()));counter_patch.append(float(e1[patch].max()))
        toe_patch.append(float(np.linalg.norm(P[patch]-pure_skin[patch],axis=1).max()))
        length=np.linalg.norm(P[edges[:,1]]-P[edges[:,0]],axis=1);assert np.all(length>0)
        log=np.abs(np.log(length/L));edge_strain.append(float(log.max()));patch_strain.append(float(log[patch[edges].all(1)].max()))
        regions[region(i)]+=1
        if PITCH_LO+1e-3<t<PITCH_HI-1e-3 and abs(t)>1e-3:
            eps=1e-4
            D=(skin(t+eps,toe(t+eps))-skin(t-eps,toe(t-eps)))/(2*eps)
            # If 2D rigid support law were valid for actual ankle/toe
            # weighted source, dPz/dtheta would equal the actual h.
            mismatch.append((float(t),float(D[i,2]-Q[i,1]),float(D[i,0])))
            I0=int(np.argmin(pure_skin[:,1]));D0=(skin(t+eps,0.)-skin(t-eps,0.))/(2*eps)
            pure_mismatch.append(float(D0[I0,2]-(pure_skin[I0,1]-g["ankle"][1])))
        grid.append((float(t),i))
    # Old anchor constructor places current lowest material point at its
    # flat XZ reference. At a verified source switch, compare the two
    # offset formulas on the SAME actual geometry at their crossing.
    jumps=[];unverified=0
    for (ta,i),(tb,j) in zip(grid[:-1],grid[1:],strict=True):
        if i==j:continue
        a,b=ta,tb
        for _ in range(20):
            t=.5*(a+b);P=skin(t,toe(t))
            if P[i,1]<=P[j,1]:a=t
            else:b=t
        t=.5*(a+b);P=skin(t,toe(t));lowest=float(P[:,1].min())
        if max(P[i,1]-lowest,P[j,1]-lowest)>FLOOR_TOL:
            unverified+=1;continue
        va,vb=off(P,i),off(P,j)
        eps=1e-4
        D=(skin(t+eps,toe(t+eps))-skin(t-eps,toe(t-eps)))/(2*eps)
        jumps.append(dict(pitch_deg=math.degrees(t),from_region=region(i),to_region=region(j),
             old_anchor_translation_jump_mm=float(np.linalg.norm((va-vb)[[0,2]])*1000),actual_support_height_slope_jump_m_per_rad=float(D[i,1]-D[j,1]),
             conditional_scheduled_max_height_speed_jump_mps=abs(float(D[i,1]-D[j,1]))*switch_rate_bound(plan,side,math.degrees(t)),
             lowest_tie_max_mm=float(max(P[i,1]-lowest,P[j,1]-lowest)*1000)))
    # Actual schedule comparison: original PURE stance events/lead plan
    # and pitch clock only, not a new IK or movement. Confirm residual
    # slope times actual source pitch rate; at exact stance boundaries
    # skip velocity estimates crossing events.
    actual_speed=[];old_stations=[]
    if plan is not None:
        for t in np.arange(1,math.floor(plan.route.duration_s*60))/60:
            f=plan.at(float(t))["feet"][side]
            if f["state"]!="stance":continue
            dt=1e-5
            pa,pb=plan.at(float(t-dt))["feet"][side],plan.at(float(t+dt))["feet"][side]
            if pa["state"]!="stance" or pb["state"]!="stance":continue
            if pa["anchor"]!=f["anchor"] or pb["anchor"]!=f["anchor"]:continue
            th,tr=scheduled_roll(plan,side,t);a=scheduled_roll(plan,side,t-dt)[0];b=scheduled_roll(plan,side,t+dt)[0]
            rate=(b-a)/(2*dt)
            if abs(rate)<1e-8:continue
            P=skin(th,tr);Q=P-g["ankle"];i=int(np.argmin(Q[:,1]))
            eps=1e-4
            D=(skin(th+eps,toe(th+eps))-skin(th-eps,toe(th-eps)))/(2*eps)
            actual_speed.append(abs(rate)*float(np.hypot(D[i,0],D[i,2]-Q[i,1])))
    # Compare static source regions from the prior exact operator.
    poses=[]
    for label,t,toe_angle in (("heel",PITCH_LO,0.),("flat",0.,0.),("toe",PITCH_HI,-PITCH_HI)):
        P=skin(t,toe_angle);i=int(np.argmin(P[:,1]));poses.append(dict(label=label,actual_lowest_region=region(i),ankle_to_floor_mm=float(off(P)[1]*1000)))
    W=np.where(np.isin(g["skin_index"],g["chain"][2:]),g["skin_weight"],0.).sum(1)
    print(json.dumps(dict(phase="official_3d_static_support",bind=mode,side=side,actual_source_vertices=len(local),finite_foot_triangles=len(tri),foot_triangle_vertex_coverage=len(referenced),fixed_flat_low_patch_count=int(patch.sum()),
         actual_non_foot_toe_weight_rows=int((W<1.-1e-6).sum()),actual_non_foot_toe_weight_in_patch=int((W[patch]<1.-1e-6).sum()),
         rigid_control_same_material_horizontal_velocity_per_rad_max_m=float(max(ev)),rigid_active_support_switch_count=len(switch),
         rigid_polyhedral_support_height_slope_switch_max_m_per_rad=max(abs(s["ankle_height_derivative_jump_m_per_rad"]) for s in switch) if switch else 0.,
         rigid_support_switches=switch,rigid_flat_projection_hull_vertices=len(rigid.hull),
         ankle_only_nonrigid_max_mm=max(pure)*1000,toe_counterroll_nonrigid_max_mm=max(counter)*1000,
         actual_roll_edge_abs_log_max=max(edge_strain),actual_flat_low_patch_edge_abs_log_max=max(patch_strain),degenerate_flat_edges_excluded=degenerate_edges,
         ankle_only_low_patch_nonrigid_max_mm=max(pure_patch)*1000,toe_counterroll_low_patch_nonrigid_max_mm=max(counter_patch)*1000,toe_articulation_increment_on_patch_max_mm=max(toe_patch)*1000,
         ankle_only_law_forward_residual_m_per_rad_max=max(abs(v) for v in pure_mismatch),actual_lowest_region_counts=regions,existing_operator_static_poses=poses,
         actual_2d_law_residual_forward_m_per_rad_max=max(abs(v[1]) for v in mismatch),
         actual_2d_law_residual_lateral_m_per_rad_max=max(abs(v[2]) for v in mismatch),
         actual_old_anchor_validated_switches=len(jumps),unverified_switches=unverified,
         max_old_anchor_switch_translation_jump_mm=max([0.]+[x["old_anchor_translation_jump_mm"] for x in jumps]),
         old_anchor_switches=jumps,
         actual_planned_rolling_speed_samples=len(actual_speed),existing_slip_gate_m_per_s=SLIP_TOL,
         pure_support_law_estimated_actual_stance_speed_max_mps=max(actual_speed) if actual_speed else None,
         pure_support_law_estimated_actual_stance_exceeds_existing_slip_count=int(sum(v>SLIP_TOL for v in actual_speed)),
         no_kinematics_or_pose_solve=True)),flush=True)

def run(fixture,modes=("neutral","fitted")):
    asset=load_gnm_asset();assert asset["manifest"].get("sourceWeightsSha256")==SHA and len(asset["positions"])==37105
    scene=load_scene(ROOT/"presets/studio_turntable.json");morphs=profile_morphs(asset,"default",scene["character"]["morphs"]);rest=apply_morphs(asset,morphs)
    route=make_plan(fixture,"straight").route
    for mode in modes:
        if mode=="fitted":
            try:from lib.gnm_io import apply_joint_morphs
            except ImportError as exc:raise ValueError("The separately verified fitted-bind runtime is required") from exc
            if not asset.get("joint_morphs"):raise ValueError("The official joint-aware pack is required for independent fitted bind")
            bind=apply_joint_morphs(asset,morphs)
        else:bind=asset["joint_bind"]
        g=prepare_legs(asset,rest,bind)
        offsets={side:roll_geometry(asset,leg,bind) for side,leg in g.items()}
        plan=LeadingStraightPlan(route,g,offsets)
        for side,leg in g.items():metrics(asset,leg,bind,mode,side,plan)
    print(json.dumps(dict(phase="decision",transfer="HOLD until actual articulated nonrigid dynamics and full contact are solved",
                             rigid_2d_control_only=True,polyhedral_height_velocity_discontinuity_separate_from_nonrigid_lbs=True,
                             no_geometry_or_actor_motion_generated=True)),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--local-only",action="store_true");p.add_argument("--fixture",type=Path,required=True);p.add_argument("--bind",choices=("neutral","fitted","both"),default="neutral");a=p.parse_args()
    if not a.local_only:p.error("Explicit local-only access required")
    run(json.loads(a.fixture.read_text()),("neutral","fitted") if a.bind=="both" else (a.bind,))
if __name__=="__main__":main()
