"""A fixed, continuous-curvature line-to-arc design for one checked clip.

Geometry and continuity are evaluated before the existing world-fixed-foot
IK diagnostic. The measured source samples are not edited or retimed.
A declared monotone Hermite station interpolation is an additional design
witness, not new captured motion and not used to resample the actor.
"""
from __future__ import annotations
import math
import numpy as np

from .hold_curved_support_ik import diagnose_curve_ik
from .hold_constrained_retarget_diagnostic import _source_frames
from .hold_support_transfer_diagnostic import FIRST,LAST
from .hold_gnm_transfer_diagnostic import _yaw_matrix
from .hold_world_route_diagnostic import horizontal_origin
from .retarget_math_prototype import RetargetError

LINE_M=.10
RAMP_M=.15
RADIUS_M=1.5
MAX_DISTANCE_M=.75
YAW_CAP_RAD_S=1.5
SPEED_CAP_M_S=1.4
LATERAL_ACCEL_CAP=1.5


class SmoothEntryGeometry:
    """Unit-speed centerline, zero -> smoothly increasing -> fixed curvature.

    On ramp 0<=u<=1, k=kmax*(3u²-2u³) and heading=kmax*L*(u³-.5u⁴).
    Hence k and its first derivative match both adjacent pieces. Centerline
    position/tangent/curvature and the associated heading derivative are
    continuous; no instantaneous turn at the line-to-arc boundary.
    """
    def __init__(self):
        self.line=LINE_M;self.ramp=RAMP_M;self.radius=RADIUS_M
        self.k=1./self.radius;self.end=self.line+self.ramp
        self.length=MAX_DISTANCE_M
        self.settings={"yaw_rate_rad_s":YAW_CAP_RAD_S,"lateral_accel_mps2":LATERAL_ACCEL_CAP}
        self.nodes,self.weights=np.polynomial.legendre.leggauss(24)
        self.end_xz=self._ramp_position(1.)
        self.end_heading=.5*self.k*self.ramp

    def _uheading(self,u):
        return self.k*self.ramp*(u**3-.5*u**4)

    def _ramp_position(self,u,nodes=None,weights=None):
        nd=self.nodes if nodes is None else nodes
        wt=self.weights if weights is None else weights
        a=.5*u*(nd+1.)
        t=self._uheading(a)
        return np.array([.5*u*self.ramp*np.dot(wt,np.sin(t)),
                         self.line+.5*u*self.ramp*np.dot(wt,np.cos(t))])

    def _ramp_state(self,u):
        heading=float(self._uheading(u))
        k=self.k*(3*u*u-2*u**3)
        dk=self.k/self.ramp*(6*u-6*u*u)
        return self._ramp_position(u),heading,float(k),float(dk)

    def _arc_state(self,d):
        h=self.end_heading+self.k*d
        xz=self.end_xz+np.array([(math.cos(self.end_heading)-math.cos(h))/self.k,
                                (math.sin(h)-math.sin(self.end_heading))/self.k])
        return xz,h,self.k,0.

    def differential(self,s):
        s=float(s)
        if not math.isfinite(s) or not 0.<=s<=self.length:
            raise ValueError("station outside fixed illustrative design")
        if s<=self.line:return np.array([0.,s]),0.,0.,0.
        if s<=self.end:return self._ramp_state((s-self.line)/self.ramp)
        return self._arc_state(s-self.end)

    def at_distance(self,s):
        p,h,k,dk=self.differential(s)
        return {"position":[float(p[0]),0.,float(p[1])],"distance_m":float(s),
                "heading_rad":h,"curvature_rad_per_m":k,"curvature_derivative_rad_per_m2":dk}

    def join_continuity(self):
        """Direct evaluation of the *two separate formulas* at each join."""
        line=(np.array([0.,self.line]),0.,0.,0.)
        before=self._ramp_state(0.)
        end=self._ramp_state(1.)
        arc=self._arc_state(0.)
        independent=np.polynomial.legendre.leggauss(48)
        quad=float(max(np.max(np.abs(self._ramp_position(u)-
                            self._ramp_position(u,*independent))) for u in np.linspace(0.,1.,17)))
        out=[]
        for a,b,station in ((line,before,self.line),(end,arc,self.end)):
            p=np.asarray(a[0]);q=np.asarray(b[0])
            tangent_a=np.array([math.sin(a[1]),math.cos(a[1])])
            tangent_b=np.array([math.sin(b[1]),math.cos(b[1])])
            out.append({"station_m":station,"position_jump_m":float(np.linalg.norm(q-p)),
                "heading_jump_rad":abs(a[1]-b[1]),"unit_tangent_jump":float(np.linalg.norm(tangent_a-tangent_b)),
                "curvature_before_after_rad_per_m":[a[2],b[2]],
                "curvature_jump_rad_per_m":abs(a[2]-b[2]),
                "curvature_derivative_jump_rad_per_m2":abs(a[3]-b[3])})
        if quad>1e-11 or any(max(j["position_jump_m"],j["unit_tangent_jump"],
                j["curvature_jump_rad_per_m"],j["curvature_derivative_jump_rad_per_m2"])>1e-10 for j in out):
            raise RetargetError("fixed geometry continuity oracle failed")
        return {"joins":out,"independent_24_vs_48_point_quadrature_max_m":quad,
                "max_curvature_rad_per_m":self.k,"minimum_radius_m":self.radius,
                "continuous_unit_tangent_and_curvature":True,
                "continuous_curvature_derivative":True}


