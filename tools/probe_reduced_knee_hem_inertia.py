"""Reduced inertial contact fixture driven by an existing GNM knee marker.
All mechanical properties and plate/box geometry are OURS. This is a
two-hinge, two-point-mass demonstrator, NOT an actual linen cloth solver.
No actual GNM replay, new data, force fit, animation phase offset or asset.
"""
from fractions import Fraction as Q
import json
import math
import time

# Existing ea376cb aggregate computed marker measurements (not human
# measurement); exact right chart frame IDs and mm, no raw asset geometry.
FRAMES=tuple(range(8,20))
KNEE=tuple(map(Q,("94.02759","136.9651","166.479","172.77024","184.69367",
                  "191.03857","178.83664","159.97329","153.70922","137.4309",
                  "111.42267","83.9486")))
OLD_HEM=tuple(map(Q,("186.5992","182.78453","193.20862","205.70063","196.46383",
                     "195.4684","214.18548","216.84394","204.67041","195.80849",
                     "191.27188","192.09737")))
OLD_NEAR=(0,165,321,259,278,0,272,0,13,0,0,0)
FPS=24
HOLD_FRAMES=12  # constructed stationary suffix, not observed GNM motion

# Ours only, SI. Massless inextensible rigid rectangular panels, masses
# at the shared knee hinge and hem; fixture damping at top/second hinge.
L1=Q(1,2);L2=Q(3,10);W=Q(3,50)
M1=.03;M2=.02;GR=9.81;D_TOP=.002;D_HINGE=.001
GAP=Q(8,1000)
YLO=Q(42,100);YHI=Q(44,100)
YMIN=YLO-GAP;YMAX=YHI+GAP
# Finite box projected near knee on upper panel, x footprint +/- 0.02m;
# box depth .02m behind its front. Initial z_front=-18mm (ours).
# Offset relative measured marker without space/time scaling.
FRONT0=Q(-18,1000)
TOPS=tuple(FRONT0+(k-KNEE[0])/1000 for k in KNEE)
BUFFER=Q(1,10**9)  # strict 1nm computational cushion, not relaxed physical gap
EPS_LOG=1e-12  # only analytic-rig numerical consistency, stricter than source 1e-5
MOTION_DETECT=1e-9  # metres; numerical onset discriminator, not real cloth threshold
SUBSTEPS=(16,32)  # same candidate, predeclared refinement
HOLD_T=Q(len(FRAMES)-1,FPS)
END_T=HOLD_T+Q(HOLD_FRAMES,FPS)
EDGES=((0,1),(0,2),(1,2),(1,3),(2,3),(2,4),(3,4),(3,5),(4,5))
FACES=((0,1,2),(1,3,2),(2,3,4),(3,5,4))


def vertices(q):
    # q=tan(theta): panel length exactly L, x width exactly W in
    # mathematical model. Lower row is translated by shared upper hinge.
    y1=float(L1)/math.sqrt(1+q[0]**2);z1=y1*q[0]
    y2=float(L2)/math.sqrt(1+q[1]**2);z2=y2*q[1]
    return tuple((sgn*float(W)/2,y,z) for y,z in ((0,0),(y1,z1),(y1+y2,z1+z2)) for sgn in (-1,1))


def norm(a):
    return math.sqrt(sum(x*x for x in a))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def metrics(q):
    p=vertices(q)
    return ([norm(sub(p[i],p[j])) for i,j in EDGES],
            [norm(cross(sub(p[b],p[a]),sub(p[c],p[a]))) for a,b,c in FACES])


REST_EDGE,REST_AREA=metrics((0.,0.))


def material_residual(q):
    e,a=metrics(q)
    assert vertices(q)[:2]==vertices((0.,0.))[:2]  # fixed top row
    return max(abs(math.log(x/y)) for x,y in zip(e,REST_EDGE,strict=True)),max(
        abs(math.log(x/y)) for x,y in zip(a,REST_AREA,strict=True))


def mass_angle(q):
    th1,th2=map(math.atan,q)
    a=(M1+M2)*float(L1)**2
    b=M2*float(L1*L2)*math.cos(th1-th2)
    c=M2*float(L2)**2
    return a,b,c


def mass_q(q):
    a,b,c=mass_angle(q)
    j1,j2=(1/(1+x*x) for x in q)
    return a*j1*j1,b*j1*j2,c*j2*j2


