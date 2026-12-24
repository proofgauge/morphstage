"""Collar-only display fold geometry: no garment source/solver edits."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'blender'),str(ROOT/'tools')]

from lib import sport_folded_collar as fold
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib import character, plant
from skin_crossing_diagnostic import strict_crossing_pairs
from test_morph_joint_bind import profiles
from unittest.mock import patch


def test_shared_refinement_preserves_unchanged_surface():
    # A flat annulus with two original oriented boundary loops. The
    # collar is the central cut; the other loop must remain unthickened.
    p=np.array([[-.01,-.01,0],[.01,-.01,0],[.01,.01,0],[-.01,.01,0],
                [-.03,-.03,0],[.03,-.03,0],[.03,.03,0],[-.03,.03,0]],np.float32)
    tri=[]
    for i in range(4):
        j=(i+1)%4
        tri.extend([[i,i+4,j+4],[i,j+4,j]])
    tri=np.array(tri,np.int64)
    _,_,loops=fold._edges_and_loops(tri,len(p))
    collar=next(loop for loop in loops if set(loop)==set(range(4)))
    hem=next(loop for loop in loops if set(loop)==set(range(4,8)))
    pattern=fold._split_pattern(tri,{"collar":collar,"unchanged_0":hem},
                                np.array([0.]*4+[1.5]*4))
    q,u,refined=fold.folded_edge_surface(p,pattern)
    np.testing.assert_array_equal(q[hem],p[hem])
    np.testing.assert_array_equal(q[pattern["outer_points"]:],refined[pattern["inside_points"]])
    nt=pattern["outer_face_count"]
    face=p[tri]
    area=np.linalg.norm(np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0]),axis=1)
    refined_face=refined[u[:nt]]
    area_refined=np.linalg.norm(np.cross(refined_face[:,1]-refined_face[:,0],refined_face[:,2]-refined_face[:,0]),axis=1)
    sums=np.bincount(pattern["face_sources"][:nt],weights=area_refined,minlength=len(tri))
    np.testing.assert_allclose(sums,area,rtol=1e-6,atol=1e-10)
    assert len(fold._edges_and_loops(u,len(q))[2])==2
    assert strict_crossing_pairs(q,u,np.ones(len(u),bool),np.ones(len(u),bool))==[]


def test_official_neutral_walk_preserves_cuffs():
    asset=load_gnm_asset()
    if not asset["joint_morphs"]:
        pytest.skip("Use verified morph-aware fitted collar pack")
    scene=load_scene(ROOT/'presets/athletic_walk.json')
    scene['character']['morphs']=profiles(asset)['neutral']
    scene['character']['outfit']='sport_set'
    scene['character']['wardrobe']={}
    scene['animation']['clip']='walk'
    scene['wind']={'strength':0,'gust':0,'turbulence':0,'direction_deg':40}
    scene['weather']={'rain_intensity':0,'wetness':0}
    with patch.object(character,'get_asset',lambda:asset),patch.object(character,'_WIND_STATE',{}),patch.object(plant,'_STATE',{}):
        evaluated=character.evaluate_character(scene,.36)
    top=next(l for l in evaluated["layers"] if l["name"]=="top")
    source=top["sources"].copy()
    p=top["posed"].copy()
    tri=top["indices"].reshape(-1,3).copy()
    pattern=fold.build_edge_pattern(asset,top,evaluated["wardrobe"]["sleeve_length"])
    q,u,refined=fold.folded_edge_surface(top["posed"],pattern)
    np.testing.assert_array_equal(top["posed"],p)
    np.testing.assert_array_equal(top["sources"],source)
    np.testing.assert_array_equal(top["indices"].reshape(-1,3),tri)
    untouched=pattern["scalar"][:len(p)]>=1.
    np.testing.assert_array_equal(q[np.flatnonzero(untouched)],p[untouched])
    untouched_faces=untouched[tri].all(axis=1)
    nt=pattern["outer_face_count"];no=pattern["outer_points"]
    face_ids=pattern["face_sources"][:nt];kept=untouched_faces[face_ids]
    np.testing.assert_array_equal(face_ids[kept],np.flatnonzero(untouched_faces))
    np.testing.assert_array_equal(u[:nt][kept],tri[untouched_faces])
    assert len(fold._edges_and_loops(u,len(q))[2])==4
    assert sorted(len(loop) for k,loop in pattern["loops"].items() if k!="collar")==[38,38,80]
    changed=(pattern["depth"][u[:nt]]>0).any(axis=1)
    before=set(strict_crossing_pairs(refined,u[:nt],changed,np.ones(nt,bool)))
    after=set(strict_crossing_pairs(q[:no],u[:nt],changed,np.ones(nt,bool)))
    assert not (after-before)
    # Neutral-walk cuffs have pre-existing intersections; this assertion
    # checks only contacts involving the new collar return and wall.
    extras=np.arange(len(u))>=nt
    assert strict_crossing_pairs(q,u,extras,np.ones(len(u),bool))==[]
