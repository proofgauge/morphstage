"""Bounded station DP for the *same* material ring, not a cloth solver.

Select original material IDs in strictly monotone order around a convex
support polygon; every transition checks original 3D length and planar
clearance, including the closing edge.
"""
from __future__ import annotations

import math
import numpy as np

from diagnose_chiton_ring_reallocation import (
    LOW, HIGH, CLEARANCE, TOL, PERIMETER_SCALES, blend_support, support_polygon,
    directed_clearance, ring_ratios,
)
from diagnose_chiton_pose_envelope import convex_hull

STATION_SPACING_M = .003
START_COUNT = 40
MAX_ARC_FACTOR = 2.0


def stations_on_polygon(polygon, spacing=STATION_SPACING_M):
    polygon = np.asarray(polygon, dtype=np.float64)
    area = .5*np.sum(polygon[:,0]*np.roll(polygon[:,1],-1)-polygon[:,1]*np.roll(polygon[:,0],-1))
    if area < -TOL:
        polygon = polygon[::-1]
    elif abs(area) <= TOL:
        raise ValueError("Degenerate support polygon")
    edge = np.roll(polygon,-1,axis=0)-polygon
    length = np.linalg.norm(edge,axis=1)
    if np.any(length <= TOL) or spacing <= 0:
        raise ValueError("Invalid station support polygon")
    # Include corners exactly, avoiding systematic short chords across sharp
    # vertices. Station spacing is bounded along each polygon edge.
    starts = np.r_[0., np.cumsum(length)]
    points, arc = [], []
    for i, l in enumerate(length):
        count = max(1, math.ceil(float(l)/spacing))
        u = np.arange(count,dtype=np.float64)/count
        points.append(polygon[i]+u[:,None]*edge[i])
        arc.append(starts[i]+u*l)
    return np.concatenate(points),np.concatenate(arc),float(starts[-1])


def transitions(points, station, perimeter, hull, pre, rest):
    """Build admissible directed monotone station edges for each material ID."""
    n = len(points)
    ref = np.linalg.norm(rest-np.roll(rest,-1,axis=0),axis=1)
    dy = pre[:,1]-np.roll(pre[:,1],-1)
    if np.any(ref <= TOL) or len(pre)!=len(rest):
        raise ValueError("Invalid material ring")
    max_arc = HIGH*MAX_ARC_FACTOR*float(ref.max())
    # Explicitly bounded arc advance. A ring may exist outside this search.
    arc2 = np.r_[station,station+perimeter]
    i = np.arange(n,dtype=np.int64)
    last = np.searchsorted(arc2,station+max_arc+TOL,side="right")-1-i
    width = min(n-1,int(last.max()))
    if width < 1:
        return np.zeros((len(ref),n,0),dtype=bool)
    offset = np.arange(1,width+1,dtype=np.int64)
    end = i[:,None]+offset
    advance = arc2[end]-station[:,None]
    edges = points[end%n]-points[:,None,:]
    squared = np.sum(edges*edges,axis=2)
    length = np.sqrt(squared)
    normal = np.stack((-edges[:,:,1],edges[:,:,0]), axis=2)
    # Project each actual hull point into the inside halfplane of each
    # candidate edge. Shortest signed distance >=8 mm (no margin reduction).
    hull_min = np.min(normal @ hull.T,axis=2)
    base = np.sum(normal*points[:,None,:],axis=2)
    clearance = np.divide(hull_min-base,length,out=np.full_like(length,-np.inf),where=length>TOL)
    spatial_ok = (clearance>=CLEARANCE-TOL)&(length>TOL)&(advance<=max_arc+TOL)
    ratio = np.sqrt(squared[None,:,:]+dy[:,None,None]**2)/ref[:,None,None]
    return spatial_ok[None,:,:] & (ratio>=LOW-TOL) & (ratio<=HIGH+TOL) & (advance[None,:,:]<=HIGH*MAX_ARC_FACTOR*ref[:,None,None]+TOL)


