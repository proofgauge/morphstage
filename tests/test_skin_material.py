"""Test actual photoreal skin units and authored color without a fake body mesh."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.materials import (  # noqa: E402
    SKIN_SCATTER_LENGTH_M, SKIN_SSS_RADIUS, SKIN_SSS_SCALE_M,
    configure_photoreal_skin_bsdf, hex_to_rgb, srgb_linear,
)
from lib.eye_materials import srgb_linear as eye_srgb_linear  # noqa: E402


def _sockets(with_scale=True):
    values={"Base Color":(.36,.2,.09,1.),"Subsurface Radius":(1.,.2,.1),
            "Subsurface Weight":.18,"Roughness":.42,"Coat Weight":.08,
            "Coat Roughness":.08,"IOR":1.5}
    if with_scale:
        values["Subsurface Scale"]=.05
    return SimpleNamespace(inputs={k:SimpleNamespace(default_value=v) for k,v in values.items()})


def test_skin_srgb_and_transport_units_are_physical():
    assert srgb_linear(hex_to_rgb("#5c3317")) == pytest.approx(
        (.10702310297826761,.033104766570885055,.008568125618069307),
    )
    assert srgb_linear((0.,.5,1.)) == pytest.approx((0.,.21404114048223255,1.))
    assert eye_srgb_linear is srgb_linear
    assert SKIN_SCATTER_LENGTH_M == pytest.approx((.001815541,.001021346,.000645286))
    assert tuple(SKIN_SSS_SCALE_M*r for r in SKIN_SSS_RADIUS)==pytest.approx(SKIN_SCATTER_LENGTH_M)


def test_skin_bsdf_changes_only_color_space_and_scatter_distance():
    for has_scale in (False,True):
        obj=_sockets(has_scale)
        before={k:v.default_value for k,v in obj.inputs.items()}
        configure_photoreal_skin_bsdf(obj,"#5c3317")
        after={k:v.default_value for k,v in obj.inputs.items()}
        assert after["Base Color"]==pytest.approx((*srgb_linear(hex_to_rgb("#5c3317")),1.))
        if has_scale:
            assert after["Subsurface Scale"]==pytest.approx(SKIN_SSS_SCALE_M)
            assert after["Subsurface Radius"]==pytest.approx(SKIN_SSS_RADIUS)
        else:
            assert after["Subsurface Radius"]==pytest.approx(SKIN_SCATTER_LENGTH_M)
        for key in ("Subsurface Weight","Roughness","Coat Weight","Coat Roughness","IOR"):
            assert before[key]==after[key]
