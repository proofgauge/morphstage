"""Research-only native scalp source migration. No production callers.

Keep existing non-ear source triangles/IDs/barycentric/radii, relocate only
roots assigned to ear-touch faces, and reject stale source/policy bindings.
No contact, rendering, dynamic or full-groom acceptance is implied.
"""
from dataclasses import dataclass
import hashlib
import heapq
import json
import math
from pathlib import Path

import numpy as np

from .gnm_io import neutral_joint_bind
from .hair_groom import SPEC
from .hair_strands import ScalpBinding, FULL_COUNT, prepare_scalp_binding, _random

WEIGHTS_SHA = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
TRI_SHA = "c858a19e18ab59247776a77d04437666640def8471dd0b4388d9349c796b9aad"
EAR_SHA = "0ff04c83b305be42f51d96b41a9c8be32423928d732c7d7c0d03921045857559"
HEAD_SHA = "4cdfa3ef14feeac7bc6711b9f089763217e98fc85781785643d847fce58de427"
SKIN_SHA = "289b2e2816b645ff4753d347ea126b17340def3ed9228dd7faaee4978d276dc2"
POLICY_VERSION = "native-ear-touch-migration-v1@26fa28bfa2ea4845596804f1d9ca45ed7f05ee8b"
REASSIGN_SALT = 0xEA229C17


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def policy_fingerprint():
    # Do not reuse a cache when admission or root redistribution changes.
    payload = dict(version=POLICY_VERSION, ear=EAR_SHA, topology=TRI_SHA,
                   count=FULL_COUNT, salt=REASSIGN_SALT, spec=SPEC)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def source_fingerprint(asset):
    """Digest all neutral inputs used by the existing scalp source binding."""
    manifest = asset["manifest"]
    if manifest.get("sourceWeightsSha256") != WEIGHTS_SHA:
        raise ValueError("Unexpected upstream weights; HOLD")
    names = manifest["jointNames"]
    if (not isinstance(names, list) or len(names) != 64 or
            not all(type(n) is str for n in names) or len(set(names)) != 64 or
            not {"head", "left_eye", "right_eye"} <= set(names)):
        raise ValueError("Invalid neutral joint layout; HOLD")
    p = np.asarray(asset["positions"])
    t = np.asarray(asset["indices"])
    w = np.asarray(asset["skin_weight"])
    j = np.asarray(asset["skin_index"])
    neutral = neutral_joint_bind(asset)
    if neutral is not asset["joint_bind"]:
        raise ValueError("Pass the immutable neutral source, not an actor bind view; HOLD")
    b = np.asarray(neutral)
    head, skin = (np.asarray(asset["masks"][n]) for n in ("head", "skin"))
    if (p.shape != (37105,3) or p.dtype != np.float32 or not np.isfinite(p).all()
            or b.shape != (64,3) or b.dtype != np.float32 or not np.isfinite(b).all()
            or w.shape != (37105,4) or w.dtype != np.float32 or not np.isfinite(w).all()
            or np.any(w < 0.) or np.any(w > 1.) or np.max(np.abs(w.sum(1)-1.)) > 1.e-5
            or j.shape != (37105,4) or j.dtype != np.uint16 or np.any(j >= 64)
            or t.shape != (222000,) or t.dtype != np.uint32 or digest(t.astype("<u4")) != TRI_SHA
            or head.shape != (37105,) or skin.shape != (37105,) or head.dtype != bool or skin.dtype != bool
            or digest(head.astype(np.uint8)) != HEAD_SHA or digest(skin.astype(np.uint8)) != SKIN_SHA):
        raise ValueError("Unverified neutral source layout; HOLD")
    payload = dict(weights=WEIGHTS_SHA, names=names, p=digest(p), bind=digest(b),
                   weight=digest(w), joint=digest(j), triangles=TRI_SHA, head=HEAD_SHA, skin=SKIN_SHA)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def verified_ears(path):
    """Read only the authorized pinned local archive; never write a mask."""
    with Path(path).open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != WEIGHTS_SHA:
            raise ValueError("Wrong official local archive; HOLD")
        handle.seek(0)
        with np.load(handle, allow_pickle=False) as z:
            names = z["vertex_group_names"].tolist()
            groups = z["vertex_groups"]
            if len(names) != 53 or len(set(names)) != 53 or groups.shape != (53,37105):
                raise ValueError("Unexpected official semantic groups; HOLD")
            raw = groups[names.index("ears")]
            if raw.dtype != np.float32 or not np.all((raw == 0.) | (raw == 1.)):
                raise ValueError("Nonbinary ear membership; HOLD")
            ear = raw.astype(bool)
            if int(ear.sum()) != 1054 or digest(ear.astype(np.uint8)) != EAR_SHA:
                raise ValueError("Wrong official ear group; HOLD")
            if digest(z["triangles"].reshape(-1,3).astype("<u4")) != TRI_SHA:
                raise ValueError("Wrong official source triangle order; HOLD")
    return ear


