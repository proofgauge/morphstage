"""Bounded sampled actual-source stance/angle/height feasibility search.

One straight authored route. Fixed sole station candidates; continuous
bounded roll/root-height witness if feasible. Not a dynamic gait solver.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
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
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_ik_bridge_preview import prepare_legs,LEG_END_MARGIN_M
from lib.world_pelvis_roll_preview import rolled_attachment,MAX_ROLL_DEG
from lib.walk_ik import MAX_KNEE
from diagnose_world_ik_bridge import profile_morphs
from diagnose_world_roll_reach import legacy_height_band,roll_geometry,LeadingStraightPlan,scheduled_roll
from diagnose_world_stance_intervals import stance_intervals

SIDES=("left","right")
ANGLES=np.linspace(-MAX_ROLL_DEG,MAX_ROLL_DEG,85)
CENTER=42
LEGACY_PERIOD=1.08
ROLL_RATE_DEG_S=2*math.pi*MAX_ROLL_DEG/LEGACY_PERIOD
SMOOTH_RATE_FACTOR=1.875
STATION_GRID_M=.005
MAX_CANDIDATES=64
MAX_STATES=30000
MAX_HISTORY_STATES=1000000
MAX_TRANSITIONS=6000000
TOL=1e-10


def merge_intervals(items):
    """Merge true overlaps only, not a convex hull over incompatible gaps."""
    out=[]
    for lo,hi in sorted(items):
        if lo>hi+TOL:continue
        if not out or lo>out[-1][1]+TOL:out.append((lo,hi))
        else:out[-1]=(out[-1][0],max(out[-1][1],hi))
    return out


def intersect_sets(a,b):
    return merge_intervals((max(x,u),min(y,v)) for x,y in a for u,v in b if max(x,u)<=min(y,v)+TOL)


def _candidate_stations(intervals,original):
    points=[]
    for lo,hi in intervals:
        count=max(1,math.ceil((hi-lo)/STATION_GRID_M))
        points.extend(np.linspace(lo,hi,count+1))
        points.append(np.clip(original,lo,hi))
    return np.unique(np.asarray(points,np.float64))


def _bounds(hip,off,root,x,station,leg,band):
    """Full upper-branch knee-range root height interval for sample/anchor."""
    d=hip+root-off-np.array([x,0.,station])
    h2=float(d[0]**2+d[2]**2)
    a,b=leg["lengths"];max_d=a+b-LEG_END_MARGIN_M
    if h2>max_d**2:return None
    min_d2=a*a+b*b+2*a*b*math.cos(math.radians(MAX_KNEE))
    lo=max(band[0],-d[1]+math.sqrt(max(0.,min_d2-h2)))
    hi=min(band[1],-d[1]+math.sqrt(max(0.,max_d**2-h2)))
    return (lo,hi) if lo<=hi+TOL else None


def _samples(plan):
    regular=[i/120 for i in range(math.floor(plan.route.duration_s*120)+1)]
    boundary=[plan.route.duration_s]
    for e in plan.events:
        boundary.extend([e.lift_time_s,e.land_time_s,max(0.,e.lift_time_s-.001)])
    return sorted(set(regular+boundary))


def plan_context(asset,rest,bind,band,route):
    g=prepare_legs(asset,rest,bind)
    plain={s:roll_geometry(asset,g[s],bind) for s in SIDES}
    semantic={s:roll_geometry(asset,g[s],bind,include_semantics=True) for s in SIDES}
    plan=LeadingStraightPlan(route,g,plain)
    hips=bind[asset["manifest"]["jointNames"].index("hips")]
    hip_angles={s:np.stack([rolled_attachment(hips,g[s]["hip"],float(a)) for a in ANGLES]) for s in SIDES}
    intervals={s:stance_intervals(plan,s) for s in SIDES}
    land={s:[e.land_time_s for e in plan.events if e.side==s] for s in SIDES}
    times=_samples(plan)
    cache={s:{} for s in SIDES}
    samples=[];sem_counts={s:{"toe_command_samples":0,"old_fore_proxy_count":0,"actual_toe_distal_weight_count":0} for s in SIDES}
    for t in times:
        state=plan.at(t)
        item={"t":t,"root":np.asarray(route.at(t)["position"],np.float64),"idx":tuple(bisect_right(land[s],t) for s in SIDES),
              "active":tuple(state["feet"][s]["state"]=="stance" for s in SIDES),"offset":{}}
        for i,s in enumerate(SIDES):
            if not item["active"][i]:continue
            pitch,toe=scheduled_roll(plan,s,t);key=(pitch,toe)
            if key not in cache[s]:cache[s][key]=semantic[s](pitch,toe)
            off,region,meaning=cache[s][key];item["offset"][s]=off
            if pitch>1e-8 and toe< -1e-8:
                counts=sem_counts[s];counts["toe_command_samples"]+=1
                counts["old_fore_proxy_count"]+=int(region=="toe")
                counts["actual_toe_distal_weight_count"]+=int(meaning["toe_weight"]>=.5 and meaning["actual_distal_to_toe_m"]>=0.)
        samples.append(item)
    return plan,g,hip_angles,intervals,samples,sem_counts


def candidate_sets(plan,g,hip_angles,intervals,samples,band):
    """Optimistic angle-free station unions first, then fixed-station intersection."""
    route_length=plan.route.distance_m
    candidates={s:[] for s in SIDES};report={s:[] for s in SIDES}
    for i,side in enumerate(SIDES):
        for idx,(start,end,anchor,terminal) in enumerate(intervals[side]):
            x=float(anchor["position"][0]);original=float(anchor["station_m"])
            allowed=[(0.,route_length)];none_count=0;count=0
            max_d=sum(g[side]["lengths"])-LEG_END_MARGIN_M
            for frame in samples:
                if not frame["active"][i] or frame["idx"][i]!=idx:continue
                count+=1
                root,off=frame["root"],frame["offset"][side]
                hip=hip_angles[side]
                vertical=root[1]+hip[:,1]+band[0]-off[1]
                dx=root[0]+hip[:,0]-x-off[0]
                r2=max_d**2-vertical**2-dx**2
                centers=root[2]+hip[:,2]-off[2]
                possible=[]
                for center,radius2,v in zip(centers,r2,vertical,strict=True):
                    if radius2<0 or v<0:continue
                    radius=math.sqrt(float(radius2))
                    possible.append((max(0.,float(center-radius)),min(route_length,float(center+radius))))
                union=merge_intervals(possible)
                if not union:none_count+=1
                allowed=intersect_sets(allowed,union)
            if count==0:raise ValueError("Missing required stance samples")
            stations=_candidate_stations(allowed,original) if allowed else np.array([])
            candidates[side].append({"x":x,"stations":stations})
            report[side].append({"start_s":start,"end_s":end,"samples":count,"individual_angle_free_empty_samples":none_count,
                                 "optimistic_common_station_count":len(allowed),"optimistic_common_station_intervals_m":allowed,
                                 "bounded_station_candidates":len(stations)})
    return candidates,report


def _span_ok(candidates,idx,a,b,maximum):
    l,r=candidates["left"][idx[0]],candidates["right"][idx[1]]
    return math.hypot(l["x"]-r["x"],float(l["stations"][a]-r["stations"][b]))<=maximum+TOL


def _swing_ok(candidates,side,old_idx,old,new_idx,new,maximum):
    if old_idx==new_idx:return old==new
    a,b=candidates[side][old_idx],candidates[side][new_idx]
    return math.hypot(a["x"]-b["x"],float(a["stations"][old]-b["stations"][new]))<=maximum+TOL


def _height_for_state(frame,ai,left,right,g,hip_angles,candidates,band):
    lo,hi=band
    for i,side in enumerate(SIDES):
        if not frame["active"][i]:continue
        c=candidates[side][frame["idx"][i]]
        station=c["stations"][left if i==0 else right]
        bounds=_bounds(hip_angles[side][ai],frame["offset"][side],frame["root"],c["x"],station,g[side],band)
        if bounds is None:return None
        lo=max(lo,bounds[0]);hi=min(hi,bounds[1])
    if lo>hi+TOL:return None
    return lo,hi


def coupled_search(plan,g,hip_angles,candidates,samples,band):
    """Finite DP: angle, fixed per-foot station identities, reachable height union."""
    y_rate=2*math.pi*(band[1]-band[0])/LEGACY_PERIOD
    history=[]
    prev={}
    first=samples[0]
    for a in range(len(candidates["left"][0]["stations"])):
        for b in range(len(candidates["right"][0]["stations"])):
            if not _span_ok(candidates,first["idx"],a,b,plan.settings["max_stance_span_m"]):continue
            h=_height_for_state(first,CENTER,a,b,g,hip_angles,candidates,band)
            if h:prev[(CENTER,a,b)]=[h]
    if not prev:return {"status":"no initial centered-roll simultaneous support","first_failed_time_s":0.,"states":0}
    history.append(prev)
    transitions=0;history_states=len(prev);max_states=len(prev)
    for k,frame in enumerate(samples[1:],1):
        old=samples[k-1];dt=frame["t"]-old["t"]
        angle_delta=ROLL_RATE_DEG_S*dt/SMOOTH_RATE_FACTOR
        height_delta=y_rate*dt/SMOOTH_RATE_FACTOR
        changed=[old["idx"][i]!=frame["idx"][i] for i in range(2)]
        new={};cache={}
        for (ai,a,b),ranges in prev.items():
            angle_lo=int(np.searchsorted(ANGLES,ANGLES[ai]-angle_delta-TOL,"left"))
            angle_hi=int(np.searchsorted(ANGLES,ANGLES[ai]+angle_delta+TOL,"right"))
            aa=range(len(candidates["left"][frame["idx"][0]]["stations"])) if changed[0] else (a,)
            bb=range(len(candidates["right"][frame["idx"][1]]["stations"])) if changed[1] else (b,)
            for na in aa:
                if not _swing_ok(candidates,"left",old["idx"][0],a,frame["idx"][0],na,plan.settings["max_swing_reach_m"]):continue
                for nb in bb:
                    if not _swing_ok(candidates,"right",old["idx"][1],b,frame["idx"][1],nb,plan.settings["max_swing_reach_m"]):continue
                    if all(frame["active"]) and not _span_ok(candidates,frame["idx"],na,nb,plan.settings["max_stance_span_m"]):continue
                    for ni in range(angle_lo,angle_hi):
                        transitions+=1
                        if transitions>MAX_TRANSITIONS:
                            return {"status":"bounded transition budget exhausted","time_s":frame["t"],"transitions":transitions}
                        key=(ni,na,nb)
                        if key not in cache:cache[key]=_height_for_state(frame,ni,na,nb,g,hip_angles,candidates,band)
                        h=cache[key]
                        if h is None:continue
                        reached=intersect_sets([(lo-height_delta,hi+height_delta) for lo,hi in ranges],[h])
                        if reached:new.setdefault(key,[]).extend(reached)
        if not new:return {"status":"no coupled angle/station/height path","first_failed_time_s":frame["t"],"transitions":transitions,"max_states":max_states}
        prev={key:merge_intervals(v) for key,v in new.items()}
        max_states=max(max_states,len(prev));history_states+=len(prev)
        if len(prev)>MAX_STATES or history_states>MAX_HISTORY_STATES:
            return {"status":"bounded state/history budget exhausted","time_s":frame["t"],"max_states":max_states,"history_states":history_states}
        history.append(prev)
    terminal=[key for key in prev if key[0]==CENTER]
    if not terminal:return {"status":"no bounded centered terminal roll","transitions":transitions,"max_states":max_states}
    key=min(terminal);height=sum(prev[key][0])/2
    witness=[(key,height)]
    for k in range(len(samples)-1,0,-1):
        frame,old=samples[k],samples[k-1];dt=frame["t"]-old["t"]
        theta=ROLL_RATE_DEG_S*dt/SMOOTH_RATE_FACTOR
        dy=y_rate*dt/SMOOTH_RATE_FACTOR
        ai,a,b=key
        found=None
        for oldkey,ranges in history[k-1].items():
            oi,oa,ob=oldkey
            if abs(ANGLES[oi]-ANGLES[ai])>theta+TOL:continue
            if not _swing_ok(candidates,"left",old["idx"][0],oa,frame["idx"][0],a,plan.settings["max_swing_reach_m"]):continue
            if not _swing_ok(candidates,"right",old["idx"][1],ob,frame["idx"][1],b,plan.settings["max_swing_reach_m"]):continue
            reachable=intersect_sets(ranges,[(height-dy,height+dy)])
            if reachable:
                found=oldkey,float(np.clip(height,*reachable[0]));break
        if found is None:raise RuntimeError("Reachability backtrace failed")
        key,height=found;witness.append(found)
    witness.reverse()
    rates=[];yrates=[]
    for k,(key,y) in enumerate(witness):
        ai,a,b=key;frame=samples[k]
        bound=_height_for_state(frame,ai,a,b,g,hip_angles,candidates,band)
        if bound is None or not bound[0]-TOL<=y<=bound[1]+TOL:
            raise RuntimeError("Sample witness outside actual height intersection")
        if k:
            dt=frame["t"]-samples[k-1]["t"]
            if dt>1e-9:
                rates.append(SMOOTH_RATE_FACTOR*abs(ANGLES[ai]-ANGLES[witness[k-1][0][0]])/dt)
                yrates.append(SMOOTH_RATE_FACTOR*abs(y-witness[k-1][1])/dt)
    # No raw body geometry or witness pose arrays in output. Sample proof
    # only; C2 interpolation connects states with reported derivative bounds,
    # but in-between dynamic contact/reach remains an unpassed gate.
    return {"status":"bounded sampled coupled witness found","samples":len(witness),"transitions":transitions,
            "max_states":max_states,"roll_rate_limit_deg_s":ROLL_RATE_DEG_S,"root_height_rate_limit_m_s":y_rate,
            "witness_roll_rate_max_deg_s":max(rates,default=0.),"witness_height_rate_max_m_s":max(yrates,default=0.),
            "witness_root_y_min_m":min(y for _,y in witness),"witness_root_y_max_m":max(y for _,y in witness)}


def diagnose(asset,rest,bind,band,route):
    plan,g,hip_angles,intervals,samples,semantics=plan_context(asset,rest,bind,band,route)
    candidates,report=candidate_sets(plan,g,hip_angles,intervals,samples,band)
    all_counts=[len(c["stations"]) for side in SIDES for c in candidates[side]]
    if not all(all_counts):
        result={"status":"optimistic any-roll common station impossible before coupled search"}
    elif max(all_counts)>MAX_CANDIDATES:
        result={"status":"bounded anchor station budget exhausted"}
    else:
        result=coupled_search(plan,g,hip_angles,candidates,samples,band)
    return {"route_duration_s":route.duration_s,"samples":len(samples),"steps":plan.record()["total_steps"],
            "nominal_step_m":plan.preferred,"unchanged_legacy_root_offset_band_m":list(band),
            "roll_amplitude_deg":MAX_ROLL_DEG,"roll_rate_limit_deg_s":ROLL_RATE_DEG_S,
            "angle_grid_deg":float(ANGLES[1]-ANGLES[0]),"station_grid_m":STATION_GRID_M,
            "old_proxy_and_actual_toe_semantic":semantics,"interval_candidate_reports":report,
            "zero_candidate_intervals":sum(n==0 for n in all_counts),"max_candidates_per_interval":max(all_counts),
            "result":result,"limits":"bounded sampled static roll source and true two-leg reach only; no dynamic swing/heel/toe/foot patch/contact run/whole actor/gait acceptance"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral")
    p.add_argument("--speed-mps",choices=[1.2,.9],default=1.2,type=float)
    args=p.parse_args()
    if not args.local_only:p.error("Explicit local-only use required")
    asset=load_gnm_asset()
    if asset["manifest"].get("sourceWeightsSha256")!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Original verified GNM Body v4 required")
    scene=load_scene(ROOT/"presets/studio_turntable.json")
    morphs=profile_morphs(asset,"default",scene["character"]["morphs"])
    rest=apply_morphs(asset,morphs);bind=asset["joint_bind"]
    if args.bind=="fitted":
        from lib.gnm_io import apply_joint_morphs
        if not asset.get("joint_morphs"):raise ValueError("Exact independent joint-aware pack required")
        bind=apply_joint_morphs(asset,morphs)
    fixture=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())
    route=RouteTrajectory([{"x":0,"z":0,"speed_mps":args.speed_mps},{"x":0,"z":4}],fixture["route_settings"])
    started=time.perf_counter()
    band=legacy_height_band(asset,morphs,bind,scene)
    result=diagnose(asset,rest,bind,band,route)
    print("WORLD_COUPLED_SUPPORT "+json.dumps({"bind":args.bind,"authored_speed_mps":args.speed_mps,"seconds":time.perf_counter()-started,**result},allow_nan=False,separators=(",",":")),flush=True)
    if result["result"]["status"]!="bounded sampled coupled witness found":raise SystemExit(1)


if __name__=="__main__":main()
