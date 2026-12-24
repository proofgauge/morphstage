"""Isolated, stateless CPU route/time prototype: world XZ plane, +Y up."""
from __future__ import annotations

from bisect import bisect_right
import math
from collections.abc import Mapping

EPS = 1e-9
PI = math.pi
TAU = 2 * PI
MAX_ROUND_DEFLECTION = 2 * PI / 3
DEFAULTS = {
    "accel_mps2": 1.2, "decel_mps2": 1.5, "yaw_rate_rad_s": 1.8,
    "lateral_accel_mps2": 1.5, "stride_m": .75, "corridor_m": 0.,
}


def _number(value, label, *, positive=False, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    value = float(value)
    if not math.isfinite(value) or (positive and value <= 0) or (nonnegative and value < 0):
        raise ValueError(f"Invalid {label}")
    return value


def _unit(a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dz)
    if not math.isfinite(length) or length <= EPS:
        raise ValueError("Route segment must have finite nonzero length")
    return (dx / length, dz / length), length


def _shortest_delta(previous, raw):
    delta = (raw - previous + PI) % TAU - PI
    # At a precise U-turn, choose positive yaw consistently in both runtimes.
    return PI if delta == -PI else delta


def _heading(u):
    # Same convention as character._xform: +Z heading zero, +X positive yaw.
    return math.atan2(u[0], u[1])


def _normalize(waypoints, settings):
    if not isinstance(waypoints, (list, tuple)) or len(waypoints) < 2:
        raise ValueError("At least two waypoints required")
    if settings is not None and not isinstance(settings, Mapping):
        raise ValueError("Invalid route settings")
    cfg = dict(DEFAULTS)
    for name in DEFAULTS:
        if settings and name in settings:
            cfg[name] = _number(settings[name], name, positive=name != "corridor_m",
                                nonnegative=name == "corridor_m")
    points = []
    for source in waypoints:
        if not isinstance(source, Mapping):
            raise ValueError("Invalid waypoint")
        xy = (_number(source.get("x"), "x"), _number(source.get("z"), "z"))
        speed = _number(source.get("speed_mps", 1.4), "speed_mps", positive=True)
        if not math.isfinite(speed * speed):
            raise ValueError("Speed squared overflows")
        hold = _number(source.get("hold_s", 0), "hold_s", nonnegative=True)
        radius = _number(source.get("round_radius_m", 0), "round_radius_m", nonnegative=True)
        stop = source.get("stop", False)
        if type(stop) is not bool:
            raise ValueError("stop must be boolean")
        point = {"xz": xy, "speed": speed, "hold": hold, "radius": radius,
                 "stop": stop or hold > 0}
        if points and xy == points[-1]["xz"]:
            # Exact coincident points are one event, never a zero-length move.
            old = points.pop()
            point["hold"] += old["hold"]
            point["stop"] = point["stop"] or old["stop"]
            if not math.isfinite(point["hold"]):
                raise ValueError("Hold duration overflow")
        points.append(point)
    if len(points) < 2:
        raise ValueError("Route has no length")
    return points, cfg


class RouteTrajectory:
    """Exact ordered arc-length path with acceleration-limited timing.

    The route itself contains no rig, animation selection, obstacle test,
    surface height, or camera. Default corners stop and turn on the polyline.
    Optional fillets stay in a caller-approved centerline corridor.
    """
    def __init__(self, waypoints, settings=None):
        self.points, self.settings = _normalize(waypoints, settings)
        p, c = self.points, self.settings
        vectors, lengths = zip(*[_unit(p[i]["xz"], p[i + 1]["xz"]) for i in range(len(p) - 1)])
        corners = [{"entry": q["xz"], "exit": q["xz"], "arc": None,
                    "stop": q["stop"], "mode": "stop" if q["stop"] else "straight"}
                   for q in p]
        self.corners = []
        for i in range(1, len(p) - 1):
            u, v = vectors[i - 1], vectors[i]
            cross = u[0] * v[1] - u[1] * v[0]
            dot = max(-1., min(1., u[0] * v[0] + u[1] * v[1]))
            angle = math.atan2(abs(cross), dot)
            q = corners[i]
            q["angle_rad"] = angle
            if angle > EPS:
                q["stop"], q["mode"] = True, "stop_turn"
                if not p[i]["stop"] and angle < MAX_ROUND_DEFLECTION and p[i]["radius"] > 0 and c["corridor_m"] > 0:
                    tan = math.tan(angle / 2)
                    # Stable 1-cos(angle/2) near zero.
                    factor = 2 * math.sin(angle / 4) ** 2
                    r = min(p[i]["radius"], .45 * min(lengths[i - 1], lengths[i]) / tan,
                            c["corridor_m"] / factor)
                    trim = r * tan
                    if r > EPS and trim > EPS:
                        x, z = p[i]["xz"]
                        entry = (x - trim * u[0], z - trim * u[1])
                        exit = (x + trim * v[0], z + trim * v[1])
                        sign = 1 if cross > 0 else -1
                        center = (entry[0] - sign * r * u[1], entry[1] + sign * r * u[0])
                        cap = min(p[i - 1]["speed"], p[i]["speed"],
                                  math.sqrt(c["lateral_accel_mps2"] * r),
                                  c["yaw_rate_rad_s"] * r)
                        q.update(entry=entry, exit=exit, stop=False, mode="round",
                                 arc={"kind": "arc", "p0": entry, "p1": exit, "center": center,
                                      "u": u, "radius_m": r, "sign": sign, "angle_rad": angle,
                                      "length_m": r * angle, "cap": cap, "stop_after": False,
                                      "hold_after": 0.})
                        q.update(trim_m=trim, radius_m=r, deviation_m=r * factor)
            self.corners.append({"waypoint": i, "mode": q["mode"], "angle_rad": angle,
                                 "radius_m": q.get("radius_m", 0.),
                                 "deviation_m": q.get("deviation_m", 0.),
                                 "trim_m": q.get("trim_m", 0.)})
        self.primitives = []
        for i in range(len(p) - 1):
            start, end = corners[i]["exit"], corners[i + 1]["entry"]
            u, length = _unit(start, end)
            self.primitives.append({"kind": "line", "p0": start, "p1": end, "u": u,
                                    "length_m": length, "cap": p[i]["speed"],
                                    "stop_after": corners[i + 1]["stop"] or i + 1 == len(p) - 1,
                                    "hold_after": p[i + 1]["hold"]})
            if corners[i + 1]["arc"] is not None:
                self.primitives.append(corners[i + 1]["arc"])
        distance, previous = 0., None
        for primitive in self.primitives:
            raw = _heading(primitive["u"])
            h = raw if previous is None else previous + _shortest_delta(previous, raw)
            primitive["s0"] = distance
            distance += primitive["length_m"]
            if not math.isfinite(distance) or distance <= primitive["s0"] or not math.isfinite(primitive["cap"]) or primitive["cap"] <= 0:
                raise ValueError("Invalid route primitive")
            primitive["s1"] = distance
            primitive["h0"] = h
            previous = h - primitive["sign"] * primitive["angle_rad"] if primitive["kind"] == "arc" else h
            primitive["h1"] = previous
        self.distance_m = distance
        if not math.isfinite(distance / c["stride_m"]):
            raise ValueError("Phase distance overflow")
        self._ends = [q["s1"] for q in self.primitives]
        self._build_timeline()

    def _build_timeline(self):
        primitives, cfg = self.primitives, self.settings
        a, d = cfg["accel_mps2"], cfg["decel_mps2"]
        n = len(primitives)
        speeds = [0.] + [0. if primitives[i - 1]["stop_after"] else min(primitives[i - 1]["cap"], primitives[i]["cap"])
                         for i in range(1, n)] + [0.]
        # Reachable velocity envelope forwards (acceleration) and backwards
        # (braking), including stop waypoints and local arc speed ceilings.
        for i, q in enumerate(primitives):
            speeds[i + 1] = min(speeds[i + 1], math.sqrt(speeds[i] ** 2 + 2 * a * q["length_m"]))
        for i in range(n - 1, -1, -1):
            speeds[i] = min(speeds[i], math.sqrt(speeds[i + 1] ** 2 + 2 * d * primitives[i]["length_m"]))
        self.boundary_speeds = speeds
        self.timeline = []
        t = 0.
        def append(record, duration):
            nonlocal t
            if duration <= 0:
                return
            end = t + duration
            if end <= t and duration <= EPS:
                return  # unrepresentable sub-nanosecond arithmetic residue
            if not math.isfinite(end) or end <= t:
                raise ValueError("Invalid motion duration")
            self.timeline.append({**record, "t0": t, "t1": end})
            t = end
        def hold(q, at_end, duration):
            append({"state": "hold", "s": q["s1"] if at_end else q["s0"],
                    "xz": q["p1"] if at_end else q["p0"], "heading": q["h1"] if at_end else q["h0"]}, duration)
        hold(primitives[0], False, self.points[0]["hold"])
        for i, q in enumerate(primitives):
            length, v0, v1 = q["length_m"], speeds[i], speeds[i + 1]
            peak2 = (2 * a * d * length + d * v0 ** 2 + a * v1 ** 2) / (a + d)
            if not math.isfinite(peak2):
                raise ValueError("Velocity envelope overflow")
            vp = max(v0, v1, min(q["cap"], math.sqrt(max(0., peak2))))
            if vp <= 0:
                raise ValueError("Route cannot move")
            da = max(0., (vp * vp - v0 * v0) / (2 * a))
            dd = max(0., (vp * vp - v1 * v1) / (2 * d))
            cruise = max(0., length - da - dd)
            local = 0.
            for ds, start_speed, acceleration, duration in (
                (da, v0, a, (vp - v0) / a),
                (cruise, vp, 0., cruise / vp),
                (dd, vp, -d, (vp - v1) / d),
            ):
                append({"state": "move", "primitive": i, "local": local, "ds": ds,
                        "v0": start_speed, "a": acceleration}, duration)
                local += ds
            if i + 1 < n and q["stop_after"]:
                next_heading = primitives[i + 1]["h0"]
                delta = next_heading - q["h1"]
                if abs(delta) > EPS:
                    # Smoothstep heading with zero angular rate at either end,
                    # maximum angular rate 1.5 * abs(delta) / duration.
                    append({"state": "turn", "s": q["s1"], "xz": q["p1"],
                            "heading": q["h1"], "delta": delta},
                           1.5 * abs(delta) / cfg["yaw_rate_rad_s"])
                if q["hold_after"] > 0:
                    append({"state": "hold", "s": q["s1"], "xz": q["p1"],
                            "heading": next_heading}, q["hold_after"])
            elif i + 1 == n:
                hold(q, True, q["hold_after"])
        self.duration_s = t
        self._time_ends = [q["t1"] for q in self.timeline]

    def _geometry(self, q, local):
        local = min(q["length_m"], max(0., local))
        if local == 0:
            return q["p0"], q["h0"]
        if local == q["length_m"]:
            return q["p1"], q["h1"]
        if q["kind"] == "line":
            return (q["p0"][0] + q["u"][0] * local, q["p0"][1] + q["u"][1] * local), q["h0"]
        phi = q["sign"] * local / q["radius_m"]
        dx, dz = q["p0"][0] - q["center"][0], q["p0"][1] - q["center"][1]
        co, si = math.cos(phi), math.sin(phi)
        return (q["center"][0] + dx * co - dz * si,
                q["center"][1] + dx * si + dz * co), q["h0"] - phi

    def at_distance(self, distance_m):
        s = min(self.distance_m, max(0., _number(distance_m, "distance_m")))
        i = min(len(self.primitives) - 1, bisect_right(self._ends, s))
        q = self.primitives[i]
        xz, heading = (q["p1"], q["h1"]) if s == self.distance_m else self._geometry(q, s - q["s0"])
        return {"position": [xz[0], 0., xz[1]], "distance_m": s,
                "heading_rad": heading, "phase_cycles": s / self.settings["stride_m"]}

    def at(self, time_s):
        t = min(self.duration_s, max(0., _number(time_s, "time_s")))
        if t == self.duration_s:
            out = self.at_distance(self.distance_m)
            return {**out, "time_s": t, "speed_mps": 0., "acceleration_mps2": 0., "state": "end"}
        event = self.timeline[bisect_right(self._time_ends, t)]
        dt = t - event["t0"]
        if event["state"] == "move":
            q = self.primitives[event["primitive"]]
            local = min(q["length_m"], event["local"] + min(event["ds"], max(0., event["v0"] * dt + .5 * event["a"] * dt * dt)))
            xz, heading = self._geometry(q, local)
            distance = min(q["s1"], q["s0"] + local)
            speed = max(0., event["v0"] + event["a"] * dt)
            acceleration = event["a"]
        else:
            xz, distance, heading = event["xz"], event["s"], event["heading"]
            if event["state"] == "turn":
                u = dt / (event["t1"] - event["t0"])
                heading += event["delta"] * (u * u * (3 - 2 * u))
            speed, acceleration = 0., 0.
        return {"position": [xz[0], 0., xz[1]], "time_s": t, "distance_m": distance,
                "heading_rad": heading, "speed_mps": speed, "acceleration_mps2": acceleration,
                "phase_cycles": distance / self.settings["stride_m"], "state": event["state"]}