def allocate_counts(prior, target, total):
    """Deterministic integer allocation preserving every valid prior count.

    Strict per-face |count-target| < 2. Extra counts go to the greatest
    deficit; face order breaks ties. Infeasible means HOLD, no fallback.
    """
    prior = np.asarray(prior)
    target = np.asarray(target)
    if (prior.ndim != 1 or target.shape != prior.shape or not len(prior)
            or prior.dtype.kind not in "iu" or np.any(prior < 0)
            or not np.isfinite(target).all() or np.any(target <= 0.)
            or type(total) is not int or not 0 < total <= FULL_COUNT or len(prior) > total
            or np.any(prior > total) or np.any(target > total) or abs(float(target.sum())-total) > 1.e-6):
        raise ValueError("Invalid area allocation inputs; HOLD")
    lo = np.maximum.reduce((prior.astype(np.int64), np.ones(len(prior),np.int64),
                            np.floor(target-2.).astype(np.int64)+1))
    hi = np.ceil(target+2.).astype(np.int64)-1
    if np.any(lo > hi) or int(lo.sum()) > total or int(hi.sum()) < total:
        raise ValueError("Cannot retain valid roots with strict source-area bound; HOLD")
    counts = lo.copy()
    queue = [(float(counts[k]-target[k]), k) for k in range(len(prior)) if counts[k] < hi[k]]
    heapq.heapify(queue)
    for _ in range(total-int(counts.sum())):
        if not queue:
            raise ValueError("No bounded allocation capacity; HOLD")
        _, k = heapq.heappop(queue)
        counts[k] += 1
        if counts[k] < hi[k]:
            heapq.heappush(queue, (float(counts[k]-target[k]), k))
    if (counts.sum() != total or np.any(counts < prior) or np.any(counts <= 0)
            or np.max(np.abs(counts-target)) >= 2.):
        raise ValueError("Source-area postcondition failed; HOLD")
    return counts


def _neighbours(p, cap, faces):
    # Exact existing neutral largest-neighbour convention on filtered cap.
    c = p[cap]
    edges = np.concatenate((faces[:,[0,1]], faces[:,[1,2]], faces[:,[2,0]]))
    edges = np.concatenate((edges, edges[:,::-1]))
    length2 = np.sum((c[edges[:,0]]-c[edges[:,1]])**2, axis=1)
    order = np.lexsort((edges[:,1], -length2, edges[:,0]))
    e = edges[order]
    unique, first = np.unique(e[:,0], return_index=True)
    if len(unique) != len(cap):
        raise ValueError("Unconnected filtered scalp vertex; HOLD")
    return e[first,1]


def _binding_digest(b):
    names = ("cap","faces","neighbour","front","rear","edge","strand_ids","root_faces","barycentric","radius")
    packed = {n:{"sha":digest(getattr(b,n)), "shape":list(getattr(b,n).shape),
                 "dtype":str(getattr(b,n).dtype)} for n in names}
    packed.update(area=float(b.area_m2), vertex_count=b.vertex_count)
    return hashlib.sha256(json.dumps(packed, sort_keys=True, separators=(",",":")).encode()).hexdigest()


@dataclass(frozen=True)
class EarMigration:
    binding: ScalpBinding
    source: str
    policy: str
    content: str


def checked_binding(asset, migration, *, expected_policy=None):
    """Only this research accessor authorizes reuse; the old cache does not.

    Check on source/policy binding transitions. A renderer may not infer
    matching roots from equal IDs or the legacy positions object pointer.
    """
    expected_policy = policy_fingerprint() if expected_policy is None else expected_policy
    if (not isinstance(migration, EarMigration) or not isinstance(migration.binding, ScalpBinding)
            or migration.policy != expected_policy
            or expected_policy != policy_fingerprint()
            or migration.source != source_fingerprint(asset)
            or migration.binding.source_positions_id != id(asset["positions"])
            or migration.content != _binding_digest(migration.binding)):
        raise ValueError("Stale or mismatched scalp source/policy binding; HOLD")
    return migration.binding


def root_source_triangles(b):
    return b.cap[b.faces[b.root_faces]]


def preserved_root_bits(old, new, stable, positions):
    """Exact triangle and barycentric order imply identical evaluated roots.

    Check the actual finite float32 source or posed vertex mesh, no tolerance.
    No geometry, hair contact or physical source-plane test is performed.
    """
    p = np.asarray(positions)
    if p.shape != (37105,3) or p.dtype != np.float32 or not np.isfinite(p).all():
        raise ValueError("Expected actual finite float32 GNM mesh; HOLD")
    a,b = root_source_triangles(old)[stable], root_source_triangles(new)[stable]
    if a.tobytes() != b.tobytes():
        raise ValueError("Preserved source triangle changed; HOLD")
    prev = np.einsum("ni,nij->nj", old.barycentric[stable], p[a])
    nxt = np.einsum("ni,nij->nj", new.barycentric[stable], p[b])
    if prev.tobytes() != nxt.tobytes():
        raise ValueError("Preserved material root changed; HOLD")
    return True