def kinetic(q,v):
    a,b,c=mass_q(q)
    return .5*(a*v[0]**2+2*b*v[0]*v[1]+c*v[1]**2)


def acceleration(q,v):
    # Point-mass double pendulum in absolute angles from downward vertical.
    # Transform theta dynamics into q=tan(theta); include Jdot*qdot term.
    th1,th2=map(math.atan,q)
    j1,j2=(1/(1+x*x) for x in q)
    w1,w2=j1*v[0],j2*v[1]
    a,b,c=mass_angle(q)
    ss=M2*float(L1*L2)*math.sin(th1-th2)
    r1=-ss*w2*w2-(M1+M2)*GR*float(L1)*math.sin(th1)-D_TOP*w1+D_HINGE*(w2-w1)
    r2= ss*w1*w1-M2*GR*float(L2)*math.sin(th2)-D_HINGE*(w2-w1)
    det=a*c-b*b
    assert det>0
    a_theta=((c*r1-b*r2)/det,(a*r2-b*r1)/det)
    return tuple((acc+2*x/(1+x*x)**2*vel*vel)/j for acc,x,vel,j in zip(a_theta,q,v,(j1,j2),strict=True))


def bound(b):
    # All face points at y in the expanded obstacle footprint are above
    # its front plus GAP iff q1*y-b >= GAP at both y extrema, provided
    # the lower panel is entirely downstream of YMAX.
    return max((b+GAP+BUFFER)/YMIN,(b+GAP+BUFFER)/YMAX)


def certified_segment(q0,q1,b0,b1,has_box):
    # This proof uses exact represented q endpoints, piecewise linear q
    # path, exact linear box endpoints (no claim about actual GNM body).
    # Panel geometry is rigid-length nonlinear map of q, not linear mesh.
    assert all(math.isfinite(x) for q in (q0,q1) for x in q)
    qs=(Q.from_float(q0[0]),Q.from_float(q1[0]))
    maxq=max(abs(x) for x in qs)
    # y_knee=L1/sqrt(1+q1^2)>expanded y limit => lower panel (always
    # downward in this chart) entirely beyond box expanded footprint.
    if has_box and L1**2 <= YMAX**2*(1+maxq**2):
        raise RuntimeError("HOLD: lower panel may enter projected obstacle; verifier scope exceeded")
    margin=None
    if has_box:
        # For upper panel z=y*q1. Both y limits and time endpoints imply
        # all intermediate material points/time in the fixed expanded
        # region, since q and front are affine within the segment.
        margin=min(y*q-b-GAP for q,b in zip(qs,(b0,b1),strict=True) for y in (YMIN,YMAX))
        if margin<0:
            raise RuntimeError("HOLD: exact represented finite-box support gap below 8 mm")
    rr=[material_residual(q) for q in (q0,q1)]
    er=max(x[0] for x in rr);ar=max(x[1] for x in rr)
    if er>EPS_LOG or ar>EPS_LOG:
        raise RuntimeError("HOLD: rigid panel material numerical consistency failed")
    return margin,er,ar


def split_rise(b0,b1,dt):
    # bound is max of two linear functions. Split at its only possible
    # slope kink; contact drift follows one affine boundary per microstep.
    z0=b0+GAP+BUFFER;z1=b1+GAP+BUFFER
    if z0*z1<0:
        f=-z0/(z1-z0)
        b=b0+(b1-b0)*f
        return [(b0,b,dt*f),(b,b1,dt*(1-f))]
    return [(b0,b1,dt)]


