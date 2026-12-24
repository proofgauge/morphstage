"""Additional analytic rows for the isolated panel contact experiment.

These helpers do not modify the current repair or production caller. The
edge inequalities are first-order proposals; the nonlinear strain and full
contact checks remain mandatory.
"""
from __future__ import annotations

import math
import numpy as np

from . import collide
from .panel_contact_experiment import ContactRow


def edge_constraint_rows(points, edges, rest_lengths, movable, max_strain=.08):
    """Two signed linearized length inequalities for every incident edge.

    For current length ell, unit direction u=(x_i-x_j)/ell:

        ell + u dot (delta_i-delta_j) in [L*(1-s), L*(1+s)].

    Retain signed [1,-1] weights, dropping a locked endpoint's coefficient
    (its displacement is zero). No endpoint is moved by row construction.
    """
    points=np.asarray(points,dtype=np.float64)
    edges=np.asarray(edges,dtype=np.int64).reshape(-1,2)
    rest_lengths=np.asarray(rest_lengths,dtype=np.float64)
    movable=np.asarray(movable,dtype=bool)
    if (points.ndim!=2 or points.shape[1]!=3 or len(movable)!=len(points)
            or rest_lengths.shape!=(len(edges),) or not math.isfinite(max_strain)
            or not 0<max_strain<1 or not np.isfinite(points).all()
            or not np.isfinite(rest_lengths).all() or np.any(rest_lengths<=1e-12)):
        raise ValueError("Invalid edge constraint geometry or strain bound")
    if len(edges) and (edges.min()<0 or edges.max()>=len(points) or np.any(edges[:,0]==edges[:,1])):
        raise ValueError("Invalid edge index")
    rows=[]
    for pair,rest in zip(edges,rest_lengths,strict=True):
        free=movable[pair]
        if not free.any():
            continue
        d=points[pair[0]]-points[pair[1]]
        length=float(np.linalg.norm(d))
        if length<=1e-12:
            # Undefined gradient, not a pass or fabricated axis.
            raise ValueError("Degenerate current edge")
        u=d/length
        ids=pair[free]
        weights=np.array([1.,-1.])[free]
        low=float(rest*(1-max_strain)); high=float(rest*(1+max_strain))
        rows.append(ContactRow(ids,weights,u,low-length))
        rows.append(ContactRow(ids,weights,-u,length-high))
    return rows


def body_gap_target(original_gap,current_gap,threshold):
    """A target that cannot lower any already valid sampled skin clearance.

    The current or originally failing contact retains the old nominal
    BODY_CLEARANCE target; a previously valid contact preserves its
    measured gap (at least zero, stricter than the old numerical tolerance).
    For a newly near sample with no finite former signed distance, preserve
    the current valid gap. A missing current nearest point has no linear
    row; the full existing oracle still checks the proposed actual array.
    """
    if not math.isfinite(current_gap):
        return None
    if not math.isfinite(threshold):
        raise ValueError("Nonfinite body threshold")
    baseline=original_gap if math.isfinite(original_gap) else current_gap
    if min(baseline,current_gap)<threshold-collide.SLACK:
        return max(collide.BODY_CLEARANCE,baseline if math.isfinite(baseline) else 0.)
    return max(0.,baseline)


def layer_signed_target(original_signed,current_signed,original_covered=True):
    """A target that cannot move an originally clear inner sample outward.

    Outward signed values are worse. Any failing sample is corrected toward
    the unchanged nominal LAYER_CLEARANCE, while an existing valid sample
    retains its prior signed distance (at most zero). If a previously
    uncovered sample is now covered, use its present valid signed distance
    as the reference; full final coverage and poke checks remain separate.
    """
    if not math.isfinite(current_signed):
        raise ValueError("Invalid covering signed distance")
    baseline=original_signed if original_covered else current_signed
    if not math.isfinite(baseline):
        raise ValueError("Invalid original signed distance")
    if max(baseline,current_signed)>.0005:
        return min(-collide.LAYER_CLEARANCE,baseline)
    return min(0.,baseline)