def monotone_path(points, valid, pre, start):
    """Optimal displacement path for one start, from 0 to exactly one revolution."""
    m,n,width = valid.shape
    if m != len(pre) or n != len(points) or not 0 <= start < n or n<m or width<1:
        return None
    index = (start+np.arange(n+1))%n
    vert_cost = np.sum((points[index][None,:,:]-pre[:,None,[0,2]])**2,axis=2)
    # One complete revolution; never wrap silently, reuse a station, or
    # omit the closing material edge. Costs do not change material ratios.
    old = np.full(n+1,np.inf)
    old[0] = vert_cost[0,0]
    back = []
    for edge_id in range(m):
        active = np.flatnonzero(np.isfinite(old))
        src_index, offset = np.nonzero(valid[edge_id,index[active]])
        src = active[src_index]
        dest = src+offset+1
        final = edge_id == m-1
        keep = (dest==n) if final else (dest<=n-(m-edge_id-1))
        src,dest = src[keep],dest[keep]
        if not len(src):
            return None
        cost = old[src] if final else old[src]+vert_cost[edge_id+1,dest]
        # Deterministic shortest path, then earliest predecessor for exact tie.
        order = np.lexsort((src,cost,dest))
        ordered_dest = dest[order]
        first = np.r_[True,ordered_dest[1:]!=ordered_dest[:-1]]
        chosen = order[first]
        parents = np.full(n+1,-1,dtype=np.int64)
        new = np.full(n+1,np.inf)
        parents[dest[chosen]],new[dest[chosen]] = src[chosen],cost[chosen]
        back.append(parents)
        old = new
    if not np.isfinite(old[n]):
        return None
    path = [n]
    for parents in reversed(back):
        path.append(int(parents[path[-1]]))
    path.reverse()
    if path[0]!=0 or path[-1]!=n or np.any(np.diff(path)<=0):
        raise RuntimeError("Invalid station path reconstruction")
    return index[np.asarray(path[:-1],np.int64)]


def row_station_options(pre, rest, section, directions):
    """Extend a failed local bounded search; preserve source Y and all edge gates."""
    reference = np.linalg.norm(rest-np.roll(rest,-1,axis=0),axis=1)
    material = float(reference.sum())
    hull = convex_hull(section)
    if len(hull)<3:
        return [],{"status":"insufficient actual section","start_trials":0}
    required = (hull@directions.T).max(axis=0)+CLEARANCE
    previous = (pre[:,[0,2]]@directions.T).max(axis=0)
    factor = 2*math.tan(math.pi/len(directions))
    options = []
    trials = 0
    scales = []
    for scale in PERIMETER_SCALES:
        support = blend_support(required,previous,material*scale,factor)
        if support is None:
            continue
        polygon = support_polygon(directions,support)
        if len(polygon)<3:
            continue
        points,station,perimeter = stations_on_polygon(polygon)
        valid = transitions(points,station,perimeter,hull,pre,rest)
        # Uniform phase samples anchored to original material vertex zero,
        # without changing any rest-coordinate mapping.
        anchor = int(np.argmin(np.sum((points-pre[0,[0,2]])**2,axis=1)))
        phases = (station[anchor]+np.arange(START_COUNT)*perimeter/START_COUNT)%perimeter
        starts = np.unique(np.searchsorted(station,phases,side="left")%len(station))
        passed = 0
        for start in starts:
            trials += 1
            path = monotone_path(points,valid,pre,int(start))
            if path is None:
                continue
            ring = pre.copy()
            ring[:,[0,2]] = points[path]
            ratio = ring_ratios(ring,reference)
            lo,hi = float(ratio.min()),float(ratio.max())
            margin = directed_clearance(ring[:,[0,2]],hull)
            if lo<LOW-TOL or hi>HIGH+TOL or margin<CLEARANCE-TOL:
                raise RuntimeError("Station path failed independent final ratio or signed-clearance check")
            options.append({"points":ring,"label":f"stations:scale={scale}:start={start}",
                            "cost":float(np.mean(np.sum((ring-pre)**2,axis=1))),
                            "min_ratio":lo,"max_ratio":hi,"clearance_m":margin})
            passed+=1
        scales.append({"scale":scale,"stations":len(points),"starts":len(starts),
                       "paths":passed,"edge_transition_counts":[int(x) for x in valid.sum(axis=(1,2))]})
    return options,{"status":"conditional station options" if options else "no path in bounded station search",
                    "start_trials":trials,"local_candidates":len(options),"scales":scales,
                    "spacing_m":STATION_SPACING_M,"max_arc_factor":MAX_ARC_FACTOR}
