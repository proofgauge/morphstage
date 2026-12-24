"""Opt-in real-pack sport wind comparison. Does not download or write assets."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import diagnose_sport_waist_ease as d


def reverse_gap(points, old, new, triangles, threshold):
    """Probe ALL lower vertices, edge centres and face centres against both tops."""
    def inspect(surface):
        normals = d.recompute_normals(surface, triangles.reshape(-1))
        grid = d.SkinFaceGrid(surface, triangles.reshape(-1), normals)
        first = int(np.flatnonzero(grid.used)[0])
        return grid, first
    ga, ia = inspect(old)
    gb, ib = inspect(new)
    radius = max(threshold, float(np.linalg.norm(new-old, axis=1).max())) + 1e-7
    # Outside both expanded bands neither a threshold event nor a swept
    # triangle contact is possible over the linear transition.
    from itertools import combinations
    old_faces = old.astype(np.float64)[triangles]
    new_faces = new.astype(np.float64)[triangles]
    low = np.minimum(old_faces.min(1),new_faces.min(1))
    high = np.maximum(old_faces.max(1),new_faces.max(1))
    triples = tuple(combinations(range(6),3))
    # Any separating projection of the six endpoint vertices also separates
    # the entire linearly moving triangle. If undecided, split the time span.
    def separated(p, at, end, depth=0):
        vertices = np.concatenate((at,end))-p
        if np.any(vertices.min(0)>1e-10) or np.any(vertices.max(0)<-1e-10):
            return True
        for i,j,k in triples:
            axis = np.cross(vertices[j]-vertices[i],vertices[k]-vertices[i])
            length = float(np.linalg.norm(axis))
            if length < 1e-16:
                continue
            projections = vertices@(axis/length)
            if projections.min()>1e-10 or projections.max() < -1e-10:
                return True
        if depth>=10:
            return False
        mid=(at+end)*.5
        return separated(p,at,mid,depth+1) and separated(p,mid,end,depth+1)
    old_bad = new_bad = introduced = inside = near = uncertain = 0
    signs = {}
    for p in points:
        a = ga.nearest(p, ia, radius)
        b = gb.nearest(p, ib, radius)
        if a is None and b is None:
            continue
        near += 1
        ids=np.flatnonzero((low<=p+1e-10).all(1)&(high>=p-1e-10).all(1))
        uncertain += int(any(not separated(p,old_faces[i],new_faces[i]) for i in ids))
        def complete(hit, grid, surface):
            if hit is not None:
                return hit
            vertices = np.flatnonzero(grid.used)
            distances = np.linalg.norm(surface[vertices].astype(np.float64)-p, axis=1)
            i = int(distances.argmin())
            result = grid.nearest(p, int(vertices[i]), float(distances[i])+1e-9)
            assert result is not None
            return result
        a, b = complete(a, ga, old), complete(b, gb, new)
        def side(w):
            if w.signed is None: return "unoriented"
            if w.signed < -1e-5: return "under"
            if w.signed > 1e-5: return "over"
            return "surface"
        signed = side(a)+"_to_"+side(b)
        signs[signed] = signs.get(signed,0)+1
        prev, curr = a.distance < threshold-1e-5, b.distance < threshold-1e-5
        old_bad += int(prev); new_bad += int(curr); introduced += int(curr and not prev)
        inside += int(b.signed is not None and b.signed < -1e-5 and not (a.signed is not None and a.signed < -1e-5))
    return dict(samples=len(points), near=near, old_deficit=old_bad, new_deficit_total=new_bad,
                introduced_deficit=introduced, became_under_including_unoriented=inside,
                oriented_under_to_over=signs.get("under_to_over",0), signs=signs, uncertified_sweeps=uncertain)


def check(asset, template, label, wind, clip):
    scene = copy.deepcopy(template)
    if wind is not None:
        scene["wind"] = wind
    scene["animation"]["clip"] = clip
    baseline, _ = d.evaluate(scene, asset, False)
    fitted, _ = d.evaluate(scene, asset, True)
    np.testing.assert_array_equal(baseline["body"], fitted["body"])
    a = {v["name"]:v for v in baseline["layers"]}
    b = {v["name"]:v for v in fitted["layers"]}
    assert set(a) == set(b)
    for name in a:
        for k in ("indices", "skin_index", "skin_weight"):
            np.testing.assert_array_equal(a[name][k], b[name][k])
        if name != "top":
            for k in ("positions","posed"):
                np.testing.assert_array_equal(a[name][k], b[name][k])
    top, new = a["top"]["posed"], b["top"]["posed"]
    material = (a["top"]["positions"] != b["top"]["positions"]).any(1)
    np.testing.assert_array_equal(top[~material], new[~material])
    tri = a["top"]["indices"].reshape(-1,3)
    btri = a["bottom"]["indices"].reshape(-1,3)
    lower = a["bottom"]["posed"]
    body = baseline["body"]
    skin = asset["parts"]["skin"].reshape(-1,3)
    faces = (top != new).any(1)[tri].any(1)
    all_faces = np.ones(len(tri), bool)
    result = {"case": label, "clip": clip, "wind": baseline["wind"], "changed_faces":int(faces.sum()),
              "exact_remote_rows":int((~material).sum()), "bottom_exact":True}
    # A new intersection must touch a changed face, but its other face may
    # be anywhere in the top, bottom or skin. Compare pair identities, not totals.
    def report(k, old, new):
        result[k] = dict(old=len(old), new=len(new), introduced=len(new-old))
    report("self", set(d.strict_crossing_pairs(top,tri,faces,all_faces)),
           set(d.strict_crossing_pairs(new,tri,faces,all_faces)))
    report("body", d.mesh_crossings(top,tri[faces],body,skin), d.mesh_crossings(new,tri[faces],body,skin))
    report("layer", d.mesh_crossings(top,tri[faces],lower,btri), d.mesh_crossings(new,tri[faces],lower,btri))
    def cross(v):
        return np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])
    result["reversed"] = int((np.einsum("ij,ij->i",cross(top),cross(new))[faces]<0).sum())
    points, support = d.samples(top,tri,faces)
    next_points, _ = d.samples(new,tri,faces)
    result["top_body"] = d.clearance(points,next_points,body,skin,
        d.recompute_normals(body,asset["indices"]),d.collide.BODY_CLEARANCE,a["top"]["sources"][support])
    result["top_bottom"] = d.clearance(points,next_points,lower,btri,
        d.recompute_normals(lower,btri.reshape(-1)),d.collide.LAYER_CLEARANCE)
    below_points, _ = d.samples(lower,btri,np.ones(len(btri),bool))
    result["bottom_top"] = reverse_gap(below_points,top,new,tri,d.collide.LAYER_CLEARANCE)
    for evaluated in (baseline,fitted):
        d._assert_outside_body(evaluated)
        d._assert_layers(evaluated)
    def front(v):
        return d._front_poke_pixels(v,tri.reshape(-1),body,skin.reshape(-1),body,d._collision_normals(baseline))
    result["front"] = [front(top),front(new)]
    print(json.dumps(result, allow_nan=False), flush=True)
    return (not any(result[k]["introduced"] for k in ("self","body","layer"))
            and not any(result[k].get(v,0) for k in ("top_body","top_bottom","bottom_top")
                        for v in ("introduced_deficit","introduced_inside","missing"))
            # A lower sample belongs UNDER the top. Acquiring an oriented
            # under witness from an unoriented edge is not a crossing. Keep
            # the raw transitions visible and reject even an uncertified sweep.
            and result["bottom_top"]["oriented_under_to_over"] == 0
            and result["bottom_top"]["uncertified_sweeps"] == 0
            and result["reversed"] == 0 and result["front"][1] <= result["front"][0])


def zero_equivalence(asset, scene):
    """Preserve every 7213 waist-ease posed coordinate in the eight zero-wind poses."""
    from unittest.mock import patch
    profiles = d.profiles(asset)
    profiles["athletic"] = scene["character"]["morphs"]
    profiles["weight_only_heavy"] = {**profiles["short_heavy"], "belly":0.}
    profiles["belly_only_low_weight"] = {**profiles["short_heavy"], "weight":.15}
    cases = [(k,"walk") for k in ("neutral","default","athletic","tall_feminine","weight_only_heavy","belly_only_low_weight")]
    cases += [("athletic","pray_orans"),("tall_feminine","pray_orans")]
    for key, clip in cases:
        state = copy.deepcopy(scene)
        state["animation"]["clip"] = clip
        state["character"]["morphs"] = profiles[key]
        state["wind"] = dict(strength=0,gust=0,turbulence=0,direction_deg=40)
        state["weather"] = dict(rain_intensity=0,wetness=0)
        with patch.object(d.wardrobe,"material_reference",lambda *_:None):
            base, _ = d.evaluate(state,asset,True)
        new, _ = d.evaluate(state,asset,True)
        np.testing.assert_array_equal(base["body"],new["body"])
        assert [l["name"] for l in base["layers"]] == [l["name"] for l in new["layers"]]
        for old, fitted in zip(base["layers"],new["layers"],strict=True):
            for k in ("positions","posed","indices","skin_index","skin_weight"):
                np.testing.assert_array_equal(old[k],fitted[k])
        print(json.dumps(dict(zero_waist_parent_exact=key,clip=clip)),flush=True)


def main():
    asset = d.load_gnm_asset()
    if not asset["joint_morphs"]:
        raise SystemExit("Use the verified morph-aware GNM runtime pack")
    scene = d.load_scene(ROOT / "presets" / "athletic_walk.json")
    zero_equivalence(asset,scene)
    for case in [
        ("preset",None,scene["animation"]["clip"]),
        ("strong",dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40),scene["animation"]["clip"]),
        ("raised",dict(strength=.85,gust=.35,turbulence=.30,direction_deg=40),"pray_orans")
    ]:
        if not check(asset, scene, *case):
            raise SystemExit("NO-GO: "+case[0])


if __name__ == "__main__":
    main()
