"""Bounded independent civil world-route/footfall contract, JSON-compatible.

No scene/actor integration. Each call builds the existing pure route
trajectory and sole-reference plan, exports detached absolute-time
records, and rejects malformed or unsupported requests before planning.
"""
from __future__ import annotations

import math
from .route_trajectory_prototype import RouteTrajectory
from .world_footfalls_prototype import WorldFootfallPlan

VERSION="morphstage.civil_world_route.v1"
SPACE="local_xz_m"
MAX_WAYPOINTS=64
MAX_POLYLINE_M=100.
MAX_DURATION_S=180.
MAX_SAMPLES=256
MAX_EVENTS=1024
MAX_XZ_M=10000.
MAX_WALK_SPEED_MPS=2.
EPS=1e-7
SIDES=("left","right")
TOP_KEYS={"version","coordinate_space","mode","waypoints","foot_corridor_m",
          "lead_foot","route_settings","sample_times_s"}
POINT_KEYS={"x","z","speed_mps","hold_s","stop","round_radius_m"}
ROUTE_RANGES={"accel_mps2":(.1,3.),"decel_mps2":(.1,3.),"yaw_rate_rad_s":(.2,3.),
              "lateral_accel_mps2":(.1,3.),"corridor_m":(0.,2.)}


class CivilWorldRouteError(ValueError):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


def fail(message,code="INVALID_INPUT"):
    raise CivilWorldRouteError(code,message)


def obj(x,keys,label):
    if type(x) is not dict or any(type(k) is not str or k not in keys for k in x):
        fail("Invalid "+label+" object or unknown field")
    return x


def num(x,label,lo,hi):
    # Compare the bounded domain first so an enormous Python int cannot
    # overflow during float conversion. A JSON bool is not a number.
    if type(x) not in (int,float) or not lo<=x<=hi:
        fail("Invalid bounded "+label)
    v=float(x)
    if not math.isfinite(v):fail("Invalid finite "+label)
    return v


def seq(x,label,lo,hi):
    if type(x) is not list or not lo<=len(x)<=hi:
        fail("Invalid bounded "+label+" array")
    return x


def normalize(spec):
    s=obj(spec,TOP_KEYS,"civil route")
    if (any(type(s.get(k)) is not str for k in ("version","coordinate_space","mode"))
            or s.get("version")!=VERSION or s.get("coordinate_space")!=SPACE or s.get("mode")!="walk"):
        fail("Explicit civil world route v1 / local XZ metres / walk required")
    way=seq(s.get("waypoints"),"waypoints",2,MAX_WAYPOINTS)
    cfg={}
    for k,v in obj(s.get("route_settings",{}),set(ROUTE_RANGES),"route settings").items():
        cfg[k]=num(v,k,*ROUTE_RANGES[k])
    foot=num(s.get("foot_corridor_m"),"foot corridor metres",.15,5.)
    lead=s.get("lead_foot","left")
    if type(lead) is not str or lead not in SIDES:fail("Invalid lead foot")
    points=[];distance=0.;hold_total=0.
    for i,item in enumerate(way):
        p=obj(item,POINT_KEYS,"waypoint")
        x=num(p.get("x"),"X metres",-MAX_XZ_M,MAX_XZ_M)
        z=num(p.get("z"),"Z metres",-MAX_XZ_M,MAX_XZ_M)
        v=num(p.get("speed_mps",1.4),"waypoint speed",.1,MAX_WALK_SPEED_MPS)
        hold=num(p.get("hold_s",0.),"hold seconds",0.,60.)
        radius=num(p.get("round_radius_m",0.),"corner radius metres",0.,5.)
        stop=p.get("stop",False)
        if type(stop) is not bool:fail("Waypoint stop must be boolean")
        if radius>0. and (i in (0,len(way)-1) or stop or hold>0. or cfg.get("corridor_m",0.)<=0.):
            fail("A rounded interior corner requires an explicit corridor and no stop/hold")
        if points:
            d=math.hypot(x-points[-1]["x"],z-points[-1]["z"])
            if d<.01:fail("Adjacent waypoints must be at least one centimetre apart")
            distance+=d
        hold_total+=hold
        if distance>MAX_POLYLINE_M or hold_total>120.:
            fail("Route input exceeds distance or hold budget")
        points.append(dict(x=x,z=z,speed_mps=v,hold_s=hold,stop=stop,round_radius_m=radius))
    times=[num(t,"absolute sample seconds",0.,MAX_DURATION_S) for t in
           seq(s.get("sample_times_s",[0.]),"sample times",1,MAX_SAMPLES)]
    return points,cfg,foot,lead,times,distance


def finite_tree(x):
    if type(x) in (int,float):
        if not math.isfinite(x):fail("Nonfinite output","INVARIANT")
    elif type(x) in (list,tuple):
        for v in x:finite_tree(v)
    elif type(x) is dict:
        for v in x.values():finite_tree(v)


def invariant(found,label):
    if not found:fail("Invalid planned sole contract: "+label,"INVARIANT")


def same(a,b):
    return abs(a-b)<=EPS