def drift(q,v,dt,b0,b1,has_box):
    # Kick (internal dynamics) then drift linear in generalized coordinates.
    # If unconstrained endpoint would cross the active affine contact,
    # solve the time of first crossing and apply an inelastic impulse
    # in the actual coupled mass matrix. Not an authored phase shift.
    D=float(dt)
    aq=acceleration(q,v)
    u=tuple(vi+D*ai for vi,ai in zip(v,aq,strict=True))
    qfree=tuple(x+D*vi for x,vi in zip(q,u,strict=True))
    if not has_box or qfree[0]>=float(bound(b1)):
        return qfree,u,[(q,qfree,b0,b1,Q(0),Q(1))],None
    c0,c1=map(float,(bound(b0),bound(b1)))
    speed=(c1-c0)/D
    gap0=q[0]-c0
    rel=speed-u[0]
    if gap0<-1e-12 or rel<=0:
        raise RuntimeError("HOLD: inconsistent contact event geometry")
    # Clamp solely tiny roundoff at initial touching, exact support
    # inequalities (without BUFFER) are checked afterwards.
    f=max(0.,min(1.,gap0/(D*rel)))
    hit=tuple(x+f*D*vi for x,vi in zip(q,u,strict=True))
    a,b,c=mass_q(hit);det=a*c-b*b
    inv11=c/det;inv21=-b/det
    impulse=rel/inv11
    assert impulse>0
    plus=(u[0]+inv11*impulse,u[1]+inv21*impulse)
    assert abs(plus[0]-speed)<1e-12
    # Inelastic normal response transfers coupled momentum; work balance
    # at impact is lambda*v_boundary minus dissipated approach energy.
    residual=abs((kinetic(hit,plus)-kinetic(hit,u))-(impulse*speed-.5*impulse*rel))
    if residual>1e-12:
        raise RuntimeError("HOLD: impact work balance mismatch")
    qnext=tuple(x+(1-f)*D*vi for x,vi in zip(hit,plus,strict=True))
    ff=Q.from_float(f)
    bh=b0+(b1-b0)*ff
    return qnext,plus,[(q,hit,b0,bh,Q(0),ff),(hit,qnext,bh,b1,ff,Q(1))],(ff,impulse,residual)


def hem_z(q):
    return vertices(q)[-1][2]


def simulate(mode,nsub):
    q=(0.,0.);v=(0.,0.)
    ts=Q(0)
    impulses=[];mins=[];max_edge=max_area=0.
    im_error=0.
    records=[(ts,q,v)]
    old_frames=[(float(hem_z(q)*1000),0.)]
    common_state=None
    has_box=mode!="no_knee"
    measured=list(TOPS)+[TOPS[-1]]*HOLD_FRAMES
    if mode=="held_final": measured=[TOPS[-1]]*len(measured)
    if mode=="held_initial" or mode=="no_knee": measured=[TOPS[0]]*len(measured)
    for fi,(p0,p1) in enumerate(zip(measured,measured[1:])):
        for si in range(nsub):
            a=p0+(p1-p0)*Q(si,nsub);b=p0+(p1-p0)*Q(si+1,nsub);dt=Q(1,FPS*nsub)
            for b0,b1,dd in split_rise(a,b,dt):
                qn,vn,segs,hit=drift(q,v,dd,b0,b1,has_box)
                for qa,qb,ba,bb,fa,fb in segs:
                    margin,er,ar=certified_segment(qa,qb,ba,bb,has_box)
                    if margin is not None: mins.append(margin)
                    max_edge=max(max_edge,er);max_area=max(max_area,ar)
                    # All endpoints of each affine drift, including impact
                    # split. Keep geometry/quantitative metrics, not fake
                    # sampling of an authored animation offset.
                    records.append((ts+dd*fb,qb,vn))
                if hit:
                    when=ts+dd*hit[0]
                    impulses.append((when,hit[1]))
                    im_error=max(im_error,hit[2])
                ts+=dd;q,v=qn,vn
        if fi+1<len(FRAMES):
            old_frames.append((hem_z(q)*1000,vertices(q)[2][2]*1000))
        if ts==HOLD_T:
            common_state=(q,v)
    assert ts==END_T and common_state is not None
    maxz=max(records,key=lambda r:hem_z(r[1]))
    peak_t,peak_q,_=maxz
    onset=next((t for t,a,_ in records if abs(hem_z(a))>MOTION_DETECT),None)
    first_impulse=impulses[0][0] if impulses else None
    if first_impulse is not None and onset is not None and onset<first_impulse:
        raise RuntimeError("HOLD: pre-contact hem response")
    # No fewer material/contact gates in negative/control runs.
    peak=(float(peak_t),hem_z(peak_q)*1000)
    return dict(mode=mode,substeps_per_input_frame=nsub,
                segment_end_records=len(records),impact_count=len(impulses),
                first_contact_seconds=float(first_impulse) if first_impulse is not None else None,
                first_detectable_hem_seconds=float(onset) if onset is not None else None,
                max_hem_z_mm=max(hem_z(a)*1000 for _,a,_ in records),
                min_hem_z_mm=min(hem_z(a)*1000 for _,a,_ in records),
                hem_peak_seconds_and_mm=peak,hem_peak_at_record_boundary=peak_t in (0,END_T),
                total_positive_generalized_impulse=sum(x[1] for x in impulses),
                max_impulse_work_balance_error=im_error,
                minimum_exact_support_gap_mm=float(GAP+min(mins))*1000 if mins else None,
                max_edge_abs_log_ratio=max_edge,max_area_abs_log_ratio=max_area,
                common_suffix_start_state_q_and_velocity=common_state,
                common_suffix_start_hem_mm=hem_z(common_state[0])*1000,
                final_state=(q,v),final_hem_mm=hem_z(q)*1000,
                input_frame_hem_and_knee_shift_mm=old_frames)


