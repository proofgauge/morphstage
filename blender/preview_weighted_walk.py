#!/usr/bin/env python3
"""Explicit comparison entry point; use the existing Blender renderer and scene."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

from lib import gnm_scene  # noqa: E402
from lib.walk_ik_preview import evaluate_weighted_walk_preview  # noqa: E402
from morphstage_render import main  # noqa: E402


def run():
    angle = float(os.environ.get("MORPHSTAGE_PREVIEW_TOE_ROLL","48"))
    if not math.isfinite(angle) or not 0 < angle <= 60:
        raise ValueError("Experimental toe roll must be in (0, 60] degrees")

    def preview(scene,time=0.,character=None):
        return evaluate_weighted_walk_preview(scene,time,character,toe_roll_deg=angle)

    # The normal executable still references its original evaluator. This
    # wrapper is a separate explicit command and must use a new output path.
    with patch.object(gnm_scene,"evaluate_character",preview):
        main()


if __name__ == "__main__":
    run()
