"""Isolated true-strand rest comb: surface-curved short hair and gravity drape.

Only the guide lattice queries the posed head skin; native strands retain
neutral barycentric roots. This is not a time-domain/collision-complete solver.
The previous hair_strands builder remains available unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import math
import numpy as np

from .hair_groom import _smooth, _unit
from .hair_strands import (
    BATCH_SIZE, POINTS_PER_STRAND, StrandBundle, _guide_paths, _random,
    _strand_count, prepare_scalp_binding,
)
from .lbs import recompute_normals

INTERNAL_STEPS = 21
CELL = .024
SEARCH = .024
CONTACT_TOLERANCE = .0002
NEIGHBOURS = tuple(product((-1, 0, 1), repeat=3))


@dataclass(frozen=True)
class SurfaceHit:
    near: np.ndarray
    scalp: np.ndarray
    signed: np.ndarray
    distance: np.ndarray
    normal: np.ndarray


class HeadSurface:
    """Batched nearest vertex within a bounded radius; no new dependency.

    The signed gap is a local vertex-normal approximation, not exact triangle
    signed distance. Queries outside the radius are explicitly unknown/far.
    """
    def __init__(self, asset, posed, scalp_ids):
        mask=np.asarray(asset["masks"]["head"],bool)&np.asarray(asset["masks"]["skin"],bool)
        self.ids=np.flatnonzero(mask)
        if not len(self.ids):
            raise ValueError("Missing genuine head skin")
        self.positions=np.asarray(posed,dtype=np.float64)[self.ids]
        self.normals=np.asarray(recompute_normals(posed,asset["indices"]),dtype=np.float64)[self.ids]
        if not np.isfinite(self.normals).all() or np.any(np.linalg.norm(self.normals,axis=1)<.5):
            raise ValueError("Invalid actual head skin normals")
        self.scalp=np.isin(self.ids,scalp_ids)
        keys=np.floor(self.positions/CELL).astype(np.int64)
        self.buckets={}
        self.near_cache={}
        for index,key in enumerate(keys):
            self.buckets.setdefault(tuple(key),[]).append(index)

    def _candidates(self,key):
        if key not in self.near_cache:
            candidates=[]
            for offset in NEIGHBOURS:
                candidates.extend(self.buckets.get(tuple(key[i]+offset[i] for i in range(3)),()))
            self.near_cache[key]=np.array(candidates,dtype=np.int32)
        return self.near_cache[key]

    def query(self,points):
        p=np.asarray(points,dtype=np.float64)
        count=len(p)
        near=np.zeros(count,bool)
        scalp=np.zeros(count,bool)
        dist=np.full(count,np.inf)
        signed=np.full(count,np.inf)
        normal=np.zeros_like(p)
        if count==0:
            return SurfaceHit(near,scalp,signed,dist,normal)
        if p.shape!=(count,3) or not np.isfinite(p).all():
            raise ValueError("Invalid guide query")
        keys=np.floor(p/CELL).astype(np.int64)
        order=np.lexsort((keys[:,2],keys[:,1],keys[:,0]))
        k=keys[order]
        edges=np.r_[0,1+np.flatnonzero(np.any(k[1:]!=k[:-1],axis=1)),len(k)]
        for start,stop in zip(edges[:-1],edges[1:]):
            key=tuple(k[start])
            candidates=self._candidates(key)
            if not len(candidates):
                continue
            for ix in range(start,stop,128):
                ids=order[ix:min(ix+128,stop)]
                delta=p[ids,None,:]-self.positions[candidates][None,:,:]
                d2=np.einsum("nki,nki->nk",delta,delta)
                closest=np.argmin(d2,axis=1)
                d=np.sqrt(d2[np.arange(len(ids)),closest])
                ok=d<=SEARCH
                if not np.any(ok):
                    continue
                target=ids[ok]
                selected=candidates[closest[ok]]
                v=p[target]-self.positions[selected]
                n=self.normals[selected]
                near[target]=True
                scalp[target]=self.scalp[selected]
                normal[target]=n
                dist[target]=d[ok]
                signed[target]=(v*n).sum(axis=1)
        return SurfaceHit(near,scalp,signed,dist,normal)


def _bounded_wind(wind):
    w=np.asarray(wind,dtype=np.float64)
    if w.shape!=(3,) or not np.isfinite(w).all():
        raise ValueError("Invalid rest-comb wind")
    s=float(np.max(np.abs(w)))
    if s:
        unit=w/s
        w=unit*min(s,3./float(np.linalg.norm(unit)))
    return w




def _head_orientation(asset, binding, posed):
    """Actual posed anatomical axes, no world-facing assumption for ear routing."""
    neutral=np.asarray(asset["positions"])
    xyz=np.asarray(posed,dtype=np.float64)
    names=asset["manifest"]["jointNames"]
    eyes=asset["joint_bind"][[names.index("left_eye"),names.index("right_eye")]]
    midpoint=eyes.mean(axis=0)
    mask=np.asarray(asset["masks"]["eye"],bool)|np.asarray(asset["masks"]["cornea"],bool)
    left=xyz[mask&(neutral[:,0]>midpoint[0])]
    right=xyz[mask&(neutral[:,0]<midpoint[0])]
    if not len(left) or not len(right):
        raise ValueError("Rest comb needs actual bilateral eye centres")
    center=(left.mean(axis=0)+right.mean(axis=0))*.5
    between=left.mean(axis=0)-right.mean(axis=0)
    if np.linalg.norm(between)<1e-6:
        raise ValueError("Collapsed actual eye axis")
    xaxis=between/np.linalg.norm(between)
    cap_neutral=neutral[binding.cap]
    high_cut=np.quantile(cap_neutral[:,1],.9)
    crown=xyz[binding.cap[cap_neutral[:,1]>=high_cut]].mean(axis=0)
    up=crown-center
    up=up-xaxis*np.dot(up,xaxis)
    if np.linalg.norm(up)<1e-6:
        raise ValueError("Collapsed actual head up axis")
    up=up/np.linalg.norm(up)
    forward=_unit(np.cross(xaxis,up),np.array([0.,0.,1.]))
    if np.dot(forward,center-xyz[binding.cap].mean(axis=0))<0.:
        forward=-forward
    width=float(np.max(np.abs(cap_neutral[:,0]-midpoint[0])))
    span=float(cap_neutral[:,1].max()-midpoint[1])
    if width<=1e-8 or span<=1e-8:
        raise ValueError("Invalid rest-comb lateral scalp landmarks")
    lateral=np.abs(cap_neutral[:,0]-midpoint[0])/width
    height=(cap_neutral[:,1]-midpoint[1])/span
    sides=_smooth((lateral-.55)/.25)*(1.-_smooth((height-.45)/.35))
    return center,xaxis,-forward,sides


def _long_style_amount(style,length_m):
    from .hair_groom import SPEC
    profile=SPEC["styles"].get(style,SPEC["styles"]["short_textured"])
    nominal=.5*(profile["length"][0]+profile["length"][1]) if length_m is None else float(length_m)
    return float(_smooth((nominal-.055)/.045))


def _natural_flow_vectors(roots,n,base,front,edge,center,xaxis,back,up,side_weight,amount,side):
    """A continuous, geometry-relative soft part and crown whorl.

    An authored style choice, not demographic inference. Root locations and
    arc lengths are not changed. Direction is transported by the rest-comb
    solver and every contact gate remains separate.
    """
    local=roots-center
    x=local@xaxis;z=local@back;h=local@up
    width=max(float(np.quantile(np.abs(x),.95)),1e-6)
    hspan=max(float(h.max()-h.min()),1e-6)
    zspan=max(float(z.max()-z.min()),1e-6)
    height=(h-h.min())/hspan
    depth=(z-z.min())/zspan
    # Small off-centre crown whorl, tied to the actual scalp landmarks.
    crown=_smooth((height-.63)/.31)
    w=crown*np.exp(-((x/width-side*.14)/.32)**2-((depth-.63)/.24)**2)
    if not np.isfinite(w).all() or float(w.sum())<=1e-10:
        raise ValueError("Natural crown flow needs valid scalp landmarks")
    whorl_center=(roots*w[:,None]).sum(axis=0)/w.sum()
    offset=roots-whorl_center
    horizontal=offset-up*(offset@up)[:,None]
    radial=horizontal-n*(horizontal*n).sum(axis=1,keepdims=True)
    tangent=_unit(base-n*(base*n).sum(axis=1,keepdims=True),base)
    radial=_unit(radial,tangent)
    spiral=_unit(radial+side*.42*np.cross(n,radial),tangent)
    distance=np.linalg.norm(horizontal,axis=1)
    whorl=.40*amount*crown*np.exp(-(distance/(.55*width))**2)*_smooth(distance/(.09*width))
    # Continuous side part, with no line-wise split into disconnected tufts.
    part_sign=np.tanh((x-side*.14*width)/(.16*width))
    part_vector=back[None,:]+.52*part_sign[:,None]*xaxis
    part_vector=_unit(part_vector-n*(part_vector*n).sum(axis=1,keepdims=True),tangent)
    part=.46*amount*front*_smooth((height-.32)/.39)
    direction=_unit(tangent*(1.-part[:,None])+part_vector*part[:,None],tangent)
    direction=_unit(direction*(1.-whorl[:,None])+spiral*whorl[:,None],direction)
    vertical=np.clip(n@up,0.,1.)
    outward=.06+.11*vertical*(.5+.5*edge)
    direction=_unit(direction+n*outward[:,None],base)
    # Slight geometry-driven root envelope variation, not an opaque cap.
    scale=.87+.18*(1.-vertical)+.10*whorl
    scale=1.+amount*(scale-1.)
    # Broad gradual merge around the ears, not isolated outward wires.
    broad=_smooth((np.abs(x)/width-.35)/.55)*(1.-.45*_smooth((height-.60)/.35))
    lateral=amount*(.55*side_weight+.45*broad)
    down=np.array([0.,-1.,0.])
    rear=.77*back+.23*down
    free=_unit(.90*down[None,:]+.45*back[None,:]+.08*part_sign[:,None]*xaxis,down)
    return direction,scale,lateral,rear,free


def _natural_root_flow(asset,binding,posed,roots,base,field,amount,flow):
    center,xaxis,back,sides=_head_orientation(asset,binding,posed)
    neutral=np.asarray(asset["positions"])[binding.cap]
    cap_top=neutral[:,1]>=np.quantile(neutral[:,1],.9)
    top=roots[cap_top].mean(axis=0)-center
    up=top-xaxis*np.dot(top,xaxis)-back*np.dot(top,back)
    if np.linalg.norm(up)<1e-6:
        raise ValueError("Invalid natural groom head frame")
    up=up/np.linalg.norm(up)
    hit=field.query(roots)
    if not np.all(hit.near) or not np.isfinite(hit.normal).all():
        raise ValueError("Natural groom requires actual root surface normals")
    side=1. if flow=="natural_part_left" else -1.
    return _natural_flow_vectors(roots,hit.normal,base,binding.front,binding.edge,
                                 center,xaxis,back,up,sides,amount,side)


def _rest_guides(asset, binding, rest, posed, style, length_m, wind, field, flow):
    old, _sides=_guide_paths(binding,rest,posed,style,length_m,(0.,0.,0.))
    # The previous genuine guide arc supplies style and nominal length. A small
    # increase leaves room for individual tip-length variation by sampling
    # along the combed path rather than scaling its coordinates off the scalp.
    lengths=np.linalg.norm(np.diff(old,axis=1),axis=2).sum(axis=1).astype(np.float64)*1.08
    steps=INTERNAL_STEPS*(3 if float(lengths.max())>.32 else 2 if float(lengths.max())>.18 else 1)
    step=lengths/steps
    roots=old[:,0].astype(np.float64)
    pos=roots.copy()
    direction=_unit(old[:,1]-old[:,0],np.array([0.,0.,-1.])).astype(np.float64)
    long=_smooth((lengths-.035)/.065)
    rand=_random(binding.cap,0x6E624EB7)
    target=(.0018+.0022*long)*(.8+.4*rand)
    down=np.array([0.,-1.,0.])
    style_long=_long_style_amount(style,length_m)
    if flow not in ("legacy","natural_part_left","natural_part_right"):
        raise ValueError("Unknown native groom flow")
    if flow!="legacy" and style_long<=0.:
        raise ValueError("Natural soft-part flow experiment requires longer hair")
    if style_long>0.:
        _,_,back,side_weight=_head_orientation(asset,binding,posed)
        lateral_bias=side_weight*style_long
        rear_sweep=.85*back+.15*down
        free_side=_unit(.90*down+.50*back,down)
        if flow!="legacy":
            direction,scale,lateral_bias,rear_sweep,free_side=_natural_root_flow(
                asset,binding,posed,roots,direction,field,style_long,flow)
            target*=scale
    w=_bounded_wind(wind)
    path=np.empty((len(roots),steps+1,3),np.float32)
    path[:,0]=roots
    hit=field.query(pos)
    for j in range(1,steps+1):
        distance=step*j
        q=j/steps
        fall=long*_smooth((distance-.012)/.045)
        # Keep longer frontal fibres travelling backward across the crown
        # before gravity pulls them over the forehead; a style choice, not
        # a mass or length change.
        if style_long>0.:
            frontal_hold=style_long*binding.front*(1.-_smooth((distance-.025)/.035))
            fall*=1.-.75*frontal_hold
        # Keep contact near the hair-bearing scalp as long as the path is
        # still in that region and within a bounded initial wrap arc.
        wrap=hit.near&hit.scalp&(distance<.075+.015*long)
        n=hit.normal
        signed=np.where(hit.near,hit.signed,target)
        transported=_unit(direction-n*(direction*n).sum(axis=1,keepdims=True),direction)
        grav=down-n*(down*n).sum(axis=1,keepdims=True)
        grav_len=np.linalg.norm(grav,axis=1)
        grav=np.where((grav_len>.15)[:,None],_unit(grav,transported),transported)
        comb=_unit(transported*(1.-fall[:,None])+grav*fall[:,None],transported)
        if style_long>0.:
            rear_tangent=_unit(rear_sweep-n*(rear_sweep*n).sum(axis=1,keepdims=True),transported)
            # The lower side scalp flows around/behind the ear, not along an
            # arbitrary sideward tangent. Roots and actual scalp contact stay.
            comb=_unit(comb*(1.-.70*lateral_bias[:,None])+rear_tangent*(.70*lateral_bias[:,None]),comb)
        clearance=np.minimum(target,distance*.40)
        # Follow changing local surface curvature, not a fixed initial tangent.
        # A bounded correction maintains the thin air gap over the skin.
        adjust=np.clip((clearance-signed)/np.maximum(step,1e-8),-.57,.5)
        comb=_unit(comb+n*adjust[:,None],comb)
        free=_unit(direction*(1.-.38*fall[:,None])+down*(.38*fall[:,None])
                   +w[None,:]*(.045*q*long[:,None]),direction)
        if style_long>0.:
            release=lateral_bias*_smooth((distance-.012)/.028)
            free=_unit(free*(1.-.82*release[:,None])+free_side*(.82*release[:,None]),free)
        desired=np.where(wrap[:,None],comb,free)
        # At any near head/neck surface, avoid moving directly through it.
        inward=(desired*n).sum(axis=1)
        prevent=hit.near & (hit.signed<np.maximum(clearance,.0025)) & (inward<0.)
        projected=desired-n*inward[:,None]
        fallback=(_unit(transported*(1.-lateral_bias[:,None])+rear_tangent*lateral_bias[:,None],transported)
                  if style_long>0. else transported)
        desired=np.where(prevent[:,None],_unit(projected+n*.10,fallback),desired)
        trial=pos+desired*step[:,None]
        trial_hit=field.query(trial)
        # Reorient a bounded arc-length step instead of teleporting a point
        # after projection. This does not claim exact finite-fiber collision.
        for _ in range(2):
            bad=trial_hit.near&(trial_hit.signed<clearance)
            if not np.any(bad):
                break
            correction=trial_hit.normal[bad]*(clearance[bad]-trial_hit.signed[bad])[:,None]
            desired[bad]=_unit(trial[bad]+correction-pos[bad],desired[bad])
            trial[bad]=pos[bad]+desired[bad]*step[bad,None]
            corrected=field.query(trial[bad])
            for field_name in ("near","scalp","signed","distance","normal"):
                getattr(trial_hit,field_name)[bad]=getattr(corrected,field_name)
        direction=_unit(trial-pos,desired)
        pos=trial
        hit=trial_hit
        path[:,j]=pos
    return path,lengths




def _resample_repaired(path, length):
    """Trim/redistribute along the repaired polyline, not through its chords."""
    d=np.linalg.norm(np.diff(path,axis=1),axis=2)
    cumulative=np.c_[np.zeros(len(path)),np.cumsum(d,axis=1)]
    # Never invent an extra segment if a correction shortened the path.
    stop=np.minimum(cumulative[:,-1],length)
    q=np.linspace(0.,1.,path.shape[1])[None,:]*stop[:,None]
    i=np.minimum(np.sum(cumulative[:,None,:]<=q[:,:,None],axis=2)-1,path.shape[1]-2)
    i=np.maximum(i,0)
    rows=np.arange(len(path))[:,None]
    lo=cumulative[rows,i];hi=cumulative[rows,i+1]
    t=np.divide(q-lo,hi-lo,out=np.zeros_like(q),where=(hi-lo)>1e-10)
    result=path[rows,i]*(1.-t[:,:,None])+path[rows,i+1]*t[:,:,None]
    result[:,0]=path[:,0]
    return result.astype(np.float32)


def _repair_guide_paths(field, paths, lengths, binding):
    """Rare contact repair with distributed local offsets and exact root pin.

    A fixed step may be unable to clear a steep adjacent scalp facet even
    though the prior step was outside. Move only offending guides, smooth
    their contact correction into adjacent nodes, then sample along the
    repaired arc to the original nominal length. Recheck, never lower the
    local gap criterion.
    """
    out=paths.copy()
    steps=out.shape[1]-1
    long=_smooth((lengths-.035)/.065)
    target=(.0018+.0022*long)*(.8+.4*_random(binding.cap,0x6E624EB7))
    repaired=np.zeros((len(out),steps),bool)
    for _ in range(5):
        h=field.query(out[:,1:].reshape(-1,3))
        bad=np.flatnonzero(h.near&(h.signed<0.))
        if not len(bad):
            break
        guide=bad//steps
        row=bad%steps+1
        repaired[guide,row-1]=True
        distance=np.minimum(lengths[guide],lengths[guide]*row/steps)
        goal=np.minimum(target[guide],distance*.40)
        correction=h.normal[bad]*(goal-h.signed[bad])[:,None]
        # No arbitrary long displacement to disguise a bad scalp. If local
        # repair cannot work within a modest bound, the renderer gate fails.
        norm=np.linalg.norm(correction,axis=1)
        correction*=np.minimum(1.,.008/np.maximum(norm,1e-9))[:,None]
        ids=np.unique(guide)
        remap=np.full(len(out),-1,dtype=np.int32);remap[ids]=np.arange(len(ids))
        delta=np.zeros((len(ids),steps+1,3),np.float64)
        weights=np.zeros((len(ids),steps+1),np.float64)
        for offset,w in ((-2,.22),(-1,.55),(0,1.),(1,.55),(2,.22)):
            j=row+offset
            valid=(j>0)&(j<=steps)
            np.add.at(delta,(remap[guide[valid]],j[valid]),correction[valid]*w)
            np.add.at(weights,(remap[guide[valid]],j[valid]),w)
        patch=out[ids].astype(np.float64)+delta/np.maximum(1.,weights[:,:,None])
        patch[:,0]=out[ids,0]
        out[ids]=_resample_repaired(patch,lengths[ids])
    # Chord resampling can shorten a sharply repaired guide. Restore only
    # a short affected distal tail along its own last tangent, not by
    # scaling the rooted path through the head. The final contact pass below
    # also checks this extension; the renderer retains its arc-ratio guard.
    actual=np.linalg.norm(np.diff(out,axis=1),axis=2).sum(axis=1)
    short=actual<.92*lengths
    if np.any(short):
        tangent=_unit(out[short,-1]-out[short,-2],
                      _unit(out[short,-1]-out[short,0],np.array([0.,-1.,0.])))
        more=np.minimum(.008,.96*lengths[short]-actual[short])
        out[short,-1]+=tangent*more[:,None]
        out[short,-2]+=tangent*(.35*more)[:,None]
        repaired[short,-2:]=True
    # Last rare high-curvature points may be reintroduced by the arc
    # resampling itself. Correct their local gap directly without another
    # whole-path resampling, retaining the original pinned root. The
    # resulting arc lengths are measured and exposed below.
    for _ in range(5):
        h=field.query(out[:,1:].reshape(-1,3))
        bad=np.flatnonzero(h.near&(h.signed<0.))
        if not len(bad):
            break
        guide=bad//steps
        row=bad%steps+1
        repaired[guide,row-1]=True
        goal=np.minimum(target[guide],lengths[guide]*row/steps*.40)
        correction=h.normal[bad]*(goal-h.signed[bad])[:,None]
        norm=np.linalg.norm(correction,axis=1)
        correction*=np.minimum(1.,.008/np.maximum(norm,1e-9))[:,None]
        out[guide,row]+=correction
    return out,int(np.count_nonzero(repaired))


@dataclass(frozen=True)
class RestCombResult:
    bundle: StrandBundle
    guide_paths: np.ndarray
    guide_lengths_m: np.ndarray
    guide_near_count: int
    guide_inside_count: int
    guide_min_signed_m: float | None
    sample_near_count: int
    sample_inside_count: int
    sample_min_signed_m: float | None
    child_near_count: int
    child_inside_count: int
    child_min_signed_m: float | None
    child_projected_points: int
    child_radius_gap_failures: int
    guide_repaired_points: int
    guide_arc_min_ratio: float
    guide_arc_max_ratio: float


def _gaps(field,points):
    h=field.query(points.reshape(-1,3))
    count=int(h.near.sum())
    inner=int(np.count_nonzero(h.near&(h.signed < -CONTACT_TOLERANCE)))
    return count,inner,float(np.min(h.signed[h.near])) if count else None


def _curve_samples(curve,tip,parameters):
    steps=curve.shape[1]-1
    s=tip[:,None]*parameters*steps
    i=np.minimum(np.floor(s).astype(np.int32),steps-1)
    w=s-i
    row=np.arange(len(curve))[:,None]
    return curve[row,i]*(1.-w[:,:,None])+curve[row,i+1]*w[:,:,None]


def _adaptive_native_samples(curve,tip,style,length_m):
    """Eight control knots, retaining a near-root knot and curvature bends.

    Candidates are actual internal guide polyline knots (before the selected
    tip); insert the maximum geometric chord-error point into the current
    partition. This is not a collision check. The unchanged strict actual
    geometry gate is still required after sampling.
    """
    uniform=np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32)
    amount=_long_style_amount(style,length_m)
    if amount<=0.:
        return np.broadcast_to(uniform,(len(curve),len(uniform)))
    from .hair_groom import SPEC
    profile=SPEC["styles"].get(style,SPEC["styles"]["short_textured"])
    nominal=.5*(profile["length"][0]+profile["length"][1]) if length_m is None else float(length_m)
    if not np.isfinite(nominal) or nominal<=0.:
        raise ValueError("Invalid native nominal hair length")
    root_u=min(float(uniform[1]),.0035/nominal)
    steps=curve.shape[1]-1
    # Normalized parameter for each actual guide vertex along the shortened
    # guide path. Points past the actual tip are excluded as candidates.
    candidate_u=(np.arange(steps+1,dtype=np.float64)[None,:]/(tip[:,None]*steps))
    candidate_u=np.minimum(candidate_u,1.)
    candidate_points=_curve_samples(curve,tip,candidate_u)
    selected=np.broadcast_to(np.array([0.,root_u,1.]),(len(curve),3)).copy()
    row=np.arange(len(curve))[:,None]
    while selected.shape[1]<POINTS_PER_STRAND:
        points=_curve_samples(curve,tip,selected)
        index=np.sum(candidate_u[:,:,None]>=selected[:,None,:],axis=2)-1
        index=np.clip(index,0,selected.shape[1]-2)
        p=points[row,index];q=points[row,index+1]
        d=q-p
        relative=candidate_points-p
        proj=np.clip(np.sum(relative*d,axis=2)/np.maximum(np.sum(d*d,axis=2),1e-18),0.,1.)
        residual=relative-d*proj[:,:,None]
        error=np.sum(residual*residual,axis=2)
        valid=(candidate_u>root_u+1e-6)&(candidate_u<1.-1e-6)&(
            np.min(np.abs(candidate_u[:,:,None]-selected[:,None,:]),axis=2)>1e-6)
        if not np.all(np.any(valid,axis=1)):
            raise ValueError("Insufficient guide knots for native strand")
        # Tiny deterministic midpoint tie-break for perfectly straight paths.
        # Geometric squared error remains the dominant score.
        tie=(candidate_u-selected[row,index])*(selected[row,index+1]-candidate_u)
        choice=np.argmax(np.where(valid,error+1e-12*tie,-np.inf),axis=1)
        selected=np.sort(np.concatenate((selected,candidate_u[np.arange(len(curve)),choice,None]),axis=1),axis=1)
    u=((1.-amount)*uniform[None,:]+amount*selected).astype(np.float32)
    if not np.isfinite(u).all() or np.any(u[:,0]!=0.) or np.any(u[:,-1]!=1.) or np.any(np.diff(u,axis=1)<=0.):
        raise ValueError("Invalid curvature-adaptive native arc samples")
    return u


def build_scalp_rest_comb(asset,rest,posed,*,style="short_textured",length_m=None,
                          density=None,wind=(0.,0.,0.),binding=None,flow="legacy"):
    """Opt-in static rest comb, output still genuine 120k native strand curves."""
    b=prepare_scalp_binding(asset,1. if density is None else density) if binding is None else binding
    if b.source_positions_id!=id(asset["positions"]):
        raise ValueError("Rest comb binding belongs to a different asset")
    if density is not None and _strand_count(density)!=len(b.strand_ids):
        raise ValueError("Density changed; prepare a new strand binding")
    rest=np.asarray(rest)
    posed=np.asarray(posed)
    if (rest.shape!=(b.vertex_count,3) or posed.shape!=rest.shape or not np.isfinite(rest).all()
            or not np.isfinite(posed).all() or np.max(np.abs(posed))>1e5):
        raise ValueError("Invalid rest-comb body")
    field=HeadSurface(asset,posed,b.cap)
    guides,lengths=_rest_guides(asset,b,rest,posed,style,length_m,wind,field,flow)
    guides,guide_repaired_points=_repair_guide_paths(field,guides,lengths,b)
    n=len(b.strand_ids)
    steps=guides.shape[1]-1
    pts=np.empty((n,POINTS_PER_STRAND,3),np.float32)
    u=np.linspace(0.,1.,POINTS_PER_STRAND,dtype=np.float32)
    adaptive=_long_style_amount(style,length_m)>0.
    radii=np.empty((n,POINTS_PER_STRAND),np.float32) if adaptive else None
    for start in range(0,n,BATCH_SIZE):
        stop=min(start+BATCH_SIZE,n)
        ids=b.strand_ids[start:stop]
        tri=b.faces[b.root_faces[start:stop]]
        bary=b.barycentric[start:stop]
        gtri=guides[tri]
        curve=np.einsum("ni,nipd->npd",bary,gtri,optimize=True)
        # Do not blend opposite paths around the head into a shortcut through
        # its interior. In a genuinely diverging root triangle, take the
        # dominant adjacent guide and a shrinking root-space offset instead.
        spread=np.maximum.reduce([np.linalg.norm(gtri[:,i]-gtri[:,j],axis=2) for i,j in ((0,1),(1,2),(2,0))])
        divergent=np.max(spread-spread[:,:1],axis=1)>.006
        if np.any(divergent):
            dg=gtri[divergent,np.argmax(bary[divergent],axis=1)]
            offset=curve[divergent,:1]-dg[:,:1]
            fade=np.linspace(1.,.45,steps+1,dtype=np.float32)
            curve[divergent]=dg+offset*fade[None,:,None]
        # Tip variation is a shortened sample of the same actual comb path.
        # No radial scaling of the whole path through the head surface.
        tip=(.84+.16*_random(ids,0x9E3779B9)).astype(np.float32)
        if adaptive:
            local_u=_adaptive_native_samples(curve,tip,style,length_m)
            points=_curve_samples(curve,tip,local_u)
            radii[start:stop]=(b.radius[start:stop,None]*(1.-.86*local_u**3)).astype(np.float32)
        else:
            # Keep the original short-hair arithmetic and storage exactly.
            s=tip[:,None]*u[None,:]*steps
            i=np.minimum(np.floor(s).astype(np.int32),steps-1)
            w=s-i
            row=np.arange(stop-start)[:,None]
            points=curve[row,i]*(1.-w[:,:,None])+curve[row,i+1]*w[:,:,None]
        points[:,0]=curve[:,0]
        pts[start:stop]=points
    if not adaptive:
        radii=(b.radius[:,None]*(1.-.86*u[None,:]**3)).astype(np.float32)
    if not np.isfinite(pts).all():
        raise ValueError("Invalid rest-comb strand")
    # Every non-root native control point receives a bounded-radius query,
    # with only rare low-gap points moved along the actual nearest skin normal.
    # The root remains untouched. This is still a local vertex-normal gap
    # diagnostic; segment interiors and true triangle/radius contact are not proven.
    total_near=total_inner=projected=radius_failures=0
    min_gap=None
    for start in range(0,n,BATCH_SIZE):
        stop=min(start+BATCH_SIZE,n)
        child=pts[start:stop,1:].reshape(-1,3).copy()
        goal=(radii[start:stop,1:]+.00008).reshape(-1)
        h=field.query(child)
        changed=np.zeros(len(child),bool)
        for _ in range(3):
            bad=h.near&(h.signed<goal)
            if not np.any(bad):
                break
            changed|=bad
            child[bad]+=h.normal[bad]*(goal[bad]-h.signed[bad])[:,None]
            q=field.query(child[bad])
            for key in ("near","scalp","signed","distance","normal"):
                getattr(h,key)[bad]=getattr(q,key)
        pts[start:stop,1:]=child.reshape(stop-start,POINTS_PER_STRAND-1,3)
        projected+=int(changed.sum())
        total_near+=int(h.near.sum())
        total_inner+=int(np.count_nonzero(h.near&(h.signed < -CONTACT_TOLERANCE)))
        # The positive local normal gap should exceed the actual shaft radius.
        # Triangle interiors/segment smoothing remain outside this proxy.
        radius_failures+=int(np.count_nonzero(h.near&(h.signed<radii[start:stop,1:].reshape(-1))))
        if np.any(h.near):
            local=float(np.min(h.signed[h.near]))
            min_gap=local if min_gap is None else min(local,min_gap)
    bundle=StrandBundle(pts,radii,b,len(b.cap))
    gd=_gaps(field,guides[:,1:])
    sd=_gaps(field,pts[:min(2048,len(pts)),1:])
    return RestCombResult(bundle,guides,lengths,*gd,*sd,total_near,total_inner,min_gap,projected,radius_failures,guide_repaired_points,
                          float(np.min(np.linalg.norm(np.diff(guides,axis=1),axis=2).sum(axis=1)/lengths)),
                          float(np.max(np.linalg.norm(np.diff(guides,axis=1),axis=2).sum(axis=1)/lengths)))
