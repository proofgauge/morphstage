"""Analytic and ordered-path checks for the independent route prototype."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.route_trajectory_prototype import RouteTrajectory  # noqa: E402

FIXTURE = json.loads((ROOT / "tests/fixtures/route_trajectory_v1.json").read_text(encoding="utf-8"))
assert FIXTURE["version"] == 1
CASES = {item["id"]: item for item in FIXTURE["cases"]}
TOL = 1e-8


def route(name):
    item = CASES[name]
    return RouteTrajectory(item["waypoints"], {**FIXTURE["settings"], **item.get("settings", {})})


def close(actual, expected, tol=TOL):
    assert abs(actual - expected) <= tol, (actual, expected)


def _corridor_distance(position, points):
    x, _, z = position
    best = math.inf
    for a, b in zip(points, points[1:]):
        dx, dz = b["x"] - a["x"], b["z"] - a["z"]
        norm = dx * dx + dz * dz
        if norm == 0:
            continue
        u = min(1, max(0, ((x - a["x"]) * dx + (z - a["z"]) * dz) / norm))
        best = min(best, math.hypot(x - (a["x"] + u * dx), z - (a["z"] + u * dz)))
    return best


def test_straight_closed_form():
    r = route("straight_analytic")
    expected = CASES["straight_analytic"]["expected"]
    close(r.distance_m, expected["distance_m"])
    close(r.duration_s, expected["duration_s"])
    for item in expected["samples"]:
        out = r.at(item["time_s"])
        close(out["distance_m"], item["distance_m"])
        close(out["speed_mps"], item["speed_mps"])
        close(out["position"][2], item["distance_m"])
        assert out["position"][:2] == [0, 0]
        close(out["heading_rad"], 0)
    assert r.at(-1) == r.at(0)
    assert r.at(100) == r.at(r.duration_s)


@pytest.mark.parametrize("name", ["sharp", "uturn", "heading_unwrap"])
def test_sharp_corners_stop_and_rotate(name):
    r = route(name)
    assert all(q["kind"] == "line" for q in r.primitives)
    turns = [event for event in r.timeline if event["state"] == "turn"]
    assert turns and all(q["mode"] == "stop_turn" for q in r.corners)
    for event in turns:
        start, mid, end = r.at(event["t0"]), r.at((event["t0"] + event["t1"]) / 2), r.at(event["t1"])
        assert start["position"] == mid["position"] == end["position"]
        assert start["speed_mps"] == mid["speed_mps"] == end["speed_mps"] == 0
        close(start["phase_cycles"], mid["phase_cycles"])
        close(mid["phase_cycles"], end["phase_cycles"])
        close(mid["heading_rad"], event["heading"] + event["delta"] / 2)
        close(end["heading_rad"], event["heading"] + event["delta"])
        close(event["t1"] - event["t0"], 1.5 * abs(event["delta"]) / r.settings["yaw_rate_rad_s"])
    if name == "heading_unwrap":
        close(r.at(r.duration_s)["heading_rad"], CASES[name]["expected"]["final_heading_rad"])
    else:
        close(turns[0]["delta"], CASES[name]["expected"]["turn_angle_rad"])


def test_rounded_corner_distance_tangent_and_caps():
    r = route("rounded")
    expected = CASES["rounded"]["expected"]
    assert len(r.primitives) == 3 and not any(e["state"] == "turn" for e in r.timeline)
    arc = r.primitives[1]
    assert arc["kind"] == "arc"
    close(arc["radius_m"], expected["radius_m"])
    close(r.corners[0]["deviation_m"], expected["deviation_m"])
    close(r.distance_m, expected["distance_m"])
    close(arc["cap"], expected["arc_speed_cap_mps"])
    close(r.primitives[0]["h1"], arc["h0"])
    close(arc["h1"], r.primitives[2]["h0"])
    assert r.boundary_speeds[1] > 0 and r.boundary_speeds[2] > 0
    for i in range(101):
        out = r.at_distance(arc["s0"] + arc["length_m"] * i / 100)
        assert _corridor_distance(out["position"], CASES["rounded"]["waypoints"]) <= r.settings["corridor_m"] + TOL
    for event in r.timeline:
        if event["state"] == "move" and event["primitive"] == 1:
            speed = r.at((event["t0"] + event["t1"]) / 2)["speed_mps"]
            assert speed / arc["radius_m"] <= r.settings["yaw_rate_rad_s"] + TOL
            assert speed ** 2 / arc["radius_m"] <= r.settings["lateral_accel_mps2"] + TOL
    adjacent = route("adjacent_rounds")
    assert [q["kind"] for q in adjacent.primitives] == ["line", "arc", "line", "arc", "line"]
    close(adjacent.primitives[2]["length_m"], .025)
    for corner in adjacent.corners:
        close(corner["radius_m"], CASES["adjacent_rounds"]["expected"]["radius_m"])


@pytest.mark.parametrize("name", ["walk_run_stop", "duplicate_hold"])
def test_speed_modes_and_stationary_holds(name):
    r = route(name)
    expected = CASES[name]["expected"]
    target = next(e for e in r.timeline if e["state"] == "hold" and abs(e["s"] - expected["hold_distance_m"]) < TOL)
    close(target["t1"] - target["t0"], expected["hold_s"])
    for time in (target["t0"], (target["t0"] + target["t1"]) / 2, target["t1"]):
        out = r.at(time)
        close(out["distance_m"], expected["hold_distance_m"])
        assert out["speed_mps"] == 0
        close(out["phase_cycles"], expected["hold_distance_m"] / r.settings["stride_m"])
    if name == "walk_run_stop":
        close(r.boundary_speeds[1], 1.2)
        assert max(r.at(r.duration_s * i / 500)["speed_mps"] for i in range(501)) > 2.5
    else:
        assert len(r.points) == 3


def test_self_crossing_never_reprojects_to_nearest_segment():
    r = route("crossing")
    a, b = [r.at_distance(s) for s in CASES["crossing"]["expected"]["crossing_s"]]
    for sample in (a, b):
        close(sample["position"][0], 1)
        close(sample["position"][2], 1)
    assert b["distance_m"] > a["distance_m"] and b["phase_cycles"] > a["phase_cycles"]
    assert abs(b["heading_rad"] - a["heading_rad"]) > 1


def test_general_continuity_corridor_and_replay(capsys):
    report = []
    for name, item in CASES.items():
        r = route(name)
        previous = None
        close(r.distance_m, item["expected"]["distance_m"])
        for i in range(501):
            sample = r.at(r.duration_s * i / 500)
            assert all(math.isfinite(v) for key, v in sample.items() if key not in ("state", "position"))
            assert all(math.isfinite(v) for v in sample["position"])
            assert sample["position"][1] == 0 and sample["speed_mps"] >= 0
            assert _corridor_distance(sample["position"], item["waypoints"]) <= r.settings["corridor_m"] + TOL
            close(sample["phase_cycles"], sample["distance_m"] / r.settings["stride_m"])
            if previous is not None:
                dt = sample["time_s"] - previous["time_s"]
                ds = sample["distance_m"] - previous["distance_m"]
                dv = sample["speed_mps"] - previous["speed_mps"]
                assert ds >= -TOL
                assert math.dist(previous["position"], sample["position"]) <= ds + TOL
                assert dv <= r.settings["accel_mps2"] * dt + TOL
                assert dv >= -r.settings["decel_mps2"] * dt - TOL
                assert abs(sample["heading_rad"] - previous["heading_rad"]) <= r.settings["yaw_rate_rad_s"] * dt + TOL
            previous = sample
        for event in r.timeline[:-1]:
            t = event["t1"]
            before, after = r.at(t - 1e-7), r.at(t + 1e-7)
            assert abs(before["speed_mps"] - after["speed_mps"]) < 1e-5
            assert abs(before["heading_rad"] - after["heading_rad"]) < 1e-5
        expected = r.at(1)
        for fps in (24, 30, 60):
            other = route(name)
            for frame in range(fps + 1):
                sample = other.at(frame / fps)
            assert sample == expected
        r.at(r.duration_s)
        r.at(.1)
        assert r.at(1) == expected == r.at(1)
        report.append({"id": name, "distance_m": r.distance_m, "duration_s": r.duration_s,
                       "corners": r.corners, "samples": [r.at(r.duration_s * u) for u in (0, .1, .25, .5, .75, .9, 1)]})
    with capsys.disabled():
        print("MORPHSTAGE_ROUTE_PROTOTYPE_PY " + json.dumps(report, allow_nan=False, separators=(",", ":")))


def test_invalid_routes_and_times():
    valid = [{"x": 0, "z": 0}, {"x": 0, "z": 1}]
    for points in ([valid[0]], [valid[0], valid[0]],
                   [{"x": math.inf, "z": 0}, valid[1]],
                   [{"x": 0, "z": 0, "speed_mps": 0}, valid[1]],
                   [{"x": 0, "z": 0, "stop": "yes"}, valid[1]],
                   [{"x": 0, "z": 0, "hold_s": -1}, valid[1]]):
        with pytest.raises(ValueError):
            RouteTrajectory(points)
    for settings in ({"accel_mps2": 0}, {"stride_m": -1}, {"corridor_m": -1}, {"yaw_rate_rad_s": math.nan}):
        with pytest.raises(ValueError):
            RouteTrajectory(valid, settings)
    with pytest.raises(ValueError):
        route("sharp").at(math.nan)
    with pytest.raises(ValueError):
        route("sharp").at_distance(math.inf)
