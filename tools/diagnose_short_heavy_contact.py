#!/usr/bin/env python3
"""Diagnostic only: short-heavy morphed skin contacts and experimental repairs.

Requires the real official GNM runtime pack with identity-specific joint
endpoints on the exact accepted sport source + morph-aware bind candidate.
Never substitutes a body asset, modifies runtime state on disk or changes
production clearance. No network. Reports JSON evidence to stdout only.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'blender'), str(ROOT / 'tests'), str(ROOT / 'tools')]
root = ROOT
import skin_face_grid_diagnostic as g
from lib import character, plant, collide
from lib.gnm_io import load_gnm_asset, apply_joint_morphs, apply_morphs
from lib.lbs import linear_blend_skin, recompute_normals
from lib.motion import solve_pose
from lib.scene import load_scene
from test_morph_joint_bind import profiles, pose_for, strict_crossings, CUFF
from test_cloth_collision import _assert_outside_body, _assert_layers, _collision_normals, _front_poke_pixels

def verified_asset():
    asset = load_gnm_asset()
    if asset['manifest'].get('sourceWeightsSha256') != '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353':
        raise RuntimeError('The diagnostic requires the pinned official Body 4.0 pack')
    if list(asset['joint_morphs']) != asset['manifest']['morphs']:
        raise RuntimeError('Fresh official joint-morph endpoints are required')
    return asset

def boundaries(layer):
    tri = layer['indices'].reshape(-1, 3)
    pairs = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], axis=0), axis=1)
    edges, count = np.unique(pairs, axis=0, return_counts=True)
    bd = edges[count == 1]
    adj = {}
    for a, b in bd:
        adj.setdefault(int(a), set()).add(int(b))
        adj.setdefault(int(b), set()).add(int(a))
    assert np.all(count <= 2) and all((len(v) == 2 for v in adj.values()))
    loops = []
    seen = set()
    for start in sorted(adj):
        if start in seen:
            continue
        seq = [start]
        p = None
        q = start
        while True:
            n = next((x for x in sorted(adj[q]) if x != p))
            if n == start:
                break
            seq.append(n)
            p, q = (q, n)
        seen.update(seq)
        loops.append(np.asarray(seq))
    return loops

def body_probe():
    """Actual posed cuff-adjacent skin against same-side torso skin."""
    A = verified_asset()
    J = A['joint_bind']
    names = A['manifest']['jointNames']
    T = A['parts']['skin'].reshape(-1, 3)
    sw = A['skin_weight']
    si = A['skin_index']
    M = profiles(A)['short_heavy']
    bad = [764, 768, 424, 425, 770, 1468, 1871, 629, 632, 10466, 10123, 10468, 11164, 11165, 11166, 11569, 10327, 10330]

    def weight_of(group):
        return np.sum(np.where(np.isin(si, [names.index(n) for n in group]), sw, 0), axis=1)
    tors = weight_of({'hips', 'spine_1', 'spine_2', 'spine_3'})
    for active in (False, True):
        fit = apply_joint_morphs(A, M) if active else J
        pose = pose_for('walk', 0.36)
        j, r, _, corr = solve_pose(A, pose, fit)
        rest = apply_morphs(A, M, corr)
        body = linear_blend_skin(rest, fit, si, sw, j, r)
        geo = recompute_normals(body, A['indices'])
        for side in ('left', 'right'):
            cuff = np.array(CUFF[side])
            arm = weight_of({side + '_arm', side + '_elbow'})
            sgn = 1 if side == 'left' else -1
            first = np.isin(T, cuff).any(1)
            second = (tors[T].mean(1) >= 0.5) & (arm[T].mean(1) < 0.15) & (A['positions'][T].mean(1)[:, 0] * sgn >= 0)
            pairs = strict_crossings(body, T, first, second)
            tg = g.SkinFaceGrid(body, T[second], geo)
            used = np.unique(T[second])
            points = body[used]
            rows = []
            for i in cuff:
                p = body[i]
                d = np.linalg.norm(points - p, axis=1)
                k = int(np.argmin(d))
                v = tg.nearest(p, int(used[k]), float(d[k]))
                if v and (v.signed is None or v.signed < 0.016 or i in bad):
                    rows.append({'src': int(i), 'd_mm': round(v.distance * 1000, 4), 'signed_mm': None if v.signed is None else round(v.signed * 1000, 4), 'tri': T[second][v.triangle].tolist()})
            print('BODY_TORSO', json.dumps({'calibrated': active, 'side': side, 'cuff_faces': int(first.sum()), 'torso_faces': int(second.sum()), 'strict_intersection_pairs': pairs, 'near_rows': rows}, allow_nan=False), flush=True)

def rest_probe():
    """The same strict witness sets without applying a pose."""
    A = verified_asset()
    J = A['joint_bind']
    names = A['manifest']['jointNames']
    T = A['parts']['skin'].reshape(-1, 3)
    sw = A['skin_weight']
    si = A['skin_index']
    M = profiles(A)['short_heavy']
    bad = [764, 768, 424, 425, 770, 1468, 1871, 629, 632, 10466, 10123, 10468, 11164, 11165, 11166, 11569, 10327, 10330]

    def weight_of(group):
        return np.sum(np.where(np.isin(si, [names.index(n) for n in group]), sw, 0), axis=1)
    tors = weight_of({'hips', 'spine_1', 'spine_2', 'spine_3'})
    for label in ('neutral', 'default', 'short_heavy', 'tall_feminine', 'broad_muscular'):
        m = profiles(A)[label]
        body = apply_morphs(A, m)
        geo = recompute_normals(body, A['indices'])
        row = {'profile': label}
        for side in ('left', 'right'):
            cuff = np.array(CUFF[side])
            arm = weight_of({side + '_arm', side + '_elbow'})
            sgn = 1 if side == 'left' else -1
            first = np.isin(T, cuff).any(1)
            second = (tors[T].mean(1) >= 0.5) & (arm[T].mean(1) < 0.15) & (A['positions'][T].mean(1)[:, 0] * sgn >= 0)
            pairs = strict_crossings(body, T, first, second)
            row[side] = pairs
        print('REST_TORSO', json.dumps(row), flush=True)

def roll_probe():
    """Sample contact response to additional arm roll; not a gait recommendation."""
    A = verified_asset()
    J = A['joint_bind']
    names = A['manifest']['jointNames']
    T = A['parts']['skin'].reshape(-1, 3)
    sw = A['skin_weight']
    si = A['skin_index']
    M = profiles(A)['short_heavy']
    bad = [764, 768, 424, 425, 770, 1468, 1871, 629, 632, 10466, 10123, 10468, 11164, 11165, 11166, 11569, 10327, 10330]

    def weight_of(group):
        return np.sum(np.where(np.isin(si, [names.index(n) for n in group]), sw, 0), axis=1)
    tors = weight_of({'hips', 'spine_1', 'spine_2', 'spine_3'})
    fit = apply_joint_morphs(A, M)
    for roll in (0, 2, 4, 6, 8, 10, 12, 15):
        pose = pose_for('walk', 0.36)
        for side in ('left', 'right'):
            pose.joint(side + '_arm').roll += roll
        j, r, _, corr = solve_pose(A, pose, fit)
        rest = apply_morphs(A, M, corr)
        body = linear_blend_skin(rest, fit, si, sw, j, r)
        geo = recompute_normals(body, A['indices'])
        row = {'angle_add': roll, 'arms': {}}
        for side in ('left', 'right'):
            cuff = np.array(CUFF[side])
            arm = weight_of({side + '_arm', side + '_elbow'})
            sgn = 1 if side == 'left' else -1
            first = np.isin(T, cuff).any(1)
            second = (tors[T].mean(1) >= 0.5) & (arm[T].mean(1) < 0.15) & (A['positions'][T].mean(1)[:, 0] * sgn >= 0)
            pairs = strict_crossings(body, T, first, second)
            tg = g.SkinFaceGrid(body, T[second], geo)
            used = np.unique(T[second])
            points = body[used]
            signed = []
            dist = []
            neg = 0
            missing = 0
            for i in cuff:
                p = body[i]
                d = np.linalg.norm(points - p, axis=1)
                k = int(np.argmin(d))
                v = tg.nearest(p, int(used[k]), float(d[k]))
                if v is None:
                    missing += 1
                    continue
                dist.append(v.distance)
                if v.signed is not None:
                    signed.append(v.signed)
            paxis = j[names.index(side + '_elbow')] - j[names.index(side + '_arm')]
            pa = paxis / np.linalg.norm(paxis)
            angle = float(np.degrees(np.arccos(np.clip(np.dot(pa, [0, -1, 0]), -1, 1))))
            row['arms'][side] = {'cross_pairs': pairs, 'min_clearance_mm': float(min(dist) * 1000), 'min_signed_mm': None if not signed else float(min(signed) * 1000), 'inside_source_count': sum((x < -1e-05 for x in signed)), 'signed_count': len(signed), 'ambiguous_count': len(cuff) - len(signed) - missing, 'axis_from_down_deg': angle}
        print('ROLL_DIAGNOSTIC', json.dumps(row, allow_nan=False), flush=True)

def direct_identity_probe(weights):
    """Compare current additive rest with direct verified GNM identity evaluation."""
    A = verified_asset()
    J = A['joint_bind']
    names = A['manifest']['jointNames']
    T = A['parts']['skin'].reshape(-1, 3)
    sw = A['skin_weight']
    si = A['skin_index']
    M = profiles(A)['short_heavy']
    bad = [764, 768, 424, 425, 770, 1468, 1871, 629, 632, 10466, 10123, 10468, 11164, 11165, 11166, 11569, 10327, 10330]

    def weight_of(group):
        return np.sum(np.where(np.isin(si, [names.index(n) for n in group]), sw, 0), axis=1)
    tors = weight_of({'hips', 'spine_1', 'spine_2', 'spine_3'})
    import export_gnm as ex
    from lib.gnm_io import morph_weight
    model = ex._load_gnm(Path(weights))
    jmap = {n: J[i] for i, n in enumerate(names)}
    for label in ('neutral', 'default', 'short_heavy', 'tall_feminine', 'broad_muscular'):
        m = profiles(A)[label]
        ident = np.zeros(model.identity_dim, np.float32)
        for n in ex.MORPH_NAMES:
            basis, _expr = ex.morph_identity(model, n, 1.0)
            ident += np.float32(morph_weight(n, m)) * basis
        raw = ex._eval(model, identity=ident)
        warped = ex.apply_proportion_warp(raw, m, jmap)
        normal = ex._compute_normals(warped, A['indices'])
        relief = np.zeros_like(warped)
        for key, params in [('weight', (0.0, 1.0, 0.0)), ('muscle', (1.0, 0.0, 0.0)), ('age', (0.15, 0.45, 1.0))]:
            amount = morph_weight(key, m)
            if amount:
                relief += np.float32(amount) * ex.landmark_relief(warped, normal, A['anatomy'], *params)
        direct = warped + relief
        runtime = apply_morphs(A, m)
        row = {'profile': label, 'identity_l2': float(np.linalg.norm(ident)), 'max_identity_abs': float(np.abs(ident).max()), 'results': {}}
        for stage, body in [('runtime', runtime), ('official_raw_direct', raw), ('direct_once_warp', warped), ('direct_once_warp_relief', direct)]:
            counts = {}
            for side in ('left', 'right'):
                cuff = np.array(CUFF[side])
                arm = weight_of({side + '_arm', side + '_elbow'})
                sgn = 1 if side == 'left' else -1
                first = np.isin(T, cuff).any(1)
                second = (tors[T].mean(1) >= 0.5) & (arm[T].mean(1) < 0.15) & (A['positions'][T].mean(1)[:, 0] * sgn >= 0)
                counts[side] = strict_crossings(body, T, first, second)
            row['results'][stage] = {'pairs': counts, 'dims': np.ptp(body, axis=0).round(4).tolist()}
        print('DIRECT_IDENTITY', json.dumps(row, allow_nan=False), flush=True)

def cloth_roll_probe():
    """Two matched full collision evaluations with unchanged 8 mm garment clearance."""
    A = verified_asset()
    M = profiles(A)
    skin_tri = A['parts']['skin']
    from collections import Counter
    from test_morph_joint_bind import CUFF
    scene = load_scene(root / 'presets/studio_turntable.json')
    scene['character']['morphs'] = M['short_heavy']
    scene['character']['outfit'] = 'sport_set'
    scene['character']['wardrobe'] = {}
    scene['animation']['clip'] = 'walk'
    scene['wind'] = {'strength': 0, 'gust': 0, 'turbulence': 0, 'direction_deg': 40}
    scene['weather'] = {'rain_intensity': 0, 'wetness': 0}
    names = A['manifest']['jointNames']
    results = []

    def exact_probe(body, nrm, points):
        geo = recompute_normals(body, A['indices'])
        surf = collide.body_surface(body, nrm, A['masks']['skin'])
        global_skin = np.flatnonzero(A['masks']['skin'])
        fg = g.SkinFaceGrid(body, skin_tri, geo)

        def get(q):
            hit = surf.nearest(q, collide.SEARCH_RADIUS)
            if hit is None:
                return (None, None)
            w = fg.nearest(q, int(global_skin[hit[0]]), hit[1])
            return (None, None) if w is None else (float(w.distance), None if w.signed is None else float(w.signed))
        return [get(q) for q in points]
    for roll in (0, 10):
        old_anim = character.evaluate_animation

        def adjust(*args, **kw):
            pose = old_anim(*args, **kw)
            for side in ('left', 'right'):
                pose.joint(side + '_arm').roll += roll
            return pose
        t = time.monotonic()
        with patch.object(character, 'get_asset', lambda: A), patch.object(character, '_WIND_STATE', {}), patch.object(plant, '_STATE', {}), patch.object(character, 'evaluate_animation', adjust):
            e = character.evaluate_character(scene, 0.36)
        row = {'roll_add': roll}
        for gate, fn in [('body', _assert_outside_body), ('layers', _assert_layers)]:
            try:
                fn(e)
                row[gate] = 'PASS'
            except AssertionError as exc:
                row[gate] = 'FAIL ' + str(exc)
        body = e['body']
        nrm = _collision_normals(e)
        top = next((l for l in e['layers'] if l['name'] == 'top'))
        bottom = next((l for l in e['layers'] if l['name'] == 'bottom'))
        ids = top['sources']
        tri = top['indices'].reshape(-1, 3)
        p = top['posed']
        rest = top['positions']
        loops = boundaries(top)
        cuff = np.concatenate([l for l in loops if len(l) == 38])
        assert set(ids[cuff]) == set(CUFF['left'] + CUFF['right'])
        assert hashlib.sha256(ids.tobytes() + top['indices'].tobytes()).hexdigest() == 'ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b'
        assert hashlib.sha256(bottom['sources'].tobytes() + bottom['indices'].tobytes()).hexdigest() == '902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a'
        incidence = np.isin(tri, cuff).any(1)
        one_ring = np.unique(tri[incidence])
        incidence = np.isin(tri, one_ring).any(1)
        patch_tri = tri[incidence]
        verts = np.unique(patch_tri)
        edge = np.unique(np.sort(np.concatenate([patch_tri[:, [0, 1]], patch_tri[:, [1, 2]], patch_tri[:, [2, 0]]]), axis=1), axis=0)
        samples = np.concatenate([p[verts], p[edge].mean(1), p[patch_tri].mean(1)], axis=0)
        witnesses = exact_probe(body, nrm, np.concatenate([p[np.concatenate(loops)], samples], axis=0))

        def counts(w):
            d = np.array([v[0] if v[0] is not None else np.nan for v in w])
            s = np.array([v[1] if v[1] is not None else np.nan for v in w])
            return {'samples': len(w), 'distance_deficient': int(np.count_nonzero(d < collide.BODY_CLEARANCE - 1e-05)), 'signed_inside': int(np.count_nonzero(s < -1e-05)), 'min_distance_mm': float(np.nanmin(d) * 1000), 'min_signed_mm': float(np.nanmin(s) * 1000), 'ambiguous': int(np.count_nonzero(np.isnan(s))), 'missing': int(np.count_nonzero(np.isnan(d)))}
        bdn = sum(map(len, loops))
        row['boundary'] = counts(witnesses[:bdn])
        row['patch'] = counts(witnesses[bdn:])
        row['front'] = _front_poke_pixels(p, top['indices'], body, skin_tri, body, nrm)
        length0 = np.linalg.norm(rest[edge[:, 0]] - rest[edge[:, 1]], axis=1)
        length = np.linalg.norm(p[edge[:, 0]] - p[edge[:, 1]], axis=1)
        ratio = length / np.maximum(length0, 1e-08)
        area0 = np.linalg.norm(np.cross(rest[patch_tri[:, 1]] - rest[patch_tri[:, 0]], rest[patch_tri[:, 2]] - rest[patch_tri[:, 0]]), axis=1)
        area = np.linalg.norm(np.cross(p[patch_tri[:, 1]] - p[patch_tri[:, 0]], p[patch_tri[:, 2]] - p[patch_tri[:, 0]]), axis=1)
        row['patch_edges'] = {'n': len(edge), 'max_abs_material_stretch_mm': float(np.max(np.abs(length - length0)) * 1000), 'max_length_ratio': float(ratio.max()), 'p95_length_ratio': float(np.quantile(ratio, 0.95)), 'min_area_ratio': float((area / np.maximum(area0, 1e-12)).min()), 'triangles': len(patch_tri), 'collapsed_area_below_1pct': int(np.count_nonzero(area < area0 * 0.01))}
        row['seconds'] = time.monotonic() - t
        if results:
            prev = results[0]
            z = np.array([(a if a is not None else np.nan, b if b is not None else np.nan) for a, b in witnesses[bdn:]])
            oldw = prev['witnesses']
            df = z[:, 0] < collide.BODY_CLEARANCE - 1e-05
            old_df = oldw[:, 0] < collide.BODY_CLEARANCE - 1e-05
            inside = z[:, 1] < -1e-05
            old_inside = oldw[:, 1] < -1e-05
            row['patch_new_deficient'] = int((df & ~old_df).sum())
            row['patch_recovered_deficient'] = int((~df & old_df).sum())
            row['patch_new_signed_inside'] = int((inside & ~old_inside).sum())
            row['patch_recovered_inside'] = int((~inside & old_inside).sum())
            row['edge_ratio_increased_gt_10pct'] = int((ratio > prev['ratio'] * 1.1).sum())
        print('CLOTH_ROLL', json.dumps(row, allow_nan=False), flush=True)
        results.append({'witnesses': np.array([(a if a is not None else np.nan, b if b is not None else np.nan) for a, b in witnesses[bdn:]]), 'ratio': ratio})

def soft_patch_probe():
    """Bounded rest-skin experiment, never called by the production runtime.

    1 mm numerical skin-contact separation does NOT replace the 8 mm cloth
    threshold. Unique closest-face vertex constraints are seeded first, then
    actual intersecting torso face planes constrain a bounded connected patch.
    The engineering shape guard is not a medically validated tissue tolerance.
    Any residual torso intersection or increased same-arm crossing is NO-GO.
    """
    A = verified_asset()
    M = profiles(A)
    skin_tri = A['parts']['skin']
    from test_morph_joint_bind import CUFF, strict_crossings
    from lib.gnm_io import apply_morphs
    names = A['manifest']['jointNames']
    J = A['joint_bind']
    P = A['positions']
    si = A['skin_index']
    sw = A['skin_weight']
    T = skin_tri.reshape(-1, 3)

    def weight_of(group):
        return np.sum(np.where(np.isin(si, [names.index(n) for n in group]), sw, 0), axis=1)
    tors = weight_of({'hips', 'spine_1', 'spine_2', 'spine_3'})
    m = M['short_heavy']
    base = apply_morphs(A, m).astype(np.float64)
    geo = recompute_normals(base.astype(np.float32), A['indices'])
    out = base.copy()
    adj = {}
    for tri in T:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            adj.setdefault(int(a), set()).add(int(b))
            adj.setdefault(int(b), set()).add(int(a))
    scope = {}
    for side in ('left', 'right'):
        sgn = 1 if side == 'left' else -1
        arm = weight_of({side + '_arm', side + '_elbow'})
        pure = weight_of({side + '_arm'}) >= 0.99
        cuff = np.array(CUFF[side])
        first = np.isin(T, cuff).any(1)
        second = (tors[T].mean(1) >= 0.5) & (arm[T].mean(1) < 0.15) & (P[T].mean(1)[:, 0] * sgn >= 0)
        face_indices = T[second]
        tg = g.SkinFaceGrid(base, face_indices, geo)
        used = np.unique(face_indices)
        torso_pts = base[used]
        lo = torso_pts.min(0) - 0.02
        hi = torso_pts.max(0) + 0.02
        near_ids = np.flatnonzero(pure & A['masks']['skin'] & (base >= lo).all(1) & (base <= hi).all(1))
        force = {}

        def witness(q):
            dist = np.linalg.norm(torso_pts - q, axis=1)
            k = int(np.argmin(dist))
            return tg.nearest(q, int(used[k]), float(dist[k]))
        for src in near_ids:
            v = witness(base[src])
            if v and v.signed is not None and (v.signed < 0.001):
                force[int(src)] = v.normal * (0.001 - v.signed)
        delta = {i: d.copy() for i, d in force.items()}
        prev = set(force)
        seen = set(force)
        for ring, factor in ((1, 0.5), (2, 0.25)):
            frontier = {n for i in prev for n in adj[i] if n not in seen and pure[n]}
            for q in sorted(frontier):
                neighbors = sorted(adj[q] & prev)
                if neighbors:
                    delta[q] = 0.5 * np.mean([delta[n] for n in neighbors], axis=0)
            seen |= frontier
            prev = frontier
        for i, d in delta.items():
            out[i] += d
        scope[side] = (first, second, force, delta)
        print('REST_SOFT_PATCH_SEED', json.dumps({'side': side, 'forced': len(force), 'total': len(delta), 'max_move_mm': max([np.linalg.norm(d) * 1000 for d in delta.values()] or [0])}), flush=True)
    for side, (first, second, force, delta) in scope.items():
        changed = np.isin(T, list(delta)).any(1)
        local_T = T[changed]
        edges = np.unique(np.sort(np.concatenate([local_T[:, [0, 1]], local_T[:, [1, 2]], local_T[:, [2, 0]]]), 1), axis=0)
        before = np.linalg.norm(base[edges[:, 0]] - base[edges[:, 1]], axis=1)
        after = np.linalg.norm(out[edges[:, 0]] - out[edges[:, 1]], axis=1)
        a = np.cross(base[local_T[:, 1]] - base[local_T[:, 0]], base[local_T[:, 2]] - base[local_T[:, 0]])
        b = np.cross(out[local_T[:, 1]] - out[local_T[:, 0]], out[local_T[:, 2]] - out[local_T[:, 0]])
        oldn = np.linalg.norm(a, axis=1)
        newn = np.linalg.norm(b, axis=1)
        ratio = after / np.maximum(before, 1e-08)
        print('REST_SOFT_PATCH', json.dumps({'side': side, 'strict_cuff_vs_torso_old': strict_crossings(base, T, first, second), 'strict_cuff_vs_torso_new': strict_crossings(out, T, first, second), 'all_changed_arm_vs_torso_old': strict_crossings(base, T, changed, second), 'all_changed_arm_vs_torso_new': strict_crossings(out, T, changed, second), 'affected_triangles': len(local_T), 'edge_min_ratio': float(ratio.min()), 'edge_max_ratio': float(ratio.max()), 'edge_p95_ratio': float(np.quantile(ratio, 0.95)), 'face_flips': int((np.einsum('ij,ij->i', a, b) < 0).sum()), 'min_area_ratio': float((newn / np.maximum(oldn, 1e-12)).min())}, allow_nan=False), flush=True)
    good = all((strict_crossings(out, T, scope[side][0], scope[side][1]) == 0 for side in scope))
    print('REST_SOFT_STRICT_CUFF_PASS', good, flush=True)
    from test_morph_joint_bind import segment_hits

    def cross_pairs(body, first, second):
        points = np.asarray(body[T], np.float64)
        low, high = (points.min(1), points.max(1))
        other = np.flatnonzero(second)
        pairs = []
        for i in np.flatnonzero(first):
            cand = other[(low[other] <= high[i]).all(1) & (high[other] >= low[i]).all(1)]
            cand = cand[~np.isin(T[cand], T[i]).any(1)]
            if not len(cand):
                continue
            a, b = (points[i], points[cand])
            crossed = np.zeros(len(cand), bool)
            for j, k in ((0, 1), (1, 2), (2, 0)):
                crossed |= segment_hits(a[j], a[k], b)
            for q in np.flatnonzero(~crossed):
                for j, k in ((0, 1), (1, 2), (2, 0)):
                    if segment_hits(b[q, j], b[q, k], a[None])[0]:
                        crossed[q] = True
                        break
            pairs.extend(((int(i), int(q)) for q in cand[crossed]))
        return pairs

    def shape_guard(candidate):
        moved = np.flatnonzero(np.linalg.norm(candidate - base, axis=1) > 1e-09)
        affected = np.isin(T, moved).any(1)
        at = T[affected]
        ed = np.unique(np.sort(np.concatenate([at[:, [0, 1]], at[:, [1, 2]], at[:, [2, 0]]]), 1), axis=0)
        a = np.cross(base[at[:, 1]] - base[at[:, 0]], base[at[:, 2]] - base[at[:, 0]])
        b = np.cross(candidate[at[:, 1]] - candidate[at[:, 0]], candidate[at[:, 2]] - candidate[at[:, 0]])
        ratio = np.linalg.norm(candidate[ed[:, 0]] - candidate[ed[:, 1]], axis=1) / np.maximum(np.linalg.norm(base[ed[:, 0]] - base[ed[:, 1]], axis=1), 1e-08)
        ar = np.linalg.norm(b, axis=1) / np.maximum(np.linalg.norm(a, axis=1), 1e-12)
        return {'moved': len(moved), 'max_move_mm': float(np.linalg.norm(candidate - base, axis=1).max() * 1000), 'min_edge_ratio': float(ratio.min()), 'max_edge_ratio': float(ratio.max()), 'flips': int(np.count_nonzero(np.einsum('ij,ij->i', a, b) < 0)), 'min_area_ratio': float(ar.min())}
    for iteration in range(6):
        constraints = {}
        pair_summary = {}
        blocked = 0
        for side, (first, second, force, delta0) in scope.items():
            pure = weight_of({side + '_arm'}) >= 0.99
            current_moved = (np.linalg.norm(out - base, axis=1) > 1e-09) & pure
            active = first | np.isin(T, np.flatnonzero(current_moved)).any(1)
            pairs = cross_pairs(out, active, second)
            pair_summary[side] = len(pairs)
            for arm_face, torso_face in pairs:
                torso = base[T[torso_face]]
                normal = np.cross(torso[1] - torso[0], torso[2] - torso[0])
                ln = np.linalg.norm(normal)
                if ln < 1e-10:
                    blocked += 1
                    continue
                normal /= ln
                if np.dot(normal, geo[T[torso_face]].mean(0)) <= 0:
                    blocked += 1
                    continue
                found = False
                for v in T[arm_face]:
                    signed = float(np.dot(out[v] - torso[0], normal))
                    if pure[v] and signed < 0.001:
                        constraints.setdefault(int(v), []).append((normal.copy(), 0.001 - signed))
                        found = True
                if not found:
                    blocked += 1
        if not constraints:
            print('PLANE_STOP', iteration, pair_summary, 'blocked', blocked, flush=True)
            break
        delta = {}
        for v, planes in sorted(constraints.items()):
            step = np.zeros(3)
            for _ in range(3):
                for n, required in planes:
                    lack = required - float(np.dot(step, n))
                    if lack > 0:
                        step += lack * n
            delta[v] = step
        pure_any = (weight_of({'left_arm'}) >= 0.99) | (weight_of({'right_arm'}) >= 0.99)
        free = {n for i in delta for n in adj[i] if n not in delta and pure_any[n]}
        for v in sorted(free):
            near = sorted(adj[v] & set(constraints))
            if near:
                delta[v] = 0.25 * np.mean([delta[n] for n in near], axis=0)
        trial = out.copy()
        for v, d in delta.items():
            trial[v] += d
        guard = shape_guard(trial)
        if guard['flips'] or guard['min_edge_ratio'] < 0.75 or guard['max_edge_ratio'] > 1.25 or (guard['min_area_ratio'] < 0.5) or (guard['max_move_mm'] > 10):
            print('PLANE_SHAPE_REJECT', json.dumps({'iteration': iteration, 'prior_pairs': pair_summary, 'blocked': blocked, 'guard': guard}), flush=True)
            break
        out = trial
        print('PLANE_STEP', json.dumps({'iteration': iteration, 'prior_pairs': pair_summary, 'blocked': blocked, 'constraints': len(constraints), 'guard': guard}), flush=True)
    summary = {}
    for side, (first, second, force, delta0) in scope.items():
        pure = weight_of({side + '_arm'}) >= 0.99
        moved = np.flatnonzero((np.linalg.norm(out - base, axis=1) > 1e-09) & pure)
        changed = np.isin(T, moved).any(1)
        arm = weight_of({side + '_arm', side + '_elbow'})
        allarm = arm[T].mean(1) >= 0.5
        summary[side] = {'cuff_pairs_old': strict_crossings(base, T, first, second), 'cuff_pairs_new': strict_crossings(out, T, first, second), 'touched_pairs_old': strict_crossings(base, T, changed, second), 'touched_pairs_new': strict_crossings(out, T, changed, second), 'allarm_pairs_old': strict_crossings(base, T, allarm, second), 'allarm_pairs_new': strict_crossings(out, T, allarm, second), 'same_side_arm_other_new': strict_crossings(out, T, changed, allarm & ~changed), 'same_side_arm_other_old': strict_crossings(base, T, changed, allarm & ~changed)}
    print('REST_CONTINUOUS_SUMMARY', json.dumps({'sides': summary, 'guard': shape_guard(out)}, allow_nan=False), flush=True)
    no_go = any((v['cuff_pairs_new'] or v['touched_pairs_new'] or v['allarm_pairs_new'] or (v['same_side_arm_other_new'] > v['same_side_arm_other_old']) for v in summary.values()))
    print('DIAGNOSTIC_NO_GO' if no_go else 'DIAGNOSTIC_ONLY: additional dynamic body and garment gates required')
    return int(no_go)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('body', 'rest', 'roll', 'cloth-roll', 'direct-identity', 'soft-patch'))
    parser.add_argument('--weights', type=Path, help='Explicit local pinned official archive for direct-identity only')
    args = parser.parse_args()
    if args.mode == 'direct-identity':
        if args.weights is None:
            parser.error('--weights is required; no automatic downloads')
        direct_identity_probe(args.weights)
    elif args.mode == 'soft-patch':
        return soft_patch_probe()
    else:
        {'body': body_probe, 'rest': rest_probe, 'roll': roll_probe, 'cloth-roll': cloth_roll_probe}[args.mode]()
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
