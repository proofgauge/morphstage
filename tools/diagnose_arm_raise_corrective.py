"""Independent, read-only raise-arm corrective study on arm source candidate C.

No exporter, rig, runtime, production asset or collision threshold is changed.
The right-shoulder response preserves the original signed local normal-volume
proxy; it is NOT a muscle simulation or a correction-disable operation.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"blender"), str(ROOT/"tools"), str(ROOT/"tests")]
from arm_source_contact import strict_skin_pairs, face_categories
from diagnose_arm_source_protection import arm_weight, prepare_poisson_candidate
from export_gnm import _load_gnm, _eval, _smoothstep
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.lbs import linear_blend_skin
from lib.scene import load_scene
from lib.motion import evaluate_animation, solve_pose


def prepare_raise_arm_candidate(model, source):
    """D: local right shoulder correction view of already prepared source C.

    Official full skinning weights and raw source side define the unchanged
    arm support. The old deltoid/trapezius scalar amplitude is retained.
    Four iterations of equal-weight one-ring diffusion on source skin normals
    regularize the direction; a fixed smooth support ramp protects the edge.
    Restore the original signed area integral of the local outward movement
    with one positive scale; this is a first-order volume proxy, not measured
    anatomical muscle volume. All other arrays remain the exact same objects.
    """
    alpha, _ = arm_weight(model, source)
    raw = _eval(model, identity=np.zeros(model.identity_dim, np.float32))
    old = source["correctives"]["raise_arm_r"]
    amp = np.linalg.norm(old, axis=1)
    # The .01 mm floor and .2 mm ramp make the influence go smoothly to zero
    # well away from the actual deltoid. They do not allow a collision.
    scope = (alpha > 0) & (raw[:, 0] < 0) & (amp > 1e-5)
    ramp = alpha * _smoothstep(1e-5, 2e-4, amp) * (raw[:, 0] < 0)
    ramp[~scope] = 0
    if not scope.any() or np.any(scope & source["masks"]["head"]):
        raise ValueError("Invalid official shoulder support")
    normal = source["normals"].astype(np.float64)
    tri = source["parts"]["skin"].reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate((
        tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]
    )), axis=1), axis=0)
    a = np.concatenate((edges[:, 0], edges[:, 1]))
    b = np.concatenate((edges[:, 1], edges[:, 0]))
    degree = np.bincount(a, minlength=len(raw))
    direction = normal.copy()
    for _ in range(4):
        accum = np.zeros_like(direction)
        np.add.at(accum, a, direction[b])
        average = np.divide(accum, degree[:, None], out=direction.copy(),
                            where=degree[:, None] > 0)
        direction = .5 * direction + .5 * average

    xyz = source["positions"][tri]
    area_tri = np.linalg.norm(np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0]), axis=1) / 6
    area = np.zeros(len(raw))
    for k in range(3):
        np.add.at(area, tri[:, k], area_tri)

    def outward(field):
        return np.einsum("ij,ij->i", field, normal)

    target = float(np.dot(area[scope], outward(old)[scope]))
    direction_field = amp[:, None] * direction
    anchor = float(np.dot(area[scope], (outward(old)*(1-ramp))[scope]))
    integral = float(np.dot(area[scope], (outward(direction_field)*ramp)[scope]))
    if not np.isfinite([target, anchor, integral]).all() or integral <= 0 or target <= anchor:
        raise ValueError("Nonpositive/invalid local shoulder volume proxy")
    field = old.copy()
    field[scope] = (old[scope]*(1-ramp[scope,None]) +
                    direction_field[scope]*((target-anchor)/integral)*ramp[scope,None])
    # Only round for presentation. Do NOT repair, drop, or forgive any pair.
    if not np.isfinite(field).all() or not np.array_equal(field[~scope], old[~scope]):
        raise ValueError("Corrective exterior changed")
    result = {**source, "correctives": {**source["correctives"], "raise_arm_r": field}}
    new_integral = float(np.dot(area[scope], outward(field)[scope]))
    lengths = np.linalg.norm(source["positions"][edges[:,0]]-source["positions"][edges[:,1]], axis=1)
    boundary = scope[edges].any(1) & ~scope[edges].all(1)
    local = scope[edges].any(1)

    def gradient(f, chosen):
        ids = edges[chosen]
        g = np.linalg.norm(f[ids[:,0]]-f[ids[:,1]], axis=1) / np.maximum(lengths[chosen], 1e-8)
        return [float(np.percentile(g,95)), float(g.max())]

    metadata = {
        "vertices": int(scope.sum()), "area_m2": float(area[scope].sum()),
        "volume_proxy_old_m3": target, "volume_proxy_new_m3": new_integral,
        "volume_proxy_ratio": new_integral / target,
        "max_old_mm": float(amp[scope].max()*1000),
        "max_new_mm": float(np.linalg.norm(field[scope],axis=1).max()*1000),
        "rms_new_mm": float(np.sqrt(np.mean(np.sum(field[scope]**2,axis=1)))*1000),
        "local_gradient_old_p95_max": gradient(old, local),
        "local_gradient_new_p95_max": gradient(field, local),
        "boundary_edge_count": int(boundary.sum()),
        "boundary_gradient_old_p95_max": gradient(old, boundary),
        "boundary_gradient_new_p95_max": gradient(field, boundary),
        "sha256_le_f32": hashlib.sha256(np.ascontiguousarray(field,dtype="<f4").tobytes()).hexdigest(),
    }
    return result, scope, metadata


def profile_states():
    scene = load_scene(ROOT/"presets/athletic_walk.json")
    athletic = scene["character"]["morphs"].copy()
    return scene, {"neutral": {}, "athletic": athletic,
                   "tall": {**athletic, "height": 1., "limb_length": 1.},
                   "heavy": {**athletic, "weight": .85, "belly": .65}}


def posed_body(asset, scene, state, clip, time=.36):
    ch = scene["character"]
    animation = dict(scene["animation"])
    animation.update(posture=ch.get("posture"), gait=ch.get("gait"), pose=ch.get("pose"), clip=clip)
    pose = evaluate_animation(animation,time,motion_root=ROOT)
    joints, rotations, _, correctives = solve_pose(asset,pose)
    rest = apply_morphs(asset,state,correctives)
    body = linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],
                             asset["skin_weight"],joints,rotations)
    return body, correctives


def body_report(old, source, candidate, scope):
    scene, profiles = profile_states()
    tri = old["parts"]["skin"].reshape(-1,3)
    labels = face_categories(old,tri)
    def arm(pairs):
        return {(i,j) for i,j in pairs if labels[i].endswith("_arm") or labels[j].endswith("_arm")}
    for label, state in profiles.items():
        # Zero corrective / static exact for every vertex; entire candidate
        # retains all earlier C source-only bind geometry and its limits.
        assert np.array_equal(apply_morphs(candidate,state),apply_morphs(source,state))
        for clip in ("reach","walk"):
            op, ox = posed_body(old,scene,state,clip)
            cp, cx = posed_body(source,scene,state,clip)
            dp, dx = posed_body(candidate,scene,state,clip)
            assert ox==cx==dx
            assert np.array_equal(cp[~scope],dp[~scope])
            opairs = strict_skin_pairs(op,tri)
            cpairs = strict_skin_pairs(cp,tri)
            dpairs = strict_skin_pairs(dp,tri)
            print(label,clip, "full old/C/D",len(opairs),len(cpairs),len(dpairs),
                  "arm old/C/D",len(arm(opairs)),len(arm(cpairs)),len(arm(dpairs)),
                  "D new-old/new-C/removed-C",len(dpairs-opairs),len(dpairs-cpairs),len(cpairs-dpairs),
                  "max C/D body displacement mm",float(np.linalg.norm(dp-cp,axis=1).max()*1000),
                  "D-only family",dict(Counter(tuple(sorted((labels[i],labels[j]))) for i,j in dpairs-cpairs)),
                  flush=True)


def cloth_report(source, candidate):
    from lib import character, plant
    from lib.collide import source_gaps, body_surface, covered_poke_count, spine_polyline
    # Existing thresholds and assertion routines, no test modifications.
    from test_cloth_collision import _assert_outside_body, _assert_layers, _collision_normals
    from diagnose_business_sleeve import (source_edges,shortest_track,arm_chain,arm_progress,
        skin_group,track_mm,ROOT_LIMIT,CUFF_LIMIT,widths_mm,SECTION_TARGETS,SECTION_HALF_WIDTH)
    scene, profiles = profile_states()

    def evaluate(asset,state,clip,outfit):
        s=deepcopy(scene)
        s["character"].update(morphs=state,outfit=outfit,wardrobe={"sleeve_length":1.},hair="none",beard="none")
        s["animation"]["clip"]=clip
        s["wind"]={"direction_deg":40,"strength":0,"gust":0,"turbulence":0}
        s["weather"]={"rain_intensity":0,"wetness":0}
        with patch.object(character,"_ASSET",asset),patch.object(character,"_WIND_STATE",{}),patch.object(plant,"_STATE",{}):
            return character.evaluate_character(s,.36)

    def analyze(ev):
        co=_collision_normals(ev)
        layers={layer["name"]:layer for layer in ev["layers"]}
        gaps={k:float(source_gaps(layer["posed"],ev["body"],co,layer["sources"]).min())*1000
           for k,layer in layers.items() if layer.get("sources") is not None and len(layer["sources"])==len(layer["posed"])}
        try:
            _assert_outside_body(ev)
            body="PASS"
        except AssertionError as e:
            body="FAIL "+str(e)
        try:
            _assert_layers(ev)
            layer_gate="PASS"
        except AssertionError as e:
            layer_gate="FAIL "+str(e)
        poke=None
        if "belt" in layers:
            surf=body_surface(ev["body"],co,ev["asset"]["masks"]["skin"])
            poke=covered_poke_count(layers["top"]["posed"],layers["belt"]["posed"],
                layers["belt"]["indices"],spine=spine_polyline(ev["joints"],ev["asset"]["manifest"]["jointNames"]),
                inner_indices=layers["top"]["indices"],surface=surf)
        return gaps,body,layer_gate,poke

    def top(ev):
        l=next(l for l in ev["layers"] if l["name"]=="top")
        return {**l,"rest":l["positions"],"final":l["posed"],
                "positions_by_id":{int(v):i for i,v in enumerate(l["sources"])}}

    def path_lengths(c,d):
        a,b=top(c),top(d)
        assert np.array_equal(a["sources"],b["sources"]) and np.array_equal(a["indices"],b["indices"])
        ids=a["sources"];edges=source_edges(a)
        w,h,_=skin_group(source,"right")
        eligible=ids[(w[ids]>=.5)&(h[ids]<.5)]
        progress=arm_progress(source["positions"][eligible],
            arm_chain(source["joint_bind"],source["manifest"]["jointNames"],"right"))
        e=set(eligible.tolist());edges2=[(i,j) for i,j in edges if i in e and j in e]
        path=shortest_track(edges2,a,eligible[progress<=ROOT_LIMIT],
                            eligible[(progress>=CUFF_LIMIT)&(progress<=1)])
        if not path:
            return None
        ci=[a["positions_by_id"][i] for i in path];di=[b["positions_by_id"][i] for i in path]
        return [track_mm(x[key][ii]) for x,ii in [(a,ci),(b,di)] for key in ("rest","final")]

    def section_widths(e):
        t=top(e);ids=t["sources"];names=source["manifest"]["jointNames"]
        armw,handw,_=skin_group(source,"right")
        eligible=ids[(armw[ids]>=.5)&(handw[ids]<.5)]
        progress=arm_progress(source["positions"][eligible],arm_chain(source["joint_bind"],names,"right"))
        chain=arm_chain(e["joints"],names,"right")
        result={}
        for target in SECTION_TARGETS:
            section=eligible[np.abs(progress-target)<=SECTION_HALF_WIDTH]
            ii=[t["positions_by_id"][int(v)] for v in section]
            result[str(target)]=widths_mm(t["final"][ii],chain,target)
        return result

    for label,state in profiles.items():
        for clip in ("reach","walk"):
            c=evaluate(source,state,clip,"sport_set")
            d=evaluate(candidate,state,clip,"sport_set")
            print("SPORT",label,clip,"C",analyze(c),"D",analyze(d),
                  "right fixed sleeve arc rest/final C,D mm",path_lengths(c,d),
                  "final section widths C/D mm",section_widths(c),section_widths(d),flush=True)
    for label in ("athletic","heavy"):
        c=evaluate(source,profiles[label],"reach","business_suit")
        d=evaluate(candidate,profiles[label],"reach","business_suit")
        print("BUSINESS",label,"C",analyze(c),"D",analyze(d),
              "right fixed sleeve arc rest/final C,D mm",path_lengths(c,d),flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--weights",type=Path,required=True)
    ap.add_argument("--asset-dir",type=Path,required=True)
    ap.add_argument("--only", choices=("body","cloth","metadata"), default=None)
    args=ap.parse_args()
    model=_load_gnm(args.weights)
    old=load_gnm_asset(args.asset_dir)
    source,_,_=prepare_poisson_candidate(model,old)
    candidate,scope,metadata=prepare_raise_arm_candidate(model,source)
    print("D metadata",metadata,flush=True)
    for name, array in source.items():
        if name!="correctives":
            assert candidate[name] is array
    for name, array in source["correctives"].items():
        if name!="raise_arm_r":
            assert candidate["correctives"][name] is array
    if args.only in (None,"body"):
        body_report(old,source,candidate,scope)
    if args.only in (None,"cloth"):
        cloth_report(source,candidate)
    print("HOLD: research only; heavy profile still fails. No production change.")


if __name__=="__main__":
    main()
