"""Independent world-space footfall event planning on the ordered route.
No body/IK, actual sole geometry, terrain, flight, or production caller.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from collections.abc import Mapping
import math

from .route_trajectory_prototype import RouteTrajectory

EPS = 1e-8
TAU = 2 * math.pi
MAX_PRIMITIVES = 512
MAX_EVENTS = 4096
MAX_TRIALS = 24
DEFAULTS = {
    "min_step_m": .25, "max_step_m": .65, "preferred_step_m": .5,
    "lateral_m": .10, "min_swing_s": .14, "max_swing_s": .8,
    "double_support_s": .04, "swing_fraction": .75,
    "max_swing_reach_m": 1.45, "max_stance_span_m": .9,
    "max_root_reach_m": .95, "max_foot_yaw_rad": 1.2,
    "pivot_yaw_rad": .9, "foot_margin_m": .05, "max_walk_speed_mps": 2.,
}


class FootfallPlanError(ValueError):
    """A bounded pure plan failed; do not silently move a stance foot."""


@dataclass(frozen=True)
class SoleReference:
    position: tuple[float, float, float]
    yaw_rad: float
    station_m: float
    land_time_s: float


@dataclass(frozen=True)
class FootfallEvent:
    side: str
    kind: str
    lift_time_s: float
    land_time_s: float
    lift_distance_m: float
    land_distance_m: float
    previous: SoleReference
    target: SoleReference


def _required(cfg):
    if not isinstance(cfg, Mapping) or "foot_corridor_m" not in cfg:
        raise FootfallPlanError("An explicit world foot corridor is required")
    if cfg.get("mode", "walk") != "walk":
        raise FootfallPlanError("Run flight is a separate unsupported contact contract")
    out = {**DEFAULTS, **{k: cfg[k] for k in DEFAULTS if k in cfg}}
    out["foot_corridor_m"] = cfg["foot_corridor_m"]
    for k, v in out.items():
        if isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) or v <= 0:
            raise FootfallPlanError(f"Invalid {k}")
        out[k] = float(v)
    if not out["min_step_m"] <= out["preferred_step_m"] <= out["max_step_m"]:
        raise FootfallPlanError("Invalid step interval")
    if out["min_swing_s"] > out["max_swing_s"] or out["swing_fraction"] > 1:
        raise FootfallPlanError("Invalid swing interval")
    if out["foot_corridor_m"] <= out["foot_margin_m"]:
        raise FootfallPlanError("No room for foot margin")
    lead = cfg.get("lead_foot", "left")
    if lead not in ("left", "right"):
        raise FootfallPlanError("Invalid lead foot")
    return out, lead


def _other(side):
    return "right" if side == "left" else "left"


def _xz_distance(a, b):
    return math.hypot(a[0] - b[0], a[2] - b[2])


def _distance_to_polyline(point, route):
    x, z = point[0], point[2]
    best = math.inf
    for a, b in zip(route.points, route.points[1:]):
        a, b = a["xz"], b["xz"]
        dx, dz = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dz * dz
        if length2 <= 0:
            continue
        u = max(0., min(1., ((x - a[0]) * dx + (z - a[1]) * dz) / length2))
        best = min(best, math.hypot(x - a[0] - u * dx, z - a[1] - u * dz))
    return best



class _PolylineCorridor:
    """Exact Boolean radius queries; prior witness affects search order only.

    For ordinary finite coordinates the old minimum-distance test is
    equivalent to existence of any segment whose distance + margin <= limit.
    Keep all original projection arithmetic and the final addition/comparison;
    use the old complete-distance path outside a conservative finite domain.
    """
    def __init__(self, route):
        self.route = route
        self.last = 0
        self.safe = (type(route) is RouteTrajectory and
                     all(abs(v) <= 1e100 for p in route.points for v in p["xz"]))

    def eligible(self, point):
        return self.safe and all(abs(point[k]) <= 1e100 for k in (0, 2))

    def within(self, point, margin, limit, *, landing=False):
        if not self.eligible(point):
            value = _distance_to_polyline(point, self.route) + margin
            return not (value > limit) if landing else value <= limit
        x, z = point[0], point[2]
        points = self.route.points
        n = len(points) - 1
        for offset in range(n):
            i = (self.last + offset) % n
            a, b = points[i]["xz"], points[i + 1]["xz"]
            dx, dz = b[0] - a[0], b[1] - a[1]
            length2 = dx * dx + dz * dz
            if length2 <= 0:
                continue
            u = max(0., min(1., ((x - a[0]) * dx + (z - a[1]) * dz) / length2))
            if math.hypot(x - a[0] - u * dx, z - a[1] - u * dz) + margin <= limit:
                self.last = i
                return True
        return False


def _swing_corridor(route, old, new, allowed, polyline=None):
    # A conservative straight-chord reference between planned anchors.
    # Distance to a closed polyline is 1-Lipschitz; half sample spacing
    # upper-bounds any unsampled point's additional distance.
    length = _xz_distance(old, new)
    count = max(1, math.ceil(length / .02))
    if count > 512:
        return False
    if polyline is not None and not (polyline.eligible(old) and polyline.eligible(new)):
        polyline = None  # retain old whole-chord calculation outside the fast domain
    bound = 0.
    for i in range(count + 1):
        u = i / count
        point = (old[0] + u * (new[0] - old[0]), 0., old[2] + u * (new[2] - old[2]))
        if polyline is None:
            bound = max(bound, _distance_to_polyline(point, route))
        elif not polyline.within(point, length / (2 * count), allowed + EPS):
            return False
    return True if polyline is not None else bound + length / (2 * count) <= allowed + EPS


def _max_root_reach(route, anchor, a, b):
    """Maximum centerline-to-anchor distance on an ordered arc-length interval."""
    worst = 0.
    for q in route.primitives:
        lo, hi = max(a, q["s0"]), min(b, q["s1"])
        if hi < lo:
            continue
        for s in (lo, hi):
            worst = max(worst, _xz_distance(route.at_distance(s)["position"], anchor))
        if q["kind"] == "arc":
            x, z = q["center"]
            dx, dz = anchor[0] - x, anchor[2] - z
            start = math.atan2(q["p0"][1] - z, q["p0"][0] - x)
            opposite = math.atan2(dz, dx) + math.pi
            angle = (q["sign"] * (opposite - start)) % TAU
            if (lo - q["s0"]) / q["radius_m"] - EPS <= angle <= (hi - q["s0"]) / q["radius_m"] + EPS:
                worst = max(worst, math.hypot(dx, dz) + q["radius_m"])
    return worst


class WorldFootfallPlan:
    def __init__(self, route: RouteTrajectory, settings):
        if not isinstance(route, RouteTrajectory) or len(route.primitives) > MAX_PRIMITIVES:
            raise FootfallPlanError("Expected bounded ordered route prototype")
        self.route = route
        self._polyline = _PolylineCorridor(route)
        self.settings, next_side = _required(settings)
        c = self.settings
        peak = max(max(e["v0"], e["v0"]+e["a"]*(e["t1"]-e["t0"]))
                   for e in route.timeline if e["state"]=="move")
        if peak > c["max_walk_speed_mps"]+EPS:
            raise FootfallPlanError("Route exceeds configured walk speed; explicit flight contract required")
        deviation = max((q["deviation_m"] for q in route.corners), default=0.)
        if deviation + c["lateral_m"] + c["foot_margin_m"] > c["foot_corridor_m"] + EPS:
            raise FootfallPlanError("Insufficient explicit corridor for the lateral sole references")
        if 2 * c["lateral_m"] > c["max_stance_span_m"] + EPS:
            raise FootfallPlanError("Initial stance is too wide")
        self._initial = {side: self._reference(side, 0., 0.) for side in ("left", "right")}
        feet = dict(self._initial)
        events = []
        self._blocks = []
        jobs = self._jobs()
        phase = 0
        for job in jobs:
            if job["kind"] == "move":
                steps, new, feet, next_side = self._move_block(job, feet, next_side, MAX_EVENTS - len(events))
                self._blocks.append({"s0": job["s0"], "s1": job["s1"], "steps": steps, "phase0": phase})
                phase += steps
                events.extend(new)
            else:
                new, feet, next_side = self._pivot(job, feet, next_side, MAX_EVENTS - len(events))
                events.extend(new)
            if len(events) > MAX_EVENTS:
                raise FootfallPlanError("Footfall budget exceeded")
        self.events = tuple(events)
        self._total_steps = phase
        self._per_side = {side: [e for e in events if e.side == side] for side in ("left", "right")}
        self._validate_stance()
        # plan_record is a copy. The immutable event values are not edited by at().

    def _jobs(self):
        moves = {}
        jobs = []
        for event in self.route.timeline:
            if event["state"] == "move":
                moves.setdefault(event["primitive"], []).append(event)
            elif event["state"] == "turn":
                jobs.append({"kind": "pivot", **event})
        first = 0
        for i, q in enumerate(self.route.primitives):
            if not q["stop_after"]:
                continue
            if first not in moves or i not in moves:
                raise FootfallPlanError("Missing movement interval")
            jobs.append({"kind": "move", "t0": moves[first][0]["t0"], "t1": moves[i][-1]["t1"],
                         "s0": self.route.primitives[first]["s0"], "s1": q["s1"]})
            first = i + 1
        return sorted(jobs, key=lambda q: q["t0"])

    def _reference(self, side, time_s, s):
        sample = self.route.at(time_s)
        if abs(sample["distance_m"] - s) > 1e-7:
            raise FootfallPlanError("Landing time/distance mismatch")
        p, yaw = sample["position"], sample["heading_rad"]
        # The existing GNM bind convention labels anatomical left as local +X.
        lateral = self.settings["lateral_m"] * (1 if side == "left" else -1)
        pos = (p[0] + lateral * math.cos(yaw), 0., p[2] - lateral * math.sin(yaw))
        if not self._polyline.within(pos, self.settings["foot_margin_m"], self.settings["foot_corridor_m"] + EPS, landing=True):
            raise FootfallPlanError("Landing reference outside explicit corridor")
        return SoleReference(pos, yaw, s, time_s)

    def _at_distance_time(self, job, s):
        if s <= job["s0"]:
            return job["t0"]
        if s >= job["s1"]:
            return job["t1"]
        lo, hi = job["t0"], job["t1"]
        for _ in range(64):
            mid = (lo + hi) / 2
            if self.route.at(mid)["distance_m"] < s:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def _event(self, feet, side, kind, previous_time, touch, s):
        c = self.settings
        interval = touch - previous_time
        swing = min(c["max_swing_s"], interval * c["swing_fraction"], interval - c["double_support_s"])
        lift = touch - swing
        if (not all(math.isfinite(x) for x in (interval,swing,lift)) or swing<=0
                or swing < c["min_swing_s"]-EPS or not previous_time<lift<touch):
            raise FootfallPlanError("Insufficient time for swing and double support")
        target = self._reference(side, touch, s)
        old, other = feet[side], feet[_other(side)]
        if _xz_distance(old.position, target.position) > c["max_swing_reach_m"] + EPS:
            raise FootfallPlanError("Sole target exceeds configured swing reach")
        if abs(target.yaw_rad - old.yaw_rad) > c["max_foot_yaw_rad"] + EPS:
            raise FootfallPlanError("Sole target yaw exceeds configured step-turn bound")
        if _xz_distance(other.position, target.position) > c["max_stance_span_m"] + EPS:
            raise FootfallPlanError("Double-support span exceeds configured limit")
        if not _swing_corridor(self.route, old.position, target.position,
                               c["foot_corridor_m"] - c["foot_margin_m"], self._polyline):
            raise FootfallPlanError("Conservative swing chord leaves approved corridor")
        feet[side] = target
        return FootfallEvent(side, kind, lift, touch, self.route.at(lift)["distance_m"],
                             s, old, target)

    def _move_block(self, job, feet, lead, remaining):
        c = self.settings
        length = job["s1"] - job["s0"]
        counts = (length/c["max_step_m"], length/c["min_step_m"], length/c["preferred_step_m"])
        if not all(math.isfinite(value) for value in counts):
            raise FootfallPlanError("Non-finite bounded step count")
        lo = max(1, math.ceil(counts[0]-EPS))
        hi = min(remaining, math.floor(counts[1]+EPS))
        if lo > hi:
            raise FootfallPlanError("Stop-to-stop distance cannot fit bounded steps")
        preferred = math.floor(counts[2]+.5)
        candidates = sorted(range(lo, hi + 1), key=lambda n: (abs(n - preferred), n))[:MAX_TRIALS]
        first_error = None
        for n in candidates:
            next_side, trial_feet, trial = lead, dict(feet), []
            previous = job["t0"]
            try:
                for k in range(1, n + 1):
                    station = job["s1"] if k == n else job["s0"] + length * k / n
                    touch = self._at_distance_time(job, station)
                    trial.append(self._event(trial_feet, next_side, "move", previous, touch, station))
                    previous, next_side = touch, _other(next_side)
                return n, trial, trial_feet, next_side
            except FootfallPlanError as exc:
                if first_error is None:
                    first_error = str(exc)
        raise FootfallPlanError("No feasible bounded walk schedule: " + (first_error or "no candidate"))

    def _pivot(self, job, feet, side, remaining):
        # Alternating short pivot steps follow actual stationary heading
        # quantiles. Two-step yaw change has its own configured bound.
        turns = abs(job["delta"])/self.settings["pivot_yaw_rad"]
        if not math.isfinite(turns) or turns>remaining:
            raise FootfallPlanError("Pivot budget exceeded")
        count = max(2,2*math.ceil(turns))
        if count > remaining:
            raise FootfallPlanError("Pivot budget exceeded")
        previous, trial = job["t0"], []
        feet = dict(feet)
        for k in range(1, count + 1):
            target = k / count
            lo, hi = 0., 1.
            for _ in range(64):
                u = (lo + hi) / 2
                if u * u * (3 - 2 * u) < target:
                    lo = u
                else:
                    hi = u
            touch = job["t1"] if k == count else job["t0"] + (job["t1"] - job["t0"]) * (lo + hi) / 2
            trial.append(self._event(feet, side, "pivot", previous, touch, job["s"]))
            previous, side = touch, _other(side)
        return trial, feet, side

    def _validate_stance(self):
        for side, events in self._per_side.items():
            anchor, start = self._initial[side], 0.
            for event in events:
                self._stance_span(anchor, start, event.lift_time_s)
                anchor, start = event.target, event.land_time_s
            self._stance_span(anchor, start, self.route.duration_s)

    def _stance_span(self, anchor, start, end):
        a, b = self.route.at(start)["distance_m"], self.route.at(end)["distance_m"]
        if _max_root_reach(self.route, anchor.position, a, b) > self.settings["max_root_reach_m"] + EPS:
            raise FootfallPlanError("World stance reference outside configured root reach")

    def _phase(self, distance):
        phase = 0.
        for block in self._blocks:
            if distance >= block["s1"]:
                phase = block["phase0"] + block["steps"]
            elif distance >= block["s0"]:
                phase = block["phase0"] + block["steps"] * (distance - block["s0"]) / (block["s1"] - block["s0"])
                break
        return phase

    def at(self, time_s):
        route = self.route.at(time_s)
        t = route["time_s"]
        feet = {}
        for side in ("left", "right"):
            anchor = self._initial[side]
            state = None
            for event in self._per_side[side]:
                if t < event.lift_time_s:
                    break
                if t < event.land_time_s:
                    state = {"state": "swing", "anchor": None, "from": asdict(event.previous),
                             "target": asdict(event.target),
                             "progress": (t - event.lift_time_s) / (event.land_time_s - event.lift_time_s)}
                    break
                anchor = event.target
            feet[side] = state if state is not None else {"state": "stance", "anchor": asdict(anchor), "from": None, "target": None, "progress": None}
        planted = [side for side in ("left", "right") if feet[side]["state"] == "stance"]
        if not planted:
            raise RuntimeError("Walk planner must not produce flight")
        step_phase = self._phase(route["distance_m"])
        return {"time_s": t, "distance_m": route["distance_m"], "heading_rad": route["heading_rad"],
                "route_state": route["state"], "step_phase": step_phase, "phase_cycles": step_phase / 2,
                "support": "double" if len(planted) == 2 else planted[0], "feet": feet}

    def record(self):
        return {"initial": {side: asdict(ref) for side, ref in self._initial.items()},
                "events": [asdict(event) for event in self.events],
                "blocks": [dict(block) for block in self._blocks], "total_steps": self._total_steps}
