"""Local-only conditional ring geometry search; never a real contact solver.

Uses verified derived GNM sections and immutable original material links.
No raw model upload, no production modification, no per-frame rest shapes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_chiton_pose_envelope import array_description, convex_hull, file_sha, perimeter  # noqa: E402

LOW = .92
HIGH = 1.08
CLEARANCE = .008
TOL = 1e-9
PHASE_COUNT = 80
PERIMETER_SCALES = (.94, .96, .98, 1., 1.02, 1.04, 1.06, 1.079)


def checked_cache(path):
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    if not meta.get("local_only") or meta.get("cache_sha256") != file_sha(path):
        raise ValueError("Local cache metadata/hash mismatch")
    with np.load(path, allow_pickle=False) as f:
        if set(f.files) != set(meta["arrays"]):
            raise ValueError("Unexpected cache array inventory")
        arrays = {}
        for key in f.files:
            a = f[key]
            if array_description(a) != meta["arrays"][key]:
                raise ValueError("Cache array fingerprint mismatch")
            arrays[key] = a
    return arrays, meta


def support_polygon(directions, support):
    """Convex intersection of all actual projected support halfplanes."""
    extent = max(1., float(np.abs(support).max()) * 4 + 1)
    polygon = np.array([[-extent,-extent],[extent,-extent],[extent,extent],[-extent,extent]])
    for normal, h in zip(directions, support, strict=True):
        if not len(polygon):
            return polygon
        old = polygon
        result = []
        for a, b in zip(old, np.roll(old, -1, axis=0), strict=True):
            da, db = float(np.dot(a, normal)-h), float(np.dot(b, normal)-h)
            ina, inb = da <= TOL, db <= TOL
            if ina and not inb:
                result.append(a + (b-a) * da/(da-db))
            elif not ina and inb:
                result.append(a + (b-a) * da/(da-db))
                result.append(b)
            elif inb:
                result.append(b)
        polygon = np.asarray(result, dtype=np.float64).reshape(-1,2)
    if len(polygon) > 1:
        keep = np.linalg.norm(polygon - np.roll(polygon, -1, axis=0), axis=1) > TOL
        polygon = polygon[keep]
    return polygon


def blend_support(required, pre, budget, factor):
    """Valid convex-support combination with a circumscribed-perimeter budget."""
    minimum = factor * required.sum()
    if minimum > budget + TOL:
        return None
    union = np.maximum(required, pre)
    maximum = factor * union.sum()
    if budget >= maximum:
        return union + (budget-maximum)/(factor*len(required))
    alpha = (budget-minimum)/(maximum-minimum) if maximum > minimum else 0.
    return required + alpha*(union-required)


def resample_polygon(polygon, fractions, phase):
    edge_lengths = np.linalg.norm(np.roll(polygon,-1,axis=0)-polygon,axis=1)
    if np.any(edge_lengths <= TOL):
        raise ValueError("Degenerate support polygon")
    ends = np.r_[0., np.cumsum(edge_lengths)]
    distances = (fractions + phase) % 1 * ends[-1]
    idx = np.searchsorted(ends, distances, side="right")-1
    u = (distances - ends[idx]) / edge_lengths[idx]
    return polygon[idx] + u[:,None]*(polygon[(idx+1)%len(polygon)]-polygon[idx])


def directed_clearance(polygon, hull):
    """Conservative convex-kernel clearance of the actual section hull.

    Every hull point must lie on the interior side of every candidate edge,
    by r. A nonconvex ring that fails its kernel check is not thereby proven
    body infeasible; it cannot be certified by this particular 2D method.
    """
    edges = np.roll(polygon,-1,axis=0)-polygon
    lengths = np.linalg.norm(edges,axis=1)
    if np.any(lengths<=TOL):
        return -math.inf
    signed_area = .5*np.sum(polygon[:,0]*np.roll(polygon[:,1],-1)-polygon[:,1]*np.roll(polygon[:,0],-1))
    if abs(signed_area)<=TOL:
        return -math.inf
    delta = hull[None,:,:]-polygon[:,None,:]
    cross = edges[:,None,0]*delta[:,:,1]-edges[:,None,1]*delta[:,:,0]
    return float((cross*(1 if signed_area>0 else -1)/lengths[:,None]).min())


def ring_ratios(ring, reference):
    return np.linalg.norm(ring-np.roll(ring,-1,axis=0),axis=1)/reference


def row_options(pre, rest, section, directions, fixed):
    reference = np.linalg.norm(rest-np.roll(rest,-1,axis=0),axis=1)
    if np.any(reference <= TOL):
        raise ValueError("Invalid material row link")
    material = float(reference.sum())
    hull = convex_hull(section)
    if len(hull)<3:
        return [], {"status":"insufficient actual section", "local_candidates":0}
    required = (hull@directions.T).max(axis=0)+CLEARANCE
    previous = (pre[:,[0,2]]@directions.T).max(axis=0)
    factor = 2*math.tan(math.pi/len(directions))
    # Candidate geometry is a new POSITION guess only; original material
    # lengths/IDs, exact pre Y, neighboring edges all remain constraints.
    options, tested, edge_pass, clearance_pass = [], 0, 0, 0
    best_violation = math.inf

    def try_ring(ring, label):
        nonlocal tested, edge_pass, clearance_pass, best_violation
        tested += 1
        ratio = ring_ratios(ring, reference)
        lo, hi = float(ratio.min()), float(ratio.max())
        margin = directed_clearance(ring[:,[0,2]], hull)
        edges_ok = lo >= LOW-TOL and hi <= HIGH+TOL
        clear_ok = margin >= CLEARANCE-TOL
        edge_pass += int(edges_ok)
        clearance_pass += int(clear_ok)
        violation = max(0.,LOW-lo,hi-HIGH)+max(0.,CLEARANCE-margin)
        best_violation = min(best_violation, violation)
        if edges_ok and clear_ok:
            options.append({"points": ring, "label": label,
                            "cost": float(np.mean(np.sum((ring-pre)**2,axis=1))),
                            "min_ratio": lo, "max_ratio": hi, "clearance_m": margin})

    try_ring(pre.copy(), "original_pre")
    if not fixed:
        fractions = np.r_[0., np.cumsum(reference)[:-1]]/material
        for scale in PERIMETER_SCALES:
            budget = material*scale
            h = blend_support(required, previous, budget, factor)
            if h is None:
                continue
            polygon = support_polygon(directions,h)
            if len(polygon)<3:
                continue
            for k in range(PHASE_COUNT):
                xz = resample_polygon(polygon,fractions,k/PHASE_COUNT)
                ring = pre.copy()
                ring[:,[0,2]] = xz
                try_ring(ring, f"scale={scale}:phase={k}")
    return options, {"status":"conditional row candidates" if options else "none in bounded search",
                     "tested":tested, "edge_pass":edge_pass,"clearance_pass":clearance_pass,
                     "local_candidates":len(options),"lowest_local_violation":best_violation if math.isfinite(best_violation) else None,
                     "required_circumscribed_perimeter_m":float(factor*required.sum()), "material_circumference_m":material}


def classify_links(links, n):
    i,j = links[:,0],links[:,1]
    ri,rj = i//n,j//n
    structural = (ri==rj)|(i%n==j%n)
    return ri,rj,structural


def select_path(options, links, lengths, n):
    ri,rj,structural = classify_links(links,n)
    costs = np.array([q["cost"] for q in options[0]],dtype=np.float64)
    back=[np.full(len(costs),-1,dtype=np.int64)]
    reachable = [len(costs)]
    for row in range(1,len(options)):
        chosen = ((ri==row-1)&(rj==row))|((rj==row-1)&(ri==row))
        a = np.where(ri[chosen]==row-1,links[chosen,0]%n,links[chosen,1]%n)
        b = np.where(ri[chosen]==row,links[chosen,0]%n,links[chosen,1]%n)
        l, s = lengths[chosen],structural[chosen]
        if not len(l) or not s.any():
            raise ValueError("Missing longitudinal/shear material links")
        active = np.flatnonzero(np.isfinite(costs))
        previous = np.stack([options[row-1][k]["points"] for k in active])
        new = np.full(len(options[row]),math.inf)
        parents = np.full(len(new),-1,dtype=np.int64)
        nearest = None
        for k,q in enumerate(options[row]):
            diff = previous[:,a,:]-q["points"][b][None,:,:]
            ratio = np.linalg.norm(diff,axis=2)/l[None,:]
            max_ratio = ratio.max(axis=1)
            min_struct = ratio[:,s].min(axis=1)
            valid = (max_ratio<=HIGH+TOL)&(min_struct>=LOW-TOL)
            if np.any(valid):
                possible = np.flatnonzero(valid)
                best = possible[int(np.argmin(costs[active[possible]]))]
                parents[k] = active[best]
                new[k] = costs[active[best]]+q["cost"]
            violation = np.maximum(0.,max_ratio-HIGH)+np.maximum(0.,LOW-min_struct)
            best = int(np.argmin(violation))
            if nearest is None or violation[best]<nearest["violation"]:
                nearest = {"violation":float(violation[best]),"cross_max_ratio":float(max_ratio[best]),
                           "cross_structural_min":float(min_struct[best])}
        reachable.append(int(np.isfinite(new).sum()))
        if not np.any(np.isfinite(new)):
            return None, {"status":"no compatible adjacent material links in bounded search",
                          "first_unreachable_row":row,"reachable_candidates":reachable,
                          "nearest_transition":nearest}
        costs = new
        back.append(parents)
    chosen = [int(np.argmin(costs))]
    for row in range(len(back)-1,0,-1):
        chosen.append(int(back[row][chosen[-1]]))
    chosen.reverse()
    positions = np.concatenate([options[row][k]["points"] for row,k in enumerate(chosen)])
    ratios = np.linalg.norm(positions[links[:,0]]-positions[links[:,1]],axis=1)/lengths
    min_struct = float(ratios[structural].min())
    max_all = float(ratios.max())
    if min_struct<LOW-TOL or max_all>HIGH+TOL:
        raise RuntimeError("Internal material path verification failed")
    return positions, {"status":"conditional compatible ring path found",
                       "reachable_candidates":reachable,"max_all_ratio":max_all,
                       "min_structural_ratio":min_struct,
                       "chosen_labels":[options[row][k]["label"] for row,k in enumerate(chosen)],
                       "min_conditional_clearance_m":min(options[row][k]["clearance_m"] for row,k in enumerate(chosen))}


def search(arrays, time_s, supplement=None):
    times = arrays["pose_times_s"]
    matches = np.flatnonzero(times==time_s)
    if len(matches)!=1:
        raise ValueError("Use one exact cached pose time")
    pose = int(matches[0])
    rest, pre = arrays["reference_rest_lower"].astype(np.float64),arrays["pose_pre_lower_local"][pose].astype(np.float64)
    rows = arrays["pose_row_plane_y_m"].shape[1]
    n = len(rest)//rows
    if n*rows != len(rest) or rest.shape!=pre.shape:
        raise ValueError("Invalid original annulus")
    pins = arrays["waist_pins"]
    fixed = len(pins)//n
    if fixed*n!=len(pins) or not np.array_equal(pins,np.arange(len(pins))):
        raise ValueError("Expected complete supported waist rows")
    if time_s==.55 and not np.array_equal(pre[pins],arrays["anchor_pose_waist_pre_local"]):
        raise ValueError("Original waist body provenance mismatch")
    dirs = arrays["support_directions_xz"]
    offsets=arrays["section_offsets"]
    options, reports = [],[]
    for row in range(rows):
        k=pose*rows+row
        section=arrays["section_points_xz"][offsets[k]:offsets[k+1]]
        states,report=row_options(pre[row*n:(row+1)*n],rest[row*n:(row+1)*n],section,dirs,row<fixed)
        if not states and row>=fixed and supplement is not None:
            states, extra = supplement(pre[row*n:(row+1)*n],rest[row*n:(row+1)*n],section,dirs)
            report["station_search"] = extra
        reports.append({"row":row,**report})
        options.append(states)
    if any(not states for states in options):
        return None,{"status":"no local row candidates in bounded search","rows":reports,
                     "empty_rows":[i for i,q in enumerate(options) if not q]}
    positions,result=select_path(options,arrays["reference_material_links"],arrays["reference_material_link_lengths_m"],n)
    if positions is not None:
        if not np.array_equal(positions[pins],pre[pins]) or not np.array_equal(positions[:,1],pre[:,1]):
            raise RuntimeError("Candidate must preserve true waist and every pre Y")
        result["max_displacement_from_pre_m"]=float(np.linalg.norm(positions-pre,axis=1).max())
    result["rows"]=reports
    return positions,result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",required=True,type=Path)
    p.add_argument("--time",type=float,default=.55)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--station-dp",action="store_true",
                   help="Supplement empty rows with bounded monotone station DP")
    p.add_argument("--out",type=Path,help="Optional NEW local-only geometry only if conditional search passes")
    args=p.parse_args()
    if not args.local_only:
        p.error("Explicit local-only cache use required")
    cache=args.cache.resolve()
    if ROOT in cache.parents:
        p.error("Keep private derived cache outside repository")
    if args.out:
        out=args.out.resolve()
        if ROOT in out.parents or out.suffix!=".npz" or out.exists() or not out.parent.is_dir() or args.time!=.55:
            p.error("Optional output must be new local .npz outside repository, verified anchor pose only")
    arrays,meta=checked_cache(cache)
    started=time.perf_counter()
    supplement = None
    if args.station_dp:
        from diagnose_chiton_ring_stations import row_station_options
        supplement = row_station_options
    positions,result=search(arrays,args.time,supplement=supplement)
    report={"time_s":args.time,"seconds":time.perf_counter()-started,"cache_sha256":meta["cache_sha256"],**result,
            "limits":"conditional planar section + original material links only; NOT actual body/contact/waist/layers/coverage or dynamic feasibility"}
    if positions is not None and args.out:
        # No raw body geometry, only candidate initial lower positions and
        # source cached material topology. Actual verification still required.
        with args.out.resolve().open("xb") as f:
            np.savez_compressed(f,initial_lower_pelvis=positions)
        with np.load(args.out,allow_pickle=False) as f:
            if array_description(f["initial_lower_pelvis"])!=array_description(positions):
                raise RuntimeError("Candidate output verification failed")
        report["candidate_file_sha256"]=file_sha(args.out)
    print("MORPHSTAGE_CHITON_RING_RELOCATION "+json.dumps(report,allow_nan=False,separators=(",",":")),flush=True)


if __name__=="__main__":
    main()
