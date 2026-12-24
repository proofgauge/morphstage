"""Independent numeric prototype gates; no human asset or production cloth claim."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.cloth_inertia_prototype import ClothStrip, SPEC  # noqa: E402


def _trace(pulse_ticks, contact_enabled):
    cloth = ClothStrip(pulse_ticks, contact_enabled=contact_enabled)
    frames = [cloth.at(tick) for tick in range(SPEC["end_tick"] + 1)]
    hem = np.array([float(frame.positions[cloth.hem, 2].mean()) for frame in frames])
    return cloth, frames, hem


@pytest.mark.parametrize("pulse_ticks", SPEC["pulse_ticks"])
def test_contact_drives_a_delayed_free_hem_without_penetration(pulse_ticks, capsys):
    cloth, frames, hem = _trace(pulse_ticks, True)
    _control, _control_frames, free = _trace(pulse_ticks, False)
    response = hem - free
    event_ticks = [frame.tick for frame in frames if frame.contact_corrections > 0]
    assert event_ticks, "The pusher never contacted the independent strip"
    first_contact = event_ticks[0]
    peak_tick = int(np.argmax(response))
    pusher_peak = SPEC["pulse_start_tick"] + pulse_ticks // 2
    peak = float(response[peak_tick])
    gap = min(frame.minimum_triangle_gap_m for frame in frames if frame.minimum_triangle_gap_m is not None)
    stretch = max(frame.maximum_stretch_ratio for frame in frames)
    area = min(frame.minimum_triangle_area_m2 for frame in frames)
    before = float(np.max(np.abs(response[:first_contact]))) if first_contact else 0.0
    pin_error = max(float(np.max(np.abs(frame.positions[cloth.pins] - cloth.rest[cloth.pins]))) for frame in frames)
    report = {
        "pulse_ticks": pulse_ticks, "step_hz": SPEC["step_hz"],
        "first_contact_tick": first_contact, "pusher_peak_tick": pusher_peak,
        "hem_peak_tick": peak_tick, "hem_peak_lag_ticks": peak_tick - pusher_peak,
        "hem_peak_response_m": peak, "precontact_difference_m": before,
        "minimum_sampled_triangle_gap_m": gap, "maximum_stretch_ratio": stretch,
        "minimum_triangle_area_m2": area, "maximum_pin_error_m": pin_error,
        "final_response_m": float(response[-1]),
    }
    with capsys.disabled():
        print("MORPHSTAGE_CLOTH_PROTOTYPE_PY " + json.dumps(report, allow_nan=False, separators=(",", ":")))
    gate = SPEC["gate"]
    # The contact-off control has no direct forward actuation. Response should
    # be created by contact, transmitted through the sheet and then damped.
    assert float(np.max(np.abs(free))) <= 1e-10
    assert 0 < first_contact <= pusher_peak
    assert before <= gate["precontact_hem_difference_m"]
    assert peak >= gate["minimum_hem_response_m"]
    assert gate["minimum_peak_lag_ticks"] <= peak_tick - pusher_peak <= gate["maximum_peak_lag_ticks"]
    assert gap >= gate["minimum_triangle_gap_m"]
    assert stretch <= gate["maximum_stretch_ratio"]
    assert area > 1e-8 and pin_error == 0
    assert abs(float(response[-1])) <= peak * gate["maximum_final_response_fraction"]
    assert all(np.isfinite(frame.positions).all() for frame in frames)


def test_canonical_tick_is_independent_of_output_fps_and_sample_order():
    target = 100  # common tick, during the default pulse recovery
    expected = ClothStrip().at(target).positions
    for fps in (24, 30, 60):
        cloth = ClothStrip()
        for tick in range(0, target + 1, SPEC["step_hz"] // fps):
            frame = cloth.at(tick)
        assert frame.tick == target
        assert frame.positions.tobytes() == expected.tobytes()
    cloth = ClothStrip()
    cloth.at(35)
    assert cloth.at(target).positions.tobytes() == expected.tobytes()
    cloth.at(140)
    replay = cloth.at(target)
    assert replay.positions.tobytes() == expected.tobytes()
    # A returned snapshot is not the model's mutable internal array.
    replay.positions[:] = -123
    assert cloth.at(target).positions.tobytes() == expected.tobytes()
    for invalid in (-1, 1.5, SPEC["end_tick"] + 1):
        with pytest.raises(ValueError):
            cloth.at(invalid)