def make_smooth_entry():
    g=SmoothEntryGeometry()
    # The existing IK diagnostic consumes only arc-relative station limits,
    # cap and radius; this explicit static geometry is not a RouteTrajectory
    # or an independent planner clock, and changes neither implementation.
    cap=min(SPEED_CAP_M_S,math.sqrt(LATERAL_ACCEL_CAP*RADIUS_M),YAW_CAP_RAD_S*RADIUS_M)
    return g,{"kind":"fixed_smooth_entry_ours","s0":0.,"s1":g.length,
              "radius_m":g.radius,"cap":cap}


def _station_witness(stations,dt):
    """C1 monotone Hermite witness through exactly the measured stations.

    Shared harmonic interior slopes and one-sided boundary secants.
    Derivative extrema per cubic are evaluated analytically; no velocity
    clipping and no changes to measured source sample positions or clock.
    """
    s=np.asarray(stations,dtype=np.float64)
    if (s.ndim!=1 or not 3<=len(s)<=128 or not np.isfinite(s).all()
            or not math.isfinite(dt) or dt<=0 or np.any(np.diff(s)<=0.)):
        raise ValueError("expected finite increasing original stations")
    d=np.diff(s)/dt
    m=np.empty_like(s);m[0]=d[0];m[-1]=d[-1]
    m[1:-1]=2*d[:-1]*d[1:]/(d[:-1]+d[1:])
    qa=-6*d+3*m[:-1]+3*m[1:]
    qb=6*d-4*m[:-1]-2*m[1:]
    qc=m[:-1]
    def velocity(i,u):return float((qa[i]*u+qb[i])*u+qc[i])
    sl=[]
    for i in range(len(d)):
        u=[0.,1.]
        if abs(qa[i])>1e-15:
            at=-qb[i]/(2*qa[i])
            if 0.<at<1.:u.append(float(at))
        sl.extend(velocity(i,t) for t in u)
    lo=min(sl);hi=max(sl)
    endpoint_jump=max(abs(velocity(i,1.)-velocity(i+1,0.)) for i in range(len(d)-1))
    enderr=max(abs(velocity(i,1.)-m[i+1]) for i in range(len(d)))
    if lo<=0 or endpoint_jump>1e-10 or enderr>1e-10:raise RetargetError("monotone C1 station witness failed")
    def pos(i,u):
        return float(s[i]+dt*(qc[i]*u+.5*qb[i]*u*u+qa[i]*u**3/3.))
    reconstruction=max(abs(pos(i,1.)-s[i+1]) for i in range(len(d)))
    if reconstruction>1e-11:raise RetargetError("witness changed original station sample")
    def at_station(x):
        if not s[0]<x<s[-1]:raise ValueError("join not inside original source window")
        i=min(len(s)-2,int(np.searchsorted(s,x,side="right")-1))
        a,b=0.,1.
        for _ in range(50):
            u=.5*(a+b)
            if pos(i,u)<x:a=u
            else:b=u
        u=.5*(a+b)
        return (i+u)*dt,velocity(i,u),i,u
    return {"peak_m_s":float(hi),"minimum_m_s":float(lo),"measured_secant_peak_m_s":float(d.max()),
            "sample_reconstruction_max_m":float(reconstruction),
            "speed_jump_internal_source_ticks_m_s":float(endpoint_jump)},at_station


def preflight_design(source_projection,dt):
    g,region=make_smooth_entry()
    geometry=g.join_continuity()
    witness,at=_station_witness(source_projection,dt)
    peak=witness["peak_m_s"];yaw_bound=peak*g.k;lateral_bound=peak**2*g.k
    if peak>region["cap"]+1e-12 or yaw_bound>g.settings["yaw_rate_rad_s"]+1e-12 or lateral_bound>LATERAL_ACCEL_CAP+1e-12:
        raise RetargetError("continuous station-witness speed/curvature cap exceeded; no clipping")
    for j in geometry["joins"]:
        sec,v,i,u=at(j["station_m"])
        kb,ka=j["curvature_before_after_rad_per_m"]
        # A C1 root/source-station witness and continuous k imply
        # continuous theta_dot=k*s_dot at the exact join.
        j.update(witness_elapsed_time_s=sec,bracket_original_source_frames=[FIRST+i,FIRST+i+1],
                 bracket_fraction=u,witness_station_velocity_m_s=v,
                 yaw_rate_before_after_rad_s=[kb*v,ka*v],
                 yaw_rate_jump_rad_s=abs((kb-ka)*v))
    return {"geometry_ours":{"line_length_m":LINE_M,"ramp_length_m":RAMP_M,
                "final_radius_m":RADIUS_M,"speed_cap_m_s":region["cap"],"yaw_cap_rad_s":YAW_CAP_RAD_S},
            "continuity":geometry,"declared_station_interpolator":witness,
            "max_analytic_yaw_speed_bound_rad_s":yaw_bound,
            "max_analytic_centerline_lateral_acceleration_bound_m_s2":lateral_bound,
            "interpolation_is_not_new_measurement_or_pose_resampling":True,
            "actual_source_between_tick_velocity_unmeasured":True,
            "source_speed_or_time_clipped":False}


def diagnose_smooth_entry(clip,asset):
    data=_source_frames(clip,asset,"right")
    roots=data["root"][FIRST:LAST+1]
    q=(roots-horizontal_origin(roots[0]))@_yaw_matrix(data["yaw"])
    # Design continuity and source-speed witnesses before the actual IK.
    pre=preflight_design(q[:,2],clip.frame_time_s)
    r=diagnose_curve_ik(clip,asset,turn=1,geometry_factory=make_smooth_entry)
    r["curve_entry_preflight"]=pre
    r["no_inferred_contact_in_unknown"]=True
    r["production_route_or_full_gait_accepted"]=False
    return r
