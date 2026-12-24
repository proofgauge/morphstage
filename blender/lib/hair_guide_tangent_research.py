"""Research-only continuous near-tangent scalp guide steering.

The existing prevent predicate, signed gaps, root frame, ideal arc step,
subsequent trial-contact repair and strict physical gates are unchanged.
This one response removes the fixed 0.10 normal-vector jump as inward
approaches zero, while matching the old response for inward <= -0.10.
"""
import numpy as np
from .hair_groom import _unit


def continuous_prevent_direction(desired, projected, normal, inward, prevent, transported):
    desired=np.asarray(desired);projected=np.asarray(projected);normal=np.asarray(normal)
    inward=np.asarray(inward);prevent=np.asarray(prevent);transported=np.asarray(transported)
    n=len(inward)
    if (inward.shape!=(n,) or prevent.shape!=(n,) or prevent.dtype!=np.bool_
            or any(x.shape!=(n,3) or not np.isfinite(x).all() for x in (desired,projected,normal,transported))
            or not np.isfinite(inward).all() or np.any(prevent & (inward>=0.))):
        raise ValueError("Invalid guide steering; HOLD")
    # Reflect very small inward normal components; cap the positive
    # response at the original constant. Corrective direction is continuous
    # as inward approaches 0-, with old response unchanged for <= -0.10.
    lift=np.minimum(.10,np.maximum(0.,-inward))
    corrected=_unit(projected+normal*lift[:,None],transported)
    return np.where(prevent[:,None],corrected,desired)
