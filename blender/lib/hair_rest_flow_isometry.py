"""Opt-in native post-comb rest flow. Length-conserving, not hair dynamics.

Use with a completed curvature-adaptive rest comb and then rerun the complete
original proxy and true posed-triangle checks. No hidden solver acceptance,
renderer default, or independent geometric root estimation.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .hair_groom import _smooth
from .hair_rest_comb_adaptive import HeadSurface, _head_orientation
from .hair_strands import StrandBundle


def _rotate(v, axes, angles):
    """Batched Rodrigues rotation, all operands in posed GNM Y-up metres."""
    axis=axes[:,None,:]
    c=np.cos(angles)[:,None,None]; s=np.sin(angles)[:,None,None]
    return v*c + np.cross(axis,v)*s + axis*(v*axis).sum(axis=-1,keepdims=True)*(1.-c)


def _unit(v):
    n=np.linalg.norm(v,axis=-1,keepdims=True)
    return v/np.maximum(n,1.e-12)


@dataclass(frozen=True)
class RestFlow:
    bundle: StrandBundle
    limited_strands: int
    retained_original_shafts: int


def style_native_rest_flow(asset,posed,bundle,*,part="left"):
    """Restyle with the unchanged local radius gate, never a true-contact proof."""
    field=HeadSurface(asset,posed,bundle.binding.cap)
    return _style_native_rest_flow(asset,posed,bundle,field,part=part)


def _style_native_rest_flow(asset, posed, bundle, field, *, part="left"):
    """Style only; roots come from the exact same immutable faces and weights.

    The near-root departure link stays in the original orientation; its tiny
    floating point root representation is canonicalized once for this mode.
    The rest of each shaft turns rigidly about control one. A crown-local twist
    and a gentle tuck at the lateral scalp are thus independent of guide
    divergence, knot spacing and strand count. The result is *not* a collision
    certificate, even if the incoming bundle has one.
    """
    if part not in ("left","right"):
        raise ValueError("Select left or right native rest flow")
    b=bundle.binding
    if id(asset["positions"])!=b.source_positions_id:
        raise ValueError("Rest-flow binding does not belong to supplied head")
    xyz=np.asarray(posed,dtype=np.float64)
    p=np.asarray(bundle.positions)
    if (xyz.shape!=(b.vertex_count,3) or p.dtype!=np.float32 or
        p.ndim!=3 or p.shape[0]!=len(b.strand_ids) or p.shape[1]<3 or p.shape[2]!=3 or
        not np.isfinite(xyz).all() or not np.isfinite(p).all()):
        raise ValueError("Invalid posed head or native rest-flow curves")
    center,lr,back,ear=_head_orientation(asset,b,xyz)
    cap=b.cap; neutral=np.asarray(asset["positions"])[cap]
    high=neutral[:,1]>=np.quantile(neutral[:,1],.9)
    up=xyz[cap[high]].mean(axis=0)-center
    up=up-lr*np.dot(up,lr)-back*np.dot(up,back)
    if np.linalg.norm(up)<1.e-7:
        raise ValueError("Degenerate actual scalp frame")
    up=_unit(up)
    local=xyz[cap]-center
    width=max(np.quantile(np.abs(local@lr),.95),1.e-8)
    lo,hi=(local@up).min(),(local@up).max()
    zlo,zhi=(local@back).min(),(local@back).max()
    mirror=1. if part=="left" else -1.
    # Rest-space partition is not indexed by a hard left/right strand split;
    # signed temple tilt below tends to zero smoothly at the centre line.
    output=p.copy()
    limited=retained=0
    for first in range(0,len(p),8192):
        sl=slice(first,min(first+8192,len(p)))
        fi=b.faces[b.root_faces[sl]]
        bary=b.barycentric[sl].astype(np.float64)
        tri=xyz[cap[fi]]
        roots=np.einsum("ni,nij->nj",bary,tri,optimize=True)
        if np.max(np.linalg.norm(roots-p[sl,0],axis=1))>5.e-7:
            raise ValueError("Input native roots do not match their posed scalp face")
        relative=roots-center
        x=relative@lr/width
        h=(relative@up-lo)/max(hi-lo,1.e-8)
        z=(relative@back-zlo)/max(zhi-zlo,1.e-8)
        n=_unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
        if np.any(np.linalg.norm(n,axis=1)<.999):
            raise ValueError("Collapsed native root face")
        source=p[sl].astype(np.float64)
        pivot=source[:,1:2]
        v=source[:,2:]-pivot
        # An off-centre crown whorl, authored rather than inferred from sex or
        # ancestry. Orient toward a spiralling scalp tangent, not outward lift.
        dx=x-.14*mirror; dz=z-.63
        rad=dx[:,None]*lr + 1.4*dz[:,None]*back
        rad=_unit(rad-n*(rad*n).sum(axis=1,keepdims=True))
        desired=_unit(rad+mirror*.55*np.cross(n,rad))
        shaft=source[:,2]-source[:,1]
        tan=_unit(shaft-n*(shaft*n).sum(axis=1,keepdims=True))
        cross=(np.cross(tan,desired)*n).sum(axis=1)
        # A small bounded turn instead of discontinuous angles near +/-pi.
        crown=_smooth((h-.64)/.28)*np.exp(-((dx/.55)**2+(dz/.33)**2))
        theta=np.deg2rad(5.0)*crown*cross
        unrotated=v
        # For descending hair, positive outward-right offsets turn *down*
        # and downward offsets turn *in*. Keep initial departure unmodified.
        # Upward crown fibres are not tucked against the scalp.
        side=np.einsum("ni,ni->n",bary,ear[fi])
        descending=_smooth(-((source[:,-1]-source[:,1])@up)/.035)
        tilt=-np.deg2rad(3.5)*side*descending*np.tanh(x/.25)
        axis=np.broadcast_to(np.cross(lr,up),(len(tri),3))
        def place(index,amount):
            v1=_rotate(unrotated[index],n[index],theta[index]*amount)
            return (pivot[index]+_rotate(v1,axis[index],tilt[index]*amount)).astype(np.float32)
        index=np.arange(len(tri)); fraction=np.ones(len(tri))
        shaft=place(index,fraction)
        goal=bundle.radii[sl,2:]
        def bad(idx):
            hit=field.query(shaft[idx].reshape(-1,3))
            return np.any((hit.near & (hit.signed<goal[idx].ravel())).reshape(len(idx),-1),axis=1)
        # Skin contact takes precedence over a cosmetic rotation. Backtrack
        # only the failing shafts, testing actual stored floats, never radius
        # or strand count. Count and disclose any unchanged rotations.
        pending=index[bad(index)]; limited+=len(pending)
        for _ in range(4):
            if not len(pending):break
            fraction[pending]*=.5
            shaft[pending]=place(pending,fraction[pending])
            pending=pending[bad(pending)]
        retained+=len(pending)
        if len(pending):
            shaft[pending]=p[sl,2:][pending]
            if np.any(bad(pending)):
                raise ValueError("Incoming comb failed its retained local scalp radius gate")
        output[sl,2:]=shaft
        output[sl,0]=roots
    return RestFlow(StrandBundle(output,bundle.radii,b,bundle.guide_count),int(limited),int(retained))
