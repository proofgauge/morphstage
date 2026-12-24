"""Isolated, bounded rest-space shoulder corrective for arm-only diagnostics."""
from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import patch

import numpy as np

from . import character as character_module
from .lbs import linear_blend_skin

# Existing one-sided GNM raise-arm corrective is ~7.3 mm at its maximum.
# This experimental rest-space displacement is similarly bounded; it is
# not a learned anatomical blend shape or a guarantee against all collisions.
MAX_REST_DELTA_M = 0.0075
ITERATIONS = 96


def _edges(triangles):
    return np.unique(
        np.sort(np.concatenate((triangles[:, [0, 1]], triangles[:, [1, 2]],
                                triangles[:, [2, 0]])), axis=1), axis=0,
    )


def shoulder_zone(asset):
    """Immutable source region: shoulder blend and two topological rings."""
    names = asset["manifest"]["jointNames"]
    positions = asset["positions"]
    skin = np.asarray(asset["masks"]["skin"], dtype=bool)
    weights, indices = asset["skin_weight"], asset["skin_index"]
    bind = asset["joint_bind"]
    triangles = np.asarray(asset["indices"], dtype=np.int32).reshape(-1, 3)
    edges = _edges(triangles)
    mobility = np.zeros(len(positions), dtype=np.float64)
    allowed = []
    for side, sign in (("left", 1.), ("right", -1.)):
        arm = names.index(f"{side}_arm")
        alpha = np.sum(weights * (indices == arm), axis=1)
        other = np.sum(weights * np.isin(indices, (
            names.index(f"{side}_shoulder"), names.index("spine_3"), names.index("spine_2"),
        )), axis=1)
        blend = (alpha > .001) & (alpha < .999) & (other > .001) & (alpha+other > .999)
        # Seed from genuine bind shoulder-blend weights, not pose or image.
        mobility[blend] = np.sqrt(4 * alpha[blend] * (1-alpha[blend]))
        near = ((alpha+other > .999)
                & (np.linalg.norm(positions-bind[arm], axis=1) < .14)
                & skin & (positions[:, 0]*sign > .06))
        allowed.append(near)
    seed_count = int(np.count_nonzero(mobility))
    if not seed_count or np.any((mobility>0) & ~skin):
        raise ValueError("Official shoulder blend source region is empty or outside skin")
    for ring in range(2):
        for near in allowed:
            used = (mobility > 0) & near
            neighbors = np.unique(edges[used[edges].any(axis=1)].reshape(-1))
            added = neighbors[(~used[neighbors]) & near[neighbors]]
            mobility[added] = .35**(ring+1)
    changed = mobility > 0
    e = edges[changed[edges].any(axis=1)]
    tr = triangles[changed[triangles].any(axis=1)]
    nodes = np.unique(np.concatenate((e.reshape(-1), tr.reshape(-1))))
    lookup = np.full(len(positions), -1, dtype=np.int32)
    lookup[nodes] = np.arange(len(nodes))
    arm_ids = [i for i, name in enumerate(names)
               if any(name == f"{s}_{p}" or name.startswith(f"{s}_hand_")
                      for s in ("left", "right") for p in ("arm", "elbow", "hand", "shoulder"))]
    arm_affected = np.sum(weights * np.isin(indices, arm_ids), axis=1) > .01
    return {
        "nodes": nodes, "mobility": mobility[nodes], "edges": lookup[e], "triangles": lookup[tr],
        "source_mask": changed, "seed_count": seed_count,
        "audit_edges": edges[arm_affected[edges].any(axis=1)],
        "audit_triangles": triangles[arm_affected[triangles].any(axis=1)],
    }


