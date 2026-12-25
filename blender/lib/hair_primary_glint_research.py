"""Measured-width primary-glint research; isolated material only.

Wortmann et al. JCS 54 (2003), Table I dark hair 1 cm: primary lobe
FWHM 10.3 degrees, at incidence 40 degrees relative to shaft normal.
The Chiang longitudinal lobe is a proxy, not a fitted full goniometer.
"""
from __future__ import annotations
import math
import numpy as np
INCIDENCE_DEG=40.
TARGET_FWHM_DEG=10.3

def _log_i0(x):
    x=np.asarray(x,float)
    if np.any(x<0) or not np.isfinite(x).all():raise ValueError("Invalid Bessel argument; HOLD")
    out=np.empty_like(x);low=x<500.
    out[low]=np.log(np.i0(x[low]))
    y=x[~low]
    out[~low]=y-.5*np.log(2*np.pi*y)+np.log1p(1/(8*y)+9/(128*y*y)+225/(3072*y*y*y))
    return out

def longitudinal_width(beta,offset_deg=2.):
    """Primary M-only relative FWHM in the incidence-plane detector angle.

    From Chiang et al. 2016 Eq.7 and the longitudinal variance formula.
    The constant normalization cancels in half-height; the result is not
    the integrated azimuthal/fresnel/multiple-scattering response. Limit
    the analysis to the measured detector-side hemisphere of 0–80°.
    """
    if not math.isfinite(beta) or not .02<=beta<=.5 or not math.isfinite(offset_deg) or not 0.<=offset_deg<=4.:
        raise ValueError("Outside validated research domain; HOLD")
    v=(.726*beta+.812*beta**2+3.7*beta**20)**2
    t=np.radians(np.linspace(0.,80.,16001))
    inc=math.radians(INCIDENCE_DEG)
    # Opposite outgoing inclination; root-to-tip reflection is shifted by
    # twice the cuticle tilt (detector angle from the shaft normal).
    theta_o=-(t+math.radians(2.*offset_deg))
    log=_log_i0(np.cos(inc)*np.cos(theta_o)/v)-np.sin(inc)*np.sin(theta_o)/v
    if not np.isfinite(log).all():raise ValueError("Nonfinite lobe; HOLD")
    peak=int(np.argmax(log));goal=log[peak]-math.log(2.)
    inside=np.flatnonzero(log>=goal)
    if not len(inside) or inside[0]==0 or inside[-1]==len(t)-1 or len(inside)!=inside[-1]-inside[0]+1:
        raise ValueError("Unbounded half-height in measured domain; HOLD")
    lo,hi=int(inside[0]),int(inside[-1])
    def cross(i,j):return t[i]+(t[j]-t[i])*(goal-log[i])/(log[j]-log[i])
    return (math.degrees(cross(hi,hi+1)-cross(lo-1,lo)),math.degrees(t[peak]))

def measured_coat(old_beta=.38,offset_deg=2.):
    lo,hi=.02,.25
    if not longitudinal_width(lo,offset_deg)[0]<TARGET_FWHM_DEG<longitudinal_width(hi,offset_deg)[0]:
        raise ValueError("No measured width bracket; HOLD")
    for _ in range(48):
        mid=.5*(lo+hi)
        if longitudinal_width(mid,offset_deg)[0]<TARGET_FWHM_DEG:lo=mid
        else:hi=mid
    beta=.5*(lo+hi)
    coat=1.-beta/old_beta
    if not 0.<coat<1.:raise ValueError("Invalid coat; HOLD")
    return dict(primary_beta=beta,coat=coat,target_deg=TARGET_FWHM_DEG,
                model_width_deg=longitudinal_width(beta,offset_deg)[0],
                old_model_width_deg=longitudinal_width(old_beta,offset_deg)[0],
                peak_deg=longitudinal_width(beta,offset_deg)[1],
                primary_low_high_deg=[longitudinal_width(beta*.88,offset_deg)[0],longitudinal_width(beta*1.12,offset_deg)[0]])

def apply_primary_coat(shader):
    """Only the Chiang first-reflection roughness modifier; all other inputs
    (Color, absorption mode, alpha, radial roughness, random) untouched."""
    if shader.type!="BSDF_HAIR_PRINCIPLED" or shader.model!="CHIANG" or shader.parametrization!="COLOR":
        raise ValueError("Wrong hair material; HOLD")
    I=shader.inputs
    for name,value in (("Roughness",.38),("Radial Roughness",.48),("Random Roughness",.12),("Coat",0.),("Offset",math.radians(2.))):
        if I[name].is_linked or not math.isclose(I[name].default_value,value,abs_tol=1e-6):
            raise ValueError("Wrong baseline input: "+name+"; HOLD")
    result=measured_coat()
    I["Coat"].default_value=result["coat"]
    result["stored_coat"]=float(I["Coat"].default_value)
    return result
