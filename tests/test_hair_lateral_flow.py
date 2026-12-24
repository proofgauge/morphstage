"""Actual side-flow geometric diagnostic; visual gate remains separate."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))

from lib.scene import load_scene
from lib.character import evaluate_character
from lib.hair_strands import prepare_scalp_binding
from lib.hair_rest_comb import build_scalp_rest_comb,_head_orientation,_long_style_amount


def test_short_native_style_does_not_activate_long_ear_bias():
    assert _long_style_amount("short_textured",.035)==0.
    assert _long_style_amount("short_textured",.04)==0.
    assert _long_style_amount("short_textured",.10)>0.


def test_actual_idle_long_hair_side_flow_preserves_roots_and_contact():
    scene=load_scene(ROOT/"presets"/"athletic_walk.json")
    scene["animation"].update(clip="idle",fps=1,duration=1.)
    e=evaluate_character(scene,0.)
    a=e["asset"]
    b=prepare_scalp_binding(a,1.)
    center,xaxis,back,side=_head_orientation(a,b,e["body"])
    tri=b.faces[b.root_faces]
    weight=np.einsum("ni,ni->n",b.barycentric,side[tri])
    side_roots=weight>.5
    assert side_roots.sum()>30000
    comb=build_scalp_rest_comb(a,e["rest"],e["body"],length_m=.10,binding=b,wind=e["wind_force"])
    p=comb.bundle.positions
    roots=np.einsum("ni,nid->nd",b.barycentric,e["body"][b.cap[tri]])
    assert len(p)==120000 and np.max(np.linalg.norm(p[:,0]-roots,axis=1))<5e-7
    assert comb.guide_inside_count==0 and comb.child_radius_gap_failures==0
    assert .90<=comb.guide_arc_min_ratio<=comb.guide_arc_max_ratio<=1.18
    arc=np.linalg.norm(np.diff(p,axis=1),axis=2).sum(axis=1)
    assert .085<float(np.median(arc))<.105
    # Compare protrusion relative to each lateral scalp strand's own root,
    # not to the broad mask/head bounding box that also includes the neck.
    x=np.abs((p-center)@xaxis)
    outward=x.max(axis=1)-x[:,0]
    assert float(np.quantile(outward[side_roots],.95))<.019
    assert float(np.quantile(outward[side_roots],.99))<.026
    assert float(np.max(outward[side_roots]))<.032
    frontal=np.einsum("ni,ni->n",b.barycentric,b.front[tri])>.70
    posterior=(p[:,-1]-p[:,0])@back
    assert float(np.median(posterior[frontal]))>.020