def _strain(rest, posed, uncorrected, zone):
    e, tr = zone["audit_edges"], zone["audit_triangles"]
    l0 = np.linalg.norm(rest[e[:, 1]]-rest[e[:, 0]], axis=1)
    valid = l0 > 1e-5
    l = np.linalg.norm(posed[e[:, 1]]-posed[e[:, 0]], axis=1)[valid]
    ratio = l/l0[valid]
    def crosses(points):
        return np.cross(points[tr[:, 1]]-points[tr[:, 0]], points[tr[:, 2]]-points[tr[:, 0]])
    n0, n, raw = crosses(rest), crosses(posed), crosses(uncorrected)
    area0, area, ar = (np.linalg.norm(v, axis=1) for v in (n0, n, raw))
    keep = area0 > 1e-8
    aratio = area[keep]/area0[keep]
    flip = (np.sum(n*raw, axis=1) < 0) & keep & (ar > 1e-8)
    # Track angle distortion with the actual original source triangle angles.
    def angles(points):
        q = points[tr[keep]]
        result = []
        for i in range(3):
            a, b = q[:, (i+1)%3]-q[:, i], q[:, (i+2)%3]-q[:, i]
            denominator = np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-15)
            result.append(np.degrees(np.arccos(np.clip(np.sum(a*b,axis=1)/denominator,-1,1))))
        return np.stack(result, axis=1)
    angle_delta = np.abs(angles(posed)-angles(rest))
    return {
        "edges": int(valid.sum()), "small_edges_excluded": int((~valid).sum()),
        "edge_over_2": int(np.count_nonzero(ratio > 2)),
        "edge_below_quarter": int(np.count_nonzero(ratio < .25)),
        "edge_ratio_max": float(ratio.max()), "edge_ratio_p99": float(np.quantile(ratio,.99)),
        "edge_stretch_max_m": float((l-l0[valid]).max()),
        "triangles": int(keep.sum()), "small_triangles_excluded": int((~keep).sum()),
        "area_over_3": int(np.count_nonzero(aratio > 3)),
        "area_below_quarter": int(np.count_nonzero(aratio < .25)),
        "area_ratio_max": float(aratio.max()),
        "triangle_normal_reversal": int(flip.sum()),
        "angle_delta_p99_deg": float(np.quantile(angle_delta,.99)),
        "angle_delta_max_deg": float(angle_delta.max()),
    }