def validate_plan(route,record):
    events=record["events"]
    invariant(len(events)<=MAX_EVENTS,"event budget")
    anchors=dict(record["initial"])
    last_land=0.;last_side=None
    for e in events:
        side=e["side"]
        invariant(side in SIDES and side!=last_side and e["kind"] in ("move","pivot"),"alternating event")
        t0,t1=e["lift_time_s"],e["land_time_s"]
        invariant(t0-last_land>=.04-EPS and 0<=t0<t1<=route.duration_s+EPS,"double-support or clock")
        invariant(.14-EPS<=t1-t0<=.8+EPS,"swing bounds")
        invariant(e["previous"]==anchors[side],"immutable previous world anchor")
        target=e["target"]
        invariant(target["position"][1]==0 and same(target["land_time_s"],t1)
                  and same(target["station_m"],e["land_distance_m"]),"flat target reference")
        invariant(same(route.at(t0)["distance_m"],e["lift_distance_m"]) and
                  same(route.at(t1)["distance_m"],e["land_distance_m"]),"fixed route station/time")
        if e["kind"]=="pivot":
            invariant(same(e["lift_distance_m"],e["land_distance_m"]),"stationary pivot")
        mid=route.at((t0+t1)/2.)
        invariant(mid["state"]==("turn" if e["kind"]=="pivot" else "move"),"route/foot event assignment")
        anchors[side]=target;last_land=t1;last_side=side
    return anchors


def sample(route,plan,t):
    r=route.at(t);f=plan.at(t)
    invariant(same(r["time_s"],t) and same(f["time_s"],t) and
              same(r["distance_m"],f["distance_m"]) and same(r["heading_rad"],f["heading_rad"]),"route/sample clock")
    invariant(r["position"][1]==0 and 0<=r["speed_mps"]<=MAX_WALK_SPEED_MPS+EPS,"flat root / walk speed")
    states=[s for s in SIDES if f["feet"][s]["state"]=="stance"]
    invariant(bool(states) and f["support"]==("double" if len(states)==2 else states[0]),"no flight exact support")
    if r["state"] in ("hold","end"):
        invariant(f["support"]=="double" and r["speed_mps"]==0.,"stationary double support")
    for s in SIDES:
        q=f["feet"][s]
        if q["state"]=="stance":
            invariant(q["anchor"] is not None and q["anchor"]["position"][1]==0
                      and q["from"] is None and q["target"] is None and q["progress"] is None,"stance data")
        else:
            invariant(q["state"]=="swing" and q["anchor"] is None and q["from"] is not None
                      and q["target"] is not None and 0<=q["progress"]<1,"swing references only")
    return {"route":r,"footfall":f}


def plan_civil_world_route(spec):
    points,cfg,foot,lead,times,polyline=normalize(spec)
    try:
        route=RouteTrajectory(points,cfg)
        if not 0<route.duration_s<=MAX_DURATION_S:
            fail("Route exceeds duration budget","INFEASIBLE")
        if any(route.corners[i-1]["mode"]!="round" for i in range(1,len(points)-1)
               if points[i]["round_radius_m"]>0.):
            fail("Requested rounded corner was not feasible","INFEASIBLE")
        if any(t>route.duration_s for t in times):fail("Sample outside exact route duration")
        plan=WorldFootfallPlan(route,{"foot_corridor_m":foot,"lead_foot":lead,"mode":"walk"})
    except CivilWorldRouteError:raise
    except (ValueError,ArithmeticError) as exc:
        raise CivilWorldRouteError("INFEASIBLE",str(exc)) from exc
    record=plan.record()
    final=validate_plan(route,record)
    peak=max(max(e["v0"],e["v0"]+e["a"]*(e["t1"]-e["t0"]))
             for e in route.timeline if e["state"]=="move")
    invariant(0<peak<=MAX_WALK_SPEED_MPS+EPS,"planned peak speed")
    intervals=[]
    for e in route.timeline:
        t0,t1=e["t0"],e["t1"]
        row={"state":e["state"],"start_time_s":t0,"end_time_s":t1,
             "start_station_m":route.at(t0)["distance_m"],"end_station_m":route.at(t1)["distance_m"]}
        intervals.append(row)
        if e["state"]=="hold":
            sample(route,plan,(t0+t1)/2.)
    start=sample(route,plan,0.);end=sample(route,plan,route.duration_s)
    invariant(all(end["footfall"]["feet"][s]["anchor"]==final[s] for s in SIDES),"terminal exact anchors")
    shapes=[{"kind":p["kind"],"start_xz_m":list(p["p0"]),"end_xz_m":list(p["p1"]),
             "start_station_m":p["s0"],"end_station_m":p["s1"],"speed_cap_mps":p["cap"],
             "heading_start_rad":p["h0"],"heading_end_rad":p["h1"],
             "center_xz_m":list(p["center"]) if p["kind"]=="arc" else None,
             "radius_m":p.get("radius_m")} for p in route.primitives]
    out={"version":VERSION,"coordinate_space":SPACE,"mode":"walk",
        "scope":{"planned_world_sole_references_only":True,"actual_gnm_ik_accepted":False,
                 "natural_human_gait_accepted":False,"terrain_or_swept_body_accepted":False,
                 "garment_physics_accepted":False,"production_actor_integration":False},
        "route":{"distance_m":route.distance_m,"duration_s":route.duration_s,
                 "input_polyline_length_m":polyline,"peak_speed_mps":peak,
                 "settings":dict(route.settings),"waypoints":[dict(p) for p in points],"corners":[dict(x) for x in route.corners],
                 "centerline":shapes,"intervals":intervals},
        "footfall_settings":{**plan.settings,"mode":"walk","lead_foot":lead},"footfalls":record,
        "start":start,"end":end,"samples":[sample(route,plan,t) for t in times]}
    finite_tree(out)
    # Detached data only; no public mutable planner/state objects.
    return out
