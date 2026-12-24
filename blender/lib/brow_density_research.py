"""Source-bound longitudinal eyebrow density research only.

One parameterization: measured head/body/tail relative density 110/126/95
(Lin, Hair Transplant Forum International 2019, Table 1). Same density rule
on both authentic cap sides; preserve the existing per-side and full budget,
all baseline IDs/barycentric/radius/flow; relocate only necessary root face IDs.
No new skin area, art/physical acceptance, or default runtime imports.
"""
from dataclasses import replace
import numpy as np
from .facial_groom import prepare_facial_binding

_DENSITY = np.array((110., 126., 95.), np.float64)
_SAMPLES = np.array((.075, .45, .875), np.float64)


def density_fields(asset, binding):
    b = binding
    p = np.asarray(asset["positions"], np.float64)
    if (b.region != "brows" or b.source_positions_id != id(asset["positions"])
            or p.shape != (b.vertex_count, 3) or not np.isfinite(p).all()):
        raise ValueError("Require authentic neutral brow binding")
    c = p[b.cap]
    names = asset["manifest"]["jointNames"]
    joints = np.asarray(asset["joint_bind"], np.float64)
    center = .5 * (joints[names.index("left_eye"), 0] + joints[names.index("right_eye"), 0])
    vside = np.sign(c[:, 0] - center).astype(np.int32)
    if not np.isin(vside, (-1, 1)).all():
        raise ValueError("Ambiguous brow midline")
    side = vside[b.faces[:, 0]]
    if not np.all(vside[b.faces] == side[:, None]):
        raise ValueError("Brow triangle crosses midline")
    u = np.empty(len(c), np.float64)
    for s in (-1, 1):
        take = vside == s
        x = s * (c[take, 0] - center)
        if len(x) < 3 or x.max() <= x.min():
            raise ValueError("Collapsed brow side extent")
        u[take] = (x - x.min()) / (x.max() - x.min())
    tri = c[b.faces]
    area = .5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    if not np.isfinite(area).all() or np.any(area <= 1e-12):
        raise ValueError("Invalid source brow triangles")
    # The smooth longitudinal artist profile uses relative mean density from
    # one primary male cohort, not a universal or absolute biological density.
    # Linear vertex interpolation makes the face mass integral exact for that
    # piecewise-linear-on-the-mesh profile; no face or boundary is enlarged.
    weight = np.interp(u, _SAMPLES, _DENSITY)[b.faces].mean(axis=1)
    return side, u, area, weight, tri.mean(axis=1)


def redistrib_full(asset, binding):
    """Minimum number of relocated existing root rows for this target quota.

    Each side retains its exact old count; each face gets floor or ceil of
    weighted expected count. Among legal roundups favor existing surplus
    counts, then larger fractional quota and stable source-face index. This
    minimizes number of moved rows subject to those quotas, not global travel.
    Keep low-density prefix rows first. Match remaining donors/recipient slots
    greedily by neutral triangle-center distance within the same side only.
    """
    b = binding
    if len(b.strand_ids) != b.full_count or len(np.unique(b.strand_ids)) != b.full_count:
        raise ValueError("Need the complete immutable original brow root pool")
    side, u, area, weight, center = density_fields(asset, b)
    old = np.bincount(b.root_faces, minlength=len(b.faces))
    target = old.copy()
    expected = np.empty(len(b.faces), np.float64)
    out = b.root_faces.copy()
    for s in (-1, 1):
        faces = np.flatnonzero(side == s)
        n = int(old[faces].sum())
        mass = area[faces] * weight[faces]
        want = n * mass / mass.sum()
        expected[faces] = want
        floor = np.floor(want).astype(np.int64)
        frac = want - floor
        extra = n - int(floor.sum())
        eligible = np.flatnonzero(frac > 1e-12)
        if extra < 0 or extra > len(eligible):
            raise ValueError("Invalid brow density target quota")
        # A roundup wherever original count exceeds floor saves one migration.
        # The primary priority is preserving roots, not an aesthetic random search.
        preserve = (old[faces] > floor).astype(np.int32)
        choice = eligible[np.lexsort((faces[eligible], -frac[eligible], -preserve[eligible]))[:extra]]
        goal = floor.copy()
        goal[choice] += 1
        target[faces] = goal
        donors = []
        receivers = []
        for f, delta in zip(faces, goal - old[faces]):
            if delta < 0:
                # Binding order already defines nested visible density prefixes.
                donors.extend(np.flatnonzero(b.root_faces == f)[int(delta):].tolist())
            elif delta > 0:
                receivers.extend([int(f)] * int(delta))
        donors = np.asarray(donors, np.int32)
        receivers = np.asarray(receivers, np.int32)
        if len(donors) != len(receivers):
            raise ValueError("Brow density migration budget mismatch")
        if len(donors):
            d = np.linalg.norm(center[b.root_faces[donors], None, :] - center[receivers][None, :, :], axis=2)
            i, j = np.indices(d.shape)
            i, j = i.ravel(), j.ravel()
            pair_order = np.lexsort((j, b.strand_ids[donors[i]], d.ravel()))
            used_i = np.zeros(len(donors), bool)
            used_j = np.zeros(len(receivers), bool)
            for k in pair_order:
                ii, jj = i[k], j[k]
                if not used_i[ii] and not used_j[jj]:
                    out[donors[ii]] = receivers[jj]
                    used_i[ii] = True
                    used_j[jj] = True
            if not used_i.all() or not used_j.all():
                raise ValueError("Incomplete brow density migration")
        if int(np.count_nonzero(side[out] == s)) != n:
            raise ValueError("Brow side count changed")
    if not np.array_equal(np.bincount(out, minlength=len(b.faces)), target):
        raise ValueError("Brow density target not met")
    if np.max(np.abs(target - expected)) >= 1. + 1e-10:
        raise ValueError("Brow density target exceeded quota rounding")
    moved = out != b.root_faces
    assert int(moved.sum()) == int(np.maximum(old-target,0).sum())
    if not np.array_equal(side[out], side[b.root_faces]):
        raise ValueError("Root migrated across brow sides")
    out.setflags(write=False)
    return replace(b, root_faces=out), dict(side=side,u=u,area=area,weight=weight,expected=expected,
                                           old_counts=old,target_counts=target,moved=moved)


def prepare_brow_density_binding(asset, groups, region, *, density=1.0, present=True):
    """Explicit research wrapper, no mutation of ordinary face runtime."""
    base = prepare_facial_binding(asset, groups, region, density=density, present=present)
    if base is None or region != "brows":
        return base
    full = base if len(base.strand_ids) == base.full_count else prepare_facial_binding(asset, groups, region, density=1., present=True)
    migrated, _ = redistrib_full(asset, full)
    n = len(base.strand_ids)
    if not np.array_equal(base.strand_ids, full.strand_ids[:n]) or not np.array_equal(base.root_faces, full.root_faces[:n]):
        raise ValueError("Original brow density prefix inconsistent")
    roots = migrated.root_faces[:n]
    roots.setflags(write=False)
    return replace(base, root_faces=roots)