def shoulder_corrective(asset, rest, joints, rotations, zone=None):
    """Derive a deterministic local rest delta from actual posed strain.

    Original weight/index arrays, source topology, joint coordinates and
    rotations are never changed. Pinned outer neighborhood nodes maintain
    the torso/arm shape. The bounded Jacobi solve improves local edge
    lengths and triangle areas; affine inverse converts the result into
    the existing shared morphed rest-space, before full body/garment skin.
    """
    zone = shoulder_zone(asset) if zone is None else zone
    nodes = zone["nodes"]
    mu = zone["mobility"]
    movable = mu > 0
    ids = np.flatnonzero(movable)
    indices, weights = asset["skin_index"], asset["skin_weight"]
    bind = asset["joint_bind"]
    rest64 = np.asarray(rest[nodes], dtype=np.float64)
    base = linear_blend_skin(rest, bind, indices, weights, joints, rotations)
    p0 = base[nodes].astype(np.float64)
    p = p0.copy()
    affine = np.sum(rotations[indices[nodes[ids]]] * weights[nodes[ids], :, None, None], axis=1).astype(np.float64)
    singular = np.linalg.svd(affine, compute_uv=False)
    if not np.isfinite(singular).all() or float(singular.min()) < .35:
        raise ValueError("Shoulder corrective affine inverse unsafe")
    inv = np.linalg.inv(affine)
    e = zone["edges"]
    a,b = e.T
    l0 = np.linalg.norm(rest64[b]-rest64[a],axis=1)
    good = l0 > 1e-5
    a,b,l0 = a[good], b[good], l0[good]
    ew = .003/np.maximum(l0,.001)
    mobility_sum = mu[a]+mu[b]
    wa,wb = mu[a]/mobility_sum,mu[b]/mobility_sum
    edeg = np.bincount(np.r_[a,b], weights=np.r_[ew,ew], minlength=len(nodes))
    ta,tb,tc = zone["triangles"].T
    ar0 = np.linalg.norm(np.cross(rest64[tb]-rest64[ta],rest64[tc]-rest64[ta]),axis=1)
    good = ar0 > 1e-8
    ta,tb,tc,ar0 = ta[good],tb[good],tc[good],ar0[good]
    tw = .003/np.maximum(np.sqrt(ar0),.001)
    tdeg = np.bincount(np.r_[ta,tb,tc], weights=np.r_[tw,tw,tw], minlength=len(nodes))
    uncorrected_cross = np.cross(p0[tb]-p0[ta],p0[tc]-p0[ta])
    uncorrected_area = np.linalg.norm(uncorrected_cross,axis=1)
    reference_normal = uncorrected_cross/np.maximum(uncorrected_area,1e-15)[:,None]
    corners = [(ta,tb,tc),(tb,tc,ta),(tc,ta,tb)]
    angle_refs = []
    for c0,c1,c2 in corners:
        u,v = rest64[c1]-rest64[c0],rest64[c2]-rest64[c0]
        denominator = np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1),1e-15)
        angle_refs.append(np.arccos(np.clip(np.sum(u*v,axis=1)/denominator,-1,1)))
    for _ in range(ITERATIONS):
        v = p[b]-p[a]
        length = np.linalg.norm(v,axis=1)
        goal = np.clip(length,l0*.8,l0*1.2)
        vec = v*((length-goal)/np.maximum(length,1e-12))[:,None]
        move = np.zeros_like(p)
        np.add.at(move,a,vec*(wa*ew)[:,None])
        np.add.at(move,b,-vec*(wb*ew)[:,None])
        p[ids] += .85*move[ids]/np.maximum(edeg[ids,None],1e-10)
        # Actual triangle area gradient, preserving the source surface
        # against highly stretched/sliver cells without flattening the pose.
        cp = np.cross(p[tb]-p[ta],p[tc]-p[ta])
        area = np.sum(cp*reference_normal,axis=1)
        normal = reference_normal
        ga,gb,gc = (np.cross(v,normal) for v in (p[tb]-p[tc],p[tc]-p[ta],p[ta]-p[tb]))
        den = (mu[ta]*np.sum(ga*ga,axis=1)+mu[tb]*np.sum(gb*gb,axis=1)
               +mu[tc]*np.sum(gc*gc,axis=1))
        aim = np.clip(area,ar0*.7,ar0*1.5)
        step = -(area-aim)/np.maximum(den,1e-14)*tw
        move = np.zeros_like(p)
        np.add.at(move,ta,ga*(step*mu[ta])[:,None])
        np.add.at(move,tb,gb*(step*mu[tb])[:,None])
        np.add.at(move,tc,gc*(step*mu[tc])[:,None])
        p[ids] += .65*move[ids]/np.maximum(tdeg[ids,None],1e-10)
        # Local source angle constraint in the same bounded correction region.
        move = np.zeros_like(p)
        max_distortion = np.deg2rad(20.)
        for (c0,c1,c2), ref_angle in zip(corners,angle_refs,strict=True):
            u,v = p[c1]-p[c0],p[c2]-p[c0]
            lu,lv = np.linalg.norm(u,axis=1),np.linalg.norm(v,axis=1)
            uh,vh = u/np.maximum(lu,1e-12)[:,None],v/np.maximum(lv,1e-12)[:,None]
            cos = np.clip(np.sum(uh*vh,axis=1),-1,1)
            angle = np.arccos(cos)
            sine = np.maximum(np.sqrt(np.maximum(1-cos*cos,0)),1e-4)
            g1 = -(vh-cos[:,None]*uh)/np.maximum(lu*sine,1e-12)[:,None]
            g2 = -(uh-cos[:,None]*vh)/np.maximum(lv*sine,1e-12)[:,None]
            g0 = -g1-g2
            den = mu[c0]*np.sum(g0*g0,axis=1)+mu[c1]*np.sum(g1*g1,axis=1)+mu[c2]*np.sum(g2*g2,axis=1)
            aim = np.clip(angle,ref_angle-max_distortion,ref_angle+max_distortion)
            step = -(angle-aim)/np.maximum(den,1e-14)*tw
            np.add.at(move,c0,g0*(step*mu[c0])[:,None])
            np.add.at(move,c1,g1*(step*mu[c1])[:,None])
            np.add.at(move,c2,g2*(step*mu[c2])[:,None])
        p[ids] += .12*move[ids]/np.maximum(3*tdeg[ids,None],1e-10)
        # Bound the actual rest delta, not an unrelated post-skin translation.
        dr = np.einsum("nij,nj->ni",inv,p[ids]-p0[ids])
        distance = np.linalg.norm(dr,axis=1)
        dr *= np.minimum(1,MAX_REST_DELTA_M/np.maximum(distance,1e-12))[:,None]
        p[ids] = p0[ids]+np.einsum("nij,nj->ni",affine,dr)
    delta = np.zeros_like(rest)
    delta[nodes[ids]] = dr
    projected = linear_blend_skin(rest+delta,bind,indices,weights,joints,rotations)
    error = float(np.linalg.norm(projected[nodes]-p,axis=1).max())
    if not np.isfinite(projected).all() or error > 1e-6:
        raise ValueError(f"Shoulder corrective source reskin mismatch: {error:.9g} m")
    if not np.array_equal(projected[~zone["source_mask"]],base[~zone["source_mask"]]):
        raise RuntimeError("Shoulder corrective altered vertices outside its source neighborhood")
    raw = _strain(rest,base,base,zone)
    corrected = _strain(rest,projected,base,zone)
    angle_ok = all(corrected[k] <= raw[k]+1e-5 for k in ("angle_delta_p99_deg","angle_delta_max_deg"))
    report = {
        "seed_sources": zone["seed_count"], "active_sources": int(movable.sum()),
        "max_rest_delta_m": float(np.linalg.norm(delta,axis=1).max()),
        "affine_min_singular": float(singular.min()),
        "reskin_error_m": error, "uncorrected": raw, "corrected": corrected,
        "angle_nonregression": bool(angle_ok),
        "edge_area_gate": all(corrected[x] == 0 for x in
                 ("edge_over_2","edge_below_quarter","area_over_3","area_below_quarter","triangle_normal_reversal")),
    }
    return delta, projected, report


