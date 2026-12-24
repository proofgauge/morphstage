"""Explicit-only genuine GNM test of experimental simultaneous panel contacts.

Use the normal official pack preparation. Run this one case manually
(`python -m pytest tests/diagnose_panel_contact.py -q -s`) before offering any
production integration. Normal pytest collection and workflows are unchanged.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import character, collide, plant  # noqa: E402
from lib.panel_contact_experiment import ContactRow, _project_rows, repair_panel_contacts  # noqa: E402
from test_cloth_collision import (  # noqa: E402
    _assert_layers, _assert_outside_body, _collision_normals, _front_poke_pixels, _scene,
)
from test_gnm_visual_diagnostic import _project  # noqa: E402


def test_coupled_linear_rows_known_intersection_and_infeasible():
    # Independent hand-derived constraints: x >= .006 and -.6x+.8y >= 0.
    # The coupled solution must preserve both, not overwrite either row.
    row=ContactRow(np.array([0]),np.array([1.]),np.array([1.,0,0]),.006)
    skin=ContactRow(np.array([0]),np.array([1.]),np.array([-.6,.8,0]),0.)
    d,residual=_project_rows([row,skin],1,passes=64,trust=.02)
    np.testing.assert_allclose(d[0],[.006,.0045,0],atol=1e-7)
    assert residual<1e-7
    incompatible=ContactRow(np.array([0]),np.array([1.]),np.array([-1.,0,0]),.006)
    d,residual=_project_rows([row,incompatible],1,passes=64,trust=.02)
    assert residual>.001
    assert np.linalg.norm(d[0])<=.02+1e-8


def test_exact_wind_roman_toga_kneel_local_contact_repair(monkeypatch,capsys):
    # These are the existing PR9 exact outfit, pose, time and wind settings.
    # The candidate is explicitly evaluated atop that wind-only branch.
    scene=_scene("roman_toga","kneel",{"strength":.8,"direction_deg":40,"gust":.35,"turbulence":.25})
    with monkeypatch.context() as patch:
        patch.setattr(character,"_WIND_STATE",{})
        patch.setattr(plant,"_STATE",{})
        start=time.perf_counter()
        result=character.evaluate_character(scene,.36)
        original_seconds=time.perf_counter()-start
    manifest=result["asset"]["manifest"]
    assert (manifest["vertexCount"],manifest["triangleCount"],manifest["jointCount"])==(37105,74000,64)
    assert manifest.get("sourceWeightsSha256")=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    np.testing.assert_allclose(result["wind_force"],[.5126773715019226,.010744771920144558,.6109850406646729],atol=1e-7)
    layers={layer["name"]:layer for layer in result["layers"]}
    outer,inner=layers["toga"],layers["tunica"]
    norms=_collision_normals(result)
    body=collide.body_surface(result["body"],norms,result["asset"]["masks"]["skin"])
    spine=collide.spine_polyline(result["joints"],manifest["jointNames"])
    old_count=collide.covered_poke_count(inner["posed"],outer["posed"],outer["indices"],
                                        spine=spine,inner_indices=inner["indices"],surface=body)
    assert old_count>0, "The previously observed failure did not reproduce on this exact run"
    _assert_outside_body(result)
    start=time.perf_counter()
    repaired=repair_panel_contacts(inner["posed"],outer["posed"],outer["indices"],
                                   spine,body,inner["indices"])
    report={
        "old_count":old_count,"accepted_sampled_only":repaired.accepted,"reason":repaired.reason,
        "original_seconds":original_seconds,"repair_seconds":time.perf_counter()-start,
        "wind_force":result["wind_force"].tolist(),"history":repaired.history,
    }
    with capsys.disabled():
        print("MORPHSTAGE_PANEL_CONTACT_EXPERIMENT "+json.dumps(report,separators=(",",":"),allow_nan=False))
    if not repaired.accepted:
        np.testing.assert_array_equal(repaired.positioned,outer["posed"])
    assert repaired.accepted, repaired.reason
    # Full real garment safety checks, not just the selected local pair.
    new={**result,"layers":[{**layer,"posed":repaired.positioned}
                             if layer["name"]=="toga" else dict(layer)
                             for layer in result["layers"]]}
    for old,changed in zip(result["layers"],new["layers"],strict=True):
        np.testing.assert_array_equal(old["indices"],changed["indices"])
        if old["name"]!="toga":
            np.testing.assert_array_equal(old["posed"],changed["posed"])
    _assert_outside_body(new)
    _assert_layers(new,outfit="roman_toga",clip="kneel",time=.36)
    poke_pixels=_front_poke_pixels(repaired.positioned,outer["indices"],inner["posed"],
                                   inner["indices"],result["body"],norms)
    assert poke_pixels==0
    retained=[]
    for yaw in (0,90):
        masks=[np.any(_project([(2,verts,outer["indices"],(111,143,171))],yaw)
                          !=np.array([31,36,45]),axis=2)
               for verts in (outer["posed"],repaired.positioned)]
        retained.append(float(np.count_nonzero(masks[0]&masks[1])/np.count_nonzero(masks[0])))
    with capsys.disabled():
        print("MORPHSTAGE_PANEL_CONTACT_COVERAGE "+json.dumps({"front_poke_pixels":poke_pixels,"retained":retained}))
    assert min(retained)>=.95
