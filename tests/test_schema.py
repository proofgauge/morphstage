from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "scene.schema.json").read_text(encoding="utf-8"))
MORPHS = json.loads((ROOT / "schema" / "morphs.json").read_text(encoding="utf-8"))


def test_schema_declares_v1_and_morphs():
    assert SCHEMA["title"] == "morphstage.scene.v1"
    morph_props = SCHEMA["$defs"]["morphs"]["required"]
    assert morph_props == MORPHS["morphs"]
    assert len(morph_props) == 20
    assert "chest_volume" in morph_props
    assert "waist_hip_ratio" in morph_props
    assert "moonlit_night" in SCHEMA["properties"]["lighting"]["properties"]["preset"]["enum"]
    assert "shadow_lift" in SCHEMA["properties"]["lighting"]["properties"]
    assert "contrast_ratio" in SCHEMA["properties"]["lighting"]["properties"]
    assert "shadow_only" in SCHEMA["$defs"]["stage"]["properties"]["presentation"]["enum"]
    assert "silhouette" in SCHEMA["$defs"]["stage"]["properties"]["presentation"]["enum"]
    assert "background" in SCHEMA["$defs"]["stage"]["properties"]
    assert "venus_drape" in SCHEMA["properties"]["character"]["properties"]["outfit"]["enum"]
    assert "anatomical_figure" in SCHEMA["properties"]["character"]["properties"]["outfit"]["enum"]
    assert "marble" in SCHEMA["$defs"]["wardrobe"]["properties"]["fabric"]["enum"]
    assert "youtube_safe" in SCHEMA["$defs"]["wardrobe"]["properties"]["modesty_mode"]["enum"]
    assert "light_wrap" in SCHEMA["$defs"]["stage"]["properties"]
    assert "sleep_supine" in SCHEMA["properties"]["animation"]["properties"]["clip"]["enum"]
    assert "pray_orans" in SCHEMA["properties"]["animation"]["properties"]["clip"]["enum"]


@pytest.mark.parametrize("preset", sorted((ROOT / "presets").glob("*.json")))
def test_presets_validate(preset: Path):
    instance = json.loads(preset.read_text(encoding="utf-8"))
    jsonschema.validate(instance, SCHEMA)
    assert instance["schema"] == "morphstage.scene.v1"
    assert set(instance["character"]["morphs"]) == set(MORPHS["morphs"])


def test_rejects_smpl_free_contract_fields():
    instance = json.loads((ROOT / "presets" / "studio_turntable.json").read_text(encoding="utf-8"))
    instance["character"]["morphs"]["weight"] = 1.4
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance, SCHEMA)
