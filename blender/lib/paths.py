from __future__ import annotations

from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
BLENDER_DIR = LIB_DIR.parent
REPO_ROOT = BLENDER_DIR.parent
SCHEMA_PATH = REPO_ROOT / "schema" / "scene.schema.json"
MORPHS_PATH = REPO_ROOT / "schema" / "morphs.json"
PRESETS_DIR = REPO_ROOT / "presets"
