"""Isolated fixed-correspondence panel-contact and strain repair; not a production caller.

This experiment retains the existing sampled body and layer oracles.  The
linearised inequalities only propose displacements; acceptance is always
computed again with the unchanged nonlinear contact queries.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import collide


@dataclass(frozen=True)
class ContactRow:
    ids: np.ndarray
    weights: np.ndarray
    normal: np.ndarray
    rhs: float


@dataclass(frozen=True)
class Repair:
    accepted: bool
    positioned: np.ndarray
    history: tuple[dict, ...]
    reason: str


def _project_rows(rows, count, passes=32, trust=.008):
    """Bounded Gauss-Seidel projection of coupled linear half-spaces.

    A row requires n dot sum(b_i * displacement_i) >= rhs. Both skin and
    panel rows share the same displacement vectors; no alternating final
    overwrite by a different solver. The trust bound is per vertex.
    """
    delta = np.zeros((count, 3), dtype=np.float64)
    for _ in range(passes):
        changed = False
        for row in rows:
            residual = row.rhs - float((row.weights @ delta[row.ids]) @ row.normal)
            if residual <= 1e-8:
                continue
            denom = float((row.weights @ row.weights) * (row.normal @ row.normal))
            if denom <= 1e-12:
                continue
            step = residual / denom
            delta[row.ids] += row.weights[:, None] * row.normal * step
            lengths = np.linalg.norm(delta[row.ids], axis=1)
            delta[row.ids] *= np.minimum(1., trust / np.maximum(lengths, 1e-15))[:, None]
            changed = True
        if not changed:
            break
    remaining = max((max(0., row.rhs-float((row.weights @ delta[row.ids]) @ row.normal))
                     for row in rows), default=0.)
    return delta, remaining


def _barycentric(point, tri):
    # closest is calculated by the existing triangle query. Recover its
    # three convex weights, preserving edge and corner contacts.
    a,b,c = np.asarray(tri,dtype=np.float64)
    ab,ac,p = b-a,c-a,np.asarray(point,dtype=np.float64)-a
    d00,d01,d11 = ab@ab,ab@ac,ac@ac
    denom=d00*d11-d01*d01
    if denom <= 1e-18:
        return None
    u=((p@ab)*d11-(p@ac)*d01)/denom
    v=((p@ac)*d00-(p@ab)*d01)/denom
    w=np.clip([1-u-v,u,v],0.,1.)
    return w/w.sum()


def _skin_query(points, surface):
    gaps=np.full(len(points),np.inf,dtype=np.float64)
    norms=np.zeros((len(points),3),dtype=np.float64)
    for i,p in enumerate(points):
        hit=surface.nearest(p,collide.SEARCH_RADIUS)
        if hit is not None:
            j=hit[0]
            norms[i]=surface.normals[j]
            # Exact signed convention of the existing penetration oracle.
            gaps[i]=collide._signed(p,surface,j)
    return gaps,norms


def _measure(samples, out, tris, surface, spine):
    cover,signed,_=collide._covering_contacts(samples,out,tris.reshape(-1),spine,surface=surface)
    centers=out[tris].mean(axis=1)
    vg,vn=_skin_query(out,surface)
    cg,cn=_skin_query(centers,surface)
    pokes=np.flatnonzero((cover>=0)&(signed>.0005))
    vbad=np.flatnonzero(vg<.001-collide.SLACK)
    cbad=np.flatnonzero(cg<0.-collide.SLACK)
    # Strictly positive residuals only, unchanged existing acceptance bands.
    # This merit is for candidate step selection, not a new quality gate.
    merit=(float(np.maximum(signed[pokes]-.0005,0).sum()) +
           float(np.maximum(.001-collide.SLACK-vg[vbad],0).sum()) +
           float(np.maximum(-collide.SLACK-cg[cbad],0).sum()))
    return {
        "cover":cover,"signed":signed,"centers":centers,
        "vg":vg,"vn":vn,"cg":cg,"cn":cn,
        "pokes":pokes,"vbad":vbad,"cbad":cbad,"merit":merit,
    }


def _summary(m):
    return {"pokes":int(len(m["pokes"])),"body_vertices":int(len(m["vbad"])),
            "body_centers":int(len(m["cbad"])),"merit":float(m["merit"]),
            "max_poke_m":float(m["signed"][m["pokes"]].max()) if len(m["pokes"]) else 0.}


def _feasible_shape(out, original, tris, edges, edge_lengths, face_norms,
                    max_move=.035, max_strain=.08):
    if not np.isfinite(out).all() or np.any(out[:,1]<.012-1e-6):
        return False
    if float(np.linalg.norm(out-original,axis=1).max())>max_move+1e-8:
        return False
    lengths=np.linalg.norm(out[edges[:,0]]-out[edges[:,1]],axis=1)
    if np.any(np.abs(lengths/edge_lengths-1)>max_strain+1e-8):
        return False
    a,b,c=(out[tris[:,i]] for i in range(3))
    normals=np.cross(b-a,c-a)
    # No new degeneracies or reversal of an existing face's winding.
    if np.any(np.linalg.norm(normals,axis=1)<2e-8):
        return False
    return bool(np.all(np.einsum("ij,ij->i",normals,face_norms)>0))


def repair_panel_contacts(inner,outer,indices,spine,surface,inner_indices=None,
                          *, max_iterations=12, max_patch_vertices=64):
    """Propose a local repair, or return the input identical on failure.

    The existing body/covering oracles, reach and thresholds are not changed.
    Only a fixed one-ring patch around initial violating triangles/vertices
    may move. Full old body/layer and bounded geometric checks must converge
    on the same array. Other wardrobe layers and raster checks are the
    caller's responsibility; this is not a production acceptance result.
    """
    original=np.array(outer,dtype=np.float32,copy=True)
    tris=np.asarray(indices,dtype=np.int32).reshape(-1,3)
    samples=collide._inner_samples(np.asarray(inner,dtype=np.float32),inner_indices)
    if not len(original) or not len(tris) or spine is None or not len(samples):
        return Repair(False,original,(),"missing contact geometry")
    from .panel_contact_constraints import edge_constraint_rows

    out=original.copy()
    m=_measure(samples,out,tris,surface,spine)
    baseline=m
    history=[_summary(m)]
    if not len(m["pokes"])+len(m["vbad"])+len(m["cbad"]):
        return Repair(True,original,tuple(history),"already meets sampled gates")
    seed=np.unique(np.r_[tris[m["cover"][m["pokes"]]].reshape(-1),
                          tris[m["cbad"]].reshape(-1),m["vbad"]])
    seed_faces=np.flatnonzero(np.isin(tris,seed).any(axis=1))
    patch=np.unique(tris[seed_faces])
    if not len(patch) or len(patch)>max_patch_vertices:
        return Repair(False,original,tuple(history),"active patch exceeds bound")
    movable=np.zeros(len(out),dtype=bool); movable[patch]=True
    incident=np.flatnonzero(movable[tris].any(axis=1))
    edges=np.unique(np.sort(np.concatenate((tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]])),axis=1),axis=0)
    edge_lengths=np.linalg.norm(original[edges[:,0]]-original[edges[:,1]],axis=1)
    a,b,c=(original[tris[:,i]] for i in range(3))
    face_norms=np.cross(b-a,c-a)
    if np.any(edge_lengths<=1e-8) or np.any(np.linalg.norm(face_norms,axis=1)<2e-8):
        return Repair(False,original,tuple(history),"degenerate input panel")
    history[0]["patch_vertices"]=int(len(patch))
    # Fixed prior MATERIAL contact planes: comparing the nearest covering
    # signed value after a triangle winner changes is not the same contact.
    # Preserve each valid original row in its original barycentric material
    # correspondence, while rechecking the original nearest queries globally.
    prior=[]
    for i in patch:
        gap=float(baseline["vg"][i])
        if np.isfinite(gap) and gap>=.001-collide.SLACK:
            prior.append(ContactRow(np.array([i]),np.array([1.]),baseline["vn"][i],
                                    max(0.,gap)-gap))
    for j in incident:
        gap=float(baseline["cg"][j])
        if np.isfinite(gap) and gap>=-collide.SLACK:
            ids=tris[j]; inside=movable[ids]
            prior.append(ContactRow(ids[inside],np.full(int(inside.sum()),1./3),
                                   baseline["cn"][j],max(0.,gap)-gap))
    near_valid=(baseline["cover"]>=0)&(baseline["signed"]<=.0005)&np.isin(baseline["cover"],incident)
    for j in incident:
        valid=np.flatnonzero(near_valid & (baseline["cover"]==j))
        if not len(valid):
            continue
        ids=tris[j]; inside=movable[ids]; points=original[ids]
        away=collide._spine_away(points.mean(axis=0),spine,surface).astype(np.float64)
        closest,_=collide._closest_points(samples[valid],*points)
        for i,p in zip(valid,closest,strict=True):
            w=_barycentric(p,points)
            if w is not None and float(w[inside].sum())>1e-10:
                signed=float(baseline["signed"][i])
                prior.append(ContactRow(ids[inside],w[inside],away,signed-min(0.,signed)))
    def prior_residual(candidate):
        total=candidate.astype(np.float64)-original
        return max((max(0.,row.rhs-float((row.weights @ total[row.ids]) @ row.normal))
                    for row in prior),default=0.)
    baseline_residual=prior_residual(original)
    history[0]["prior_rows"]=len(prior)
    history[0]["prior_residual_m"]=baseline_residual
    for _ in range(max_iterations):
        total=out.astype(np.float64)-original
        rows=edge_constraint_rows(out,edges,edge_lengths,movable)
        # Prior material constraints are on total displacement; shift the
        # remaining right-hand side to this step's local unknown.
        rows.extend(ContactRow(row.ids,row.weights,row.normal,
                              row.rhs-float((row.weights @ total[row.ids]) @ row.normal))
                    for row in prior)
        # The body's nearest vertex normals constrain both movable vertices
        # and incident triangle centroids. Keep even inactive near contacts.
        for i in patch:
            if np.isfinite(m["vg"][i]):
                gap=float(m["vg"][i])
                target=collide.BODY_CLEARANCE if gap<.001-collide.SLACK else max(0.,min(gap,collide.BODY_CLEARANCE))
                rows.append(ContactRow(np.array([i]),np.array([1.]),m["vn"][i],target-gap))
        for j in incident:
            if not np.isfinite(m["cg"][j]):
                continue
            ids=tris[j]; inside=movable[ids]
            gap=float(m["cg"][j])
            target=collide.BODY_CLEARANCE if gap<-collide.SLACK else max(0.,min(gap,collide.BODY_CLEARANCE))
            rows.append(ContactRow(ids[inside],np.full(int(inside.sum()),1./3),m["cn"][j],target-gap))
        # Existing covering contacts, including near inactive rows, constrain
        # the same patch. No violating sample or incident triangle is omitted
        # from the final full-panel oracle.
        for j in incident:
            selected=np.flatnonzero(m["cover"]==j)
            if not len(selected):
                continue
            ids=tris[j]; inside=movable[ids]
            points=out[ids]
            away=collide._spine_away(points.mean(axis=0),spine,surface).astype(np.float64)
            closest,_=collide._closest_points(samples[selected],*points)
            for i,p in zip(selected,closest,strict=True):
                signed=float(m["signed"][i])
                target=-collide.LAYER_CLEARANCE if signed>.0005 else min(0.,max(signed,-collide.LAYER_CLEARANCE))
                rhs=signed-target
                if rhs<-.035:
                    continue
                w=_barycentric(p,points)
                if w is not None and float(w[inside].sum())>1e-10:
                    rows.append(ContactRow(ids[inside],w[inside],away,rhs))
        delta,residual=_project_rows(rows,len(out))
        # A physically bounded line search; no accepted step with a new
        # face reversal, excessive edge strain or displacement.
        accepted_step=False
        rejected=[]
        for scale in (1.,.5,.25,.125):
            proposal=(out.astype(np.float64)+scale*delta).astype(np.float32)
            if not _feasible_shape(proposal,original,tris,edges,edge_lengths,face_norms):
                rejected.append({"scale":scale,"reason":"nonlinear shape bound"})
                continue
            candidate=_measure(samples,proposal,tris,surface,spine)
            prev_loss=prior_residual(proposal)
            lost=int(np.count_nonzero(near_valid & (baseline["signed"]>-.02) & (candidate["cover"]<0)))
            switched=int(np.count_nonzero(near_valid & (candidate["cover"]>=0) & (candidate["cover"]!=baseline["cover"])))
            # No regression of the actual same material rows compared with
            # baseline. The 1um is numerical tolerance, not a new gate.
            good_prior=prev_loss<=max(1e-6,baseline_residual+1e-6) and lost==0
            if candidate["merit"]+1e-10 < m["merit"] and good_prior:
                out,m=proposal,candidate
                history.append({**_summary(m),"scale":scale,
                                "linear_residual_m":float(residual),
                                "max_displacement_m":float(np.linalg.norm(out-original,axis=1).max()),
                                "prior_row_residual_m":prev_loss,"near_cover_switches":switched,"lost_near_valid_cover":lost})
                accepted_step=True
                break
            rejected.append({"scale":scale,"reason":"material row or merit",**_summary(candidate),
                             "prior_row_residual_m":prev_loss,"near_cover_switches":switched,
                             "lost_near_valid_cover":lost})
        if not accepted_step:
            history.append({"rejected_trials":rejected,"row_count":len(rows),"linear_residual_m":float(residual)})
            return Repair(False,original,tuple(history),"no bounded improving matched-contact step")
        if not len(m["pokes"])+len(m["vbad"])+len(m["cbad"]) and prior_residual(out)<=1e-6:
            # Reconfirm byte-exact unaffected vertices and independent oracles.
            if not np.array_equal(out[~movable],original[~movable]):
                raise AssertionError("local repair moved a locked vertex")
            if collide.covered_poke_count(inner,out,indices,spine=spine,inner_indices=inner_indices,surface=surface):
                raise AssertionError("covering oracle disagrees")
            if collide.penetration_stats(out,surface,.001)[0] or collide.penetration_stats(out[tris].mean(axis=1),surface,0.)[0]:
                raise AssertionError("body oracle disagrees")
            return Repair(True,out,tuple(history),"joint sampled constraints pass")
    return Repair(False,original,tuple(history),"iteration budget exhausted")
