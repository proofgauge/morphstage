"""Manual CPU-only benchmark. Run from a repository checkout (no assets required)."""
import hashlib
import json
import math
from pathlib import Path
import resource
import sys
import time

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT/"blender"))
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan

SEED = 0x5eed
FIXTURE = json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())
ROUNDED = next(case for case in FIXTURE["cases"] if case["id"] == "rounded")
ROUTE = {**FIXTURE["route_settings"], **ROUNDED["route_settings"]}
FOOT = {**FIXTURE["foot_settings"], **ROUNDED["foot_settings"]}

def waypoints(blocks):
    # Ours: 4 m stop-to-stop blocks with the existing rounded-route
    # settings; .65 m fillet gives ten equal .4 m movement steps/block.
    segment = (4 + .65*(2-math.pi/2))/2
    out = [{"x": 0, "z": 0, "speed_mps": .8}]
    x = z = 0.
    for i in range(blocks):
        if i % 2 == 0: z += segment
        else: x += segment
        out.append({"x": x,"z": z,"speed_mps": .8,"round_radius_m": .65})
        if i % 2 == 0: x += segment
        else: z += segment
        out.append({"x": x,"z": z,"speed_mps": .8,"stop": True,
                    "hold_s": .25 if i % 3 == 0 else .125})
    return out

def canonical(v, quantize=False):
    if isinstance(v, (bool, str)) or v is None: return v
    if isinstance(v, (float, int)): return math.floor(v*1e7+.5) if quantize else v
    if isinstance(v, dict): return {k:canonical(v[k], quantize) for k in sorted(v)}
    return [canonical(x, quantize) for x in v]

def digest(x, q=False):
    return hashlib.sha256(json.dumps(canonical(x,q),sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def times(duration):
    state=SEED; ticks=round(duration*1000)
    out=[0.,duration]
    for _ in range(1000):
        state=(1664525*state+1013904223)&0xffffffff
        out.append((state%ticks)/1000)
    return out

def validate(route,plan,rec,blocks):
    assert len(rec["events"]) == rec["total_steps"] == 10*blocks
    assert len(route.primitives)==3*blocks
    assert sum(p["kind"]=="arc" for p in route.primitives)==blocks
    c=plan.settings
    assert abs(route.distance_m-4*blocks)<1e-8
    sole=dict(rec["initial"]);previous_land=0;previous_side=None
    for e in rec["events"]:
        side=e["side"];other="right" if side=="left" else "left"
        assert side!=previous_side and e["kind"]=="move"
        assert e["previous"]==sole[side]
        assert e["lift_time_s"]-previous_land>=c["double_support_s"]-1e-8
        assert c["min_swing_s"]-1e-8<=e["land_time_s"]-e["lift_time_s"]<=c["max_swing_s"]+1e-8
        assert abs(route.at(e["land_time_s"])["distance_m"]-e["land_distance_m"])<=1e-7
        assert abs(route.at(e["lift_time_s"])["distance_m"]-e["lift_distance_m"])<=1e-7
        for u in (0,.5,.9):
            sample=plan.at(e["lift_time_s"]+u*(e["land_time_s"]-e["lift_time_s"]))
            assert sample["support"]==other and sample["feet"][other]["anchor"]==sole[other]
            foot=sample["feet"][side]
            assert foot["state"]=="swing" and foot["anchor"] is None and foot["from"]==e["previous"] and foot["target"]==e["target"]
            assert abs(foot["progress"]-u)<=1e-8
        sample=plan.at(e["land_time_s"])
        assert sample["support"]=="double" and sample["feet"][side]["anchor"]==e["target"]
        assert sample["feet"][other]["anchor"]==sole[other]
        sole[side]=e["target"];previous_land=e["land_time_s"];previous_side=side
    holds=[e for e in route.timeline if e["state"]=="hold"]
    assert len(holds)==blocks
    for e in holds:
        v=[plan.at(t) for t in (e["t0"],(e["t0"]+e["t1"])/2,e["t1"])]
        assert all(x["support"]=="double" and x["feet"]==v[0]["feet"] and x["step_phase"]==v[0]["step_phase"] for x in v)
    assert plan.at(-1)==plan.at(0) and plan.at(route.duration_s+1)==plan.at(route.duration_s)
    return len(holds)

def run(blocks):
    points=waypoints(blocks)
    rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    w0=time.perf_counter();c0=time.process_time()
    route=RouteTrajectory(points,ROUTE)
    w1=time.perf_counter();c1=time.process_time()
    plan=WorldFootfallPlan(route,FOOT)
    w2=time.perf_counter();c2=time.process_time()
    rss2=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    ts=times(route.duration_s)
    samples=[plan.at(t) for t in ts]
    w3=time.perf_counter();c3=time.process_time()
    rec=plan.record()
    holds=validate(route,plan,rec,blocks)
    assert samples==list(reversed([plan.at(t) for t in reversed(ts)]))
    assert samples==[plan.at(t) for t in ts]
    parity={"record":rec,"samples":samples}
    return {"steps":rec["total_steps"],"segments":len(route.primitives),"holds":holds,
            "distance_m":route.distance_m,"duration_s":route.duration_s,
            "wall_s":[w1-w0,w2-w1,w3-w2],"cpu_s":[c1-c0,c2-c1,c3-c2],
            "rss_start_kib":rss0,"rss_plan_peak_kib":rss2,"rss_end_peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "raw_runtime_hash":digest(parity),"parity_hash":digest(parity,True),
            "seek_samples":len(ts)}

if __name__=="__main__":
    requested = [int(sys.argv[1])] if len(sys.argv)>1 else [10,100]
    if any(b not in (10,100) for b in requested): raise ValueError('Expected 10 or 100 blocks')
    for blocks in requested:
        print(json.dumps(run(blocks),sort_keys=True),flush=True)
