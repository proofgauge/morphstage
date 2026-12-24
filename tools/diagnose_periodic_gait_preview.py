"""One actual source periodic gait preview; no rendered or production walk."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.scene import load_scene
from lib.lbs import linear_blend_skin
from lib.motion import empty_pose,pose_corrective_weights,SIGN
from lib.walk_ik import _rx,_align,solve_two_bone,MAX_KNEE,FLOOR,CLEARANCE
from lib.world_ik_bridge_preview import prepare_legs,LEG_END_MARGIN_M
from lib.world_pelvis_roll_preview import rolled_attachment,MAX_ROLL_DEG
from diagnose_world_ik_bridge import profile_morphs
from diagnose_world_roll_reach import legacy_height_band,roll_geometry

SIDES=("left","right")
CADENCE_HZ=1.85
AVERAGE_SPEED_MPS=1.2
STEP_M=AVERAGE_SPEED_MPS/CADENCE_HZ
PERIOD_S=2/CADENCE_HZ
STRIDE_M=2*STEP_M
TOE_OFF=.60
HEEL_FLAT=.10
HEEL_RISE=.42
MAX_LATERAL_M=.028
CONTACT_TOL=1e-6
FLOOR_TOL=2e-5
MAX_ITERATIONS=10


def smooth(u):
    return u**3*(10+u*(-15+6*u))


def periodic_command(time_s,side,offset,flat_pitch,x):
    """Periodic material reference lattice; only cycle translation changes."""
    if side not in SIDES or not math.isfinite(time_s):raise ValueError("Invalid periodic foot time")
    phase_offset=0. if side=="left" else .5
    absolute=time_s/PERIOD_S+phase_offset
    slot=math.floor(absolute+1e-12);phase=max(0.,absolute-slot)
    station=STEP_M/2+STRIDE_M*(slot-phase_offset)
    if phase<=TOE_OFF:
        if phase<=HEEL_FLAT:
            pitch=math.radians(-12)*(1-smooth(phase/HEEL_FLAT));toe=0.
            mode="heel"
        elif phase<HEEL_RISE:
            pitch=toe=0.;mode="flat"
        else:
            pitch=math.radians(20)*smooth((phase-HEEL_RISE)/(TOE_OFF-HEEL_RISE));toe=-pitch;mode="toe"
        rise=0.
    else:
        u=(phase-TOE_OFF)/(1-TOE_OFF);w=smooth(u)
        station+=STRIDE_M*w
        pitch=(1-w)*math.radians(20)+w*math.radians(-12)
        toe=(1-w)*math.radians(-20)
        rise=CLEARANCE*64*u**3*(1-u)**3
        mode="swing"
    off=offset(pitch,toe)[0]
    origin=np.array([x,0.,station],np.float64)
    ankle=origin+off+np.array([0.,rise,0.])
    return {"mode":mode,"phase":phase,"origin":origin,"ankle":ankle,"rise":rise,
            "foot_rotation":_rx(flat_pitch+pitch),"toe_rotation":_rx(flat_pitch+pitch+toe)}


def pelvis_matrix(roll):
    a=math.radians(roll);c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])


def root_grid(g,bind_hips,band):
    ys=np.linspace(band[0],band[1],max(1,math.ceil((band[1]-band[0])/.002))+1)
    angles=np.linspace(-MAX_ROLL_DEG,MAX_ROLL_DEG,43)
    xs=np.linspace(-MAX_LATERAL_M,MAX_LATERAL_M,9)
    xx,yy,aa=np.meshgrid(xs,ys,angles,indexing="ij")
    xyz=np.column_stack((xx.ravel(),yy.ravel(),aa.ravel()))
    attachments={}
    for side in SIDES:
        hip=np.stack([rolled_attachment(bind_hips,g[side]["hip"],float(a)) for a in angles])
        attachments[side]=np.broadcast_to(hip[None,None,:,:],xx.shape+(3,)).reshape(-1,3)
    return xyz,attachments


def root_options(grid,hip,legs,commands,t):
    """Sample-based exact two-leg max/min reach and periodic root endpoints."""
    n=len(grid);lo=np.zeros(n);hi=np.full(n,STRIDE_M)
    centers=[];inner=[]
    for side in SIDES:
        g=legs[side];ankle=commands[side]["ankle"]
        d=hip[side][:,:2]+grid[:,:2]-ankle[:2]
        h2=np.sum(d*d,axis=1)
        a,b=g["lengths"]
        upper=(a+b-LEG_END_MARGIN_M)**2-h2
        center=ankle[2]-hip[side][:,2]
        radius=np.sqrt(np.maximum(0.,upper))
        lo=np.maximum(lo,center-radius);hi=np.minimum(hi,center+radius)
        lo=np.where(upper<0,np.inf,lo)
        low_d2=a*a+b*b+2*a*b*math.cos(math.radians(MAX_KNEE))
        centers.append(center);inner.append(np.sqrt(np.maximum(0.,low_d2-h2)))
    if abs(t)<1e-12:lo=np.maximum(lo,0.);hi=np.minimum(hi,0.)
    if abs(t-PERIOD_S)<1e-12:lo=np.maximum(lo,STRIDE_M);hi=np.minimum(hi,STRIDE_M)
    valid=np.flatnonzero(lo<=hi+1e-10)
    if not len(valid):return None
    z_nom=AVERAGE_SPEED_MPS*t
    # A deterministic finite root point per grid candidate; also inner
    # interval endpoints, so maximum knee flex does not silently clip.
    z=np.stack([np.clip(z_nom,lo[valid],hi[valid]),lo[valid],hi[valid],
                centers[0][valid]-inner[0][valid],centers[0][valid]+inner[0][valid],
                centers[1][valid]-inner[1][valid],centers[1][valid]+inner[1][valid]],axis=1)
    ok=(z>=lo[valid,None]-1e-10)&(z<=hi[valid,None]+1e-10)
    for center,radius in zip(centers,inner,strict=True):
        ok &= np.abs(z-center[valid,None])+1e-10>=radius[valid,None]
    i,j=np.nonzero(ok)
    if not len(i):return None
    k=valid[i];selected=z[i,j]
    # Nearest authored nominal progression and old center band; this is
    # per-frame selection ONLY, not accepted continuous gait optimization.
    y_nom=float((grid[:,1].min()+grid[:,1].max())/2)
    cost=(selected-z_nom)**2+(grid[k,1]-y_nom)**2+grid[k,0]**2+(.02*grid[k,2]/MAX_ROLL_DEG)**2
    best=int(np.argmin(cost));row=int(k[best])
    return {"root":np.array([grid[row,0],grid[row,1],selected[best]],np.float64),
            "roll":float(grid[row,2]),"root_candidate_count":len(i),"geometry_count":len(valid)}


def euler_xyz_degrees(r):
    """Inverse of existing Rz Ry Rx, reject unsupported singular decomposition."""
    sy=float(np.clip(-r[2,0],-1.,1.))
    ry=math.asin(sy)
    if abs(math.cos(ry))<1e-8:raise ValueError("Singular local rotation")
    rx=math.atan2(float(r[2,1]),float(r[2,2]))
    rz=math.atan2(float(r[1,0]),float(r[0,0]))
    return np.degrees([rx,ry,rz])


def rig_values(name,r):
    e=euler_xyz_degrees(r)
    signs=SIGN.get(name,(1.,1.,1.))
    return [float(x/sign) if sign else float(x) for x,sign in zip(e,signs,strict=True)]


def actual_frame(asset,bind,legs,refs,morphs,commands,choice):
    """True actual posed-source LBS and pose corrective; fixed root during solve."""
    names=asset["manifest"]["jointNames"]
    hips=bind[names.index("hips")].astype(np.float64)
    root=choice["root"];p=pelvis_matrix(choice["roll"])
    ankles={s:commands[s]["ankle"].copy() for s in SIDES}
    # Per-source subset retains the same arithmetic and original morph,
    # corrective and skin rows, without generating/rendering the whole body.
    subsets={s:{"positions":asset["positions"][legs[s]["ids"]],
                "morphs":{k:v[legs[s]["ids"]] for k,v in asset["morphs"].items()},
                "correctives":{k:v[legs[s]["ids"]] for k,v in asset["correctives"].items()}} for s in SIDES}
    max_error=math.inf
    for iteration in range(MAX_ITERATIONS+1):
        joints=(bind-hips)@p.T+hips+root
        rotations=np.broadcast_to(p,(len(bind),3,3)).copy()
        pose=empty_pose();rom_violations=[];local_angles={}
        for side in SIDES:
            g=legs[side];c=commands[side]
            hi,ki,ai,ti=g["chain"]
            h=joints[hi];ankle=ankles[side]
            knee,flex=solve_two_bone(h,ankle,*g["lengths"],pole=p@np.array([0.,0.,1.]))
            upper=_align(p@(g["knee"]-g["hip"]),knee-h)@p
            lower=_align(p@(g["ankle"]-g["knee"]),ankle-knee)@p
            fr,tr=c["foot_rotation"],c["toe_rotation"]
            joints[ki]=knee;joints[ai]=ankle;joints[ti]=ankle+fr@(g["toe"]-g["ankle"])
            rotations[hi],rotations[ki],rotations[ai],rotations[ti]=upper,lower,fr,tr
            for key,local in (("leg",p.T@upper),("knee",upper.T@lower),("foot",lower.T@fr)):
                name=side+"_"+key;values=rig_values(name,local);local_angles[name]=values
                limits=asset["rig"]["rom"][name]
                for channel,v in zip(("flex","yaw","roll"),values,strict=True):
                    low,high=limits[channel]
                    if not low-1e-5<=v<=high+1e-5:rom_violations.append({"joint":name,"channel":channel,"value_deg":v,"limits_deg":[low,high]})
            pose.joint(side+"_leg").flex=local_angles[side+"_leg"][0]
            pose.joint(side+"_knee").flex=flex
            if abs(np.linalg.norm(knee-h)-g["lengths"][0])>1e-7 or abs(np.linalg.norm(ankle-knee)-g["lengths"][1])>1e-7:
                raise RuntimeError("Actual segment length changed")
        corr=pose_corrective_weights(pose)
        metrics={};correction={}
        for side in SIDES:
            g=legs[side];c=commands[side];ref=refs[side]
            pos=apply_morphs(subsets[side],morphs,corr)
            points=linear_blend_skin(pos,bind.astype(np.float32),g["skin_index"],g["skin_weight"],joints.astype(np.float32),rotations.astype(np.float32)).astype(np.float64)
            i=int(np.argmin(points[:,1]));actual=points[i]
            if c["mode"]=="swing":
                delta=np.array([0.,max(0.,FLOOR+c["rise"]-actual[1]),0.])
            else:
                target=c["origin"]+ref["flat_relative"][i];target[1]=FLOOR
                delta=target-actual
            correction[side]=delta
            region=next((key for key,mask in ref["neutral_regions"].items() if mask[i]),"other")
            metrics[side]={"mode":c["mode"],"phase":c["phase"],"floor_gap_m":float(actual[1]-FLOOR),
                           "contact_residual_m":float(np.linalg.norm(delta)),"lowest_region_proxy":region,
                           "actual_toe_weight":float(ref["toe_weight"][i]),
                           "actual_toe_distal_m":float(g["rest_points"][i,2]-g["toe"][2]),
                           "mid_swing":bool(c["mode"]=="swing" and .35<=(c["phase"]-TOE_OFF)/(1-TOE_OFF)<=.65)}
        max_error=max(float(np.linalg.norm(v)) for v in correction.values())
        if max_error<=CONTACT_TOL:
            return {"metrics":metrics,"rom_violations":rom_violations,"local_angles":local_angles,
                    "iterations":iteration,"residual_m":max_error,"joints":joints}
        if iteration<MAX_ITERATIONS:
            for side in SIDES:ankles[side]+=correction[side]
    raise ValueError(f"Actual periodic weighted contact did not converge: {max_error:.9g} m")


def diagnostic(asset,morphs,rest,bind,band):
    g=prepare_legs(asset,rest,bind)
    offsets={};refs={};lateral={}
    for side in SIDES:
        fun,ref=roll_geometry(asset,g[side],bind,include_semantics=True,include_reference=True)
        offsets[side]=fun;refs[side]=ref
        lateral[side]=float(g[side]["hip"][0]-fun(0.,0.)[0][0])
    hips=bind[asset["manifest"]["jointNames"].index("hips")]
    grid,hip=root_grid(g,hips,band)
    times=np.linspace(0,PERIOD_S,math.ceil(PERIOD_S*120)+1)
    geometry_fail=[];dynamic_fail=[];frame_records=[];rom_count=0;rom_examples=[]
    semantic={s:{"toe_count":0,"old_toe_proxy_count":0,"actual_anatomic_toe_count":0,"heel_count":0,"heel_proxy_count":0,
                 "mid_swing_count":0,"floor_min_m":math.inf,"stance_floor_abs_max_m":0.,
                 "mid_swing_min_m":math.inf,"max_active_residual_m":0.} for s in SIDES}
    start=time.perf_counter()
    for t0 in times:
        t=float(t0)
        commands={s:periodic_command(t,s,offsets[s],refs[s]["flat_pitch"],lateral[s]) for s in SIDES}
        choice=root_options(grid,hip,g,commands,t)
        if choice is None:
            geometry_fail.append(t);frame_records.append(None);continue
        try:
            frame=actual_frame(asset,bind,g,refs,morphs,commands,choice)
        except ValueError as e:
            dynamic_fail.append({"time_s":t,"error":str(e)});frame_records.append(None);continue
        frame_records.append((t,choice["root"].copy(),choice["roll"],frame["joints"].copy()))
        rom_count+=len(frame["rom_violations"])
        if frame["rom_violations"] and len(rom_examples)<8:
            rom_examples.append({"time_s":t,"violations":frame["rom_violations"][:6]})
        for s,m in frame["metrics"].items():
            q=semantic[s];q["floor_min_m"]=min(q["floor_min_m"],m["floor_gap_m"])
            q["max_active_residual_m"]=max(q["max_active_residual_m"],m["contact_residual_m"])
            if m["mode"]!="swing":q["stance_floor_abs_max_m"]=max(q["stance_floor_abs_max_m"],abs(m["floor_gap_m"]))
            if m["mode"]=="toe":
                q["toe_count"]+=1;q["old_toe_proxy_count"]+=int(m["lowest_region_proxy"]=="toe")
                q["actual_anatomic_toe_count"]+=int(m["actual_toe_weight"]>=.5 and m["actual_toe_distal_m"]>=0.)
            if m["mode"]=="heel":
                q["heel_count"]+=1;q["heel_proxy_count"]+=int(m["lowest_region_proxy"]=="heel")
            if m["mid_swing"]:
                q["mid_swing_count"]+=1;q["mid_swing_min_m"]=min(q["mid_swing_min_m"],m["floor_gap_m"])
    valid=[r for r in frame_records if r is not None]
    body_proxy={s:{"actual_thigh_shank_m":sum(g[s]["lengths"]),
                    "actual_bind_hip_to_morphed_floor_proxy_m":float(g[s]["hip"][1]-g[s]["base"][1]),
                    "step_to_joint_chain_ratio":STEP_M/sum(g[s]["lengths"])} for s in SIDES}
    for q in semantic.values():
        for k,v in q.items():
            if isinstance(v,float) and not math.isfinite(v):q[k]=None
    adjacent=[(a,b) for a,b in zip(frame_records,frame_records[1:]) if a is not None and b is not None]
    continuity={"all_frames_actual_solve":len(valid)==len(times),"adjacent_success_pairs":len(adjacent)}
    if adjacent:
        velocities=[(b[1]-a[1])/(b[0]-a[0]) for a,b in adjacent]
        continuity.update({"root_z_speed_min_mps":min(float(v[2]) for v in velocities),
                           "root_z_speed_max_mps":max(float(v[2]) for v in velocities),
                           "root_roll_rate_max_deg_s":max(abs(b[2]-a[2])/(b[0]-a[0]) for a,b in adjacent),
                           "root_y_rate_max_mps":max(abs(v[1]) for v in velocities)})
    if len(valid)==len(times):
        first,last=valid[0],valid[-1]
        continuity["translated_seam_joint_max_m"]=float(np.linalg.norm(last[3]-first[3]-[0.,0.,STRIDE_M],axis=1).max())
    return {"period_s":PERIOD_S,"cadence_steps_per_s":CADENCE_HZ,"mean_speed_mps":AVERAGE_SPEED_MPS,
            "step_length_m":STEP_M,"stride_m":STRIDE_M,"body_proxies":body_proxy,
            "legacy_root_height_offset_band_m":list(band),"root_grid_size":len(grid),"frames":len(times),
            "geometry_fail_count":len(geometry_fail),"geometry_fail_first_s":geometry_fail[:8],
            "actual_dynamic_fail_count":len(dynamic_fail),"actual_dynamic_first_failures":dynamic_fail[:8],
            "actual_contact_converged_frames":len(valid),"actual_local_rom_violation_count":rom_count,
            "actual_first_rom_violations":rom_examples,"contact_semantic":semantic,"continuity_diagnostic":continuity,
            "root_y_observed_min_m":min(float(r[1][1]) for r in valid) if valid else None,
            "root_y_observed_max_m":max(float(r[1][1]) for r in valid) if valid else None,
            "seconds":time.perf_counter()-start,
            "limits":"one nominal periodic reference, root grid independently sampled, both true weighted feet/ROM only. No continuity optimization/contact force, no whole body/cloth/gait acceptance."}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--local-only",action="store_true")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral");args=p.parse_args()
    if not args.local_only:p.error("Explicit local-only use required")
    asset=load_gnm_asset()
    if asset["manifest"].get("sourceWeightsSha256")!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Original verified GNM Body v4 required")
    scene=load_scene(ROOT/"presets/studio_turntable.json")
    morphs=profile_morphs(asset,"default",scene["character"]["morphs"]);rest=apply_morphs(asset,morphs);bind=asset["joint_bind"]
    if args.bind=="fitted":
        from lib.gnm_io import apply_joint_morphs
        if not asset.get("joint_morphs"):raise ValueError("Exact independent joint-aware pack required")
        bind=apply_joint_morphs(asset,morphs)
    band=legacy_height_band(asset,morphs,bind,scene)
    result=diagnostic(asset,morphs,rest,bind,band)
    print("PERIODIC_GAIT_PREVIEW "+json.dumps({"bind":args.bind,**result},allow_nan=False,separators=(",",":")),flush=True)


if __name__=="__main__":main()