@contextmanager
def shoulder_corrective_context(captured):
    """Same rest delta on body and fixed source-linked wardrobe topology."""
    original_morph = character_module.apply_morphs
    original_wardrobe = character_module.build_wardrobe

    def corrected_rest(asset,morphs,extras=None):
        if asset is not captured["asset"] or "rest_before" in captured:
            raise ValueError("Unexpected shoulder corrective source evaluation")
        before = original_morph(asset,morphs,extras)
        delta, predicted, report = shoulder_corrective(asset,before,captured["joints"],captured["rotations"])
        rest = before+delta
        captured.update(rest_before=before,rest_after=rest,rest_delta=delta,
                        body_predicted=predicted,shoulder_report=report)
        return rest

    def corrected_wardrobe(asset,rest,wardrobe):
        if asset is not captured["asset"] or rest is not captured["rest_after"]:
            raise ValueError("Unexpected wardrobe corrective source evaluation")
        # Preserve original face predicate/cut. Do not reselect topology
        # from moved rest vertices or change the original shell's offsets.
        layers = original_wardrobe(asset,captured["rest_before"],wardrobe)
        result = []
        checks = {}
        for layer in layers:
            source = layer.get("sources")
            if source is None or len(source) != len(layer["positions"]):
                raise ValueError("Shoulder experiment requires source-linked wardrobe layers")
            source = np.asarray(source,dtype=np.int32)
            if (np.any(source < 0) or np.any(source >= len(rest))
                or not np.array_equal(layer["skin_index"],asset["skin_index"][source])
                or not np.array_equal(layer["skin_weight"],asset["skin_weight"][source])):
                raise ValueError("Wardrobe source correspondence differs from body")
            shift = captured["rest_delta"][source]
            moved = layer["positions"]+shift
            actual = linear_blend_skin(moved,asset["joint_bind"],layer["skin_index"],
                                       layer["skin_weight"],captured["joints"],captured["rotations"])
            orig = linear_blend_skin(layer["positions"],asset["joint_bind"],layer["skin_index"],
                                     layer["skin_weight"],captured["joints"],captured["rotations"])
            # The same weighted affine map acts on shell and source rest
            # deltas, regardless of initial geometric shell offsets.
            affine = np.sum(captured["rotations"][layer["skin_index"]]
                            *layer["skin_weight"][:,:,None,None],axis=1)
            expect = np.einsum("nij,nj->ni",affine,shift)
            error = float(np.linalg.norm(actual-orig-expect,axis=1).max())
            if error > 1e-6:
                raise ValueError("Wardrobe does not share exact shoulder deformation")
            checks[layer["name"]] = {"source_count":len(source),
                                     "triangle_count":len(layer["indices"])//3,
                                     "source_shifted":int(np.count_nonzero(np.linalg.norm(shift,axis=1)>0)),
                                     "reskin_delta_error_m":error}
            result.append({**layer,"positions":moved})
        captured["shoulder_report"]["wardrobe"] = checks
        return result

    with patch.object(character_module,"apply_morphs",corrected_rest), patch.object(
        character_module,"build_wardrobe",corrected_wardrobe
    ):
        yield
