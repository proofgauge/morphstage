"""Research-only steering response inside a declared binary32 dot-rounding band.

Do not use this to excuse any finite-radius, root, or surface contact.
Only the near-zero inward component of the old steering reaction changes.
"""
import numpy as np
from .hair_groom import _unit

# For two unit-scale vectors whose components are independently rounded to
# binary32: |fl(x)·fl(y)-x·y| <= (2u+u²)||x||||y||. A conventional binary32
# three-products/two-sums dot adds gamma_5(1+u)^2||x||||y||. The actual dot
# here operates in binary64 on stored geometry, so this is a conservative
# direct input-representation/arithmetic scale, not a bound on upstream
# triangulation, vertex selection, normal generation, or physical contact.
U32=2.**-24
GAMMA5=(5.*U32)/(1.-5.*U32)
MAX_NORM=1.000001
BAND=((2.*U32+U32**2)+GAMMA5*(1.+U32)**2)*MAX_NORM**2+16.*np.finfo(np.float64).eps

def rounding_prevent_direction(desired,projected,normal,inward,prevent,transported):
    desired=np.asarray(desired);projected=np.asarray(projected);normal=np.asarray(normal)
    inward=np.asarray(inward);prevent=np.asarray(prevent);transported=np.asarray(transported)
    n=len(inward)
    if (inward.shape!=(n,) or prevent.shape!=(n,) or prevent.dtype!=np.bool_
        or any(x.shape!=(n,3) or not np.isfinite(x).all() for x in (desired,projected,normal,transported))
        or not np.isfinite(inward).all() or np.any(prevent&(inward>=0.))):
        raise ValueError("Invalid guide steering input; HOLD")
    # Do exactly the original operation before any narrow-band modification.
    old=np.where(prevent[:,None],_unit(projected+normal*.10,transported),desired)
    band=prevent&(inward>-BAND)
    if not np.any(band):return old
    if np.any(np.linalg.norm(desired[band],axis=1)>MAX_NORM) or np.any(np.linalg.norm(normal[band],axis=1)>MAX_NORM):
        raise ValueError("Input outside stated dot-rounding scale; HOLD")
    x=(-inward[band])/BAND  # strictly 0<x<1
    lift=.10*(x*x*(3.-2.*x))
    # Near zero, the correction magnitude and its derivative approach zero;
    # at the negative band edge it matches the exact legacy .10 response.
    old[band]=_unit(projected[band]+normal[band]*lift[:,None],transported[band])
    return old
