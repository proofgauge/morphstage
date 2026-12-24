"""Standalone road/footfall preview contract. Never changes a scene or actor."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math

from .route_trajectory_prototype import RouteTrajectory
from .world_footfalls_prototype import FootfallPlanError, WorldFootfallPlan

SCHEMA = "morphstage.route-preview.v1"
MAX_TEXT_BYTES = 16_384
MAX_POINTS = 16
MAX_DISTANCE_M = 30.0
MAX_HOLD_S = 60.0
LATERAL_M = .10
FOOT_MARGIN_M = .05
# Fixed parameters from the validated route/footfall fixture, not physiological limits.
_ROUTE = {"accel_mps2": 1., "decel_mps2": 1., "yaw_rate_rad_s": 1.5,
          "lateral_accel_mps2": 1.5, "stride_m": .8}
_DOC_KEYS = {"schema", "mode", "width_m", "speed_mps", "waypoints"}
_POINT_KEYS = {"x", "z", "speed_mps", "stop", "hold_s", "round_radius_m"}


class RoutePreviewError(ValueError):
    pass


def _object(value, allowed, label):
    if type(value) is not dict or not set(value) <= allowed:
        raise RoutePreviewError(f"Invalid/unknown {label} fields")
    return value


def _number(value, lo, hi, label):
    if type(value) not in (int, float) or not lo <= value <= hi:
        raise RoutePreviewError(f"{label} must be finite in [{lo}, {hi}]")
    return float(value)


def normalize_route_preview(raw):
    """Programmatic JSON data validation; returns a new normalized document."""
    doc = _object(raw, _DOC_KEYS, "route preview")
    if doc.keys() != _DOC_KEYS or doc["schema"] != SCHEMA:
        raise RoutePreviewError("Expected complete morphstage.route-preview.v1")
    if doc["mode"] != "walk":
        raise RoutePreviewError("Only walk planning is supported; run flight and actual actor motion are not available")
    width = _number(doc["width_m"], .1, 10., "full width_m")
    speed = _number(doc["speed_mps"], .2, 2., "speed_mps")
    source = doc["waypoints"]
    if type(source) is not list or not 2 <= len(source) <= MAX_POINTS:
        raise RoutePreviewError("Expected 2–16 waypoints")
    points = []
    total, holds = 0., 0.
    for i, entry in enumerate(source):
        q = _object(entry, _POINT_KEYS, "waypoint")
        x, z = (_number(q.get(key), -1000., 1000., key) for key in ("x", "z"))
        cap = _number(q.get("speed_mps", speed), .2, 2., "outgoing speed_mps")
        hold = _number(q.get("hold_s", 0), 0., 30., "hold_s")
        radius = _number(q.get("round_radius_m", 0), 0., 10., "round_radius_m")
        stop = q.get("stop", False)
        if type(stop) is not bool:
            raise RoutePreviewError("stop must be a boolean")
        if radius > 0 and (i in (0, len(source)-1) or stop or hold > 0):
            raise RoutePreviewError("Round radius requires an interior non-stop waypoint")
        if points:
            d = math.hypot(x-points[-1]["x"], z-points[-1]["z"])
            if d < .02:
                raise RoutePreviewError("Consecutive waypoints must be at least 0.02 m apart")
            total += d
        holds += hold
        if total > MAX_DISTANCE_M or holds > MAX_HOLD_S:
            raise RoutePreviewError("Preview budget: at most 30 m authored path and 60 s total hold")
        points.append(dict(x=x, z=z, speed_mps=cap, stop=stop,
                           hold_s=hold, round_radius_m=radius))
    return dict(schema=SCHEMA, mode="walk", width_m=width, speed_mps=speed, waypoints=points)


def parse_route_preview_text(text):
    """Restricted JSON text; no filesystem, external URLs or executable data."""
    if type(text) is not str or len(text) > MAX_TEXT_BYTES:
        raise RoutePreviewError("Route JSON text exceeds 16,384 UTF-8 bytes")
    try:
        if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
            raise RoutePreviewError("Route JSON text exceeds 16,384 UTF-8 bytes")
        raw = json.loads(text)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, RoutePreviewError):
            raise
        raise RoutePreviewError("Invalid route JSON") from exc
    # Python accepts special non-finite JSON tokens; all allowed value fields
    # are checked by normalization, so none can pass the contract.
    return normalize_route_preview(raw)


def default_route_preview():
    return dict(schema=SCHEMA, mode="walk", width_m=.8, speed_mps=1.2,
                waypoints=[dict(x=0, z=0), dict(x=0, z=2, stop=True, hold_s=1),
                           dict(x=2, z=2)])


@dataclass(frozen=True)
class RoutePreview:
    document: dict
    route: RouteTrajectory
    plan: WorldFootfallPlan | None
    status: str
    reason: str | None


def build_route_preview(raw):
    """Construct route and optionally footfalls. Failure is not a solved walk."""
    doc = normalize_route_preview(raw)
    half = doc["width_m"] / 2
    route = RouteTrajectory(doc["waypoints"], {**_ROUTE,
        "corridor_m": max(0., half - LATERAL_M - FOOT_MARGIN_M)})
    try:
        plan = WorldFootfallPlan(route, {"foot_corridor_m": half,
                    "lateral_m": LATERAL_M, "foot_margin_m": FOOT_MARGIN_M, "mode": "walk"})
    except FootfallPlanError as exc:
        return RoutePreview(doc, route, None, "no_plan", str(exc))
    return RoutePreview(doc, route, plan, "planned", None)
