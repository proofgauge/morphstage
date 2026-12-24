"""Shared bounded route-preview contract; no actor or real motion."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.route_preview import (  # noqa: E402
    MAX_TEXT_BYTES, RoutePreviewError, build_route_preview, default_route_preview,
    normalize_route_preview, parse_route_preview_text,
)

FIXTURE = json.loads((ROOT / "tests/fixtures/route_preview_v1.json").read_text())


def _quantized(value):
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return math.floor(value * 1e7 + .5)
    if isinstance(value, dict):
        return {key: _quantized(value[key]) for key in sorted(value)}
    return [_quantized(x) for x in value]


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=lambda c:c["id"])
def test_preview_cases(case):
    raw = copy.deepcopy({**FIXTURE["base"], **case["override"]})
    previous = copy.deepcopy(raw)
    normalized = normalize_route_preview(raw)
    assert normalize_route_preview(normalized) == normalized
    preview = build_route_preview(raw)
    assert raw == previous
    e, route, plan = case["expected"], preview.route, preview.plan
    assert preview.status == e["status"]
    assert route.distance_m == pytest.approx(e["distance_m"], abs=1e-8)
    assert route.duration_s == pytest.approx(e["duration_s"], abs=1e-8)
    assert sum(q["state"] == "hold" for q in route.timeline) == e["holds"]
    assert sum(q["kind"] == "arc" for q in route.primitives) == e["arcs"]
    assert route.settings["corridor_m"] == pytest.approx(max(0, normalized["width_m"]/2-.10-.05))
    times = [route.duration_s*i/20 for i in range(21)]
    route_samples = [route.at(t) for t in times]
    assert route.at(-1) == route.at(0)
    assert route.at(route.duration_s+1) == route.at(route.duration_s)
    record, foot_samples = None, []
    if plan is None:
        assert preview.reason and e["event_count"] == 0
    else:
        assert preview.reason is None and plan.settings["foot_corridor_m"] == normalized["width_m"]/2
        record = plan.record()
        assert len(record["events"]) == e["event_count"]
        assert sum(q["kind"] == "pivot" for q in record["events"]) == e["pivots"]
        assert plan.at(0)["support"] == plan.at(route.duration_s)["support"] == "double"
        foot_samples = [plan.at(t) for t in times]
        assert [plan.at(t) for t in reversed(times)][::-1] == foot_samples
        for q in route.timeline:
            if q["state"] == "hold":
                a, b = plan.at(q["t0"]), plan.at((q["t0"]+q["t1"])/2)
                assert a["feet"] == b["feet"] and a["support"] == b["support"] == "double"
            if q["state"] == "turn":
                assert route.at(q["t0"])["position"] == route.at((q["t0"]+q["t1"])/2)["position"]
                assert any(q["t0"] <= t["lift_time_s"] < q["t1"] and t["kind"] == "pivot" for t in record["events"])
    # Common digest deliberately does not include runtime-specific error formatting.
    parity = {"document": normalized, "status": preview.status, "record": record,
              "route": route_samples, "feet": foot_samples}
    encoded = json.dumps(_quantized(parity), separators=(",", ":")).encode()
    print("ROUTE_PREVIEW_PARITY", case["id"], hashlib.sha256(encoded).hexdigest())
    raw["waypoints"][0]["x"] += 10
    assert preview.document == normalized and route.at(0)["position"][0] != raw["waypoints"][0]["x"]


@pytest.mark.parametrize("case", FIXTURE["invalid"], ids=lambda c:c["id"])
def test_invalid_input(case):
    with pytest.raises(RoutePreviewError):
        build_route_preview({**FIXTURE["base"], **case["override"]})


def test_safe_text_and_nonfinite_rejection():
    assert parse_route_preview_text(json.dumps(FIXTURE["base"])) == normalize_route_preview(FIXTURE["base"])
    for val in (math.nan, math.inf, -math.inf, True, None, 10**100):
        with pytest.raises(RoutePreviewError):
            normalize_route_preview({**FIXTURE["base"], "width_m":val})
    for bad in ("[1,2]", "{bad}", " "*(MAX_TEXT_BYTES+1),
                json.dumps({**FIXTURE["base"], "speed_mps":math.nan}),
                '{"schema":"morphstage.route-preview.v1","__proto__":{"actor":1}}'):
        with pytest.raises(RoutePreviewError):
            parse_route_preview_text(bad)


def test_boundaries_and_scene_separation():
    assert default_route_preview() == FIXTURE["base"]
    scene = json.loads((ROOT / "presets/studio_turntable.json").read_text())
    before = copy.deepcopy(scene)
    with pytest.raises(RoutePreviewError):
        build_route_preview(scene)
    assert scene == before
    edge = {**FIXTURE["base"], "width_m":10., "speed_mps":2.,
            "waypoints":[{"x":1000,"z":0,"hold_s":30},{"x":1000,"z":.02,"hold_s":30}]}
    normalized = normalize_route_preview(edge)
    assert normalized["width_m"] == 10 and normalized["waypoints"][1]["z"] == .02
    exact_length = {**FIXTURE["base"], "waypoints":[{"x":0,"z":0},{"x":0,"z":30}]}
    assert normalize_route_preview(exact_length)["waypoints"][-1]["z"] == 30