def prepare_ear_migration(asset, official_weights, density=1.):
    """Fresh immutable research binding, deterministic prefix of one full pool."""
    if (type(density) not in (int,float) or not math.isfinite(density)
            or not SPEC["density_floor"] <= density <= 1. or FULL_COUNT != 120000):
        raise ValueError("Invalid research density; HOLD")
    src = source_fingerprint(asset)
    ear = verified_ears(official_weights)
    old = prepare_scalp_binding(asset, 1.)
    p = np.asarray(asset["positions"], dtype=np.float64)
    source_faces = old.cap[old.faces]
    keep = ~ear[source_faces].any(1)
    if not np.any(keep):
        raise ValueError("No non-ear scalp faces; HOLD")
    source = source_faces[keep]
    cap = np.unique(source)
    cap_map = np.full(len(p),-1,np.int64)
    cap_map[cap] = np.arange(len(cap))
    faces = cap_map[source]
    face_map = np.full(len(keep),-1,np.int32)
    face_map[keep] = np.arange(len(source))
    stable = keep[old.root_faces]
    rf = face_map[old.root_faces].copy()
    prior = np.bincount(rf[stable], minlength=len(source))
    tri = p[source]
    area = .5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]),axis=1)
    if not np.isfinite(area).all() or np.any(area <= 1.e-12):
        raise ValueError("Degenerate filtered source scalp face; HOLD")
    cdf = np.cumsum(area,dtype=np.float64)
    target = area*FULL_COUNT/cdf[-1]
    counts = allocate_counts(prior,target,FULL_COUNT)
    # Separate hash order for invalid ID assignment. Existing valid IDs,
    # barycentric values, radii and source triangle order never move.
    invalid = np.flatnonzero(~stable)
    order = np.lexsort((old.strand_ids[invalid],_random(old.strand_ids[invalid],REASSIGN_SALT)))
    assign = np.repeat(np.arange(len(source),dtype=np.int32),counts-prior)
    if len(assign) != len(invalid):
        raise ValueError("Root redistribution count mismatch; HOLD")
    rf[invalid[order]] = assign
    if np.any(rf < 0) or np.any(ear[source[rf]]) or not np.array_equal(np.bincount(rf,minlength=len(faces)),counts):
        raise ValueError("Unexpected migrated root face; HOLD")

    survivors = np.searchsorted(old.cap,cap)
    if not np.array_equal(old.cap[survivors],cap):
        raise ValueError("Unknown scalp cap vertex; HOLD")
    # Material/flow channels inherited for precisely the surviving vertices.
    neigh = _neighbours(p,cap,faces)
    f,rear,edge = (getattr(old,n)[survivors] for n in ("front","rear","edge"))
    full = ScalpBinding(cap,faces,neigh,f,rear,edge,float(cdf[-1]),old.strand_ids,rf,
                        old.barycentric,old.radius,len(p),id(asset["positions"]))
    if (full.strand_ids.tobytes()!=old.strand_ids.tobytes()
            or full.barycentric.tobytes()!=old.barycentric.tobytes()
            or full.radius.tobytes()!=old.radius.tobytes()):
        raise ValueError("Original ID/barycentric/radius bits changed; HOLD")
    preserved_root_bits(old,full,stable,asset["positions"])
    count = int(math.floor(FULL_COUNT*density+.5))
    if count != FULL_COUNT:
        b = ScalpBinding(cap,faces,neigh,f,rear,edge,float(cdf[-1]),old.strand_ids[:count],
                         rf[:count],old.barycentric[:count],old.radius[:count],len(p),id(asset["positions"]))
    else:
        b = full
    for n in ("cap","faces","neighbour","front","rear","edge","strand_ids","root_faces","barycentric","radius"):
        getattr(b,n).setflags(write=False)
    result = EarMigration(b,src,policy_fingerprint(),_binding_digest(b))
    report = dict(full_count=FULL_COUNT, count=count, old_cap=len(old.cap), new_cap=len(cap),
                  old_faces=len(keep), new_faces=len(source), old_area_m2=old.area_m2,
                  new_area_m2=float(cdf[-1]), valid_source_roots=int(stable.sum()),
                  relocated_ear_touch_roots=len(invalid), retained_prefix_roots=int(stable[:count].sum()),
                  source_triangles_barycentric_radius_roots_exact=True,
                  ear_touch_new_roots=0, min_roots_per_face=int(counts.min()), max_roots_per_face=int(counts.max()),
                  max_area_count_error=float(np.max(np.abs(counts-target))),
                  source_fingerprint=src, policy_fingerprint=result.policy,
                  contact_accepted=False)
    return result, report