def report():
    start=time.perf_counter()
    coarse=simulate("driven",SUBSTEPS[0]);fine=simulate("driven",SUBSTEPS[1])
    controls=[simulate(m,SUBSTEPS[0]) for m in ("no_knee","held_initial","held_final")]
    for neg in controls:
        assert neg["impact_count"]==0 and neg["first_detectable_hem_seconds"] is None
        assert neg["max_hem_z_mm"]==neg["min_hem_z_mm"]==0
    knee_idx=max(range(len(KNEE)),key=lambda i:KNEE[i]);old_idx=max(range(len(OLD_HEM)),key=lambda i:OLD_HEM[i])
    knee_peak_t=Q(knee_idx,FPS)
    diff_t=abs(coarse["hem_peak_seconds_and_mm"][0]-fine["hem_peak_seconds_and_mm"][0])
    diff_mm=abs(coarse["hem_peak_seconds_and_mm"][1]-fine["hem_peak_seconds_and_mm"][1])
    # Declared numerical convergence discriminator only: within one input
    # sampling interval and <=1 mm between same fixture time refinements.
    # Zero chosen real-cloth phases or properties inferred.
    consistent=diff_t<=1/FPS and diff_mm<=1
    delays=[r["hem_peak_seconds_and_mm"][0]-float(knee_peak_t) for r in (coarse,fine)]
    causal=(all(r["impact_count"]>0 and r["first_detectable_hem_seconds"] is not None
                and not r["hem_peak_at_record_boundary"] for r in (coarse,fine))
            and all(d>0 for d in delays)
            and all(abs(r["common_suffix_start_hem_mm"])>MOTION_DETECT*1000 for r in (coarse,fine)))
    decision=("REDUCED CAUSAL FIXTURE PASS" if consistent and causal else
              "HOLD: causal fixture or numerical convergence not demonstrated")
    return {"decision":decision,"actual_chiton":"HOLD: unknown material, pins, exact body contact, true between-frame motion and pre-existing invalid mesh",
            "source":"ea376 existing computed right kneecap + old hem side markers; mm; not measured human fabric",
            "source_frame_ids":FRAMES,"knee_sagittal_mm":[str(x) for x in KNEE],
            "old_hem_sagittal_mm":[str(x) for x in OLD_HEM],"old_incoming_below8_counts":OLD_NEAR,
            "observed_window_knee_peak_frame":FRAMES[knee_idx],
            "old_marker_peak_frame_in_same_window":FRAMES[old_idx],
            "old_marker_peak_difference_seconds":str(Q(old_idx-knee_idx,FPS)),
            "declared_fixture":{"panel_lengths_m":[str(L1),str(L2)],"width_m":str(W),"masses_kg":[M1,M2],
                                "gravity_m_s2":GR,"damping_Nms":[D_TOP,D_HINGE],
                                "box_y_m":[str(YLO),str(YHI)],"box_x_m":["-1/50","1/50"],"box_depth_m":"1/50",
                                "initial_front_m":str(FRONT0),"gap_m":str(GAP),"numerical_buffer_m":str(BUFFER),
                                "hold_suffix_frames":HOLD_FRAMES,"substeps":SUBSTEPS},
            "coarse":coarse,"fine":fine,"negative_controls":controls,
            "hem_peak_after_input_peak_seconds":delays,
            "refinement_peak_time_difference_seconds":diff_t,"refinement_peak_amplitude_difference_mm":diff_mm,
            "refinement_check_consistent":consistent,"seconds":time.perf_counter()-start}


if __name__=="__main__":
    try:
        result=report()
    except (RuntimeError,AssertionError,ArithmeticError) as e:
        print(json.dumps({"decision":"HOLD","reason":str(e),
                          "actual_chiton":"HOLD: reduced fixture does not solve the actual garment"},indent=2))
        raise
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
