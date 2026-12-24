"""The primary, additional cast and direct textile paths agree on the authored palette."""
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.fabric_reflectance import configure_textile_bsdf
from lib.scene import SceneError, default_scene, validate_scene_dict

CASES = json.loads((ROOT / "tests/fixtures/wardrobe_color_contract.json").read_text())
SCHEMA = json.loads((ROOT / "schema/scene.schema.json").read_text())
COLORS = [k for k, v in SCHEMA["$defs"]["wardrobe"]["properties"].items()
          if v.get("$ref") == "#/$defs/hexColor"]


@pytest.mark.parametrize("color", CASES["valid"])
def test_preserves_authored_wardrobe_colors(color):
    scene = default_scene()
    scene["character"]["outfit_color"] = color
    scene["character"]["wardrobe"] = {field: color for field in COLORS}
    scene["characters"] = [{"wardrobe": {"primary": color}}]
    parsed = validate_scene_dict(scene)
    assert parsed["character"]["wardrobe"] == dict.fromkeys(COLORS, color)
    assert parsed["characters"][0]["wardrobe"]["primary"] == color


@pytest.mark.parametrize("color", CASES["invalid"])
def test_rejects_invalid_wardrobe_colors_before_rendering(color):
    for field in ["outfit_color", *COLORS]:
        for cast in (False, True):
            scene = default_scene()
            patch = {"outfit_color": color} if field == "outfit_color" else {"wardrobe": {field: color}}
            if cast:
                scene["characters"] = [patch]
            else:
                scene["character"].update(patch)
            with pytest.raises(SceneError) as error:
                validate_scene_dict(scene)
            path = "characters[0]" if cast else "character"
            assert str(error.value).startswith(path + "." + ("" if field == "outfit_color" else "wardrobe.") + field + " ")
    with pytest.raises(ValueError, match="authored_color"):
        configure_textile_bsdf(None, color, True, "cotton", {"roughness": .5, "sheen": .3}, .5)
