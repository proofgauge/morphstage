"""Explicit-only one-pose analytical and genuine toga equilibrium diagnostics."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import character,collide,plant  # noqa: E402
from lib.panel_contact_experiment import ContactRow  # noqa: E402
from lib.panel_contact_constraints import edge_constraint_rows  # noqa: E402
from lib.toga_material_equilibrium import _linear_jacobi,equilibrate_toga  # noqa: E402
from test_cloth_collision import (  # noqa: E402
    _scene,_collision_normals,_assert_outside_body,_assert_layers,_front_poke_pixels,
)
from test_gnm_visual_diagnostic import _project  # noqa: E402


def test_shared_jacobi_field_analytic_contacts_and_true_length():
    pre=np.zeros((255,3));pre[:,1]=.6;pre[-15:,1]=.02
    anchors=np.array([0,1])
    a=ContactRow(np.array([2]),np.array([1.]),np.array([1.,0.,0.]),.006)
    b=ContactRow(np.array([2]),np.array([1.]),np.array([-.6,.8,0.]),0.)
    d,r=_linear_jacobi([a,b],len(pre),pre,pre,anchors,.05,passes=128)
    np.testing.assert_allclose(d[2],[.006,.0045,0],atol=1e-7)
    assert r<1e-7 and np.all(d[anchors]==0)
    c=ContactRow(np.array([2]),np.array([1.]),np.array([-1.,0.,0.]),.006)
    _,r=_linear_jacobi([a,c],len(pre),pre,pre,anchors,.05)
    assert r>=.0059
    pre[2,0]=.112;free=np.ones(len(pre),dtype=bool);free[anchors]=False
    rows=edge_constraint_rows(pre,[[0,2]],[.1],free)
    d,r=_linear_jacobi(rows,len(pre),pre,pre,anchors,.05,passes=64)
    assert abs(d[2,0]+.004)<1e-7 and r<1e-7


def test_real_frozen_toga_kneel_equilibrium(monkeypatch,capsys):
    # Exactly the rejected PR9 wind-only pose. Capture actual material and
    # pre-collision positions, but still evaluate the full original path once
    # so the finalized inner garment, true skin normals and other layers are
    # available to the independent candidate.
    scene=_scene("roman_toga","kneel",{"strength":.8,"direction_deg":40,"gust":.35,"turbulence":.25})
    captured=[]
    original=character.resolve_garment_collisions
    def observe(body,normals,skin,layers,joints,names):
        toga=next(q for q in layers if q["name"]=="toga")
        captured.append((toga["positions"].copy(),toga["posed"].copy(),toga["indices"].copy()))
        return original(body,normals,skin,layers,joints,names)
    with monkeypatch.context() as patch:
        patch.setattr(character,"_WIND_STATE",{})
        patch.setattr(plant,"_STATE",{})
        patch.setattr(character,"resolve_garment_collisions",observe)
        result=character.evaluate_character(scene,.36)
    assert len(captured)==1
    manifest=result["asset"]["manifest"]
    assert (manifest["vertexCount"],manifest["triangleCount"],manifest["jointCount"])==(37105,74000,64)
    assert manifest.get("sourceWeightsSha256")=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    np.testing.assert_allclose(result["wind_force"],[.5126773715019226,.010744771920144558,.6109850406646729],atol=1e-7)
    rest,pre,indices=captured[0];layers={q["name"]:q for q in result["layers"]}
    old,inner=layers["toga"],layers["tunica"]
    np.testing.assert_array_equal(old["indices"],indices)
    norms=_collision_normals(result)
    surface=collide.body_surface(result["body"],norms,result["asset"]["masks"]["skin"])
    spine=collide.spine_polyline(result["joints"],manifest["jointNames"])
    def checkpoint(row):
        with capsys.disabled():print("MORPHSTAGE_TOGA_MATERIAL_EQUILIBRIUM "+json.dumps(row,separators=(",",":"),allow_nan=False),flush=True)
    started=time.perf_counter()
    candidate=equilibrate_toga(rest,pre,indices,inner["posed"],inner["indices"],surface,spine,checkpoint=checkpoint)
    with capsys.disabled():
        print("MORPHSTAGE_TOGA_MATERIAL_RESULT "+json.dumps({
            "pair_only":candidate.accepted,"reason":candidate.reason,"seconds":time.perf_counter()-started},separators=(",",":")),flush=True)
    if not candidate.accepted:
        np.testing.assert_array_equal(candidate.positioned,pre)
    assert candidate.accepted,candidate.reason
    # Only a successful sampled pair/material result proceeds to the real
    # complete scene, prior body, covered-layer, raster and coverage gates.
    new={**result,"layers":[{**q,"posed":candidate.positioned} if q["name"]=="toga" else dict(q) for q in result["layers"]]}
    _assert_outside_body(new);_assert_layers(new,outfit="roman_toga",clip="kneel",time=.36)
    assert _front_poke_pixels(candidate.positioned,indices,inner["posed"],inner["indices"],result["body"],norms)==0
    retained=[]
    for yaw in (0,90):
        masks=[np.any(_project([(2,verts,indices,(111,143,171))],yaw)!=np.array([31,36,45]),axis=2)
               for verts in (old["posed"],candidate.positioned)]
        retained.append(float(np.count_nonzero(masks[0]&masks[1])/np.count_nonzero(masks[0])))
    assert min(retained)>=.95
