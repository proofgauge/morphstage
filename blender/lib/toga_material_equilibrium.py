"""Isolated true-material toga panel equilibrium, not a production renderer.

Start from the actual pre-collision material panel. Use shared displacement
unknowns for both actual body and inner garment contacts and the original
edge length bounds. Sampling remains discrete, not continuous collision or
fully calibrated cloth simulation.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from . import collide
from .panel_contact_experiment import ContactRow,_barycentric,_skin_query
from .panel_contact_constraints import edge_constraint_rows

MAX_STRAIN=.08
MAX_STEP=.020
MAX_FROM_PRE=.25
SWEEPS=16
LINEAR_PASSES=24


@dataclass(frozen=True)
class Equilibrium:
    accepted: bool
    positioned: np.ndarray
    history: tuple[dict,...]
    reason: str


def _sample_rows(tris,edges):
    for i in range(int(tris.max())+1):
        yield np.array([i]),np.array([1.])
    for ids in edges:
        yield ids,np.array([.5,.5])
    for ids in tris:
        yield ids,np.full(3,1./3)


def _actual_samples(out,tris,edges):
    return np.concatenate((out,out[edges].mean(1),out[tris].mean(1)),axis=0)


def _measure(out,rest,pre,tris,edges,lengths,samples,surface,spine,anchor,reference_drop):
    best,signed,_=collide._covering_contacts(samples,out,tris.reshape(-1),spine,surface=surface)
    pts=_actual_samples(out,tris,edges)
    gap,normals=_skin_query(pts,surface)
    n=len(out); e=len(edges)
    thresholds=np.r_[np.full(n,.001),np.zeros(e+len(tris))]-collide.SLACK
    body_bad=gap<thresholds
    pokes=(best>=0)&(signed>.0005)
    ratio=np.linalg.norm(out[edges[:,0]]-out[edges[:,1]],axis=1)/lengths
    strain_bad=np.maximum(ratio-(1+MAX_STRAIN),0)+np.maximum((1-MAX_STRAIN)-ratio,0)
    a,b,c=(out[tris[:,i]] for i in range(3))
    areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
    drop=float(np.mean(out[anchor,1])-np.mean(out[-15:,1]))
    merit=(float(np.maximum(signed[pokes]-.0005,0).sum())+
           float(np.maximum(thresholds[body_bad]-gap[body_bad],0).sum())+
           float((strain_bad*lengths).sum()))
    report={"body_vertices":int(body_bad[:n].sum()),"body_edges":int(body_bad[n:n+e].sum()),
            "body_centers":int(body_bad[n+e:].sum()),"layer_pokes":int(pokes.sum()),
            "worst_body_gap_m":float(np.min(gap[np.isfinite(gap)])) if np.isfinite(gap).any() else None,
            "worst_layer_signed_m":float(np.max(signed[best>=0])) if np.any(best>=0) else None,
            "minimum_material_ratio":float(ratio.min()),"maximum_material_ratio":float(ratio.max()),
            "overstrain_edges":int(np.count_nonzero(strain_bad>1e-7)),
            "min_area_m2":float(areas.min()),"hem_drop_ratio":drop/reference_drop,
            "min_y_m":float(out[:,1].min()),"max_from_pre_m":float(np.linalg.norm(out-pre,axis=1).max()),
            "pin_error_m":float(np.max(np.abs(out[anchor]-pre[anchor]))),"merit":merit}
    return report,best,signed,gap,normals


def _linear_jacobi(rows,size,pre,out,anchor,hem_max,passes=LINEAR_PASSES):
    """Solve a shared linearized displacement field in batched Jacobi passes.

    Signed weights support edge differencing as well as contact barycentrics.
    The same unknown is corrected by every violated material/body/layer row;
    no separate last body projection can overwrite the layer result.
    """
    count=len(rows)
    ids=np.zeros((count,3),dtype=np.int64)
    weights=np.zeros((count,3),dtype=np.float64)
    normals=np.zeros((count,3),dtype=np.float64)
    rhs=np.zeros(count,dtype=np.float64)
    for j,row in enumerate(rows):
        ids[j,:len(row.ids)]=row.ids
        weights[j,:len(row.weights)]=row.weights
        normals[j]=row.normal
        rhs[j]=row.rhs
    denom=(weights*weights).sum(1)*(normals*normals).sum(1)
    d=np.zeros((size,3),dtype=np.float64)
    for _ in range(passes):
        response=np.einsum("ij,ij->i",(d[ids]*weights[:,:,None]).sum(1),normals)
        residual=np.maximum(rhs-response,0.)
        active=(residual>1e-9)&(denom>1e-12)
        if not active.any():
            break
        w=weights[active]
        update=w[:,:,None]*normals[active,None,:]*(residual[active]/denom[active])[:,None,None]
        sum_delta=np.zeros_like(d); contributors=np.zeros(size,dtype=np.float64)
        np.add.at(sum_delta,ids[active].ravel(),update.reshape(-1,3))
        np.add.at(contributors,ids[active].ravel(),np.abs(w).ravel()>1e-12)
        d+=.8*sum_delta/np.maximum(contributors,1.)[:,None]
        lens=np.linalg.norm(d,axis=1)
        d*=np.minimum(1.,MAX_STEP/np.maximum(lens,1e-12))[:,None]
        total=out+d-pre
        lengths=np.linalg.norm(total,axis=1)
        total*=np.minimum(1.,MAX_FROM_PRE/np.maximum(lengths,1e-12))[:,None]
        d=pre+total-out
        d[:,1]=np.maximum(d[:,1],.012-out[:,1])
        d[-15:,1]=np.minimum(d[-15:,1],hem_max-out[-15:,1])
        d[anchor]=0.
    response=np.einsum("ij,ij->i",(d[ids]*weights[:,:,None]).sum(1),normals)
    return d,float(np.max(np.maximum(rhs-response,0))) if count else 0.


def _rows(out,tris,edges,lengths,movable,samples,surface,spine,measure):
    report,best,signed,gap,normals=measure
    rows=edge_constraint_rows(out,edges,lengths,movable,MAX_STRAIN)
    n=len(out); e=len(edges)
    for j,(ids,w) in enumerate(_sample_rows(tris,edges)):
        if not np.isfinite(gap[j]):
            continue
        free=movable[ids]
        if not free.any():
            continue
        # Keep body constraints in the same contacted material unknowns.
        g=float(gap[j]); old_limit=.001 if j<n else 0.
        desired=collide.BODY_CLEARANCE if g<old_limit-collide.SLACK else max(0.,min(g,collide.BODY_CLEARANCE))
        rows.append(ContactRow(ids[free],w[free],normals[j],desired-g))
    # Representatives for each triangle's three vertex-dominant regions and
    # interior. The complete untouched sample set is remeasured on each
    # accepted candidate; representatives only precondition its proposal.
    for j,ids in enumerate(tris):
        chosen=np.flatnonzero((best==j)&(signed>-collide.LAYER_CLEARANCE))
        free=movable[ids]
        if not len(chosen) or not free.any():
            continue
        points=out[ids]
        away=collide._spine_away(points.mean(0),spine,surface).astype(np.float64)
        closest,_=collide._closest_points(samples[chosen],*points)
        reps={}
        for i,p in zip(chosen,closest,strict=True):
            w=_barycentric(p,points)
            if w is None or not w[free].sum()>1e-10:
                continue
            region=int(np.argmax(w)) if w.max()>.5 else 3
            if region not in reps or signed[i]>signed[reps[region][0]]:
                reps[region]=(i,w)
        for i,w in reps.values():
            rows.append(ContactRow(ids[free],w[free],away,collide.LAYER_CLEARANCE+float(signed[i])))
    return rows


def equilibrate_toga(rest,pre,indices,inner,inner_indices,surface,spine,*,checkpoint=None):
    """Frozen-pose isolated experiment. Never call from a renderer.

    The old pattern is a 17x15 open sheet. Its first two upper-left material
    vertices represent a small one-shoulder support. This is an explicit
    approximation, not measured historical garment construction.
    """
    rest=np.asarray(rest,dtype=np.float32); pre=np.array(pre,dtype=np.float32,copy=True)
    tris=np.asarray(indices,dtype=np.int32).reshape(-1,3)
    if rest.shape!=(255,3) or pre.shape!=rest.shape or tris.shape!=(448,3):
        raise ValueError("Expected the exact open toga panel")
    if not np.isfinite(rest).all() or not np.isfinite(pre).all() or tris.min()<0 or tris.max()>=len(rest):
        raise ValueError("Invalid panel")
    anchor=np.array([0,1],dtype=np.int64)
    movable=np.ones(len(pre),dtype=bool);movable[anchor]=False
    edges=np.unique(np.sort(np.concatenate((tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]])),axis=1),axis=0)
    lengths=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1).astype(np.float64)
    if np.any(lengths<=1e-8):
        raise ValueError("Degenerate material edge")
    samples=collide._inner_samples(np.asarray(inner,dtype=np.float32),inner_indices)
    reference_drop=float(np.mean(pre[anchor,1])-np.mean(pre[-15:,1]))
    if reference_drop<=.02:
        raise ValueError("Missing hanging lower panel")
    # Control overall hem height without prescribing motion or final shape.
    # A common upper bound preserves at least 95% of the observed drop.
    hem_max=float(np.mean(pre[anchor,1])-.95*reference_drop)
    out=pre.copy(); history=[]
    def record(measure,step,**extra):
        report={**measure[0],"sweep":step,**extra}
        history.append(report)
        if checkpoint is not None:
            checkpoint(report)
        return report
    def gate(report):
        return (report["body_vertices"]==report["body_edges"]==report["body_centers"]==report["layer_pokes"]==0
                and report["minimum_material_ratio"]>=1-MAX_STRAIN-1e-7
                and report["maximum_material_ratio"]<=1+MAX_STRAIN+1e-7
                and report["min_area_m2"]>1e-8 and report["hem_drop_ratio"]>=.95
                and report["min_y_m"]>=.012-1e-6 and report["pin_error_m"]==0
                and report["max_from_pre_m"]<=MAX_FROM_PRE+1e-6)
    m=_measure(out,rest,pre,tris,edges,lengths,samples,surface,spine,anchor,reference_drop)
    if gate(record(m,0)):
        return Equilibrium(True,out,tuple(history),"initial joint sampled/material gate")
    for step in range(1,SWEEPS+1):
        rows=_rows(out,tris,edges,lengths,movable,samples,surface,spine,m)
        d,residual=_linear_jacobi(rows,len(out),pre.astype(np.float64),out.astype(np.float64),anchor,hem_max)
        if not np.isfinite(d).all():
            return Equilibrium(False,pre,tuple(history),"nonfinite displacement")
        accepted_step=False
        for scale in (1.,.5):
            trial=(out.astype(np.float64)+d*scale).astype(np.float32)
            q=_measure(trial,rest,pre,tris,edges,lengths,samples,surface,spine,anchor,reference_drop)
            # Solver iterates can be infeasible but are not delivered/rendered.
            # Preserve finite, anchored, floor-supported, bounded material
            # geometry and require a decrease in the measured joint residual.
            if (q[0]["merit"]+1e-8<m[0]["merit"] and q[0]["pin_error_m"]==0
                    and q[0]["min_y_m"]>=.012-1e-6 and q[0]["hem_drop_ratio"]>=.95
                    and q[0]["min_area_m2"]>1e-8 and q[0]["max_from_pre_m"]<=MAX_FROM_PRE+1e-6):
                out,m=trial,q
                accepted_step=True
                if gate(record(m,step,scale=scale,row_count=len(rows),linear_residual_m=residual)):
                    # Independently repeat the original exact pair oracles.
                    if collide.covered_poke_count(inner,out,indices,spine=spine,inner_indices=inner_indices,surface=surface):
                        raise AssertionError("covering query disagrees")
                    if collide.penetration_stats(out,surface,.001)[0] or collide.penetration_stats(out[tris].mean(1),surface,0)[0]:
                        raise AssertionError("body query disagrees")
                    return Equilibrium(True,out,tuple(history),"joint sampled/material gate")
                break
        if not accepted_step:
            return Equilibrium(False,pre,tuple(history),"no improving bounded equilibrium sweep")
    return Equilibrium(False,pre,tuple(history),"joint equilibrium sweep budget exhausted")
