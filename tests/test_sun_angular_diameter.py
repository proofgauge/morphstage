"""Opt-in Blender sun angular diameter contract; old scenes remain unchanged."""
from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import lighting  # noqa: E402
from lib.scene import SceneError, default_scene, validate_daylight_angular_diameter, validate_scene_dict  # noqa: E402

SCHEMA = json.loads((ROOT / "schema/scene.schema.json").read_text(encoding="utf-8"))


def scene_with_diameter(value=12):
    doc = default_scene()
    doc["lighting"] = {"preset": "soft_daylight", "hdri_strength": .6,
                       "sun": {"angular_diameter_deg": value}}
    return doc


@pytest.mark.parametrize("value", [0, .5, 12, 180])
def test_valid_opt_in_resolves_and_round_trips(value):
    doc = scene_with_diameter(value)
    original = deepcopy(doc)
    jsonschema.validate(doc, SCHEMA)
    valid = validate_scene_dict(doc)
    assert valid["lighting"]["sun"]["angular_diameter_deg"] == value
    assert lighting.resolve_lighting(valid["lighting"])["sun"]["angular_diameter_deg"] == value
    assert doc == original


@pytest.mark.parametrize("value", [None, True, False, "12", float("nan"), float("inf"),
                                   float("-inf"), -.01, 180.01, 10**500])
def test_explicit_invalid_value_rejects(value):
    doc = scene_with_diameter(value)
    with pytest.raises(SceneError, match="angular_diameter_deg"):
        validate_scene_dict(doc)
    with pytest.raises(ValueError, match="angular_diameter_deg"):
        lighting.resolve_lighting(doc["lighting"])


@pytest.mark.parametrize("value", [None, True, False, "12", -.01, 180.01])
def test_schema_invalid_value_rejects(value):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(scene_with_diameter(value), SCHEMA)


@pytest.mark.parametrize("where,value", [
    ("preset", "three_point"), ("preset", "moonlit_night"), ("look", "ecorche"),
    ("character_look", "fresco"), ("render_look", "baroque"), ("cast_look", "watercolor"),
    ("engine", "eevee"), ("format", "glb"), ("format", "fbx"),
    ("presentation", "shadow_only"), ("presentation", "silhouette"),
])
def test_unsupported_scene_scope_rejected_only_when_opted_in(where, value):
    doc = scene_with_diameter()
    if where == "preset": doc["lighting"]["preset"] = value
    elif where == "look": doc["look"] = value
    elif where == "character_look": doc["character"]["look"] = value
    elif where == "render_look": doc["render"]["look"] = value
    elif where == "cast_look": doc["characters"] = [{**doc["character"], "look": value}]
    elif where in {"engine", "format"}: doc["render"][where] = value
    elif where == "presentation": doc["stage"] = {"presentation": value}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, SCHEMA)
    with pytest.raises(SceneError, match="angular_diameter_deg"):
        validate_scene_dict(doc)
    # Removing the option restores the original supported scene.
    del doc["lighting"]["sun"]["angular_diameter_deg"]
    jsonschema.validate(doc, SCHEMA)
    validate_scene_dict(doc)


def test_post_override_guard_rejects_skip_render_and_nonphotoreal():
    doc = validate_scene_dict(scene_with_diameter())
    with pytest.raises(SceneError, match="angular_diameter_deg"):
        validate_daylight_angular_diameter(doc, skip_render=True)
    doc["look"] = "ecorche"
    with pytest.raises(SceneError, match="angular_diameter_deg"):
        validate_daylight_angular_diameter(doc)
    # No option: the new guard must be a no-op even after CLI overrides.
    del doc["lighting"]["sun"]["angular_diameter_deg"]
    validate_daylight_angular_diameter(doc, skip_render=True)


def test_setup_only_changes_explicit_daylight_key_angle(monkeypatch):
    lights = []
    worlds = []

    def fake_world(*args):
        worlds.append(args)

    def fake_light(name, kind, location, energy, color=(1, 1, 1), size=.4):
        value = SimpleNamespace(name=name, data=SimpleNamespace(type=kind,
                                angle=.009 if kind == "SUN" else None,
                                energy=energy, color=color, size=size),
                                location=location, rotation_euler=None)
        lights.append(value)
        return value

    monkeypatch.setattr(lighting, "setup_world", fake_world)
    monkeypatch.setattr(lighting, "_add_light", fake_light)
    monkeypatch.setattr(lighting, "_aim", lambda *args: None)
    def snapshot():
        return [(v.name, dict(vars(v.data)), v.location) for v in lights]
    old = lighting.setup_lighting({"preset": "soft_daylight"}, look="photoreal")
    baseline = snapshot()
    lights.clear()
    result = lighting.setup_lighting({"preset": "soft_daylight", "sun": {"angular_diameter_deg": 12}}, look="photoreal")
    new = snapshot()
    assert [x[0] for x in baseline] == [x[0] for x in new] == ["MS_Sun", "MS_Sky"]
    assert baseline[0][1]["angle"] == .009
    assert new[0][1]["angle"] == math.radians(12)
    new[0][1]["angle"] = .009
    assert new == baseline
    assert worlds[0] == worlds[1]
    del result["sun"]["angular_diameter_deg"]
    assert result == old


@pytest.mark.parametrize("preset,look", [("golden_hour", "photoreal"), ("soft_daylight", "ecorche")])
def test_setup_rejects_before_any_light_world_mutation(monkeypatch, preset, look):
    calls = []
    monkeypatch.setattr(lighting, "setup_world", lambda *args: calls.append(args))
    with pytest.raises(ValueError, match="angular_diameter_deg"):
        lighting.setup_lighting({"preset": preset, "sun": {"angular_diameter_deg": 12}}, look=look)
    assert calls == []


@pytest.mark.parametrize("preset", sorted(lighting.PRESET_LIGHTING))
def test_omission_does_not_add_a_new_default_field(preset):
    assert "angular_diameter_deg" not in lighting.resolve_lighting({"preset": preset})["sun"]
